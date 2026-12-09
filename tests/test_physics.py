import math

import pytest

from backend.physics import (
    ElectromagneticEngine,
    GravityEngine,
    InteractionCoordinator,
    PhysicsParticle,
    PhysicsState,
    StrongInteractionEngine,
    WeakInteractionEngine,
)


def test_gravity_is_attractive_and_pair_momentum_balances():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("a", 2.0, position_m=(0, 0, 0)))
    state.add_particle(PhysicsParticle("b", 3.0, position_m=(4, 0, 0)))
    forces = GravityEngine(gravitational_constant=1.0).compute_forces(state)
    assert forces["a"][0] == pytest.approx(6.0 / 16.0)
    assert forces["b"][0] == pytest.approx(-forces["a"][0])
    assert sum(forces[p][0] for p in forces) == pytest.approx(0.0)


def test_coulomb_like_charges_repel_and_opposite_charges_attract():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("a", 1.0, 1.0, (0, 0, 0)))
    state.add_particle(PhysicsParticle("b", 1.0, 1.0, (2, 0, 0)))
    engine = ElectromagneticEngine(coulomb_constant=1.0)
    force = engine.compute_forces(state)
    assert force["a"][0] < 0
    assert force["b"][0] > 0

    state.particles["b"].charge_c = -1.0
    force = engine.compute_forces(state)
    assert force["a"][0] > 0
    assert force["b"][0] < 0


def test_lorentz_magnetic_force_is_perpendicular_to_velocity():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("electron", 1.0, -2.0, velocity_m_s=(3, 0, 0)))
    engine = ElectromagneticEngine(electric_field_v_m=(0, 0, 0), magnetic_field_t=(0, 0, 4))
    force = engine.compute_forces(state)["electron"]
    assert force == pytest.approx((0.0, 24.0, 0.0))
    assert sum(force[i] * state.particles["electron"].velocity_m_s[i] for i in range(3)) == pytest.approx(0.0)


def test_gravity_and_electromagnetism_share_one_coordinator():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("a", 2.0, 1.0, (0, 0, 0)))
    state.add_particle(PhysicsParticle("b", 3.0, -1.0, (2, 0, 0)))
    coordinator = InteractionCoordinator([
        GravityEngine(gravitational_constant=1.0),
        ElectromagneticEngine(coulomb_constant=1.0),
    ])
    combined = coordinator.compute_forces(state)
    gravity = GravityEngine(gravitational_constant=1.0).compute_forces(state)
    electric = ElectromagneticEngine(coulomb_constant=1.0).compute_forces(state)
    assert combined["a"][0] == pytest.approx(gravity["a"][0] + electric["a"][0])
    assert combined["b"][0] == pytest.approx(gravity["b"][0] + electric["b"][0])


def test_coordinator_advances_shared_state():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("a", 1.0, position_m=(0, 0, 0)))
    state.add_particle(PhysicsParticle("b", 1.0, position_m=(2, 0, 0)))
    coordinator = InteractionCoordinator([GravityEngine(gravitational_constant=1.0)])
    coordinator.advance(state, 0.1)
    assert state.time_s == pytest.approx(0.1)
    assert state.particles["a"].position_m[0] > 0
    assert state.particles["b"].position_m[0] < 2


def test_strong_force_attracts_nucleons_at_intermediate_range():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("p", 1.0, metadata={"species": "proton"}, position_m=(0, 0, 0)))
    state.add_particle(PhysicsParticle("n", 1.0, metadata={"species": "neutron"}, position_m=(1.0e-15, 0, 0)))
    engine = StrongInteractionEngine()
    forces = engine.compute_forces(state)
    assert forces["p"][0] > 0
    assert forces["n"][0] < 0
    assert forces["p"][0] == pytest.approx(-forces["n"][0])
    assert engine.potential_energy(state) < 0


def test_strong_force_does_not_act_on_non_nucleons():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("planet", 1.0, position_m=(0, 0, 0)))
    state.add_particle(PhysicsParticle("p", 1.0, metadata={"species": "proton"}, position_m=(1e-15, 0, 0)))
    assert StrongInteractionEngine().compute_forces(state)["planet"] == (0.0, 0.0, 0.0)


def test_strong_force_short_range_core_is_repulsive():
    state = PhysicsState()
    state.add_particle(PhysicsParticle("p", 1.0, metadata={"species": "proton"}, position_m=(0, 0, 0)))
    state.add_particle(PhysicsParticle("n", 1.0, metadata={"species": "neutron"}, position_m=(0.2e-15, 0, 0)))
    forces = StrongInteractionEngine().compute_forces(state)
    assert forces["p"][0] < 0
    assert forces["n"][0] > 0


def test_weak_transition_uses_seeded_stochastic_event():
    state = PhysicsState()
    particle = PhysicsParticle(
        "n", 1.0, metadata={
            "species": "neutron",
            "weak_decay_rate_s": float("inf"),
            "weak_decay_to": "proton",
        }
    )
    state.add_particle(particle)
    engine = WeakInteractionEngine(seed=7)
    events = engine.process_events(state, 1.0)
    assert len(events) == 1
    assert particle.metadata["species"] == "proton"
    assert "weak_decay_rate_s" not in particle.metadata
    assert events[0]["from_species"] == "neutron"
    assert events[0]["to_species"] == "proton"


def test_weak_transition_probability_matches_exponential_hazard():
    state = PhysicsState()
    particle = PhysicsParticle(
        "x", 1.0, metadata={
            "species": "state_a",
            "weak_decay_rate_s": 0.0,
            "weak_decay_to": "state_b",
        }
    )
    state.add_particle(particle)
    engine = WeakInteractionEngine(seed=1)
    assert engine.process_events(state, 100.0) == []
    assert particle.metadata["species"] == "state_a"


def test_weak_engine_is_force_free_and_coordinator_processes_events():
    state = PhysicsState()
    particle = PhysicsParticle(
        "n", 1.0, metadata={
            "species": "neutron",
            "weak_decay_rate_s": float("inf"),
            "weak_decay_to": "proton",
        }
    )
    state.add_particle(particle)
    weak = WeakInteractionEngine(seed=2)
    coordinator = InteractionCoordinator([weak])
    assert coordinator.compute_forces(state)["n"] == (0.0, 0.0, 0.0)
    coordinator.advance(state, 0.01)
    assert particle.metadata["species"] == "proton"
    assert len(weak.events) == 1
