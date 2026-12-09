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
    assert result["physics_backend"] == "regional_climate_grid"
    assert state.resolution.get("planet-1").level.name == "REGIONAL"
    assert state.resolution.to_dict("star-1")["level"] == "macro"
    assert state.total_energy() == energy_before


def test_added_body_gets_default_macro_resolution():
    state = UniverseState()
    state.add_body(
        "Test moon", 1e-8, [1.01, 0, 0], [0, 6, 0], body_id="moon-1"
    )
    assert state.to_dict()["bodies"][-1]["resolution"]["level"] == "macro"



def test_regional_resolution_creates_and_advances_planet_grid():
    state = UniverseState()
    result = state.set_resolution(
        "planet-1", "regional", reason="inspect planetary climate"
    )
    assert result["level"] == "regional"
    planet = next(b for b in state.to_dict()["bodies"] if b["id"] == "planet-1")
    env = planet["planetary_environment"]
    assert env["grid"] == {"rows": 12, "columns": 24}
    before = env["temperature_c"][0][0]
    state.advance(86_400.0)
    after = next(b for b in state.to_dict()["bodies"] if b["id"] == "planet-1")["planetary_environment"]
    assert after["elapsed_days"] == pytest.approx(1.0)
    assert after["temperature_c"][0][0] != before


def test_local_resolution_creates_nested_patch_and_advances_it():
    state = UniverseState()
    result = state.set_resolution(
        "planet-1", "local", reason="inspect local weather",
        latitude_deg=35.0, longitude_deg=135.0,
    )
    assert result["level"] == "local"
    assert result["physics_backend"] == "regional_climate_grid+local_patch"
    assert result["planetary_model"]["local_patches"]["default-local"]["grid_size"] == [8, 8]
    state.advance(86_400.0)
    body = next(b for b in state.to_dict()["bodies"] if b["id"] == "planet-1")
    patch = body["planetary_environment"]["local_patches"]["default-local"]
    assert patch["elapsed_days"] == pytest.approx(1.0)


def test_local_patch_can_be_added_to_regional_planet():
    state = UniverseState()
    state.set_resolution("planet-1", "regional", reason="regional baseline")
    patch = state.add_local_patch("planet-1", "storm-zone", 12.5, 42.0)
    assert patch["patch_id"] == "storm-zone"
    assert patch["center"]["latitude_deg"] == pytest.approx(12.5)
    assert state.resolution.to_dict("planet-1")["level"] == "local"


def test_stars_cannot_be_promoted_to_planetary_regional_model():
    state = UniverseState()
    with pytest.raises(ValueError):
        state.set_resolution("star-1", "regional", reason="invalid target")
    assert state.resolution.to_dict("star-1")["level"] == "macro"


def test_subday_local_step_does_not_advance_a_full_day():
    state = UniverseState()
    state.set_resolution(
        "planet-1", "local", reason="subday test",
        latitude_deg=0, longitude_deg=0,
    )
    state.advance(3600.0)
    body = next(b for b in state.to_dict()["bodies"] if b["id"] == "planet-1")
    patch = body["planetary_environment"]["local_patches"]["default-local"]
    assert patch["elapsed_days"] == pytest.approx(1.0 / 24.0)



def test_local_regional_bidirectional_coupling():
    state = UniverseState()
    state.set_resolution("planet-1", "local", reason="coupling",
                         latitude_deg=0.0, longitude_deg=0.0)
    env = state.planetary["planet-1"]
    row, col = env._nearest_cell(0.0, 0.0)
    patch = env.local_patches["default-local"]
    patch.temperature_c = [[80.0] * 8 for _ in range(8)]
    before = env.temperature_c[row][col]
    state.advance(86_400.0)
    assert env.temperature_c[row][col] != pytest.approx(before)
    assert patch.elapsed_days == pytest.approx(1.0)


def test_adaptive_resolution_promotes_to_local_when_gradient_is_high():
    state = UniverseState()
    state.enable_adaptive_resolution(
        "planet-1", latitude_deg=0.0, longitude_deg=0.0,
        local_on_temperature_gradient_c=0.1,
        local_off_temperature_gradient_c=0.01,
        local_on_moisture_gradient=0.9, local_off_moisture_gradient=0.8,
        max_micro_patches=0,
        persistence_required=1,
    )
    assert state.resolution.to_dict("planet-1")["level"] == "regional"
    env = state.planetary["planet-1"]
    row, col = env._nearest_cell(0.0, 0.0)
    env.temperature_c[row][col] = 100.0
    state.advance(3600.0)
    assert state.resolution.to_dict("planet-1")["level"] in {"local", "micro"}
    assert any(key.startswith("adaptive-cluster-") for key in env.local_patches)


def test_adaptive_resolution_demotes_after_calm_steps():
    state = UniverseState()
    state.set_resolution("planet-1", "local", reason="seed",
                         latitude_deg=0.0, longitude_deg=0.0)
    state.enable_adaptive_resolution(
        "planet-1", latitude_deg=0.0, longitude_deg=0.0,
        local_on_temperature_gradient_c=1000.0,
        local_off_temperature_gradient_c=999.0,
        local_on_moisture_gradient=2.0, local_off_moisture_gradient=1.9,
        calm_steps_to_demote=2,
    )
    state.advance(3600.0)
    state.advance(3600.0)
    assert state.resolution.to_dict("planet-1")["level"] == "regional"


def test_whole_planet_scan_ignores_smooth_latitude_gradient():
    from backend.simulation.planetary import PlanetaryEnvironment
    env = PlanetaryEnvironment(body_id="test")
    anomalies = env.scan_regional_anomalies()
    assert len(anomalies) == env.rows * env.columns
    # Smooth latitude-dependent background is not treated as a sharp local event.
    assert max(item["temperature_gradient_c"] for item in anomalies) < 4.0


