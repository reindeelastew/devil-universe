"""Common SI state and coordinator for interacting physical laws."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, Tuple

Vector3 = Tuple[float, float, float]


def _vadd(a: Vector3, b: Vector3) -> Vector3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vscale(a: Vector3, s: float) -> Vector3:
    return (a[0] * s, a[1] * s, a[2] * s)


@dataclass
class PhysicsParticle:
    """A classical particle represented in SI units."""
    particle_id: str
    mass_kg: float
    charge_c: float = 0.0
    position_m: Vector3 = (0.0, 0.0, 0.0)
    velocity_m_s: Vector3 = (0.0, 0.0, 0.0)
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.particle_id:
            raise ValueError("particle_id must not be empty")
        if self.mass_kg <= 0:
            raise ValueError("mass_kg must be positive")
        if len(self.position_m) != 3 or len(self.velocity_m_s) != 3:
            raise ValueError("position and velocity must be 3D vectors")


@dataclass
class PhysicsState:
    """The shared state read and updated by all classical law engines."""
    particles: Dict[str, PhysicsParticle] = field(default_factory=dict)
    time_s: float = 0.0

    def add_particle(self, particle: PhysicsParticle) -> None:
        if particle.particle_id in self.particles:
            raise ValueError(f"duplicate particle_id: {particle.particle_id}")
        self.particles[particle.particle_id] = particle

    def total_momentum(self) -> Vector3:
        result = (0.0, 0.0, 0.0)
        for p in self.particles.values():
            result = _vadd(result, _vscale(p.velocity_m_s, p.mass_kg))
        return result

    def total_kinetic_energy(self) -> float:
        return sum(
            0.5 * p.mass_kg * sum(v * v for v in p.velocity_m_s)
            for p in self.particles.values()
        )


class InteractionCoordinator:
    """Combines force contributions before applying one shared state update.

    The initial integrator is a kick-drift-kick predictor-corrector. It is a
    practical classical prototype, not a relativistic or quantum integrator.
    """

    def __init__(self, engines: Iterable[object] = ()) -> None:
        self.engines = list(engines)

    def add_engine(self, engine: object) -> None:
        self.engines.append(engine)

    def compute_forces(self, state: PhysicsState) -> Dict[str, Vector3]:
        forces = {pid: (0.0, 0.0, 0.0) for pid in state.particles}
        for engine in self.engines:
            contribution = engine.compute_forces(state)
            for pid, force in contribution.items():
                if pid not in forces:
                    raise KeyError(f"engine returned unknown particle: {pid}")
                forces[pid] = _vadd(forces[pid], force)
        return forces

    def advance(self, state: PhysicsState, dt_s: float) -> Dict[str, Vector3]:
        if dt_s <= 0:
            raise ValueError("dt_s must be positive")

        initial_forces = self.compute_forces(state)
        half_velocities: Dict[str, Vector3] = {}
        for pid, p in state.particles.items():
            half_v = _vadd(
                p.velocity_m_s,
                _vscale(initial_forces[pid], 0.5 * dt_s / p.mass_kg),
            )
            half_velocities[pid] = half_v
            p.position_m = _vadd(p.position_m, _vscale(half_v, dt_s))

        # Evaluate the second force at the drifted positions and midpoint velocity.
        original_velocities = {
            pid: p.velocity_m_s for pid, p in state.particles.items()
        }
        for pid, p in state.particles.items():
            p.velocity_m_s = half_velocities[pid]
        final_forces = self.compute_forces(state)

        for pid, p in state.particles.items():
            p.velocity_m_s = _vadd(
                half_velocities[pid],
                _vscale(final_forces[pid], 0.5 * dt_s / p.mass_kg),
            )
        state.time_s += dt_s
        return final_forces
