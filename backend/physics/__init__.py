"""Shared physical-law engines for DEVIL UNIVERSE.

The package combines classical forces with effective nuclear models and
analytical hydrogenic quantum states.
"""
from .core import PhysicsParticle, PhysicsState, InteractionCoordinator
from .gravity import GravityEngine
from .electromagnetism import ElectromagneticEngine
from .strong import StrongInteractionEngine
from .weak import WeakInteractionEngine
from .particles import ParticleSpecies, PARTICLE_CATALOG, ELEMENTARY_CHARGE_C, get_species, create_particle
from .hydrogen import HydrogenicAtom, QuantumState, hydrogen_ground_state
from .units import (
    au_to_m, m_to_au, solar_masses_to_kg, kg_to_solar_masses,
    years_to_seconds, seconds_to_years, au_per_year_to_m_per_second,
    m_per_second_to_au_per_year, position_au_to_m, velocity_au_year_to_m_s,
)

__all__ = [
    "PhysicsParticle", "PhysicsState", "InteractionCoordinator",
    "GravityEngine", "ElectromagneticEngine", "StrongInteractionEngine",
    "WeakInteractionEngine", "ParticleSpecies", "PARTICLE_CATALOG",
    "ELEMENTARY_CHARGE_C", "get_species", "create_particle",
    "HydrogenicAtom", "QuantumState", "hydrogen_ground_state",
    "au_to_m", "m_to_au", "solar_masses_to_kg", "kg_to_solar_masses",
    "years_to_seconds", "seconds_to_years", "au_per_year_to_m_per_second",
    "m_per_second_to_au_per_year", "position_au_to_m", "velocity_au_year_to_m_s",
]
