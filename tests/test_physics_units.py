import pytest

from backend.physics.units import (
    ASTRONOMICAL_UNIT_M,
    JULIAN_YEAR_S,
    SOLAR_MASS_KG,
    au_to_m,
    m_to_au,
    solar_masses_to_kg,
    kg_to_solar_masses,
    years_to_seconds,
    seconds_to_years,
    au_per_year_to_m_per_second,
    m_per_second_to_au_per_year,
)


def test_distance_mass_and_time_round_trip():
    assert au_to_m(1.0) == pytest.approx(ASTRONOMICAL_UNIT_M)
    assert m_to_au(ASTRONOMICAL_UNIT_M) == pytest.approx(1.0)
    assert solar_masses_to_kg(1.0) == pytest.approx(SOLAR_MASS_KG)
    assert kg_to_solar_masses(SOLAR_MASS_KG) == pytest.approx(1.0)
    assert years_to_seconds(1.0) == pytest.approx(JULIAN_YEAR_S)
    assert seconds_to_years(JULIAN_YEAR_S) == pytest.approx(1.0)


def test_velocity_round_trip():
    speed = au_per_year_to_m_per_second(1.0)
    assert m_per_second_to_au_per_year(speed) == pytest.approx(1.0)
