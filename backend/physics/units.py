"""Unit conversions between the existing N-body units and SI.

Existing simulation.State uses AU, solar masses and Julian years. The new
physics package uses metres, kilograms and seconds. These helpers make the
boundary explicit; values must never be mixed without conversion.
"""
from __future__ import annotations

ASTRONOMICAL_UNIT_M = 149_597_870_700.0
SOLAR_MASS_KG = 1.98847e30
JULIAN_YEAR_S = 365.25 * 24.0 * 60.0 * 60.0


def au_to_m(value_au: float) -> float:
    return value_au * ASTRONOMICAL_UNIT_M


def m_to_au(value_m: float) -> float:
    return value_m / ASTRONOMICAL_UNIT_M


def solar_masses_to_kg(value_solar: float) -> float:
    return value_solar * SOLAR_MASS_KG


def kg_to_solar_masses(value_kg: float) -> float:
    return value_kg / SOLAR_MASS_KG


def years_to_seconds(value_years: float) -> float:
    return value_years * JULIAN_YEAR_S


def seconds_to_years(value_seconds: float) -> float:
    return value_seconds / JULIAN_YEAR_S


def au_per_year_to_m_per_second(value_au_per_year: float) -> float:
    return value_au_per_year * ASTRONOMICAL_UNIT_M / JULIAN_YEAR_S


def m_per_second_to_au_per_year(value_m_per_second: float) -> float:
    return value_m_per_second * JULIAN_YEAR_S / ASTRONOMICAL_UNIT_M


def vector_scale(vector: tuple[float, float, float], scale: float) -> tuple[float, float, float]:
    return (vector[0] * scale, vector[1] * scale, vector[2] * scale)


def position_au_to_m(position_au: tuple[float, float, float]) -> tuple[float, float, float]:
    return vector_scale(position_au, ASTRONOMICAL_UNIT_M)


def velocity_au_year_to_m_s(velocity: tuple[float, float, float]) -> tuple[float, float, float]:
    return vector_scale(velocity, ASTRONOMICAL_UNIT_M / JULIAN_YEAR_S)
