"""FastAPI application for the DEVIL UNIVERSE prototype."""
from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.simulation.state import UniverseState

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

app = FastAPI(title="DEVIL UNIVERSE", version="0.4.0")
state = UniverseState()
state_lock = asyncio.Lock()
connections: set[WebSocket] = set()


class AdvanceRequest(BaseModel):
    seconds: float = Field(default=86_400.0, ge=0, le=31_557_600_000)


class ResolutionRequest(BaseModel):
    level: str = Field(pattern="^(coarse|macro|regional|local|micro)$")
    reason: str = Field(default="requested_by_user", min_length=1, max_length=200)
    latitude_deg: float = Field(default=0.0, ge=-90, le=90)
    longitude_deg: float = Field(default=0.0, ge=-180, le=180)


class AdaptiveResolutionRequest(BaseModel):
    enabled: bool = True
    latitude_deg: float = Field(default=0.0, ge=-90, le=90)
    longitude_deg: float = Field(default=0.0, ge=-180, le=180)
    local_on_temperature_gradient_c: float = Field(default=8.0, gt=0)
    local_off_temperature_gradient_c: float = Field(default=4.0, ge=0)
    local_on_moisture_gradient: float = Field(default=0.25, gt=0)
    local_off_moisture_gradient: float = Field(default=0.12, ge=0)
    calm_steps_to_demote: int = Field(default=5, ge=1, le=1000)


class LocalPatchRequest(BaseModel):
    patch_id: str = Field(min_length=1, max_length=80)
    latitude_deg: float = Field(ge=-90, le=90)
    longitude_deg: float = Field(ge=-180, le=180)


class AddBodyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    mass: float = Field(gt=0)
    position: list[float]
    velocity: list[float]
    kind: str = Field(default="planet", min_length=1, max_length=30)
    radius: float = Field(default=0.04, ge=0)
    body_id: str | None = Field(default=None, min_length=1, max_length=80)


async def broadcast_state() -> None:
    payload = state.to_dict()
    stale: list[WebSocket] = []
    for socket in list(connections):
        try:
            await socket.send_json(payload)
        except Exception:
            stale.append(socket)
    for socket in stale:
        connections.discard(socket)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "project": "DEVIL UNIVERSE", "version": "0.4.0"}


@app.get("/api/state")
async def get_state() -> dict:
    async with state_lock:
        return state.to_dict()


@app.post("/api/advance")
async def advance(request: AdvanceRequest) -> dict:
    async with state_lock:
        try:
            state.advance(request.seconds)
            payload = state.to_dict()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    await broadcast_state()
    return payload


@app.post("/api/bodies")
async def add_body(request: AddBodyRequest) -> dict:
    async with state_lock:
        try:
            state.add_body(
                name=request.name,
                mass=request.mass,
                position=request.position,
                velocity=request.velocity,
                kind=request.kind,
                radius=request.radius,
                body_id=request.body_id,
            )
            payload = state.to_dict()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    await broadcast_state()
    return payload


@app.post("/api/bodies/{body_id}/resolution")
async def set_body_resolution(body_id: str, request: ResolutionRequest) -> dict:
    async with state_lock:
        try:
            state.set_resolution(
                body_id,
                request.level,
                reason=request.reason,
                latitude_deg=request.latitude_deg,
                longitude_deg=request.longitude_deg,
            )
            payload = state.to_dict()
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    await broadcast_state()
    return payload


@app.post("/api/bodies/{body_id}/adaptive-resolution")
async def configure_adaptive_resolution(body_id: str, request: AdaptiveResolutionRequest) -> dict:
    async with state_lock:
        try:
            if request.enabled:
                policy = state.enable_adaptive_resolution(
                    body_id,
                    latitude_deg=request.latitude_deg,
                    longitude_deg=request.longitude_deg,
                    enabled=True,
                    local_on_temperature_gradient_c=request.local_on_temperature_gradient_c,
                    local_off_temperature_gradient_c=request.local_off_temperature_gradient_c,
                    local_on_moisture_gradient=request.local_on_moisture_gradient,
                    local_off_moisture_gradient=request.local_off_moisture_gradient,
                    calm_steps_to_demote=request.calm_steps_to_demote,
                )
            else:
                policy = state.disable_adaptive_resolution(body_id)
            payload = state.to_dict()
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    await broadcast_state()
    return {"policy": policy, "state": payload}


@app.post("/api/bodies/{body_id}/local-patches")
async def add_local_patch(body_id: str, request: LocalPatchRequest) -> dict:
    async with state_lock:
        try:
            patch = state.add_local_patch(
                body_id, request.patch_id,
                request.latitude_deg, request.longitude_deg,
            )
            payload = state.to_dict()
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    await broadcast_state()
    return {"patch": patch, "state": payload}


@app.post("/api/reset")
async def reset() -> dict:
    async with state_lock:
        state.reset()
        payload = state.to_dict()
    await broadcast_state()
    return payload


@app.websocket("/ws")
async def websocket_endpoint(socket: WebSocket) -> None:
    await socket.accept()
    connections.add(socket)
    try:
        async with state_lock:
            await socket.send_json(state.to_dict())
        while True:
            await socket.receive_text()
    except WebSocketDisconnect:
        connections.discard(socket)


@app.get("/")
async def index():
    return FileResponse(FRONTEND / "index.html")


app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
