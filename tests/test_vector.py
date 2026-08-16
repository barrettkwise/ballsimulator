"""Tests for the Vector2D type."""

from __future__ import annotations

import math

import pytest

from ballsimulator.vector import Vector2D


def test_construction_stores_components():
    v = Vector2D(3, 4)
    assert v.x == 3
    assert v.y == 4


def test_rejects_non_numeric():
    with pytest.raises(TypeError):
        Vector2D("a", 2)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        Vector2D(1, None)  # type: ignore[arg-type]


def test_rejects_bool():
    # bool is a subclass of int but shouldn't be accepted as a vector component.
    with pytest.raises(TypeError):
        Vector2D(True, 0)  # type: ignore[arg-type]


@pytest.mark.parametrize("x,y,expected", [(3, 4, 5), (-3, -4, 5), (0, 0, 0), (1, 0, 1)])
def test_magnitude(x, y, expected):
    assert abs(Vector2D(x, y)) == pytest.approx(expected)


def test_addition():
    assert Vector2D(1, 2) + Vector2D(3, 4) == Vector2D(4, 6)


def test_subtraction():
    assert Vector2D(5, 7) - Vector2D(2, 3) == Vector2D(3, 4)


def test_scalar_multiplication():
    assert Vector2D(1, 2) * 3 == Vector2D(3, 6)
    assert 3 * Vector2D(1, 2) == Vector2D(3, 6)


def test_scalar_division():
    assert Vector2D(4, 6) / 2 == Vector2D(2, 3)


def test_division_by_zero_raises():
    with pytest.raises(ZeroDivisionError):
        Vector2D(1, 1) / 0


def test_negation():
    assert -Vector2D(1, -2) == Vector2D(-1, 2)


def test_dot_product():
    assert Vector2D(1, 2).dot(Vector2D(3, 4)) == 11
    # @ operator is an alias for dot.
    assert Vector2D(1, 2) @ Vector2D(3, 4) == 11


def test_dot_rejects_non_vector():
    with pytest.raises(TypeError):
        Vector2D(1, 1).dot(5)  # type: ignore[arg-type]


def test_distance_to():
    assert Vector2D(0, 0).distance_to(Vector2D(3, 4)) == pytest.approx(5)


def test_to_polar():
    mag, angle = Vector2D(1, 0).to_polar()
    assert mag == pytest.approx(1)
    assert angle == pytest.approx(0)
    mag, angle = Vector2D(0, 1).to_polar()
    assert mag == pytest.approx(1)
    assert angle == pytest.approx(math.pi / 2)


def test_addition_rejects_non_vector():
    with pytest.raises(TypeError):
        Vector2D(1, 1) + 5  # type: ignore[operator]


def test_scalar_mul_rejects_non_number():
    with pytest.raises(TypeError):
        Vector2D(1, 1) * "two"  # type: ignore[operator]
