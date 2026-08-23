from __future__ import annotations

import random
from dataclasses import dataclass, field

import numpy as np

from ballsimulator.backend.constants import AVAILABLE_COLORS, MATERIAL_DENSITIES
from ballsimulator.backend.vector import Vector2D

__all__ = ["Ball"]


@dataclass(slots=True)
class Ball:
    """
    A ball with position, velocity, and mass derived from color density.

    Attributes
    ----------
    position
        Center of the ball in window coordinates.
    velocity
        Velocity vector.
    diameter
        Diameter of the ball. Must be a positive number.
    color
        Color name or hex string. Must be a key of ``MATERIAL_DENSITIES``.
    quadrant
        Index of the window quadrant the ball is currently in (0-3), or 4 if
        it is close to an axis.
    """

    position: Vector2D
    velocity: Vector2D
    diameter: np.floating
    color: str
    quadrant: int = 4

    radius: np.floating = field(init=False)
    surface_area: np.floating = field(init=False)
    mass: np.floating = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.position, Vector2D):
            raise TypeError("position must be a Vector2D")

        if not isinstance(self.velocity, Vector2D):
            raise TypeError("velocity must be a Vector2D")

        if isinstance(self.diameter, bool) or not isinstance(
            self.diameter, (int, float, np.integer, np.floating)
        ):
            raise TypeError("diameter must be a number")

        if self.diameter <= 0:
            raise ValueError("diameter must be positive")

        if not isinstance(self.color, str):
            raise TypeError("color must be a string")

        if self.color not in MATERIAL_DENSITIES:
            raise ValueError(
                f"unknown color {self.color!r}; pick one of: {', '.join(AVAILABLE_COLORS)}"
            )

        if not isinstance(self.quadrant, int) or isinstance(self.quadrant, bool):
            raise TypeError("quadrant must be an int")

        self.diameter = np.float64(self.diameter)
        self.radius = self.diameter / 2
        self.surface_area = np.pi * np.square(self.radius)
        self.mass = MATERIAL_DENSITIES[self.color] * self.surface_area

    def step(self, dt: float) -> None:
        """Advance the ball's position by ``velocity * dt``."""

        self.position += self.velocity * dt

    def advance(self, dt: float) -> None:
        """Advance position by ``velocity * dt`` in place (no Vector2D allocation)."""

        self.position.add_inplace(self.velocity.x * dt, self.velocity.y * dt)

    def set_position(self, x: float, y: float) -> None:
        """Set position in place (no Vector2D allocation)."""

        self.position.update(x, y)

    def set_velocity_components(self, vx: float, vy: float) -> None:
        """Set velocity components in place (no Vector2D allocation)."""

        self.velocity.update(vx, vy)

    def reflect_x(self) -> None:
        """Reverse the x component of the velocity (vertical wall bounce)."""

        self.velocity.x = self.velocity.dtype.type(-self.velocity.x)

    def reflect_y(self) -> None:
        """Reverse the y component of the velocity (horizontal wall bounce)."""

        self.velocity.y = self.velocity.dtype.type(-self.velocity.y)

    def set_velocity(self, velocity: Vector2D) -> None:
        """Replace the ball's velocity."""

        if not isinstance(velocity, Vector2D):
            raise TypeError("velocity must be a Vector2D")
        self.velocity = velocity

    @classmethod
    def random_color(cls) -> str:
        return random.choice(AVAILABLE_COLORS)

    @classmethod
    def with_random_color(
        cls,
        position: Vector2D,
        velocity: Vector2D,
        diameter: float | np.floating,
        quadrant: int = 4,
    ) -> Ball:

        return cls(position, velocity, diameter, cls.random_color(), quadrant)
