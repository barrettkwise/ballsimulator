"""Tests for the simulation: generation, stepping, quadrants."""

from __future__ import annotations

import pytest

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.simulation import Simulation
from ballsimulator.backend.vector import Vector2D


def make_sim(num_balls=10, seed=42, **kw) -> Simulation:
    config = SimConfig(num_balls=num_balls, seed=seed, **kw)
    return Simulation(config)


def test_generate_balls_creates_requested_count() -> None:
    sim = make_sim(num_balls=25)
    assert sim.balls == []
    sim.generate_balls()
    assert len(sim.balls) == 25


def test_generated_balls_do_not_overlap() -> None:
    sim = make_sim(num_balls=30, seed=1)
    sim.generate_balls()
    for i, a in enumerate(sim.balls):
        for b in sim.balls[i + 1 :]:
            dx = a.position.x - b.position.x
            dy = a.position.y - b.position.y
            min_dist = a.radius + b.radius
            assert dx * dx + dy * dy >= min_dist * min_dist


def test_generate_balls_is_deterministic_with_seed() -> None:
    s1 = make_sim(num_balls=20, seed=99)
    s2 = make_sim(num_balls=20, seed=99)
    s1.generate_balls()
    s2.generate_balls()
    assert [b.position for b in s1.balls] == [b.position for b in s2.balls]
    assert [b.color for b in s1.balls] == [b.color for b in s2.balls]


def test_step_advances_time_and_step_count() -> None:
    sim = make_sim(num_balls=5, seed=7, time_step=0.1)
    sim.generate_balls()
    stats = sim.step()
    assert stats.step == 1
    assert sim.time == pytest.approx(0.1)
    assert stats.ball_count == 5


def test_step_moves_balls() -> None:
    sim = make_sim(num_balls=1, seed=1, time_step=1.0)
    sim.generate_balls()
    ball = sim.balls[0]
    start_pos = Vector2D(ball.position.x, ball.position.y)
    sim.step()
    # Ball should have moved (unless it immediately hit a wall and reflected,
    # but even then it won't be exactly at the start position after dt=1).
    assert ball.position != start_pos


def test_step_with_no_balls_is_safe() -> None:
    sim = make_sim(num_balls=0, seed=1)
    sim.generate_balls()
    assert sim.balls == []
    stats = sim.step()
    assert stats.ball_count == 0


def test_is_finished_respects_length() -> None:
    config = SimConfig(num_balls=1, seed=1, length=5.0)
    sim = Simulation(config)
    # is_finished() tracks simulated time (sim.time), not wall-clock.
    assert not sim.is_finished()
    sim.time = 4.9
    assert not sim.is_finished()
    sim.time = 5.0
    assert sim.is_finished()
    sim.time = 10.0
    assert sim.is_finished()


def test_is_finished_false_when_no_length() -> None:
    config = SimConfig(num_balls=1, seed=1, length=None)
    sim = Simulation(config)
    sim.time = 1000.0
    assert not sim.is_finished()


def test_balls_stay_within_bounds_after_many_steps() -> None:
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


# --- broad-phase toggle -------------------------------------------------


def test_default_broad_phase_is_spatial_hash() -> None:
    sim = make_sim(num_balls=1, seed=1)
    assert sim.broad_phase == "spatial_hash"


def test_broad_phase_from_config_quadrants() -> None:
    config = SimConfig(num_balls=1, seed=1, broad_phase="quadrants")
    sim = Simulation(config)
    assert sim.broad_phase == "quadrants"


def test_set_broad_phase_switches_strategy() -> None:
    sim = make_sim(num_balls=1, seed=1)
    assert sim.broad_phase == "spatial_hash"
    sim.set_broad_phase("quadrants")
    assert sim.broad_phase == "quadrants"
    # Config stays in sync with the runtime choice.
    assert sim.config.broad_phase == "quadrants"
    sim.set_broad_phase("spatial_hash")
    assert sim.broad_phase == "spatial_hash"
    assert sim.config.broad_phase == "spatial_hash"


def test_set_broad_phase_rejects_invalid_value() -> None:
    sim = make_sim(num_balls=1, seed=1)
    with pytest.raises(ValueError):
        sim.set_broad_phase("grid")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        sim.set_broad_phase("")  # type: ignore[arg-type]


def test_step_runs_under_quadrants_broad_phase() -> None:
    """Stepping with the quadrants broad-phase should not raise."""
    sim = make_sim(num_balls=5, seed=2, time_step=0.1, broad_phase="quadrants")
    sim.generate_balls()
    stats = sim.step()
    assert stats.ball_count == 5
    assert stats.step == 1


def test_collision_detected_under_both_broad_phases():
    """An overlapping pair should collide the same way under either strategy."""

    def make_overlapping_sim(broad_phase) -> Simulation:
        config = SimConfig(
            num_balls=2,
            seed=1,
            window_width=100,
            window_height=100,
            time_step=0.01,
            diameter_range=(10, 10),
            broad_phase=broad_phase,
        )
        sim = Simulation(config)
        sim.balls = [
            Ball(Vector2D(-4, 0), Vector2D(100, 0), 10, "orange"),
            Ball(Vector2D(4, 0), Vector2D(-100, 0), 10, "orange"),
        ]
        return sim

    # Spatial hash
    sim_sh = make_overlapping_sim("spatial_hash")
    v_a_before = sim_sh.balls[0].velocity.x
    v_b_before = sim_sh.balls[1].velocity.x
    sim_sh.step()
    # Equal mass → velocities exchanged after a head-on elastic collision.
    assert sim_sh.balls[0].velocity.x == pytest.approx(v_b_before)
    assert sim_sh.balls[1].velocity.x == pytest.approx(v_a_before)

    # Quadrants — same setup, same expected outcome.
    sim_q = make_overlapping_sim("quadrants")
    sim_q.step()
    assert sim_q.balls[0].velocity.x == pytest.approx(v_b_before)
    assert sim_q.balls[1].velocity.x == pytest.approx(v_a_before)


def test_broad_phase_toggle_mid_run_is_safe() -> None:
    """Switching the strategy between steps should not corrupt state."""
    sim = make_sim(num_balls=6, seed=4, time_step=1 / 60)
    sim.generate_balls()
    sim.step()
    sim.set_broad_phase("quadrants")
    sim.step()
    sim.set_broad_phase("spatial_hash")
    sim.step()
    # All balls still in bounds after toggling.
    for b in sim.balls:
        assert -sim.half_width - 1 <= b.position.x <= sim.half_width + 1
        assert -sim.half_height - 1 <= b.position.y <= sim.half_height + 1


# --- wall collisions ----------------------------------------------------


def test_wall_bounce_is_elastic() -> None:
    """A wall bounce should fully reverse the velocity (elastic)."""
    sim = make_sim(num_balls=0, seed=1, time_step=0.0, window_width=200, window_height=200)
    ball = Ball(Vector2D(95, 0), Vector2D(100, 0), 10, "orange")
    sim.balls = [ball]
    sim.step()
    assert float(ball.velocity.x) == pytest.approx(-100.0)
