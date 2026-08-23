from __future__ import annotations

import logging

import numpy as np

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.constants import MAX_SPEED
from ballsimulator.backend.vector import Vector2D

logger = logging.getLogger(__name__)

__all__ = ["balls_overlap", "distance_between", "resolve_wall_collision", "resolve_ball_collision"]


def _clamp_speed(ball: Ball) -> None:
    """Cap a ball's speed at ``MAX_SPEED`` to prevent numerical blow-ups."""

    speed = float(np.hypot(ball.velocity.x, ball.velocity.y))
    if speed > MAX_SPEED and speed > 0:
        scale = MAX_SPEED / speed
        ball.velocity = Vector2D(ball.velocity.x * scale, ball.velocity.y * scale)


def balls_overlap(a: Ball, b: Ball) -> bool:
    """Return ``True`` if the two balls are overlapping (strictly)."""

    dx = a.position.x - b.position.x
    dy = a.position.y - b.position.y
    return np.hypot(dx, dy) < a.radius + b.radius


def distance_between(a_pos: Vector2D, b_pos: Vector2D) -> float:
    """Euclidean distance between two points."""

    return a_pos.distance_to(b_pos)


def resolve_wall_collision(ball: Ball, half_width: float, half_height: float) -> bool:
    """
    Reflect the ball's velocity if it has crossed a wall.

    The window is treated as centered at the origin with extents
    ``[-half_width, half_width]`` x ``[-half_height, half_height]``.

    Returns True if any reflection occurred (so callers can count it).
    Mutates ``ball`` in place.
    """

    reflected = False
    px, py = ball.position.x, ball.position.y
    r = ball.radius

    if px + r >= half_width or px - r <= -half_width:
        ball.reflect_x()
        # Clamp position back inside the bounds so the ball doesn't sit past
        # the wall (which would re-trigger a reflection every frame and trap it
        # oscillating on the border).
        px = max(-half_width + r, min(half_width - r, px))
        reflected = True
        logger.debug(
            "Wall collision: ball=%s reflected on X (px=%.3f, r=%.3f, half_w=%.3f)",
            id(ball),
            px,
            r,
            half_width,
        )

    if py + r >= half_height or py - r <= -half_height:
        ball.reflect_y()
        py = max(-half_height + r, min(half_height - r, py))
        reflected = True
        logger.debug(
            "Wall collision: ball=%s reflected on Y (py=%.3f, r=%.3f, half_h=%.3f)",
            id(ball),
            py,
            r,
            half_height,
        )

    if reflected:
        ball.position = Vector2D(px, py)

    return reflected


def resolve_ball_collision(a: Ball, b: Ball) -> None:
    """Update the velocities of two balls that have collided."""

    delta = a.position - b.position
    delta_arr = np.array([delta.x, delta.y])
    dist_sq = float(delta_arr @ delta_arr)
    if dist_sq < 1e-4:
        return

    rel = a.velocity - b.velocity
    rel_arr = np.array([rel.x, rel.y])
    speed_along_normal = rel_arr @ delta_arr

    if speed_along_normal > 0:
        return

    total_mass = a.mass + b.mass
    impulse = (2 * speed_along_normal) / (total_mass * dist_sq)

    a.velocity = a.velocity - delta * (impulse * b.mass)
    b.velocity = b.velocity + delta * (impulse * a.mass)

    _clamp_speed(a)
    _clamp_speed(b)

    logger.debug(
        "Ball collision: a=%s@(%.3f,%.3f) b=%s@(%.3f,%.3f) impulse=%.6f",
        id(a),
        a.position.x,
        a.position.y,
        id(b),
        b.position.x,
        b.position.y,
        impulse,
    )
