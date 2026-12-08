"""Deterministic Newtonian N-body model for the DEVIL UNIVERSE prototype.

Units: distance = AU, mass = solar mass, time = Julian year.
The integrator is velocity-Verlet with a fixed maximum step of a quarter day.
This is a small-system educational prototype, not a cosmological solver.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

SECONDS_PER_DAY = 86_400.0
DAYS_PER_YEAR = 365.25
SECONDS_PER_YEAR = SECONDS_PER_DAY * DAYS_PER_YEAR
GRAVITATIONAL_CONSTANT = 4.0 * math.pi**2  # AU^3 / (solar_mass * year^2)
MAX_STEP_YEARS = 0.25 / DAYS_PER_YEAR
SOFTENING_AU = 1.0e-6


@dataclass
class Body:
    """One gravitating body in the simulation's barycentric coordinate frame."""

    id: str
    name: str
    kind: str
    mass: float
    radius: float
    position: list[float]
    velocity: list[float]


@dataclass
class UniverseState:
    """Mutable N-body state advanced with a velocity-Verlet integrator."""

    time_seconds: float = 0.0
    step_count: int = 0
    bodies: list[Body] = field(default_factory=list)
    _initial_energy: float = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.bodies:
            self._initialize_solar_system_demo()
        self._initial_energy = self.total_energy()

    def _initialize_solar_system_demo(self) -> None:
        star_mass = 1.0
        planet_mass = 3.003e-6
        separation = 1.0
        total_mass = star_mass + planet_mass
        relative_speed = math.sqrt(
            GRAVITATIONAL_CONSTANT * total_mass / separation
        )

        # Barycentric initial conditions: total momentum is approximately zero.
        star_x = -planet_mass / total_mass * separation
        planet_x = star_mass / total_mass * separation
        star_vy = -planet_mass / total_mass * relative_speed
        planet_vy = star_mass / total_mass * relative_speed

        self.bodies = [
            Body(
                id="star-1", name="Star", kind="star",
                mass=star_mass, radius=0.12,
                position=[star_x, 0.0, 0.0],
                velocity=[0.0, star_vy, 0.0],
            ),
            Body(
                id="planet-1", name="Planet", kind="planet",
                mass=planet_mass, radius=0.045,
                position=[planet_x, 0.0, 0.0],
                velocity=[0.0, planet_vy, 0.0],
            ),
        ]

    def _accelerations(self) -> list[list[float]]:
        accelerations = [[0.0, 0.0, 0.0] for _ in self.bodies]
        softening_squared = SOFTENING_AU**2

        for i in range(len(self.bodies)):
            for j in range(i + 1, len(self.bodies)):
                first = self.bodies[i]
                second = self.bodies[j]
                delta = [
                    second.position[k] - first.position[k]
                    for k in range(3)
                ]
                distance_squared = (
                    sum(component * component for component in delta)
                    + softening_squared
                )
                inverse_distance_cubed = distance_squared ** -1.5
                scale_i = GRAVITATIONAL_CONSTANT * second.mass * inverse_distance_cubed
                scale_j = GRAVITATIONAL_CONSTANT * first.mass * inverse_distance_cubed

                for axis in range(3):
                    accelerations[i][axis] += delta[axis] * scale_i
                    accelerations[j][axis] -= delta[axis] * scale_j

        return accelerations

    def _integrate_step(self, dt_years: float) -> None:
        old_accelerations = self._accelerations()

        # Position update using the current velocity and acceleration.
        for index, body in enumerate(self.bodies):
            for axis in range(3):
                body.position[axis] += (
                    body.velocity[axis] * dt_years
                    + 0.5 * old_accelerations[index][axis] * dt_years**2
                )

        new_accelerations = self._accelerations()

        # Complete the velocity update with the average acceleration.
        for index, body in enumerate(self.bodies):
            for axis in range(3):
                body.velocity[axis] += (
                    0.5
                    * (old_accelerations[index][axis] + new_accelerations[index][axis])
                    * dt_years
                )

        self.step_count += 1

    def advance(self, seconds: float) -> None:
        if not math.isfinite(seconds):
            raise ValueError("seconds must be a finite number")
        if seconds < 0:
            raise ValueError("seconds must be zero or greater")

        remaining_years = seconds / SECONDS_PER_YEAR
        while remaining_years > 1.0e-15:
            dt = min(remaining_years, MAX_STEP_YEARS)
            self._integrate_step(dt)
            remaining_years -= dt

        self.time_seconds += seconds

    def reset(self) -> None:
        self.time_seconds = 0.0
        self.step_count = 0
        self.bodies = []
        self._initialize_solar_system_demo()
        self._initial_energy = self.total_energy()

    def total_energy(self) -> float:
        kinetic = 0.0
        potential = 0.0
        for body in self.bodies:
            speed_squared = sum(component**2 for component in body.velocity)
            kinetic += 0.5 * body.mass * speed_squared

        for i in range(len(self.bodies)):
            for j in range(i + 1, len(self.bodies)):
                first = self.bodies[i]
                second = self.bodies[j]
                distance_squared = (
                    sum(
                        (first.position[k] - second.position[k]) ** 2
                        for k in range(3)
                    )
                    + SOFTENING_AU**2
                )
                potential -= (
                    GRAVITATIONAL_CONSTANT
                    * first.mass
                    * second.mass
                    / math.sqrt(distance_squared)
                )

        return kinetic + potential

    def to_dict(self) -> dict:
        energy = self.total_energy()
        relative_energy_error = (
            abs((energy - self._initial_energy) / self._initial_energy)
            if self._initial_energy != 0
            else 0.0
        )
        return {
            "time_seconds": self.time_seconds,
            "time_days": self.time_seconds / SECONDS_PER_DAY,
            "time_years": self.time_seconds / SECONDS_PER_YEAR,
            "step_count": self.step_count,
            "coordinate_system": {
                "name": "barycentric_demo",
                "unit": "AU",
                "axes": "right-handed Cartesian coordinates",
            },
            "bodies": [
                {
                    "id": body.id,
                    "name": body.name,
                    "kind": body.kind,
                    "mass_solar": body.mass,
                    "radius": body.radius,
                    "position": {
                        "x": body.position[0],
                        "y": body.position[1],
                        "z": body.position[2],
                    },
                    "velocity_au_per_year": {
                        "x": body.velocity[0],
                        "y": body.velocity[1],
                        "z": body.velocity[2],
                    },
                }
                for body in self.bodies
            ],
            "diagnostics": {
                "total_energy": energy,
                "initial_energy": self._initial_energy,
                "relative_energy_error": relative_energy_error,
                "integrator": "velocity_verlet",
                "maximum_timestep_days": 0.25,
            },
            "model": {
                "name": "newtonian_nbody_demo",
                "status": "prototype_physical_model",
                "description": (
                    "Newtonian mutual gravity between a one-solar-mass star "
                    "and an Earth-mass planet, integrated with velocity-Verlet. "
                    "This is a small two-body demonstration, not a full universe model."
                ),
            },
        }
