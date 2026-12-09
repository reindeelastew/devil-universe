# Physics Core

The shared law layer for DEVIL UNIVERSE. Particle positions, masses, charges,
velocities, forces, and time use SI units.

## Implemented models

- `GravityEngine`: Newtonian point-mass gravity.
- `ElectromagneticEngine`: Coulomb pair forces and Lorentz forces in supplied
  uniform electric/magnetic fields.
- `StrongInteractionEngine`: a phenomenological nucleon-nucleon potential:
  Gaussian attraction plus a short-range repulsive core. It acts only on
  particles tagged with `metadata["species"]` equal to `proton`, `neutron`,
  or `nucleon`.
- `WeakInteractionEngine`: stochastic species transitions using an
  exponential event hazard. Configure a particle with
  `metadata["weak_decay_rate_s"]` and `metadata["weak_decay_to"]`. The event
  changes its species once and is recorded in `engine.events`.
- `InteractionCoordinator`: sums force engines and advances the shared state.
  Event engines exposing `process_events(state, dt_s)` are called once per
  integration step.

## Strong interaction example

```python
from backend.physics import PhysicsParticle, PhysicsState, StrongInteractionEngine

nucleus = PhysicsState()
nucleus.add_particle(PhysicsParticle(
    "p1", 1.67e-27, metadata={"species": "proton"},
    position_m=(0.0, 0.0, 0.0),
))
nucleus.add_particle(PhysicsParticle(
    "n1", 1.67e-27, metadata={"species": "neutron"},
    position_m=(1.0e-15, 0.0, 0.0),
))
nuclear_forces = StrongInteractionEngine().compute_forces(nucleus)
```

## Weak interaction example

```python
from backend.physics import PhysicsParticle, PhysicsState, WeakInteractionEngine

state = PhysicsState()
state.add_particle(PhysicsParticle(
    "unstable", 1.67e-27,
    metadata={
        "species": "neutron",
        "weak_decay_rate_s": 1.0e-3,
        "weak_decay_to": "proton",
    },
))
weak = WeakInteractionEngine(seed=42)
events = weak.process_events(state, dt_s=100.0)
```

## Important physical scope

These are deliberately effective first models, not a fundamental quantum
field theory implementation.

- The strong model is a simplified nucleon-level potential. It does not model
  quarks, gluons, color charge, QCD, spin/isospin channels, or nuclear
  shell structure. Its parameter values are tunable demonstration defaults,
  not a precision fit to measured nuclear data.
- The weak model implements stochastic state/species transitions. It does not
  yet create daughter particles, neutrinos, decay energy spectra, or enforce
  four-momentum and charge conservation across full decay products. It is an
  event architecture, not a complete beta-decay simulator.
- Gravity remains Newtonian. Electromagnetism does not yet solve the full
  Maxwell equations or evolve radiation fields.
- The shared coordinator uses a basic kick-drift-kick integrator; specialized
  relativistic, quantum, and magnetic-field integrators remain future work.


## Particle catalog

`PARTICLE_CATALOG` defines the intrinsic reference properties of the proton, neutron, and electron. Use `create_particle(species, particle_id, ...)` to construct a dynamic `PhysicsParticle` with catalog mass, electric charge, and descriptive quantum-number metadata.

```python
from backend.physics import create_particle, PhysicsState

state = PhysicsState()
state.add_particle(create_particle("proton", "p1", position_m=(0, 0, 0)))
state.add_particle(create_particle("neutron", "n1", position_m=(1e-15, 0, 0)))
state.add_particle(create_particle("electron", "e1"))
```

The catalog includes spin (in units of hbar), baryon/lepton number, and quark-content metadata for nucleons. Proton and neutron are composite hadrons; their quark content is descriptive and does not mean this version simulates quark/gluon dynamics. Catalog nucleon masses are measured rest masses, not sums of free constituent-quark masses.
