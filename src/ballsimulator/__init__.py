"""ballsimulator: a 2D ball physics simulator with elastic collisions."""

from ballsimulator.ball import Ball
from ballsimulator.simulation import Simulation
from ballsimulator.vector import Vector2D

__version__ = "2.0.0"

__all__ = ["Ball", "Simulation", "Vector2D", "__version__"]
