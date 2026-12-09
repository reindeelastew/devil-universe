# Physics Core

The shared law layer for DEVIL UNIVERSE. Particle positions, masses, charges, velocities, forces, and time use SI units.

## Implemented models

- `GravityEngine`: Newtonian point-mass gravity.
- `ElectromagneticEngine`: Coulomb pair forces and Lorentz forces in supplied uniform electric/magnetic fields.
- `StrongInteractionEngine`: a phenomenological nucleon-nucleon potential, not QCD.
- `WeakInteractionEngine`: stochastic species transitions; not a complete decay-product simulator.
- `InteractionCoordinator`: sums force engines and advances the shared state.
- `PARTICLE_CATALOG` / `create_particle`: proton, neutron, and electron reference properties and SI particle constructors.
- `HydrogenicAtom`: analytical non-relativistic quantum stationary-state model for a point nucleus and one electron.

## Hydrogen atom example

```python
from backend.physics import hydrogen_ground_state, HydrogenicAtom, QuantumState

hydrogen = hydrogen_ground_state()
print(hydrogen.energy_ev)  # approximately -13.6 eV
print(hydrogen.effective_bohr_radius_m)  # approximately 5.29e-11 m

# A hydrogen-like ion with nuclear charge Z=2 (He+):
helium_ion = HydrogenicAtom(
    atomic_number=2,
    nuclear_mass_kg=6.64e-27,
    state=QuantumState(1, 0, 0),
)
print(helium_ion.energy_ev)  # approximately -54.4 eV
```

## Model scope and limitations

The hydrogenic model uses the analytical Schrödinger energy spectrum with reduced-mass correction. It supports valid `(n, l, m)` labels and computes energy levels for hydrogen-like one-electron systems. The radial probability distribution is currently implemented only for the 1s state. Level-to-level photon energy and wavelength are calculated from energy differences.

This is not yet a multi-electron atom model. It does not calculate electron correlation, electron-electron repulsion, orbital filling, spin coupling, fine/hyperfine structure, relativistic corrections, external-field splitting, transition probabilities, or time-dependent wavefunction dynamics. In particular, `transition_photon` calculates the energy difference; it does not assert that a transition is allowed or predict its rate.

The shared classical coordinator must not be used to propagate quantum electron states.
