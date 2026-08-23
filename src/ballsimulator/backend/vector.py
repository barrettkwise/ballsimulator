from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import numpy as np

from ballsimulator.backend.constants import NUMPY_REAL_TYPES

__all__ = ["Vector2D"]


@dataclass(slots=True)
class Vector2D:
    """
    A two dimensional vector with Cartesian coordinates.

    Attributes
    ----------
    x
        The x component of the vector.
    y
        The y component of the vector.
    """

    dtype: ClassVar[np.dtype] = np.dtype(np.float64)

    x: np.floating
    y: np.floating

    @classmethod
    def set_dtype(cls, dtype: type | np.dtype | str) -> None:
        """Set the underlying numpy dtype for new vectors."""

        new_dtype = np.dtype(dtype)
        if new_dtype.kind != "f":
            raise ValueError(
                f"dtype must be a floating-point type, got {new_dtype!r} (kind {new_dtype.kind!r})"
            )

        cls.dtype = new_dtype

    def __post_init__(self) -> None:
        self.x = self._coerce(self.x, "x")
        self.y = self._coerce(self.y, "y")

    @classmethod
    def _coerce(cls, value: object, name: str) -> np.floating:
        if isinstance(value, bool):
            raise TypeError(f"{name} must be a number, got {type(value).__name__}")

        if isinstance(value, (int, float, *NUMPY_REAL_TYPES)):
            return cls.dtype.type(value)

        raise TypeError(f"{name} must be a number, got {type(value).__name__}")

    def __str__(self) -> str:
        return f"({self.x}i, {self.y}j)"

    def __repr__(self) -> str:
        return f"Vector2D({self.x!r}, {self.y!r})"

    def dot(self, other: Vector2D) -> np.floating:
        """Compute the dot product of this vector with another."""

        self._require_vector(other)
        a = np.array([self.x, self.y])
        b = np.array([other.x, other.y])

        return a @ b

    __matmul__ = dot

    def __add__(self, other: Vector2D) -> Vector2D:
        self._require_vector(other)
        return Vector2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vector2D) -> Vector2D:
        self._require_vector(other)
        return Vector2D(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float | np.floating) -> Vector2D:
        self._require_scalar(scalar)
        return Vector2D(self.x * scalar, self.y * scalar)

    __rmul__ = __mul__

    def __neg__(self) -> Vector2D:
        return Vector2D(-self.x, -self.y)

    def __truediv__(self, scalar: float | np.floating) -> Vector2D:
        self._require_scalar(scalar)
        if scalar == 0:
            raise ZeroDivisionError("cannot divide vector by zero")

        return Vector2D(self.x / scalar, self.y / scalar)

    def __abs__(self) -> np.floating:
        """Compute the Euclidean length of the vector."""

        return np.hypot(self.x, self.y)

    def update(self, x: float, y: float) -> None:
        """Set both components in place (avoids allocating a new Vector2D)."""

        self.x = self.dtype.type(x)
        self.y = self.dtype.type(y)

    def add_inplace(self, dx: float, dy: float) -> None:
        """Add ``(dx, dy)`` to this vector in place."""

        self.x = self.dtype.type(self.x + dx)
        self.y = self.dtype.type(self.y + dy)

    def scale_inplace(self, scalar: float) -> None:
        """Multiply both components by ``scalar`` in place."""

        self.x = self.dtype.type(self.x * scalar)
        self.y = self.dtype.type(self.y * scalar)

    def distance_to(self, other: Vector2D) -> np.floating:
        """Compute the Euclidean distance to another vector."""

        self._require_vector(other)
        return np.hypot(self.x - other.x, self.y - other.y)

    def to_polar(self) -> tuple[np.floating, np.floating]:
        """Return ``(magnitude, angle_radians)``."""

        return np.hypot(self.x, self.y), np.arctan2(self.y, self.x)

    @staticmethod
    def _require_vector(other: object) -> None:
        if not isinstance(other, Vector2D):
            raise TypeError(f"expected Vector2D, got {type(other).__name__}")

    @staticmethod
    def _require_scalar(scalar: object) -> None:
        if isinstance(scalar, bool):
            raise TypeError(f"expected a number, got {type(scalar).__name__}")

        if not isinstance(scalar, (int, float, *NUMPY_REAL_TYPES)):
            raise TypeError(f"expected a number, got {type(scalar).__name__}")
