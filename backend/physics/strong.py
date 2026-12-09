"""Phenomenological short-range nuclear force between nucleons.

This is an effective nucleon-nucleon model, not QCD or a quark/gluon solver.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp
from typing import Dict

from .core import PhysicsState, Vector3


@dataclass
class StrongInteractionEngine:
    """Gaussian attractive well plus a short-range repulsive core.

    Only particles whose metadata["species"] is proton, neutron, or nucleon
    participate. Energies are joules and ranges are metres.
    """
    attractive_depth_j: float = 1.0e-12
    attractive_range_m: float = 1.5e-15
    repulsive_depth_j: float = 2.0e-12
    repulsive_range_m: float = 0.5e-15

    def __post_init__(self) -> None:
        if self.attractive_depth_j < 0 or self.repulsive_depth_j < 0:
            raise ValueError("potential depths must be non-negative")
        if self.attractive_range_m <= 0 or self.repulsive_range_m <= 0:
            raise ValueError("potential ranges must be positive")

    @staticmethod
    def _is_nucleon(particle) -> bool:
        return particle.metadata.get("species") in {"proton", "neutron", "nucleon"}

    def compute_forces(self, state: PhysicsState) -> Dict[str, Vector3]:
        forces = {pid: (0.0, 0.0, 0.0) for pid in state.particles}
        particles = [p for p in state.particles.values() if self._is_nucleon(p)]
        for i, a in enumerate(particles):
            for b in particles[i + 1:]:
                dx = b.position_m[0] - a.position_m[0]
                dy = b.position_m[1] - a.position_m[1]
                dz = b.position_m[2] - a.position_m[2]
                r2 = dx * dx + dy * dy + dz * dz
                if r2 == 0.0:
                    continue
                attractive = (
                    self.attractive_depth_j / self.attractive_range_m**2
                    * exp(-r2 / self.attractive_range_m**2)
                )
                repulsive = (
                    self.repulsive_depth_j / self.repulsive_range_m**2
                    * exp(-r2 / self.repulsive_range_m**2)
                )
                scale = 2.0 * (attractive - repulsive)
                pair = (scale * dx, scale * dy, scale * dz)
                forces[a.particle_id] = tuple(
                    forces[a.particle_id][k] + pair[k] for k in range(3)
                )
                forces[b.particle_id] = tuple(
                    forces[b.particle_id][k] - pair[k] for k in range(3)
                )
        return forces

    def potential_energy(self, state: PhysicsState) -> float:
        particles = [p for p in state.particles.values() if self._is_nucleon(p)]
        energy = 0.0
        for i, a in enumerate(particles):
            for b in particles[i + 1:]:
                r2 = sum(
                    (b.position_m[k] - a.position_m[k]) ** 2 for k in range(3)
                )
                energy -= self.attractive_depth_j * exp(
                    -r2 / self.attractive_range_m**2
                )
                energy += self.repulsive_depth_j * exp(
                    -r2 / self.repulsive_range_m**2
                )
        return energy
