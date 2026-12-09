import math

import pytest

from backend.physics import (
    ElectromagneticEngine,
    GravityEngine,
    InteractionCoordinator,
    PhysicsParticle,
    PhysicsState,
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
    assert force["a"][0] > 0
    assert force["b"][0] < 0

    state.particles["b"].charge_c = -1.0
    force = engine.compute_forces(state)
    assert force["a"][0] < 0
    assert force["b"][0] > 0


def test_lorentz_magnetic_force_is_perpendicular_to_velocity():
    state = PhysicsState()
    state.add_particle(
        PhysicsParticle("electron", 1.0, -2.0, velocity_m_s=(3, 0, 0))
    )
    engine = ElectromagneticEngine(
        electric_field_v_m=(0, 0, 0),
        magnetic_field_t=(0, 0, 4),
    )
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
