"""Shared physical-law engines for DEVIL UNIVERSE.

The first implementation uses SI units and classical point-particle models.
"""
from .core import PhysicsParticle, PhysicsState, InteractionCoordinator
from .gravity import GravityEngine
from .electromagnetism import ElectromagneticEngine
from .units import (
    au_to_m,
    m_to_au,
    solar_masses_to_kg,
    kg_to_solar_masses,
    years_to_seconds,
    seconds_to_years,
    au_per_year_to_m_per_second,
    m_per_second_to_au_per_year,
    position_au_to_m,
    velocity_au_year_to_m_s,
)

__all__ = [
    "PhysicsParticle",
    "PhysicsState",
    "InteractionCoordinator",
    "GravityEngine",
    "ElectromagneticEngine",
    "au_to_m",
    "m_to_au",
    "solar_masses_to_kg",
    "kg_to_solar_masses",
    "years_to_seconds",
    "seconds_to_years",
    "au_per_year_to_m_per_second",
    "m_per_second_to_au_per_year",
    "position_au_to_m",
    "velocity_au_year_to_m_s",
]
