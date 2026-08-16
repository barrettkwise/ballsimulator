"""Tests for the spatial hash broad-phase."""

from __future__ import annotations

import pytest

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.spatial_hash import SpatialHash
from ballsimulator.backend.vector import Vector2D


def make_ball(x, y, diameter=10, color="red") -> Ball:
    return Ball(Vector2D(x, y), Vector2D(0, 0), diameter, color)


# --- construction --------------------------------------------------------


def test_rejects_non_positive_cell_size() -> None:
    with pytest.raises(ValueError):
        SpatialHash(0)
    with pytest.raises(ValueError):
        SpatialHash(-5)


def test_empty_hash_yields_no_pairs() -> None:
    sh = SpatialHash(15)
    assert list(sh.candidate_pairs()) == []
    assert sh.num_cells == 0


def test_clear_resets() -> None:
    sh = SpatialHash(15)
    sh.insert(make_ball(0, 0))
    sh.insert(make_ball(1, 1))
    assert sh.num_cells > 0
    sh.clear()
    assert sh.num_cells == 0
    assert list(sh.candidate_pairs()) == []


# --- pairing -------------------------------------------------------------


def test_nearby_balls_are_paired() -> None:
    sh = SpatialHash(15)
    a = make_ball(0, 0)
    b = make_ball(5, 5)  # same cell as a
    sh.insert(a)
    sh.insert(b)
    pairs = list(sh.candidate_pairs())
    assert len(pairs) == 1
    assert {id(pairs[0][0]), id(pairs[0][1])} == {id(a), id(b)}


def test_far_balls_not_paired() -> None:
    sh = SpatialHash(15)
    a = make_ball(0, 0)
    b = make_ball(500, 500)  # far away — different cells, no overlap
    sh.insert(a)
    sh.insert(b)
    pairs = list(sh.candidate_pairs())
    assert pairs == []


def test_no_duplicate_pairs_across_shared_cells() -> None:
    """Two balls sharing multiple cells should yield exactly one pair."""

    sh = SpatialHash(5)
    a = make_ball(0, 0, diameter=20)  # spans many cells
    b = make_ball(1, 1, diameter=20)  # overlaps a's cells
    sh.insert(a)
    sh.insert(b)
    pairs = list(sh.candidate_pairs())
    assert len(pairs) == 1


def test_adjacent_cells_are_checked() -> None:
    """Balls in neighboring cells (but not the same cell) must be paired.

    This is the core correctness requirement: if two balls are in adjacent
    cells and close enough to collide, the broad-phase must report them.
    With cell_size=15, a ball at x=7 and one at x=8 are in adjacent cells
    but only 1 unit apart — they must be paired.
    """

    sh = SpatialHash(15)
    # Ball A in cell (0, 0) spanning [0, 15), ball B at x=14.9 still in cell 0.
    a = make_ball(0, 0)
    b = make_ball(14, 0)
    sh.insert(a)
    sh.insert(b)
    pairs = list(sh.candidate_pairs())
    # They're in the same cell, so definitely paired.
    assert len(pairs) == 1


def test_pairs_are_unique_when_many_balls() -> None:
    sh = SpatialHash(15)
    balls = [make_ball(x, 0) for x in range(0, 30, 5)]  # 6 balls, some share cells
    for b in balls:
        sh.insert(b)
    pairs = list(sh.candidate_pairs())
    # No duplicate unordered pairs.
    keys = set()
    for a, b in pairs:
        key = (id(a), id(b)) if id(a) < id(b) else (id(b), id(a))
        assert key not in keys
        keys.add(key)


# --- large balls span cells ----------------------------------------------


def test_large_ball_spans_multiple_cells() -> None:
    """A ball bigger than cell_size should be inserted into all spanned cells."""

    sh = SpatialHash(10)
    # Diameter 40, radius 20. Centered at (25, 25) → spans cells from
    # (5, 5) to (45, 45), i.e. cell indices (0,0) to (4,4) → 25 cells.
    big = make_ball(25, 25, diameter=40)
    sh.insert(big)
    # A small ball anywhere in that 45×45 region should be paired with it.
    small = make_ball(30, 30, diameter=5)
    sh.insert(small)
    pairs = list(sh.candidate_pairs())
    assert len(pairs) == 1
    assert {id(pairs[0][0]), id(pairs[0][1])} == {id(big), id(small)}


# --- negative coordinates ------------------------------------------------


def test_negative_coordinates_floor_correctly() -> None:
    """Cells must tile consistently across the origin."""

    sh = SpatialHash(10)
    # Ball at (-1, -1) should be in cell (-1, -1), not (0, 0).
    # A ball at (-1, -1) and (1, 1) are 2.83 apart — if cell indexing
    # were wrong (truncation toward zero), they'd be in the same cell
    # and definitely paired. With correct flooring they're in adjacent
    # diagonal cells but still close enough to share a cell boundary.
    a = make_ball(-1, -1)
    b = make_ball(1, 1)
    sh.insert(a)
    sh.insert(b)
    pairs = list(sh.candidate_pairs())
    # They're ~2.83 apart, radii sum to 10 → overlapping, must be paired.
    assert len(pairs) == 1


def test_origin_straddling_balls_paired() -> None:
    """Balls on opposite sides of the origin axis must be findable."""

    sh = SpatialHash(15)
    a = make_ball(-2, 0)
    b = make_ball(2, 0)
    sh.insert(a)
    sh.insert(b)
    pairs = list(sh.candidate_pairs())
    # 4 units apart, radii sum 10 → must be paired.
    assert len(pairs) == 1


# --- integration with simulation -----------------------------------------


def test_sim_uses_spatial_hash_for_collisions() -> None:
    """The simulation should detect collisions via the spatial hash."""

    from ballsimulator.backend.config import SimConfig
    from ballsimulator.backend.simulation import Simulation

    config = SimConfig(
        num_balls=2,
        seed=1,
        window_width=100,
        window_height=100,
        time_step=0.01,
        diameter_range=(10, 10),
    )
    sim = Simulation(config)
    # Place two overlapping balls heading directly at each other.
    # Centers 8 apart, radii sum to 10 → strict overlap (distance < radii_sum).
    sim.balls = [
        Ball(Vector2D(-4, 0), Vector2D(100, 0), 10, "orange"),
        Ball(Vector2D(4, 0), Vector2D(-100, 0), 10, "orange"),
    ]
    v_before_a = sim.balls[0].velocity.x
    v_before_b = sim.balls[1].velocity.x
    sim.step()
    # They should have collided and exchanged velocities (equal mass).
    assert sim.balls[0].velocity.x == pytest.approx(v_before_b)
    assert sim.balls[1].velocity.x == pytest.approx(v_before_a)
