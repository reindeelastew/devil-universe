import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";
import { OrbitControls } from "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js";

const view = document.querySelector("#universe-view");
const dot = document.querySelector("#connection-dot");
const connectionLabel = document.querySelector("#connection-label");
const timeDays = document.querySelector("#time-days");
const stepCount = document.querySelector("#step-count");
const coordX = document.querySelector("#coord-x");
const coordY = document.querySelector("#coord-y");
const coordZ = document.querySelector("#coord-z");
const modelDescription = document.querySelector("#model-description");
const advanceDayButton = document.querySelector("#advance-day");
const advanceYearButton = document.querySelector("#advance-year");
const resetButton = document.querySelector("#reset");

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x030711);
scene.fog = new THREE.FogExp2(0x030711, 0.018);

const camera = new THREE.PerspectiveCamera(48, 1, 0.1, 100);
camera.position.set(2.5, 2.2, 4.5);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(view.clientWidth, view.clientHeight);
view.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.set(0, 0, 0);

scene.add(new THREE.AmbientLight(0x9aaccb, 1.25));
const starLight = new THREE.PointLight(0xffdf9b, 85, 30);
scene.add(starLight);

const star = new THREE.Mesh(
  new THREE.SphereGeometry(0.12, 32, 24),
  new THREE.MeshBasicMaterial({ color: 0xffd27a })
);
scene.add(star);

const planet = new THREE.Mesh(
  new THREE.SphereGeometry(0.045, 24, 18),
  new THREE.MeshStandardMaterial({ color: 0x5d9fe8, roughness: 0.8 })
);
scene.add(planet);

const orbitPoints = [];
for (let i = 0; i <= 256; i++) {
  const angle = (i / 256) * Math.PI * 2;
  orbitPoints.push(new THREE.Vector3(Math.cos(angle), Math.sin(angle), 0));
}
const orbit = new THREE.LineLoop(
  new THREE.BufferGeometry().setFromPoints(orbitPoints),
  new THREE.LineBasicMaterial({ color: 0x344b70, transparent: true, opacity: 0.8 })
);
scene.add(orbit);

const grid = new THREE.GridHelper(5, 20, 0x26354e, 0x17243a);
grid.rotation.x = Math.PI / 2;
grid.position.z = -0.015;
scene.add(grid);

function resize() {
  const width = Math.max(view.clientWidth, 1);
  const height = Math.max(view.clientHeight, 1);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
}
new ResizeObserver(resize).observe(view);

function formatCoordinate(value) {
  return Number(value).toFixed(4);
}

function renderState(data) {
  timeDays.innerHTML = `${Number(data.time_days).toFixed(2)} <small>days</small>`;
  stepCount.textContent = `ステップ数：${data.step_count}`;

  const planetData = data.bodies.find((body) => body.kind === "planet");
  if (planetData) {
    const { x, y, z } = planetData.position;
    // Simulation coordinates use x-y as the orbital plane. Three.js uses
    // y as vertical here, so map simulation y to the scene's z axis.
    planet.position.set(x, 0, y);
    coordX.textContent = formatCoordinate(x);
    coordY.textContent = formatCoordinate(y);
    coordZ.textContent = formatCoordinate(z);
  }
  modelDescription.textContent = data.model.description;
}

async function requestState() {
  const response = await fetch("/api/state");
  if (!response.ok) throw new Error("状態の取得に失敗しました");
  renderState(await response.json());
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
    if (!response.ok) throw new Error("シミュレーション操作に失敗しました");
    renderState(await response.json());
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
