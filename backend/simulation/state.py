"""Deterministic Newtonian N-body model for DEVIL UNIVERSE.

Units: distance = AU, mass = solar mass, time = Julian year.
The integrator is velocity-Verlet with a maximum step of a quarter day.
This is a Newtonian point-mass prototype, not a cosmological solver.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import math

from .resolution import ResolutionLevel, ResolutionManager
from .planetary import PlanetaryEnvironment, SECONDS_PER_DAY
from .adaptive import AdaptiveResolutionPolicy

SECONDS_PER_DAY = 86_400.0
DAYS_PER_YEAR = 365.25
SECONDS_PER_YEAR = SECONDS_PER_DAY * DAYS_PER_YEAR
GRAVITATIONAL_CONSTANT = 4.0 * math.pi**2  # AU^3 / (solar_mass * year^2)
MAX_STEP_YEARS = 0.25 / DAYS_PER_YEAR
SOFTENING_AU = 1.0e-6


@dataclass
class Body:
    """One gravitating body in a right-handed Cartesian coordinate frame."""

    id: str
    name: str
    kind: str
    mass: float
    radius: float
    position: list[float]
    velocity: list[float]


@dataclass
class UniverseState:
    """Mutable N-body state advanced with a velocity-Verlet integrator."""

    time_seconds: float = 0.0
    step_count: int = 0
    bodies: list[Body] = field(default_factory=list)
    _initial_energy: float = field(init=False, repr=False)
    _initial_bodies: list[Body] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.bodies:
            self._initialize_demo_system()
        self._validate_all_bodies()
        self._initial_energy = self.total_energy()
        self._initial_bodies = deepcopy(self.bodies)
        self.resolution = ResolutionManager([body.id for body in self.bodies])
        self.planetary: dict[str, PlanetaryEnvironment] = {}
        self.adaptive_policies: dict[str, AdaptiveResolutionPolicy] = {}

    def _initialize_demo_system(self) -> None:
        """Create a compact Sun-Earth-Jupiter-like three-body demonstration."""
        star_mass = 1.0
        earth_mass = 3.003e-6
        jupiter_mass = 9.545e-4
        raw = [
            Body("star-1", "Star", "star", star_mass, 0.12,
                 [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]),
            Body("planet-1", "Earth-like planet", "planet", earth_mass, 0.045,
                 [1.0, 0.0, 0.0],
                 [0.0, math.sqrt(GRAVITATIONAL_CONSTANT * star_mass / 1.0), 0.0]),
            Body("planet-2", "Jupiter-like planet", "planet", jupiter_mass, 0.08,
                 [5.2, 0.0, 0.0],
                 [0.0, math.sqrt(GRAVITATIONAL_CONSTANT * star_mass / 5.2), 0.0]),
        ]

        total_mass = sum(body.mass for body in raw)
        center = [
            sum(body.mass * body.position[axis] for body in raw) / total_mass
            for axis in range(3)
        ]
        center_velocity = [
            sum(body.mass * body.velocity[axis] for body in raw) / total_mass
            for axis in range(3)
        ]
        for body in raw:
            body.position = [body.position[i] - center[i] for i in range(3)]
            body.velocity = [body.velocity[i] - center_velocity[i] for i in range(3)]
        self.bodies = raw

    @staticmethod
    def _validate_vector(vector: list[float], label: str) -> None:
        if len(vector) != 3 or not all(math.isfinite(float(v)) for v in vector):
            raise ValueError(f"{label} must contain exactly three finite numbers")

    def _validate_body(self, body: Body) -> None:
        if not body.id or not body.name or not body.kind:
            raise ValueError("body id, name, and kind must be non-empty")
        if not math.isfinite(body.mass) or body.mass <= 0:
            raise ValueError("body mass must be a finite number greater than zero")
        if not math.isfinite(body.radius) or body.radius < 0:
            raise ValueError("body radius must be a finite number greater than or equal to zero")
        self._validate_vector(body.position, "position")
        self._validate_vector(body.velocity, "velocity")

    def _validate_all_bodies(self) -> None:
        ids: set[str] = set()
        for body in self.bodies:
            self._validate_body(body)
            if body.id in ids:
                raise ValueError(f"duplicate body id: {body.id}")
            ids.add(body.id)

    def add_body(
        self,
        name: str,
        mass: float,
        position: list[float],
        velocity: list[float],
        *,
        kind: str = "planet",
        radius: float = 0.04,
        body_id: str | None = None,
    ) -> Body:
        """Add a body; coordinates and velocity are in the current frame."""
        next_id = body_id or f"body-{len(self.bodies) + 1}"
        body = Body(
            id=next_id,
            name=name,
            kind=kind,
            mass=float(mass),
            radius=float(radius),
            position=[float(v) for v in position],
            velocity=[float(v) for v in velocity],
        )
        self._validate_body(body)
        if any(existing.id == body.id for existing in self.bodies):
            raise ValueError(f"duplicate body id: {body.id}")
        self.bodies.append(body)
        self.resolution.register(body.id)
        # A topology change starts a new energy-diagnostic baseline.
        self._initial_energy = self.total_energy()
        self._initial_bodies = deepcopy(self.bodies)
        return body

    def set_resolution(self, body_id, level, *, reason, latitude_deg=0.0, longitude_deg=0.0):
        body = next((item for item in self.bodies if item.id == body_id), None)
        if body is None:
            raise KeyError(f"unknown body: {body_id}")
        try:
            requested_level = ResolutionLevel[level.upper()] if isinstance(level, str) else ResolutionLevel(level)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"unknown resolution level: {level}") from exc
        if requested_level >= ResolutionLevel.REGIONAL and body.kind not in {"planet", "moon", "dwarf_planet"}:
            raise ValueError("regional/local planetary models require a planet or moon body")
        record = self.resolution.set_level(body_id, requested_level, reason)
        if record.level >= ResolutionLevel.REGIONAL:
            if body_id not in self.planetary:
                self.planetary[body_id] = PlanetaryEnvironment(body_id=body_id)
        if record.level >= ResolutionLevel.LOCAL:
            environment = self.planetary[body_id]
            if "default-local" not in environment.local_patches:
                environment.add_local_patch(
                    "default-local", latitude_deg, longitude_deg
                )
            if record.level >= ResolutionLevel.MICRO:
                local_patch = environment.local_patches["default-local"]
                if "default-micro" not in local_patch.micro_patches:
                    local_patch.add_micro_patch("default-micro")
        return {
            **self.resolution.to_dict(body_id),
            "planetary_model": self.planetary[body_id].to_dict()
            if body_id in self.planetary else None,
        }

    def add_local_patch(self, body_id, patch_id, latitude_deg, longitude_deg):
        if body_id not in self.planetary:
            raise ValueError("promote the planet to regional resolution first")
        patch = self.planetary[body_id].add_local_patch(
            patch_id, latitude_deg, longitude_deg
        )
        self.resolution.set_level(
            body_id, ResolutionLevel.LOCAL, f"local patch enabled: {patch_id}"
        )
        return patch.to_dict()

    def enable_adaptive_resolution(
        self, body_id: str, *, latitude_deg: float = 0.0, longitude_deg: float = 0.0,
        enabled: bool = True, local_on_temperature_gradient_c: float = 8.0,
        local_off_temperature_gradient_c: float = 4.0,
        local_on_moisture_gradient: float = 0.25,
        local_off_moisture_gradient: float = 0.12,
        calm_steps_to_demote: int = 5, max_local_patches: int = 4,
        max_micro_patches: int = 2, compute_budget_units: int = 1600,
        micro_refine_score: float = 2.0, persistence_required: int = 2,
        scan_all_cells: bool = True,
    ) -> dict:
        body = next((item for item in self.bodies if item.id == body_id), None)
        if body is None:
            raise KeyError(f"unknown body: {body_id}")
        if body.kind not in {"planet", "moon", "dwarf_planet"}:
            raise ValueError("adaptive planetary resolution requires a planet or moon body")
        policy = AdaptiveResolutionPolicy(
            enabled=enabled, focus_latitude_deg=float(latitude_deg),
            focus_longitude_deg=float(longitude_deg),
            local_on_temperature_gradient_c=float(local_on_temperature_gradient_c),
            local_off_temperature_gradient_c=float(local_off_temperature_gradient_c),
            local_on_moisture_gradient=float(local_on_moisture_gradient),
            local_off_moisture_gradient=float(local_off_moisture_gradient),
            calm_steps_to_demote=int(calm_steps_to_demote),
            max_local_patches=int(max_local_patches),
            max_micro_patches=int(max_micro_patches),
            compute_budget_units=int(compute_budget_units),
            micro_refine_score=float(micro_refine_score),
            persistence_required=int(persistence_required),
            scan_all_cells=bool(scan_all_cells),
        )
        self.adaptive_policies[body_id] = policy
        if enabled and self.resolution.get(body_id).level < ResolutionLevel.REGIONAL:
            self.set_resolution(body_id, ResolutionLevel.REGIONAL,
                                reason="automatic resolution: regional focus enabled")
        return policy.to_dict()

    def disable_adaptive_resolution(self, body_id: str) -> dict:
        if body_id not in self.adaptive_policies:
            raise KeyError(f"no adaptive policy for body: {body_id}")
        self.adaptive_policies[body_id].enabled = False
        return self.adaptive_policies[body_id].to_dict()

    def _update_adaptive_resolutions(self) -> None:
        for body_id, policy in self.adaptive_policies.items():
            if not policy.enabled or body_id not in self.planetary:
                continue
            record = self.resolution.get(body_id)
            if record.level < ResolutionLevel.REGIONAL:
                self.set_resolution(body_id, ResolutionLevel.REGIONAL,
                                    reason="automatic resolution: regional scan active")
                record = self.resolution.get(body_id)
            env = self.planetary[body_id]
            policy.evaluation_count += 1
            if policy.scan_all_cells:
                candidates = env.scan_regional_anomalies()
            else:
                item = env.regional_metrics(policy.focus_latitude_deg, policy.focus_longitude_deg)
                item.update({"latitude_deg": policy.focus_latitude_deg,
                             "longitude_deg": policy.focus_longitude_deg,
                             "score": max(item["temperature_gradient_c"] / policy.local_on_temperature_gradient_c,
                                          item["moisture_gradient"] / policy.local_on_moisture_gradient)})
                candidates = [item]

            persistent = []
            for item in candidates:
                row, col = item["regional_cell"]["row"], item["regional_cell"]["column"]
                key = f"{row}:{col}"
                on = (item["temperature_gradient_c"] >= policy.local_on_temperature_gradient_c
                      or item["moisture_gradient"] >= policy.local_on_moisture_gradient)
                off = (item["temperature_gradient_c"] >= policy.local_off_temperature_gradient_c
                       or item["moisture_gradient"] >= policy.local_off_moisture_gradient)
                if on:
                    policy.cell_persistence[key] = policy.cell_persistence.get(key, 0) + 1
                elif not off:
                    policy.cell_persistence[key] = max(0, policy.cell_persistence.get(key, 0) - 1)
                    if policy.cell_persistence[key] == 0:
                        policy.cell_persistence.pop(key, None)
                if off and policy.cell_persistence.get(key, 0) >= policy.persistence_required:
                    persistent.append(item)

            clusters = policy.cluster_candidates(persistent, env.rows, env.columns)
            regional_units = env.rows * env.columns
            remaining = max(0, policy.compute_budget_units - regional_units)
            local_slots = min(policy.max_local_patches, remaining // 64)
            chosen = clusters[:local_slots]
            remaining -= len(chosen) * 64
            micro_slots = min(policy.max_micro_patches, remaining // 256)
            micro_chosen = [x for x in chosen if x["score"] >= policy.micro_refine_score][:micro_slots]

            desired, created = [], []
            for cluster in chosen:
                seed = cluster["cells"][0]
                patch_id = f"adaptive-cluster-r{seed['row']}-c{seed['column']}"
                desired.append(patch_id)
                if patch_id not in env.local_patches:
                    env.add_local_patch(patch_id, cluster["center_latitude_deg"], cluster["center_longitude_deg"])
                    created.append(patch_id)
            for patch_id in list(env.local_patches):
                if patch_id.startswith("adaptive-") and patch_id not in desired:
                    del env.local_patches[patch_id]

            desired_micro, micro_created = [], []
            for cluster in micro_chosen:
                seed = cluster["cells"][0]
                local_id = f"adaptive-cluster-r{seed['row']}-c{seed['column']}"
                micro_id = f"micro-{local_id}"
                desired_micro.append(micro_id)
                local = env.local_patches.get(local_id)
                if local is not None and micro_id not in local.micro_patches:
                    local.add_micro_patch(micro_id, local_y=4, local_x=4)
                    micro_created.append(micro_id)
            for local in env.local_patches.values():
                for micro_id in list(local.micro_patches):
                    if micro_id.startswith("micro-adaptive-") and micro_id not in desired_micro:
                        del local.micro_patches[micro_id]

            policy.active_patch_ids = desired
            policy.active_micro_patch_ids = desired_micro
            used = regional_units + len(desired) * 64 + len(desired_micro) * 256
            policy.last_metrics = {
                "cells_scanned": regional_units if policy.scan_all_cells else 1,
                "raw_anomaly_cells": len(persistent),
                "cluster_count": len(clusters),
                "clusters": clusters[:8],
                "created_patch_ids": created,
                "created_micro_patch_ids": micro_created,
                "compute_budget": {"budget_units": policy.compute_budget_units,
                                   "regional_units": regional_units,
                                   "local_units": len(desired) * 64,
                                   "micro_units": len(desired_micro) * 256,
                                   "used_units": used,
                                   "remaining_units": policy.compute_budget_units - used},
                "temporal_tracking": {"tracked_cells": len(policy.cell_persistence),
                                      "persistence_required": policy.persistence_required},
                "top_anomalies": candidates[:5],
            }
            if desired:
                level = ResolutionLevel.MICRO if desired_micro else ResolutionLevel.LOCAL
                self.resolution.set_level(body_id, level,
                    "automatic resolution: clustered anomalies refined within compute budget")
                policy.calm_steps = 0
            elif record.level >= ResolutionLevel.LOCAL:
                policy.calm_steps += 1
                if policy.calm_steps >= policy.calm_steps_to_demote:
                    for patch_id in list(env.local_patches):
                        if patch_id.startswith("adaptive-"):
                            del env.local_patches[patch_id]
                    policy.active_patch_ids = []
                    policy.active_micro_patch_ids = []
                    self.resolution.set_level(body_id, ResolutionLevel.REGIONAL,
                        "automatic resolution: anomaly clusters dissipated")
                    policy.calm_steps = 0

    def _accelerations(self) -> list[list[float]]:
        accelerations = [[0.0, 0.0, 0.0] for _ in self.bodies]
        softening_squared = SOFTENING_AU**2

        # Each pair is evaluated once; Newton's third law updates both bodies.
        for i in range(len(self.bodies)):
            for j in range(i + 1, len(self.bodies)):
                first = self.bodies[i]
                second = self.bodies[j]
                delta = [second.position[k] - first.position[k] for k in range(3)]
                distance_squared = sum(v * v for v in delta) + softening_squared
                inverse_distance_cubed = distance_squared ** -1.5
                scale_i = GRAVITATIONAL_CONSTANT * second.mass * inverse_distance_cubed
                scale_j = GRAVITATIONAL_CONSTANT * first.mass * inverse_distance_cubed
                for axis in range(3):
                    accelerations[i][axis] += delta[axis] * scale_i
                    accelerations[j][axis] -= delta[axis] * scale_j
        return accelerations

    def _integrate_step(self, dt_years: float) -> None:
        old_accelerations = self._accelerations()
        for index, body in enumerate(self.bodies):
            for axis in range(3):
                body.position[axis] += (
                    body.velocity[axis] * dt_years
                    + 0.5 * old_accelerations[index][axis] * dt_years**2
                )

        new_accelerations = self._accelerations()
        for index, body in enumerate(self.bodies):
            for axis in range(3):
                body.velocity[axis] += (
                    0.5 * (old_accelerations[index][axis] + new_accelerations[index][axis])
                    * dt_years
                )
        self.step_count += 1

    def advance(self, seconds: float) -> None:
        if not math.isfinite(seconds):
            raise ValueError("seconds must be a finite number")
        if seconds < 0:
            raise ValueError("seconds must be zero or greater")

        remaining_years = seconds / SECONDS_PER_YEAR
        while remaining_years > 1.0e-15:
            dt = min(remaining_years, MAX_STEP_YEARS)
            self._integrate_step(dt)
            remaining_years -= dt
        for body_id, environment in self.planetary.items():
            record = self.resolution.get(body_id)
            if record.level < ResolutionLevel.REGIONAL:
                continue
            planet = next((item for item in self.bodies if item.id == body_id), None)
            if planet is None:
                continue
            star = next((item for item in self.bodies if item.kind == "star"), None)
            flux = 1361.0
            if star is not None:
                distance_squared = sum(
                    (planet.position[axis] - star.position[axis]) ** 2
                    for axis in range(3)
                )
                distance_au = max(0.05, math.sqrt(distance_squared))
                flux = 1361.0 / (distance_au * distance_au)
            environment.advance(
                seconds,
                stellar_flux_w_m2=flux,
                advance_local=record.level >= ResolutionLevel.LOCAL,
                advance_micro=record.level >= ResolutionLevel.MICRO,
            )
        self._update_adaptive_resolutions()
        self.time_seconds += seconds

    def reset(self) -> None:
        self.time_seconds = 0.0
        self.step_count = 0
        self.bodies = deepcopy(self._initial_bodies)
        self._initial_energy = self.total_energy()
        self.resolution = ResolutionManager([body.id for body in self.bodies])
        self.planetary = {}
        self.adaptive_policies = {}

    def total_energy(self) -> float:
        kinetic = 0.0
        potential = 0.0
        for body in self.bodies:
            speed_squared = sum(component**2 for component in body.velocity)
            kinetic += 0.5 * body.mass * speed_squared
        for i in range(len(self.bodies)):
            for j in range(i + 1, len(self.bodies)):
                first, second = self.bodies[i], self.bodies[j]
                distance_squared = sum(
                    (first.position[k] - second.position[k]) ** 2 for k in range(3)
                ) + SOFTENING_AU**2
                potential -= (
                    GRAVITATIONAL_CONSTANT * first.mass * second.mass
                    / math.sqrt(distance_squared)
                )
        return kinetic + potential

    def total_momentum(self) -> list[float]:
        return [
            sum(body.mass * body.velocity[axis] for body in self.bodies)
            for axis in range(3)
        ]

    def total_angular_momentum(self) -> list[float]:
        result = [0.0, 0.0, 0.0]
        for body in self.bodies:
            x, y, z = body.position
            vx, vy, vz = body.velocity
            result[0] += body.mass * (y * vz - z * vy)
            result[1] += body.mass * (z * vx - x * vz)
            result[2] += body.mass * (x * vy - y * vx)
        return result

    @staticmethod
    def _vector_magnitude(vector: list[float]) -> float:
        return math.sqrt(sum(component * component for component in vector))

    def to_dict(self) -> dict:
        energy = self.total_energy()
        energy_scale = max(abs(self._initial_energy), 1.0e-30)
        relative_energy_error = abs(energy - self._initial_energy) / energy_scale
        momentum = self.total_momentum()
        angular_momentum = self.total_angular_momentum()
        return {
            "time_seconds": self.time_seconds,
            "time_days": self.time_seconds / SECONDS_PER_DAY,
            "time_years": self.time_seconds / SECONDS_PER_YEAR,
            "step_count": self.step_count,
            "coordinate_system": {
                "name": "barycentric_cartesian",
                "unit": "AU",
                "axes": "right-handed Cartesian coordinates",
            },
            "bodies": [
                {
                    "id": body.id,
                    "name": body.name,
                    "kind": body.kind,
                    "resolution": self.resolution.to_dict(body.id),
                    "planetary_environment": self.planetary[body.id].to_dict() if body.id in self.planetary else None,
                    "adaptive_resolution": self.adaptive_policies[body.id].to_dict()
                    if body.id in self.adaptive_policies else None,
                    "mass_solar": body.mass,
                    "radius": body.radius,
                    "position": {"x": body.position[0], "y": body.position[1], "z": body.position[2]},
                    "velocity_au_per_year": {
                        "x": body.velocity[0],
                        "y": body.velocity[1],
                        "z": body.velocity[2],
                    },
                }
                for body in self.bodies
            ],
            "diagnostics": {
                "total_energy": energy,
                "initial_energy": self._initial_energy,
                "relative_energy_error": relative_energy_error,
                "total_momentum": {"x": momentum[0], "y": momentum[1], "z": momentum[2]},
                "momentum_magnitude": self._vector_magnitude(momentum),
                "total_angular_momentum": {
                    "x": angular_momentum[0],
                    "y": angular_momentum[1],
                    "z": angular_momentum[2],
                },
                "integrator": "velocity_verlet",
                "maximum_timestep_days": 0.25,
                "body_count": len(self.bodies),
            },
            "model": {
                "name": "newtonian_nbody",
                "status": "prototype_physical_model",
                "description": (
                    f"Newtonian mutual gravity between {len(self.bodies)} point-mass bodies, "
                    "integrated with velocity-Verlet. No collisions, relativistic effects, "
                    "or extended-body structure are modeled."
                ),
            },
        }
