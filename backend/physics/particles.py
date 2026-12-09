"""Reference particle catalog and constructors for common matter particles.

The catalog stores intrinsic properties; PhysicsParticle stores dynamic SI state.
Values are based on CODATA/PDG reference values and are not fit parameters.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Tuple

from .core import PhysicsParticle, Vector3

ELEMENTARY_CHARGE_C = 1.602176634e-19


@dataclass(frozen=True)
class ParticleSpecies:
    """Intrinsic properties for a particle species.

    spin is expressed in units of hbar. Quark content is descriptive metadata;
    this catalog does not dynamically simulate quarks or QCD.
    """
    name: str
    display_name: str
    mass_kg: float
    charge_c: float
    spin_hbar: float
    baryon_number: float = 0.0
    lepton_number: float = 0.0
    quark_content: Tuple[str, ...] = ()
    category: str = "elementary"


_PARTICLES = {
    "proton": ParticleSpecies(
        name="proton", display_name="Proton",
        mass_kg=1.67262192369e-27,
        charge_c=ELEMENTARY_CHARGE_C, spin_hbar=0.5,
        baryon_number=1.0, quark_content=("up", "up", "down"),
        category="composite_hadron",
    ),
    "neutron": ParticleSpecies(
        name="neutron", display_name="Neutron",
        mass_kg=1.67492749804e-27,
        charge_c=0.0, spin_hbar=0.5,
        baryon_number=1.0, quark_content=("up", "down", "down"),
        category="composite_hadron",
    ),
    "electron": ParticleSpecies(
        name="electron", display_name="Electron",
        mass_kg=9.1093837139e-31,
        charge_c=-ELEMENTARY_CHARGE_C, spin_hbar=0.5,
        lepton_number=1.0, category="elementary_lepton",
    ),
}

PARTICLE_CATALOG: Mapping[str, ParticleSpecies] = MappingProxyType(_PARTICLES)


def get_species(name: str) -> ParticleSpecies:
    """Return a particle definition by canonical name."""
    try:
        return PARTICLE_CATALOG[name.lower()]
    except (AttributeError, KeyError):
        raise ValueError(f"unknown particle species: {name!r}") from None


def create_particle(
    species: str,
    particle_id: str,
    position_m: Vector3 = (0.0, 0.0, 0.0),
    velocity_m_s: Vector3 = (0.0, 0.0, 0.0),
) -> PhysicsParticle:
    """Create a dynamic PhysicsParticle populated from the species catalog."""
    definition = get_species(species)
    metadata = {
        "species": definition.name,
        "display_name": definition.display_name,
        "spin_hbar": definition.spin_hbar,
        "baryon_number": definition.baryon_number,
        "lepton_number": definition.lepton_number,
        "particle_category": definition.category,
    }
    if definition.quark_content:
        metadata["quark_content"] = definition.quark_content
    return PhysicsParticle(
        particle_id=particle_id,
        mass_kg=definition.mass_kg,
        charge_c=definition.charge_c,
        position_m=position_m,
        velocity_m_s=velocity_m_s,
        metadata=metadata,
    )
