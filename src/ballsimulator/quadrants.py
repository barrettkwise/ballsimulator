"""Spatial bookkeeping: assign balls to window quadrants.

Quadrants let the simulator skip balls that obviously can't be colliding,
which keeps the per-frame cost manageable for large ball counts.

Quadrant index convention (origin at window center)::

        y+
        |
     1  |  0
   -----+----- x+
     2  |  3
        |

Quadrant 4 is a sentinel for balls sitting close to an axis — those are
checked against all quadrants because they may straddle a boundary.
"""

from __future__ import annotations

from ballsimulator.ball import Ball

# Balls within this many units of an axis are flagged as "on the axis".
AXIS_TOLERANCE = 10.0

NUM_QUADRANTS = 5  # 0-3 spatial, 4 = on-axis


def quadrant_for(position_x: float, position_y: float) -> int:
    """Return the quadrant index for a position."""
    if abs(position_x) <= AXIS_TOLERANCE or abs(position_y) <= AXIS_TOLERANCE:
        return 4
    if position_x > 0:
        return 0 if position_y > 0 else 3
    return 1 if position_y > 0 else 2


def build_quadrant_index(balls: list[Ball]) -> dict[int, list[Ball]]:
    """Group balls into a ``{quadrant: [balls]}`` dict.

    Each ball is placed in exactly one list, keyed by its current quadrant.
    Mutates each ball's ``quadrant`` attribute to match.
    """
    index: dict[int, list[Ball]] = {i: [] for i in range(NUM_QUADRANTS)}
    for ball in balls:
        q = quadrant_for(ball.position.x, ball.position.y)
        ball.quadrant = q
        index[q].append(ball)
    return index


def candidate_pairs(index: dict[int, list[Ball]]) -> list[tuple[Ball, Ball]]:
    """Yield unordered ball pairs worth checking for collisions.

    A ball is checked against:
    - every other ball in its own quadrant, and
    - every ball in the on-axis bucket (quadrant 4).

    Pairs are deduplicated: if (a, b) is yielded, (b, a) is not.
    """
    pairs: list[tuple[Ball, Ball]] = []
    seen: set[tuple[int, int]] = set()

    on_axis = index[4]

    for q in range(4):
        bucket = index[q]
        n = len(bucket)
        # within-quadrant pairs
        for i in range(n):
            for j in range(i + 1, n):
                _add_pair(pairs, seen, bucket[i], bucket[j])
        # cross with on-axis
        for ball in bucket:
            for other in on_axis:
                if ball is other:
                    continue
                _add_pair(pairs, seen, ball, other)

    # on-axis vs on-axis
    n = len(on_axis)
    for i in range(n):
        for j in range(i + 1, n):
            _add_pair(pairs, seen, on_axis[i], on_axis[j])

    return pairs


def _add_pair(out: list[tuple[Ball, Ball]], seen: set[tuple[int, int]], a: Ball, b: Ball) -> None:
    key = (id(a), id(b)) if id(a) < id(b) else (id(b), id(a))
    if key in seen:
        return
    seen.add(key)
    out.append((a, b))
