"""Shared physical-law engines for DEVIL UNIVERSE.

The first implementation uses SI units and classical point-particle models.
"""
from .core import PhysicsParticle, PhysicsState, InteractionCoordinator
from .gravity import GravityEngine
from .electromagnetism import ElectromagneticEngine

__all__ = [
    "PhysicsParticle",
    "PhysicsState",
    "InteractionCoordinator",
    "GravityEngine",
    "ElectromagneticEngine",
]
