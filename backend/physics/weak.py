"""Event-based effective weak interaction model.

Weak interactions are represented as stochastic particle-species transitions,
not as a classical position-dependent force. This layer models transition
hazards; it does not yet create complete decay-product kinematics.
"""
from __future__ import annotations

import random
from math import exp
from typing import Dict, List

from .core import PhysicsState, Vector3


class WeakInteractionEngine:
    """Apply metadata-configured exponential transition rates.

    A particle opts into a transition by setting:
      metadata["weak_decay_rate_s"] = rate in s^-1
      metadata["weak_decay_to"] = destination species string

    For a time interval dt, event probability is 1 - exp(-rate * dt).
    On transition, the species is changed and the one-shot rate configuration
    is removed so the same transition is not repeatedly triggered.
    """
    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.events: List[dict] = []

    def compute_forces(self, state: PhysicsState) -> Dict[str, Vector3]:
        """Weak transitions are not represented as an ordinary classical force."""
        return {pid: (0.0, 0.0, 0.0) for pid in state.particles}

    def process_events(self, state: PhysicsState, dt_s: float) -> List[dict]:
        if dt_s <= 0:
            raise ValueError("dt_s must be positive")
        generated = []
        for particle in list(state.particles.values()):
            rate = particle.metadata.get("weak_decay_rate_s")
            target = particle.metadata.get("weak_decay_to")
            if rate is None or target is None:
                continue
            if rate < 0:
                raise ValueError("weak_decay_rate_s must be non-negative")
            if not isinstance(target, str) or not target:
                raise ValueError("weak_decay_to must be a non-empty species string")
            probability = 1.0 if rate == float("inf") else 1.0 - exp(-rate * dt_s)
            if self._rng.random() < probability:
                source = particle.metadata.get("species", "unspecified")
                particle.metadata["species"] = target
                particle.metadata.pop("weak_decay_rate_s", None)
                particle.metadata.pop("weak_decay_to", None)
                event = {
                    "time_s": state.time_s + dt_s,
                    "particle_id": particle.particle_id,
                    "channel": "effective_weak_transition",
                    "from_species": source,
                    "to_species": target,
                    "model": "stochastic_exponential_hazard",
                }
                generated.append(event)
        self.events.extend(generated)
        return generated
