"""Hydrogenic one-electron atom model using quantum stationary states.

This is an analytical non-relativistic Schrödinger model for a point nucleus
and one electron. It is exact within that approximation for hydrogen-like
systems; it is not a multi-electron chemistry or time-dependent wavefunction
solver.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .particles import ELEMENTARY_CHARGE_C, get_species

HBAR_J_S = 1.054571817e-34
EPSILON_0_F_M = 8.8541878128e-12
PLANCK_J_S = 6.62607015e-34
SPEED_OF_LIGHT_M_S = 299_792_458.0
ELECTRON_VOLT_J = 1.602176634e-19


@dataclass(frozen=True)
class QuantumState:
    """Hydrogenic orbital quantum numbers (n, l, m)."""

    n: int = 1
    l: int = 0
    m: int = 0

    def __post_init__(self) -> None:
        if self.n < 1:
            raise ValueError("principal quantum number n must be >= 1")
        if not 0 <= self.l < self.n:
            raise ValueError("orbital quantum number l must satisfy 0 <= l < n")
        if not -self.l <= self.m <= self.l:
            raise ValueError("magnetic quantum number m must satisfy -l <= m <= l")


@dataclass(frozen=True)
class HydrogenicAtom:
    """A point nucleus with charge +Z e and one quantum-mechanical electron."""

    atomic_number: int = 1
    nuclear_mass_kg: float | None = None
    state: QuantumState = QuantumState()

    def __post_init__(self) -> None:
        if not isinstance(self.atomic_number, int) or self.atomic_number < 1:
            raise ValueError("atomic_number must be a positive integer")
        if self.nuclear_mass_kg is not None and self.nuclear_mass_kg <= 0.0:
            raise ValueError("nuclear_mass_kg must be positive")

    @property
    def nucleus_mass_kg(self) -> float:
        if self.nuclear_mass_kg is not None:
            return self.nuclear_mass_kg
        if self.atomic_number == 1:
            return get_species("proton").mass_kg
        raise ValueError("nuclear_mass_kg is required when atomic_number is not 1")

    @property
    def reduced_mass_kg(self) -> float:
        electron_mass = get_species("electron").mass_kg
        nucleus_mass = self.nucleus_mass_kg
        return electron_mass * nucleus_mass / (electron_mass + nucleus_mass)

    @property
    def effective_bohr_radius_m(self) -> float:
        z = self.atomic_number
        return (
            4.0 * math.pi * EPSILON_0_F_M * HBAR_J_S**2
            / (self.reduced_mass_kg * z * ELEMENTARY_CHARGE_C**2)
        )

    @property
    def energy_j(self) -> float:
        z = self.atomic_number
        denominator = 2.0 * (4.0 * math.pi * EPSILON_0_F_M) ** 2 * HBAR_J_S**2
        return (
            -self.reduced_mass_kg * z**2 * ELEMENTARY_CHARGE_C**4
            / denominator / self.state.n**2
        )

    @property
    def energy_ev(self) -> float:
        return self.energy_j / ELECTRON_VOLT_J

    def radial_probability_density_per_m(self, radius_m: float) -> float:
        """Return 4πr²|ψ|² for the 1s state, normalized over r >= 0."""
        if self.state != QuantumState(1, 0, 0):
            raise NotImplementedError("spatial probability density is currently implemented only for 1s")
        if radius_m < 0.0:
            raise ValueError("radius_m must be non-negative")
        a = self.effective_bohr_radius_m
        return 4.0 * radius_m**2 / a**3 * math.exp(-2.0 * radius_m / a)

    def transition_photon(self, final_state: QuantumState) -> dict[str, float | str]:
        """Calculate photon energy and wavelength for a level-to-level change.

        Transition probabilities and dipole selection rules are not modeled.
        """
        final_atom = HydrogenicAtom(
            atomic_number=self.atomic_number,
            nuclear_mass_kg=self.nuclear_mass_kg,
            state=final_state,
        )
        delta_energy_j = abs(final_atom.energy_j - self.energy_j)
        if delta_energy_j == 0.0:
            raise ValueError("initial and final states have identical energies")
        return {
            "energy_j": delta_energy_j,
            "energy_ev": delta_energy_j / ELECTRON_VOLT_J,
            "wavelength_m": PLANCK_J_S * SPEED_OF_LIGHT_M_S / delta_energy_j,
            "process": "emission" if final_atom.energy_j < self.energy_j else "absorption",
        }


def hydrogen_ground_state() -> HydrogenicAtom:
    """Construct ordinary hydrogen in its 1s ground state."""
    return HydrogenicAtom(atomic_number=1, state=QuantumState(1, 0, 0))
