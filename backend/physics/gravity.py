"""Newtonian gravity engine (SI units, point masses)."""
from __future__ import annotations

from typing import Dict

from .core import PhysicsState, Vector3

GRAVITATIONAL_CONSTANT = 6.67430e-11


class GravityEngine:
    """Pairwise Newtonian gravity with equal-and-opposite pair forces."""

    def __init__(
        self,
        gravitational_constant: float = GRAVITATIONAL_CONSTANT,
        softening_m: float = 0.0,
    ) -> None:
        if gravitational_constant <= 0 or softening_m < 0:
            raise ValueError("G must be positive and softening must be non-negative")
        self.G = gravitational_constant
        self.softening_m = softening_m

    def compute_forces(self, state: PhysicsState) -> Dict[str, Vector3]:
        ids = list(state.particles)
        forces = {pid: [0.0, 0.0, 0.0] for pid in ids}
        eps2 = self.softening_m ** 2

        for i, aid in enumerate(ids):
            a = state.particles[aid]
            for bid in ids[i + 1:]:
                b = state.particles[bid]
                dx = b.position_m[0] - a.position_m[0]
                dy = b.position_m[1] - a.position_m[1]
                dz = b.position_m[2] - a.position_m[2]
                r2 = dx * dx + dy * dy + dz * dz + eps2
                if r2 == 0:
                    raise ValueError("coincident point masses require nonzero softening")
                inv_r3 = 1.0 / (r2 ** 1.5)
                scale = self.G * a.mass_kg * b.mass_kg * inv_r3
                pair = (scale * dx, scale * dy, scale * dz)
                for axis in range(3):
                    forces[aid][axis] += pair[axis]
                    forces[bid][axis] -= pair[axis]

        return {pid: (v[0], v[1], v[2]) for pid, v in forces.items()}

    def potential_energy(self, state: PhysicsState) -> float:
        ids = list(state.particles)
        energy = 0.0
        eps2 = self.softening_m ** 2
        for i, aid in enumerate(ids):
            a = state.particles[aid]
            for bid in ids[i + 1:]:
                b = state.particles[bid]
                dx = b.position_m[0] - a.position_m[0]
                dy = b.position_m[1] - a.position_m[1]
                dz = b.position_m[2] - a.position_m[2]
                r = (dx * dx + dy * dy + dz * dz + eps2) ** 0.5
                if r == 0:
                    raise ValueError("coincident point masses require nonzero softening")
                energy -= self.G * a.mass_kg * b.mass_kg / r
        return energy
