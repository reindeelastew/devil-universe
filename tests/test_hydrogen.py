import pytest

from backend.physics import HydrogenicAtom, QuantumState, hydrogen_ground_state


def test_hydrogen_ground_state_has_expected_binding_energy_and_radius():
    atom = hydrogen_ground_state()
    assert atom.energy_ev == pytest.approx(-13.6, rel=2e-3)
    assert atom.effective_bohr_radius_m == pytest.approx(5.29e-11, rel=2e-3)


def test_hydrogenic_energy_scales_with_n_and_nuclear_charge():
    ground = HydrogenicAtom(atomic_number=1, state=QuantumState(1, 0, 0))
    excited = HydrogenicAtom(atomic_number=1, state=QuantumState(2, 0, 0))
    helium_ion = HydrogenicAtom(
        atomic_number=2, nuclear_mass_kg=6.64e-27, state=QuantumState(1, 0, 0)
    )
    assert excited.energy_ev == pytest.approx(ground.energy_ev / 4.0, rel=1e-12)
    assert helium_ion.energy_ev == pytest.approx(4.0 * ground.energy_ev, rel=2e-3)


def test_1s_radial_probability_density_is_zero_at_origin_and_positive_away():
    atom = hydrogen_ground_state()
    assert atom.radial_probability_density_per_m(0.0) == 0.0
    assert atom.radial_probability_density_per_m(atom.effective_bohr_radius_m) > 0.0


def test_radial_probability_density_rejects_negative_radius():
    with pytest.raises(ValueError):
        hydrogen_ground_state().radial_probability_density_per_m(-1.0)


def test_probability_density_is_not_claimed_for_unimplemented_orbitals():
    atom = HydrogenicAtom(state=QuantumState(2, 1, 0))
    with pytest.raises(NotImplementedError):
        atom.radial_probability_density_per_m(1e-10)


def test_transition_photon_returns_balmer_alpha_energy_and_wavelength():
    initial = HydrogenicAtom(state=QuantumState(3, 0, 0))
    result = initial.transition_photon(QuantumState(2, 0, 0))
    assert result["process"] == "emission"
    assert result["energy_ev"] == pytest.approx(1.89, rel=2e-2)
    assert result["wavelength_m"] == pytest.approx(656e-9, rel=2e-2)


def test_invalid_quantum_numbers_are_rejected():
    with pytest.raises(ValueError):
        QuantumState(n=0)
    with pytest.raises(ValueError):
        QuantumState(n=1, l=1)
    with pytest.raises(ValueError):
        QuantumState(n=2, l=1, m=2)


def test_non_hydrogenic_nucleus_requires_mass():
    with pytest.raises(ValueError):
        _ = HydrogenicAtom(atomic_number=2).energy_ev