def test_whole_planet_adaptive_scan_creates_patch_at_anomaly():
    state = UniverseState()
    state.enable_adaptive_resolution(
        "planet-1", local_on_temperature_gradient_c=5.0,
        local_off_temperature_gradient_c=2.0,
        local_on_moisture_gradient=0.9, local_off_moisture_gradient=0.8,
        max_local_patches=2,
        persistence_required=1,
    )
    env = state.planetary["planet-1"]
    env.temperature_c[5][7] += 30.0
    state.advance(3600.0)
    policy = state.adaptive_policies["planet-1"]
    assert policy.last_metrics["cells_scanned"] == 12 * 24
    assert policy.active_patch_ids
    patch = env.local_patches[policy.active_patch_ids[0]]
    assert patch.center_latitude_deg != 0.0 or patch.center_longitude_deg != 0.0


def test_coupling_diagnostics_quantify_parent_cell_feedback():
    state = UniverseState()
    state.set_resolution("planet-1", "local", reason="coupling diagnostics",
                         latitude_deg=0.0, longitude_deg=0.0)
    env = state.planetary["planet-1"]
    patch = env.local_patches["default-local"]
    patch.temperature_c = [[80.0] * 8 for _ in range(8)]
    row, col = env._nearest_cell(0.0, 0.0)
    before = env.temperature_c[row][col]
    state.advance(86_400.0)
    diagnostics = env.to_dict()["coupling"]["diagnostics"]
    assert diagnostics["feedback_count"] >= 1
    assert diagnostics["last_temperature_delta_c"] != 0.0
    assert diagnostics["cumulative_abs_temperature_delta_c"] > 0.0
    assert env.temperature_c[row][col] != pytest.approx(before)



def test_cluster_merges_adjacent_cells_and_wraps_longitude():
    from backend.simulation.adaptive import AdaptiveResolutionPolicy
    policy = AdaptiveResolutionPolicy()
    candidates = []
    for row, col in [(5, 0), (5, 23), (6, 0), (9, 10)]:
        candidates.append({
            "regional_cell": {"row": row, "column": col},
            "latitude_deg": -90 + (row + 0.5) * 15,
            "longitude_deg": -180 + (col + 0.5) * 15,
            "score": 3.0,
        })
    clusters = policy.cluster_candidates(candidates, 12, 24)
    assert len(clusters) == 2
    assert clusters[0]["cell_count"] == 3
    assert abs(abs(clusters[0]["center_longitude_deg"]) - 180.0) < 20.0


def test_adaptive_budget_creates_micro_patch_and_advances_it():
    state = UniverseState()
    state.enable_adaptive_resolution(
        "planet-1", local_on_temperature_gradient_c=5.0,
        local_off_temperature_gradient_c=2.0,
        local_on_moisture_gradient=0.9, local_off_moisture_gradient=0.8,
        compute_budget_units=1600, max_local_patches=4, max_micro_patches=2,
        persistence_required=1,
    )
    env = state.planetary["planet-1"]
    env.temperature_c[5][7] += 30.0
    state.advance(3600.0)
    policy = state.adaptive_policies["planet-1"]
    assert state.resolution.to_dict("planet-1")["level"] == "micro"
    assert policy.active_micro_patch_ids
    assert policy.last_metrics["compute_budget"]["used_units"] <= 1600
    micro_id = policy.active_micro_patch_ids[0]
    local_id = policy.active_patch_ids[0]
    before = env.local_patches[local_id].micro_patches[micro_id].elapsed_days
    state.advance(86_400.0)
    after = env.local_patches[local_id].micro_patches[micro_id].elapsed_days
    assert after > before


def test_adaptive_budget_can_limit_refinement_to_regional_only():
    state = UniverseState()
    state.enable_adaptive_resolution(
        "planet-1", local_on_temperature_gradient_c=5.0,
        local_off_temperature_gradient_c=2.0,
        local_on_moisture_gradient=0.9, local_off_moisture_gradient=0.8,
        compute_budget_units=288,
    )
    state.planetary["planet-1"].temperature_c[5][7] += 30.0
    state.advance(3600.0)
    assert state.resolution.to_dict("planet-1")["level"] == "regional"
    assert not state.adaptive_policies["planet-1"].active_patch_ids


def test_temporal_policy_requires_two_consecutive_anomaly_scans_by_default():
    state = UniverseState()
    state.enable_adaptive_resolution(
        "planet-1", local_on_temperature_gradient_c=5.0,
        local_off_temperature_gradient_c=2.0,
        local_on_moisture_gradient=0.9, local_off_moisture_gradient=0.8,
    )
    env = state.planetary["planet-1"]
    env.temperature_c[5][7] += 30.0
    state.advance(3600.0)
    assert not state.adaptive_policies["planet-1"].active_patch_ids
    state.advance(3600.0)
    assert state.adaptive_policies["planet-1"].active_patch_ids


def test_manual_micro_resolution_creates_and_advances_nested_micro_patch():
    state = UniverseState()
    result = state.set_resolution("planet-1", "micro", reason="inspect fine detail")
    assert result["level"] == "micro"
    assert result["physics_backend"] == "regional_climate_grid+local_patch+micro_patch"
    state.advance(86_400.0)
    body = next(x for x in state.to_dict()["bodies"] if x["id"] == "planet-1")
    micro = body["planetary_environment"]["local_patches"]["default-local"]["micro_patches"]["default-micro"]
    assert micro["elapsed_days"] == pytest.approx(1.0)
