"""Tests for collision detection and resolution in physics.py."""

from __future__ import annotations

import pytest

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.physics import (
    balls_overlap,
    distance_between,
    resolve_ball_collision,
    resolve_wall_collision,
)
from ballsimulator.backend.vector import Vector2D


def make_ball(pos, vel, diameter=10, color="red") -> Ball:
    return Ball(Vector2D(*pos), Vector2D(*vel), diameter, color)


# --- overlap detection ---------------------------------------------------


def test_overlapping_balls_detected() -> None:
    a = make_ball((0, 0), (0, 0), diameter=20)
    b = make_ball((5, 0), (0, 0), diameter=20)  # centers 5 apart, radii sum 20
    assert balls_overlap(a, b)


def test_touching_balls_not_overlapping() -> None:
    # centers exactly radii_sum apart -> not strict overlap
    a = make_ball((0, 0), (0, 0), diameter=10)  # radius 5
    b = make_ball((10, 0), (0, 0), diameter=10)  # radius 5, centers 10 apart
    assert not balls_overlap(a, b)


def test_far_balls_not_overlapping() -> None:
    a = make_ball((0, 0), (0, 0), diameter=10)
    b = make_ball((100, 100), (0, 0), diameter=10)
    assert not balls_overlap(a, b)


def test_distance_between() -> None:
    assert distance_between(Vector2D(0, 0), Vector2D(3, 4)) == pytest.approx(5)


# --- wall collisions -----------------------------------------------------


def test_wall_collision_right_wall() -> None:
    b = make_ball((95, 0), (10, 0), diameter=10)  # radius 5, right edge at 100
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.x == -10


def test_wall_collision_left_wall() -> None:
    b = make_ball((-95, 0), (-10, 0), diameter=10)
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.x == 10


def test_wall_collision_top_wall() -> None:
    b = make_ball((0, 95), (0, 10), diameter=10)
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.y == -10


def test_wall_collision_no_reflection_when_safe() -> None:
    b = make_ball((0, 0), (10, 10), diameter=10)
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert not reflected
    assert b.velocity == Vector2D(10, 10)


# --- ball-ball collisions ------------------------------------------------


def test_head_on_equal_mass_swaps_velocities() -> None:
    """Two equal-mass balls colliding head-on should exchange velocities."""
    a = make_ball((-5, 0), (1, 0), diameter=10, color="orange")
    b = make_ball((5, 0), (-1, 0), diameter=10, color="orange")
    resolve_ball_collision(a, b)
    assert a.velocity.x == pytest.approx(-1)
    assert b.velocity.x == pytest.approx(1)


def test_separating_balls_not_affected() -> None:
    """If balls are moving apart, the resolver should be a no-op."""
    a = make_ball((-5, 0), (-1, 0), diameter=10, color="orange")  # moving left
    b = make_ball((5, 0), (1, 0), diameter=10, color="orange")  # moving right
    original_a = a.velocity
    original_b = b.velocity
    resolve_ball_collision(a, b)
    assert a.velocity == original_a
    assert b.velocity == original_b


def test_coincident_balls_no_op() -> None:
    """Zero distance must not raise (divide-by-zero guard)."""
    a = make_ball((0, 0), (1, 0), diameter=10, color="orange")
    b = make_ball((0, 0), (-1, 0), diameter=10, color="orange")
    resolve_ball_collision(a, b)  # should not raise


def test_momentum_conserved_equal_mass() -> None:
    """Total momentum is conserved in an elastic collision (equal masses)."""
    a = make_ball((-5, 0), (3, 0), diameter=10, color="orange")
    b = make_ball((5, 0), (-1, 0), diameter=10, color="orange")
    p_before = a.velocity * a.mass + b.velocity * b.mass
    resolve_ball_collision(a, b)
    p_after = a.velocity * a.mass + b.velocity * b.mass
    assert p_after.x == pytest.approx(p_before.x)
    assert p_after.y == pytest.approx(p_before.y)


def test_momentum_conserved_unequal_mass() -> None:
    """Total momentum is conserved for unequal masses too."""
    a = make_ball((-5, 0), (3, 1), diameter=20, color="red")  # heavier
    b = make_ball((5, 0), (-2, 0), diameter=10, color="orange")  # lighter
    p_before = a.velocity * a.mass + b.velocity * b.mass
    resolve_ball_collision(a, b)
    p_after = a.velocity * a.mass + b.velocity * b.mass
    # Compare components (magnitude is a vector, so split)
    assert p_after.x == pytest.approx(p_before.x, rel=1e-9)
    assert p_after.y == pytest.approx(p_before.y, rel=1e-9)


def test_off_axis_collision_changes_both_components() -> None:
    """A collision off the x-axis should affect y velocity too.

    This is the regression test for the original bug where the physics
    only used the x coordinate, producing wrong off-axis bounces.
    """
    a = make_ball((-3, -3), (1, 1), diameter=10, color="orange")
    b = make_ball((3, 3), (-1, -1), diameter=10, color="orange")
    resolve_ball_collision(a, b)
    # Both x and y should have changed for a diagonal collision.
    assert a.velocity.x != pytest.approx(1)
    assert a.velocity.y != pytest.approx(1)
