import * as THREE from "three";
import { OrbitControls } from "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js";

const view = document.querySelector("#universe-view");
const dot = document.querySelector("#connection-dot");
const connectionLabel = document.querySelector("#connection-label");
const timeDays = document.querySelector("#time-days");
const stepCount = document.querySelector("#step-count");
const coordX = document.querySelector("#coord-x");
const coordY = document.querySelector("#coord-y");
const coordZ = document.querySelector("#coord-z");
const bodyName = document.querySelector("#body-name");
const bodySummary = document.querySelector("#body-summary");
const modelDescription = document.querySelector("#model-description");
const advanceDayButton = document.querySelector("#advance-day");
const advanceYearButton = document.querySelector("#advance-year");
const resetButton = document.querySelector("#reset");
const addBodyForm = document.querySelector("#add-body-form");

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x030711);
scene.fog = new THREE.FogExp2(0x030711, 0.008);

const camera = new THREE.PerspectiveCamera(48, 1, 0.01, 1000);
camera.position.set(3, 3, 7);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(view.clientWidth, view.clientHeight);
view.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.set(0, 0, 0);

scene.add(new THREE.AmbientLight(0x9aaccb, 1.25));
scene.add(new THREE.HemisphereLight(0x7895c8, 0x111827, 0.7));

const grid = new THREE.GridHelper(20, 80, 0x26354e, 0x17243a);
grid.position.y = -0.015;
scene.add(grid);

const bodyObjects = new Map();
const bodyTrails = new Map();
const palette = [0x5d9fe8, 0xd68b5d, 0x9b83d7, 0x6ac4a2, 0xd5c36a, 0xc477a8];

function toScenePosition(position) {
  return new THREE.Vector3(position.x, position.z, -position.y);
}

function createBodyObject(body, index) {
  const isStar = body.kind === "star";
  const isMoon = body.kind === "moon";
  const visualRadius = Math.max(Number(body.radius) || 0, isStar ? 0.09 : isMoon ? 0.018 : 0.025);
  const material = isStar
    ? new THREE.MeshBasicMaterial({ color: 0xffd27a })
    : new THREE.MeshStandardMaterial({ color: palette[index % palette.length], roughness: 0.78 });
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(visualRadius, 24, 18),
    material
  );
  scene.add(mesh);

  if (isStar) {
    const light = new THREE.PointLight(0xffdf9b, 70, 80);
    mesh.add(light);
  }

  const trailMaterial = new THREE.LineBasicMaterial({
    color: isStar ? 0xffd27a : palette[index % palette.length],
    transparent: true,
    opacity: 0.58
  });
  const trail = new THREE.Line(
    new THREE.BufferGeometry(),
    trailMaterial
  );
  scene.add(trail);

  bodyObjects.set(body.id, mesh);
  bodyTrails.set(body.id, { line: trail, points: [] });
  return mesh;
}

function updateBodyObjects(bodies, timeDaysValue) {
  const activeIds = new Set(bodies.map((body) => body.id));

  for (const [id, mesh] of bodyObjects) {
    if (!activeIds.has(id)) {
      scene.remove(mesh);
      mesh.geometry.dispose();
      mesh.material.dispose();
      bodyObjects.delete(id);
      const trailData = bodyTrails.get(id);
      if (trailData) {
        scene.remove(trailData.line);
        trailData.line.geometry.dispose();
        trailData.line.material.dispose();
        bodyTrails.delete(id);
      }
    }
  }

  bodies.forEach((body, index) => {
    const mesh = bodyObjects.get(body.id) || createBodyObject(body, index);
    const position = toScenePosition(body.position);
    mesh.position.copy(position);

    const trailData = bodyTrails.get(body.id);
    if (timeDaysValue === 0) trailData.points = [];
    const last = trailData.points[trailData.points.length - 1];
    if (!last || last.distanceToSquared(position) > 1e-12) {
      trailData.points.push(position.clone());
      if (trailData.points.length > 1200) trailData.points.shift();
      trailData.line.geometry.dispose();
      trailData.line.geometry = new THREE.BufferGeometry().setFromPoints(trailData.points);
    }
  });
}

