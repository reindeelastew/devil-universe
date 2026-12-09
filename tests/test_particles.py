import pytest

from backend.physics import (
    ELEMENTARY_CHARGE_C,
    PARTICLE_CATALOG,
    create_particle,
    get_species,
)


def test_catalog_defines_proton_neutron_and_electron():
    assert set(PARTICLE_CATALOG) == {"proton", "neutron", "electron"}


def test_particle_reference_properties():
    proton = get_species("proton")
    neutron = get_species("neutron")
    electron = get_species("electron")

    assert proton.mass_kg == pytest.approx(1.67262192369e-27)
    assert neutron.mass_kg == pytest.approx(1.67492749804e-27)
    assert electron.mass_kg == pytest.approx(9.1093837139e-31)
    assert proton.charge_c == ELEMENTARY_CHARGE_C
    assert neutron.charge_c == 0.0
    assert electron.charge_c == -ELEMENTARY_CHARGE_C
    assert proton.quark_content == ("up", "up", "down")
    assert neutron.quark_content == ("up", "down", "down")
    assert proton.spin_hbar == neutron.spin_hbar == electron.spin_hbar == 0.5


def test_factory_builds_physics_particle_with_catalog_properties():
    electron = create_particle(
        "electron", "e1",
        position_m=(1.0, 2.0, 3.0),
        velocity_m_s=(4.0, 5.0, 6.0),
    )
    assert electron.particle_id == "e1"
    assert electron.mass_kg == get_species("electron").mass_kg
    assert electron.charge_c == -ELEMENTARY_CHARGE_C
    assert electron.position_m == (1.0, 2.0, 3.0)
    assert electron.velocity_m_s == (4.0, 5.0, 6.0)
    assert electron.metadata["species"] == "electron"
    assert electron.metadata["lepton_number"] == 1.0


def test_factory_preserves_nucleon_metadata_for_strong_engine():
    proton = create_particle("proton", "p1")
    assert proton.metadata["species"] == "proton"
    assert proton.metadata["quark_content"] == ("up", "up", "down")
    assert proton.metadata["baryon_number"] == 1.0


def test_unknown_species_is_rejected():
    with pytest.raises(ValueError, match="unknown particle species"):
        create_particle("muon", "mu1")
