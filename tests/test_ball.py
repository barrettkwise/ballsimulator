"""Tests for the Ball dataclass."""

from __future__ import annotations

import pytest

from ballsimulator.backend.ball import MATERIAL_DENSITIES, Ball
from ballsimulator.backend.vector import Vector2D


def make_ball(pos=(0, 0), vel=(0, 0), diameter=10, color="red", quadrant=4) -> Ball:
    return Ball(Vector2D(*pos), Vector2D(*vel), diameter, color, quadrant)


def test_post_init_derives_radius_area_mass() -> None:
    b = make_ball(diameter=10, color="red")
    assert b.radius == 5
    assert b.surface_area == pytest.approx(3.141592653589793 * 25)
    # density of red is 1.2
    assert b.mass == pytest.approx(1.2 * b.surface_area)


def test_rejects_non_vector_position() -> None:
    with pytest.raises(TypeError):
        Ball((0, 0), Vector2D(0, 0), 10, "red")  # type: ignore[arg-type]


def test_rejects_zero_diameter() -> None:
    with pytest.raises(ValueError):
        make_ball(diameter=0)


def test_rejects_unknown_color() -> None:
    with pytest.raises(ValueError):
        make_ball(color="chartreuse")


def test_step_advances_position_by_velocity_dt() -> None:
    b = make_ball(pos=(0, 0), vel=(10, -5))
    b.step(0.5)
    assert b.position == Vector2D(5, -2.5)


def test_reflect_x_flips_x_velocity() -> None:
    b = make_ball(vel=(3, 4))
    b.reflect_x()
    assert b.velocity == Vector2D(-3, 4)


def test_reflect_y_flips_y_velocity() -> None:
    b = make_ball(vel=(3, 4))
    b.reflect_y()
    assert b.velocity == Vector2D(3, -4)


def test_set_velocity_validates_type() -> None:
    b = make_ball()
    b.set_velocity(Vector2D(1, 1))
    assert b.velocity == Vector2D(1, 1)
    with pytest.raises(TypeError):
        b.set_velocity((1, 1))  # type: ignore[arg-type]


def test_random_color_picks_from_materials() -> None:
    colors = {Ball.random_color() for _ in range(50)}
    assert colors.issubset(set(MATERIAL_DENSITIES.keys()))


def test_with_random_color_uses_valid_color() -> None:
    b = Ball.with_random_color(Vector2D(0, 0), Vector2D(0, 0), 10)
    assert b.color in MATERIAL_DENSITIES
