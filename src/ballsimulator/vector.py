"""2D vector type used throughout the simulator."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(slots=True)
class Vector2D:
    """
    A two-dimensional vector with Cartesian coordinates.

    Immutable, hashable, and supports the usual arithmetic operations:

    - ``a + b`` / ``a - b`` — vector +/- vector
    - ``a * s`` / ``s * a`` — vector scaled by a scalar
    - ``a / s`` — vector divided by a scalar
    - ``-a`` — negation
    - ``a @ b`` / ``a.dot(b)`` — dot product
    - ``abs(a)`` — magnitude
    """

    x: float
    y: float

    def __post_init__(self) -> None:
        if not isinstance(self.x, (int, float)) or isinstance(self.x, bool):
            raise TypeError(f"x must be a number, got {type(self.x).__name__}")
        if not isinstance(self.y, (int, float)) or isinstance(self.y, bool):
            raise TypeError(f"y must be a number, got {type(self.y).__name__}")

    def __str__(self) -> str:
        return f"({self.x}i, {self.y}j)"

    def __repr__(self) -> str:
        return f"Vector2D({self.x!r}, {self.y!r})"

    def dot(self, other: Vector2D) -> float:
        """Scalar (dot) product of self and other."""

        self._require_vector(other)
        a = np.array([self.x, self.y])
        b = np.array([other.x, other.y])
        return float(a @ b)

    # `a @ b` is an alias for `a.dot(b)`.
    __matmul__ = dot

    def __add__(self, other: Vector2D) -> Vector2D:
        self._require_vector(other)
        return Vector2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vector2D) -> Vector2D:
        self._require_vector(other)
        return Vector2D(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> Vector2D:
        self._require_scalar(scalar)
        return Vector2D(self.x * scalar, self.y * scalar)

    __rmul__ = __mul__

    def __neg__(self) -> Vector2D:
        return Vector2D(-self.x, -self.y)

    def __truediv__(self, scalar: float) -> Vector2D:
        self._require_scalar(scalar)
        if scalar == 0:
            raise ZeroDivisionError("cannot divide vector by zero")
        return Vector2D(self.x / scalar, self.y / scalar)

    def __abs__(self) -> float:
        """Magnitude of the vector."""

        return float(np.hypot(self.x, self.y))

    def distance_to(self, other: Vector2D) -> float:
        """Euclidean distance between two vectors (treated as points)."""

        self._require_vector(other)
        return float(np.hypot(self.x - other.x, self.y - other.y))

    def to_polar(self) -> tuple[float, float]:
        """Return ``(magnitude, angle_radians)``."""

        return float(np.hypot(self.x, self.y)), float(np.arctan2(self.y, self.x))

    @staticmethod
    def _require_vector(other: object) -> None:
        if not isinstance(other, Vector2D):
            raise TypeError(f"expected Vector2D, got {type(other).__name__}")

    @staticmethod
    def _require_scalar(scalar: object) -> None:
        if isinstance(scalar, bool) or not isinstance(scalar, (int, float)):
            raise TypeError(f"expected a number, got {type(scalar).__name__}")
