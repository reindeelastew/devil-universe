import math

from backend.simulation.state import (
    DAYS_PER_YEAR,
    SECONDS_PER_YEAR,
    UniverseState,
)


def test_initial_state_has_star_and_planet():
    state = UniverseState()
    data = state.to_dict()
    assert data["time_seconds"] == 0
    assert [body["kind"] for body in data["bodies"]] == ["star", "planet"]
    assert abs(data["bodies"][1]["position"]["x"] - 1.0) < 1e-8
    assert data["model"]["name"] == "newtonian_nbody_demo"


def test_planet_moves_under_mutual_gravity():
    state = UniverseState()
    initial_y = state.to_dict()["bodies"][1]["position"]["y"]
    state.advance(30 * 86_400.0)
    position = state.to_dict()["bodies"][1]["position"]
    assert position["y"] > initial_y
    assert abs(position["x"] - 1.0) > 1e-4


def test_energy_error_stays_small_over_ten_years():
    state = UniverseState()
    state.advance(10 * SECONDS_PER_YEAR)
    diagnostics = state.to_dict()["diagnostics"]
    assert math.isfinite(diagnostics["relative_energy_error"])
    assert diagnostics["relative_energy_error"] < 1e-5


def test_reset_restores_initial_conditions():
    state = UniverseState()
    state.advance(1234)
    state.reset()
    data = state.to_dict()
    assert state.time_seconds == 0
    assert state.step_count == 0
    assert abs(data["bodies"][1]["position"]["x"] - 1.0) < 1e-8
    assert abs(data["bodies"][1]["position"]["y"]) < 1e-8
