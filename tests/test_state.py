import math

import pytest

from backend.simulation.state import (
    SECONDS_PER_YEAR,
    UniverseState,
)


def test_default_state_contains_three_mutually_gravitating_bodies():
    state = UniverseState()
    data = state.to_dict()
    assert data["time_seconds"] == 0
    assert len(data["bodies"]) == 3
    assert data["diagnostics"]["body_count"] == 3
    assert data["model"]["name"] == "newtonian_nbody"


def test_all_bodies_move_under_mutual_gravity():
    state = UniverseState()
    initial = [body["position"] for body in state.to_dict()["bodies"]]
    state.advance(30 * 86_400.0)
    current = state.to_dict()["bodies"]
    assert any(
        abs(current[i]["position"][axis] - initial[i][axis]) > 1e-8
        for i in range(len(current))
        for axis in ("x", "y", "z")
    )


def test_energy_error_stays_small_over_ten_years():
    state = UniverseState()
    state.advance(10 * SECONDS_PER_YEAR)
    diagnostics = state.to_dict()["diagnostics"]
    assert math.isfinite(diagnostics["relative_energy_error"])
    assert diagnostics["relative_energy_error"] < 1e-5


def test_total_momentum_is_nearly_conserved():
    state = UniverseState()
    initial = state.total_momentum()
    state.advance(5 * SECONDS_PER_YEAR)
    final = state.total_momentum()
    assert max(abs(final[i] - initial[i]) for i in range(3)) < 1e-10


def test_add_body_changes_body_count_and_starts_new_energy_baseline():
    state = UniverseState()
    state.advance(1000)
    added = state.add_body(
        "Test moon",
        1.0e-8,
        [1.01, 0.0, 0.0],
        [0.0, 6.0, 0.0],
        body_id="moon-1",
        kind="moon",
    )
    data = state.to_dict()
    assert added.id == "moon-1"
    assert len(data["bodies"]) == 4
    assert data["diagnostics"]["relative_energy_error"] == 0.0


def test_reset_restores_initial_conditions_including_added_bodies():
    state = UniverseState()
    state.add_body("Test moon", 1.0e-8, [1.01, 0, 0], [0, 6, 0], body_id="moon-1")
    state.advance(1234)
    state.reset()
    data = state.to_dict()
    assert state.time_seconds == 0
    assert state.step_count == 0
    assert len(data["bodies"]) == 4
    moon = next(body for body in data["bodies"] if body["id"] == "moon-1")
    assert abs(moon["position"]["x"] - 1.01) < 1e-12


def test_rejects_invalid_body_and_duplicate_id():
    state = UniverseState()
    with pytest.raises(ValueError):
        state.add_body("Bad", -1, [0, 0, 0], [0, 0, 0])
    with pytest.raises(ValueError):
        state.add_body("Duplicate", 1, [0, 0, 0], [0, 0, 0], body_id="star-1")



def test_bodies_start_with_macro_resolution():
    state = UniverseState()
    assert all(
        body["resolution"]["level"] == "macro"
        for body in state.to_dict()["bodies"]
    )


def test_resolution_can_be_promoted_without_changing_gravity_state():
    state = UniverseState()
    energy_before = state.total_energy()
    result = state.set_resolution(
        "planet-1", "regional", reason="climate study"
    )
    assert result["level"] == "regional"
    assert result["physics_backend"] == "not_yet_implemented"
    assert state.resolution.to_dict("star-1")["level"] == "macro"
    assert state.total_energy() == energy_before


def test_added_body_gets_default_macro_resolution():
    state = UniverseState()
    state.add_body(
        "Test moon", 1e-8, [1.01, 0, 0], [0, 6, 0], body_id="moon-1"
    )
    assert state.to_dict()["bodies"][-1]["resolution"]["level"] == "macro"
