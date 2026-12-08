"""Minimal, deterministic state model for the first DEVIL UNIVERSE prototype.

This is deliberately a toy orbital model: one star and one planet on a
fixed circular orbit. It is a scaffold for the time/coordinate/state APIs,
not an N-body solver or a precision ephemeris.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

SECONDS_PER_DAY = 86_400.0
DAYS_PER_YEAR = 365.25
ORBITAL_PERIOD_SECONDS = DAYS_PER_YEAR * SECONDS_PER_DAY
ORBIT_RADIUS_AU = 1.0


@dataclass
class UniverseState:
    """Mutable simulation clock; derived celestial positions are deterministic."""

    time_seconds: float = 0.0
    step_count: int = 0

    def advance(self, seconds: float) -> None:
        if not math.isfinite(seconds):
            raise ValueError("seconds must be a finite number")
        if seconds < 0:
            raise ValueError("seconds must be zero or greater")
        self.time_seconds += seconds
        self.step_count += 1

    def reset(self) -> None:
        self.time_seconds = 0.0
        self.step_count = 0

    def to_dict(self) -> dict:
        angle = (
            2.0 * math.pi * (self.time_seconds % ORBITAL_PERIOD_SECONDS)
            / ORBITAL_PERIOD_SECONDS
        )
        planet = {
            "x": ORBIT_RADIUS_AU * math.cos(angle),
            "y": ORBIT_RADIUS_AU * math.sin(angle),
            "z": 0.0,
        }
        return {
            "time_seconds": self.time_seconds,
            "time_days": self.time_seconds / SECONDS_PER_DAY,
            "step_count": self.step_count,
            "coordinate_system": {
                "name": "heliocentric_demo",
                "unit": "AU",
                "axes": "x-y plane; z is perpendicular to the orbital plane",
            },
            "bodies": [
                {"id": "star-1", "name": "Star", "kind": "star",
                 "position": {"x": 0.0, "y": 0.0, "z": 0.0}, "radius": 0.12},
                {"id": "planet-1", "name": "Planet", "kind": "planet",
                 "position": planet, "radius": 0.045},
            ],
            "model": {
                "name": "circular_orbit_demo",
                "status": "illustrative_approximation",
                "description": (
                    "A fixed circular orbit with a one-year period. "
                    "Gravity and mutual interactions are not yet simulated."
                ),
            },
        }
