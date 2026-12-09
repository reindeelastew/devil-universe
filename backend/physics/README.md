# Physics Core (initial implementation)

This package is the first shared law layer for DEVIL UNIVERSE.

## Implemented

- `PhysicsState` and `PhysicsParticle`: shared classical particle state.
- `GravityEngine`: pairwise Newtonian point-mass gravity in SI units.
- `ElectromagneticEngine`: pairwise electrostatic Coulomb force and Lorentz force
  from a caller-supplied uniform electric/magnetic field.
- `InteractionCoordinator`: sums force contributions from multiple engines and
  advances one shared state using a kick-drift-kick predictor-corrector.
- `units.py`: explicit conversion helpers for the existing AU / solar-mass /
  Julian-year N-body simulation.

## Minimal example

```python
from backend.physics import (
    PhysicsParticle, PhysicsState, GravityEngine,
    ElectromagneticEngine, InteractionCoordinator,
)

world = PhysicsState()
world.add_particle(PhysicsParticle(
    "positive", mass_kg=1.0, charge_c=1.0,
    position_m=(0.0, 0.0, 0.0),
))
world.add_particle(PhysicsParticle(
    "negative", mass_kg=1.0, charge_c=-1.0,
    position_m=(1.0, 0.0, 0.0),
))

physics = InteractionCoordinator([
    GravityEngine(),
    ElectromagneticEngine(),
])
total_forces = physics.compute_forces(world)
physics.advance(world, dt_s=1.0e-6)
```

All positions are metres, masses kilograms, velocities metres/second, charges
coulombs, electric fields volts/metre, magnetic fields tesla, forces newtons,
and time seconds.

## Deliberate limitations

This is a classical prototype, not a complete fundamental-physics simulator.

- Gravity is Newtonian; no general relativity or gravitational radiation.
- Electromagnetism currently includes electrostatic pair forces and Lorentz
  forces in externally supplied uniform fields. It does not yet solve Maxwell's
  equations or evolve electromagnetic waves and fields.
- The coordinator uses a kick-drift-kick predictor-corrector. It is not a
  relativistic integrator or a specialized long-term Boris particle pusher.
- Point-particle singularities are reported unless the caller explicitly
  configures nonzero softening.
- The new SI state is currently a separate shared physics state. The existing
  N-body simulation remains intact; unit conversion helpers are provided, but
  a lossless automatic state adapter is a subsequent integration task.

The next physics milestones are a tested adapter to the existing N-body state,
electrostatic field solving, Maxwell FDTD, and then quantum/effective models for
the strong and weak interactions.