function resize() {
  const width = Math.max(view.clientWidth, 1);
  const height = Math.max(view.clientHeight, 1);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
}
new ResizeObserver(resize).observe(view);

function formatCoordinate(value) {
  return Number(value).toFixed(5);
}

function renderState(data) {
  const days = Number(data.time_days);
  timeDays.innerHTML = `${days.toFixed(2)} <small>days</small>`;
  stepCount.textContent = `ステップ数：${Number(data.step_count).toLocaleString()}`;

  const bodies = data.bodies || [];
  updateBodyObjects(bodies, days);
  const selected = bodies.find((body) => body.kind !== "star") || bodies[0];

  if (selected) {
    bodyName.textContent = selected.name;
    const { x, y, z } = selected.position;
    coordX.textContent = formatCoordinate(x);
    coordY.textContent = formatCoordinate(y);
    coordZ.textContent = formatCoordinate(z);
  } else {
    bodyName.textContent = "天体なし";
  }

  const diagnostics = data.diagnostics || {};
  bodySummary.textContent = `天体数：${bodies.length} ／ 相対エネルギー誤差：${Number(diagnostics.relative_energy_error || 0).toExponential(2)}`;
  modelDescription.textContent = data.model.description;
}

async function readResponse(response) {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof payload.detail === "string" ? payload.detail : "シミュレーション操作に失敗しました";
    throw new Error(detail);
  }
  return payload;
}

async function requestState() {
  const response = await fetch("/api/state");
  renderState(await readResponse(response));
}

async function postAction(path, body) {
  const buttons = [advanceDayButton, advanceYearButton, resetButton];
  buttons.forEach((button) => { button.disabled = true; });
  try {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined
    });
    renderState(await readResponse(response));
    connectionLabel.textContent = "シミュレーション更新済み";
  } catch (error) {
    connectionLabel.textContent = error.message;
  } finally {
    buttons.forEach((button) => { button.disabled = false; });
  }
}

advanceDayButton.addEventListener("click", () => {
  postAction("/api/advance", { seconds: 86400 });
});
advanceYearButton.addEventListener("click", () => {
  postAction("/api/advance", { seconds: 31557600 });
});
resetButton.addEventListener("click", () => postAction("/api/reset"));

addBodyForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(addBodyForm);
  const number = (key) => Number(form.get(key));
  const payload = {
    name: String(form.get("name")).trim(),
    mass: number("mass"),
    kind: String(form.get("kind")),
    radius: number("radius"),
    position: [number("x"), number("y"), number("z")],
    velocity: [number("vx"), number("vy"), number("vz")]
  };
  const submitButton = addBodyForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  try {
    const response = await fetch("/api/bodies", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    renderState(await readResponse(response));
    connectionLabel.textContent = "天体を追加しました";
  } catch (error) {
    connectionLabel.textContent = error.message;
  } finally {
    submitButton.disabled = false;
  }
});

const protocol = location.protocol === "https:" ? "wss" : "ws";
const socket = new WebSocket(`${protocol}://${location.host}/ws`);
socket.addEventListener("open", () => {
  dot.classList.add("online");
  connectionLabel.textContent = "サーバー接続中";
});
socket.addEventListener("message", (event) => {
  renderState(JSON.parse(event.data));
});
socket.addEventListener("close", () => {
  dot.classList.remove("online");
  connectionLabel.textContent = "接続が切れました（再読み込みしてください）";
});
socket.addEventListener("error", () => {
  dot.classList.remove("online");
  connectionLabel.textContent = "接続エラー";
});

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();

requestState().catch((error) => {
  connectionLabel.textContent = error.message;
});
