from backend.simulation.state import ORBITAL_PERIOD_SECONDS, UniverseState


def test_initial_state_has_star_and_planet():
    state = UniverseState()
    data = state.to_dict()
    assert data["time_seconds"] == 0
    assert [body["kind"] for body in data["bodies"]] == ["star", "planet"]
    assert data["bodies"][1]["position"] == {"x": 1.0, "y": 0.0, "z": 0.0}


def test_planet_returns_to_start_after_one_period():
    state = UniverseState()
    state.advance(ORBITAL_PERIOD_SECONDS)
    position = state.to_dict()["bodies"][1]["position"]
    assert abs(position["x"] - 1.0) < 1e-9
    assert abs(position["y"]) < 1e-9


def test_reset_clears_clock_and_step_count():
    state = UniverseState()
    state.advance(1234)
    state.reset()
    assert state.time_seconds == 0
    assert state.step_count == 0
