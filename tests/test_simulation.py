"""Tests for the simulation: generation, stepping, quadrants."""

from __future__ import annotations

import pytest

from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.simulation import Simulation


def make_sim(num_balls=10, seed=42, **kw) -> Simulation:
    config = SimConfig(num_balls=num_balls, seed=seed, **kw)
    return Simulation(config)


def test_generate_balls_creates_requested_count():
    sim = make_sim(num_balls=25)
    assert sim.balls == []
    sim.generate_balls()
    assert len(sim.balls) == 25


def test_generated_balls_do_not_overlap():
    sim = make_sim(num_balls=30, seed=1)
    sim.generate_balls()
    for i, a in enumerate(sim.balls):
        for b in sim.balls[i + 1 :]:
            dx = a.position.x - b.position.x
            dy = a.position.y - b.position.y
            min_dist = a.radius + b.radius
            assert dx * dx + dy * dy >= min_dist * min_dist


def test_generate_balls_is_deterministic_with_seed():
    s1 = make_sim(num_balls=20, seed=99)
    s2 = make_sim(num_balls=20, seed=99)
    s1.generate_balls()
    s2.generate_balls()
    assert [b.position for b in s1.balls] == [b.position for b in s2.balls]
    assert [b.color for b in s1.balls] == [b.color for b in s2.balls]


def test_step_advances_time_and_step_count():
    sim = make_sim(num_balls=5, seed=7, time_step=0.1)
    sim.generate_balls()
    stats = sim.step()
    assert stats.step == 1
    assert sim.time == pytest.approx(0.1)
    assert stats.ball_count == 5


def test_step_moves_balls():
    sim = make_sim(num_balls=1, seed=1, time_step=1.0)
    sim.generate_balls()
    ball = sim.balls[0]
    start_pos = ball.position
    sim.step()
    # Ball should have moved (unless it immediately hit a wall and reflected,
    # but even then it won't be exactly at the start position after dt=1).
    assert ball.position != start_pos


def test_step_with_no_balls_is_safe():
    sim = make_sim(num_balls=0, seed=1)
    sim.generate_balls()
    assert sim.balls == []
    stats = sim.step()
    assert stats.ball_count == 0


def test_is_finished_respects_length():
    config = SimConfig(num_balls=1, seed=1, length=5.0)
    sim = Simulation(config)
    assert not sim.is_finished(0.0)
    assert not sim.is_finished(4.9)
    assert sim.is_finished(5.0)
    assert sim.is_finished(10.0)


def test_is_finished_false_when_no_length():
    config = SimConfig(num_balls=1, seed=1, length=None)
    sim = Simulation(config)
    assert not sim.is_finished(1000.0)


def test_balls_stay_within_bounds_after_many_steps():
    """No ball should tunnel through a wall over a long run."""
    sim = make_sim(num_balls=15, seed=3, time_step=1 / 60)
    sim.generate_balls()
    half_w = sim.half_width
    half_h = sim.half_height
    for _ in range(600):  # 10 simulated seconds at 60fps
        sim.step()
    for b in sim.balls:
        assert -half_w - 1 <= b.position.x <= half_w + 1, f"ball at x={b.position.x} escaped bounds"
        assert -half_h - 1 <= b.position.y <= half_h + 1, f"ball at y={b.position.y} escaped bounds"
