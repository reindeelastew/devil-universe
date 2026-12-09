"""Classical electromagnetic force engine (SI units).

Includes pairwise electrostatic Coulomb forces and Lorentz forces from an
optional externally specified, spatially uniform E/B field. Dynamic Maxwell
field evolution is intentionally a later stage.
"""
from __future__ import annotations

from typing import Dict

from .core import PhysicsState, Vector3

COULOMB_CONSTANT = 8.9875517923e9


def _cross(a: Vector3, b: Vector3) -> Vector3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


class ElectromagneticEngine:
    """Coulomb interaction plus q(E + v×B) from uniform external fields."""

    def __init__(
        self,
        coulomb_constant: float = COULOMB_CONSTANT,
        softening_m: float = 0.0,
        electric_field_v_m: Vector3 = (0.0, 0.0, 0.0),
        magnetic_field_t: Vector3 = (0.0, 0.0, 0.0),
    ) -> None:
        if coulomb_constant <= 0 or softening_m < 0:
            raise ValueError("Coulomb constant must be positive and softening non-negative")
        self.k = coulomb_constant
        self.softening_m = softening_m
        self.electric_field_v_m = electric_field_v_m
        self.magnetic_field_t = magnetic_field_t

    def set_uniform_fields(
        self,
        electric_field_v_m: Vector3 = (0.0, 0.0, 0.0),
        magnetic_field_t: Vector3 = (0.0, 0.0, 0.0),
    ) -> None:
        self.electric_field_v_m = electric_field_v_m
        self.magnetic_field_t = magnetic_field_t

    def compute_forces(self, state: PhysicsState) -> Dict[str, Vector3]:
        ids = list(state.particles)
        forces = {pid: [0.0, 0.0, 0.0] for pid in ids}
        eps2 = self.softening_m ** 2

        # Internal electrostatic forces: each pair is evaluated once.
        for i, aid in enumerate(ids):
            a = state.particles[aid]
            if a.charge_c == 0:
                continue
            for bid in ids[i + 1:]:
                b = state.particles[bid]
                if b.charge_c == 0:
                    continue
                dx = b.position_m[0] - a.position_m[0]
                dy = b.position_m[1] - a.position_m[1]
                dz = b.position_m[2] - a.position_m[2]
                r2 = dx * dx + dy * dy + dz * dz + eps2
                if r2 == 0:
                    raise ValueError("coincident charges require nonzero softening")
                scale = self.k * a.charge_c * b.charge_c / (r2 ** 1.5)
                # Force on a points away from b for like charges: use r_a - r_b.
                pair = (-scale * dx, -scale * dy, -scale * dz)
                for axis in range(3):
                    forces[aid][axis] += pair[axis]
                    forces[bid][axis] -= pair[axis]

        # Lorentz force from fields supplied by the environment.
        for pid, p in state.particles.items():
            if p.charge_c == 0:
                continue
            magnetic = _cross(p.velocity_m_s, self.magnetic_field_t)
            for axis in range(3):
                forces[pid][axis] += p.charge_c * (
                    self.electric_field_v_m[axis] + magnetic[axis]
                )

        return {pid: (v[0], v[1], v[2]) for pid, v in forces.items()}

    def electrostatic_potential_energy(self, state: PhysicsState) -> float:
        ids = list(state.particles)
        energy = 0.0
        eps2 = self.softening_m ** 2
        for i, aid in enumerate(ids):
            a = state.particles[aid]
            for bid in ids[i + 1:]:
                b = state.particles[bid]
                if a.charge_c == 0 or b.charge_c == 0:
                    continue
                dx = b.position_m[0] - a.position_m[0]
                dy = b.position_m[1] - a.position_m[1]
                dz = b.position_m[2] - a.position_m[2]
                r = (dx * dx + dy * dy + dz * dz + eps2) ** 0.5
                if r == 0:
                    raise ValueError("coincident charges require nonzero softening")
                energy += self.k * a.charge_c * b.charge_c / r
        return energy
