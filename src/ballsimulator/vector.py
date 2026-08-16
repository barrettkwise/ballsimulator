from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import numpy as np

# numpy scalar types that count as "real numbers" for validation. This covers
# both the default float64 and any precision a caller configures via
# :meth:`Vector2D.set_dtype`, plus the common integer numpy scalars.
_NUMPY_REAL_TYPES: tuple[type, ...] = (
    np.int8,
    np.int16,
    np.int32,
    np.int64,
    np.uint8,
    np.uint16,
    np.uint32,
    np.uint64,
    np.float16,
    np.float32,
    np.float64,
)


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

    Note
    -----
    This class is immutable. All operations return new instances.

    The numeric precision of ``x`` and ``y`` is configurable via the
    class-level :attr:`dtype`. Any real number (Python ``int``/``float`` or a
    numpy scalar) passed at construction is coerced to that dtype; ``bool`` is
    always rejected (it is not a genuine numeric component). Change the
    precision for all subsequently constructed vectors with
    :meth:`set_dtype`, e.g. ``Vector2D.set_dtype(np.float32)``.
    """

    # Configurable precision for x/y. Defaults to float64; callers may switch
    # to float32 (smaller, faster, less precise) or any numpy float dtype.
    # This is a class variable, NOT a field, so it does not appear in the
    # constructor signature.
    dtype: ClassVar[np.dtype] = np.dtype(np.float64)

    x: np.float64
    y: np.float64

    @classmethod
    def set_dtype(cls, dtype: type | np.dtype | str) -> None:
        """Configure the numeric precision used for ``x`` and ``y``.

        Affects all vectors constructed afterwards. Existing instances keep
        their already-stored precision. Accepts anything :func:`numpy.dtype`
        understands, e.g. ``np.float32``, ``"float32"``, or ``np.float64``.

        Only floating-point dtypes are allowed; integer precision would
        silently truncate velocities and positions during simulation.
        """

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
        """Coerce ``value`` to the configured dtype, rejecting bool/non-numbers."""

        # bool is a subclass of int but is not a genuine numeric component.
        if isinstance(value, bool):
            raise TypeError(f"{name} must be a number, got {type(value).__name__}")
        # Accept Python int/float and any real numpy scalar.
        if isinstance(value, (int, float, *_NUMPY_REAL_TYPES)):
            return cls.dtype.type(value)
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")

    def __str__(self) -> str:
        return f"({self.x}i, {self.y}j)"

    def __repr__(self) -> str:
        return f"Vector2D({self.x!r}, {self.y!r})"

    def dot(self, other: Vector2D) -> np.floating:
        """Dot product of this vector with another."""

        self._require_vector(other)
        a = np.array([self.x, self.y])
        b = np.array([other.x, other.y])

        return a @ b

    # `a @ b` is an alias for `a.dot(b)`.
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
        """Magnitude of the vector."""

        return np.hypot(self.x, self.y)

    def distance_to(self, other: Vector2D) -> np.floating:
        """Euclidean distance between this vector and another."""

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
        if not isinstance(scalar, (int, float, *_NUMPY_REAL_TYPES)):
            raise TypeError(f"expected a number, got {type(scalar).__name__}")
