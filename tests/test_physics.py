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


def test_wall_collision_clamps_position_back_inside() -> None:
    """A ball that has tunneled past the wall must be clamped back inside,
    otherwise it sits past the boundary and re-reflects every frame (stuck)."""
    b = make_ball((98, 0), (10, 0), diameter=10)  # radius 5, center at 98 -> edge at 103
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.x == -10
    # Center clamped so the edge sits exactly on the wall (100 - radius 5 = 95).
    assert b.position.x == pytest.approx(95)
    assert b.position.y == pytest.approx(0)


def test_wall_collision_clamps_left_wall() -> None:
    b = make_ball((-98, 0), (-10, 0), diameter=10)  # edge at -103
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.x == 10
    assert b.position.x == pytest.approx(-95)


def test_wall_collision_clamps_top_wall() -> None:
    b = make_ball((0, 98), (0, 10), diameter=10)  # edge at 103
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.y == -10
    assert b.position.y == pytest.approx(95)


def test_wall_collision_clamps_corner() -> None:
    """Both axes reflected and clamped when the ball escapes a corner."""
    b = make_ball((98, 98), (10, 10), diameter=10)
    reflected = resolve_wall_collision(b, half_width=100, half_height=100)
    assert reflected
    assert b.velocity.x == -10
    assert b.velocity.y == -10
    assert b.position.x == pytest.approx(95)
    assert b.position.y == pytest.approx(95)


def test_ball_does_not_oscillate_on_border() -> None:
    """Regression: a ball past the wall must not flip-flop velocity every frame.
    Before the position clamp, the ball stayed past the wall and got re-reflected
    each step, trapping it on the border with near-zero net displacement."""
    b = make_ball((99, 0), (10, 0), diameter=10)  # deep past right wall
    half = 100
    for _ in range(20):
        resolve_wall_collision(b, half_width=half, half_height=half)
        # Move by the (reflected) velocity for one step.
        b.step(1.0)
    # Ball must be well inside the bounds, not stuck at the wall.
    assert b.position.x < half - 1, f"ball stuck near wall at x={b.position.x}"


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


# --- elastic collision behavior ----------------------------------------


def test_head_on_collision_is_elastic() -> None:
    """Equal-mass head-on collision should exchange velocities (elastic)."""
    a = make_ball((-5, 0), (1, 0), diameter=10, color="orange")
    b = make_ball((5, 0), (-1, 0), diameter=10, color="orange")
    resolve_ball_collision(a, b)
    assert a.velocity.x == pytest.approx(-1)
    assert b.velocity.x == pytest.approx(1)


def test_wall_bounce_reverses_velocity() -> None:
    """A wall bounce should fully reverse the velocity (elastic)."""
    b = make_ball((98, 0), (10, 0), diameter=10)
    resolve_wall_collision(b, half_width=100, half_height=100)
    assert b.velocity.x == pytest.approx(-10.0)
