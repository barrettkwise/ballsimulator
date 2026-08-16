"""Tests for quadrant assignment and candidate-pair generation."""

from __future__ import annotations

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.quadrants import build_quadrant_index, candidate_pairs, quadrant_for
from ballsimulator.backend.vector import Vector2D


def make_ball(x, y) -> Ball:
    return Ball(Vector2D(x, y), Vector2D(0, 0), 10, "red")


def test_quadrant_for_each_region() -> None:
    assert quadrant_for(100, 100) == 0
    assert quadrant_for(-100, 100) == 1
    assert quadrant_for(-100, -100) == 2
    assert quadrant_for(100, -100) == 3


def test_quadrant_for_on_axis() -> None:
    assert quadrant_for(0, 100) == 4
    assert quadrant_for(100, 0) == 4
    assert quadrant_for(5, 100) == 4  # within tolerance
    assert quadrant_for(100, -9) == 4  # within tolerance


def test_build_quadrant_index_assigns_each_ball_once() -> None:
    balls = [
        make_ball(100, 100),  # 0
        make_ball(-100, 100),  # 1
        make_ball(0, 0),  # 4
        make_ball(100, -100),  # 3
    ]
    index = build_quadrant_index(balls)
    total = sum(len(v) for v in index.values())
    assert total == len(balls)
    assert index[0] == [balls[0]]
    assert index[1] == [balls[1]]
    assert index[3] == [balls[3]]
    assert index[4] == [balls[2]]


def test_candidate_pairs_no_duplicates() -> None:
    balls = [make_ball(x, 0) for x in range(6)]  # all on-axis (quadrant 4)
    index = build_quadrant_index(balls)
    pairs = candidate_pairs(index)
    # n=6 on-axis -> C(6,2) = 15 unique pairs
    assert len(pairs) == 15
    # No duplicate pairs (in either order).
    keys = set()
    for a, b in pairs:
        key = (id(a), id(b)) if id(a) < id(b) else (id(b), id(a))
        assert key not in keys
        keys.add(key)


def test_candidate_pairs_within_quadrant_only() -> None:
    """Two balls in the same quadrant should be paired; far quadrants should not."""
    balls = [make_ball(100, 100), make_ball(110, 100), make_ball(-100, -100)]
    index = build_quadrant_index(balls)
    pairs = candidate_pairs(index)
    # balls[0] and balls[1] are both in quadrant 0 -> one pair.
    # balls[2] is alone in quadrant 2 -> no pairs.
    assert len(pairs) == 1
    a, b = pairs[0]
    # Ball is mutable/unhashable, so compare by identity rather than building a set.
    assert {id(a), id(b)} == {id(balls[0]), id(balls[1])}
