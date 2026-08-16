"""Collision detection and resolution for balls and walls.

The original simulator computed ball-on-ball velocities using only the x
coordinate, which produced visibly wrong bounces whenever two balls struck
each other off-axis. This module implements the standard 2D elastic
collision formula using the full contact normal.
"""

from __future__ import annotations

from ballsimulator.ball import Ball
from ballsimulator.vector import Vector2D


def balls_overlap(a: Ball, b: Ball) -> bool:
    """Return True if the two balls' circles overlap.

    Overlap is strict (``<``) so that balls just touching do not count as
    colliding — this avoids sticky/repeated collisions between resting balls.
    """

    # Inline the distance check for speed; this runs every frame for every pair.
    dx = a.position.x - b.position.x
    dy = a.position.y - b.position.y
    center_dist_sq = dx * dx + dy * dy
    radii_sum = a.radius + b.radius
    return center_dist_sq < radii_sum * radii_sum


def distance_between(a_pos: Vector2D, b_pos: Vector2D) -> float:
    """Euclidean distance between two points."""

    return a_pos.distance_to(b_pos)


def resolve_wall_collision(ball: Ball, half_width: float, half_height: float) -> bool:
    """Reflect the ball's velocity if it has crossed a wall.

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
        reflected = True

    if py + r >= half_height or py - r <= -half_height:
        ball.reflect_y()
        reflected = True

    return reflected


def resolve_ball_collision(a: Ball, b: Ball) -> None:
    """Resolve an elastic collision between two balls.

    Uses the standard 2D elastic collision along the contact normal:

    .. math::

        v_1' = v_1 - \\frac{2 m_2}{m_1 + m_2}
               \\frac{\\langle v_1 - v_2,\\, x_1 - x_2 \\rangle}
                    {\\lVert x_1 - x_2 \\rVert^2} (x_1 - x_2)

    and symmetrically for :math:`v_2'`. Both balls are updated in place.

    If the balls are exactly coincident (zero normal), this is a no-op to
    avoid a divide-by-zero; the simulator will separate them next frame.
    """

    delta = a.position - b.position
    dist_sq = delta.x * delta.x + delta.y * delta.y
    if dist_sq == 0.0:
        return

    rel_velocity = a.velocity - b.velocity
    # Scalar projection of relative velocity onto the contact normal.
    speed_along_normal = rel_velocity.dot(delta)

    # Balls separating already — don't pull them back together.
    if speed_along_normal > 0:
        return

    total_mass = a.mass + b.mass
    impulse = (2 * speed_along_normal) / (total_mass * dist_sq)

    a.velocity = a.velocity - delta * (impulse * b.mass)
    b.velocity = b.velocity + delta * (impulse * a.mass)
