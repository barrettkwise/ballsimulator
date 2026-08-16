"""Tests for the centralized logging configuration and that key code paths
actually emit log records at sensible levels."""

from __future__ import annotations

import io
import logging

import pytest

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.logging import get_logger, setup_logging
from ballsimulator.backend.simulation import Simulation
from ballsimulator.backend.storage import save_balls
from ballsimulator.backend.vector import Vector2D


@pytest.fixture(autouse=True)
def _reset_ballsim_logger():
    """Snapshot/restore the package logger so tests don't leak handlers/levels."""
    pkg = logging.getLogger("ballsimulator")
    saved_level = pkg.level
    saved_handlers = list(pkg.handlers)
    saved_propagate = pkg.propagate
    yield
    pkg.setLevel(saved_level)
    pkg.handlers = saved_handlers
    pkg.propagate = saved_propagate


def test_setup_logging_returns_package_logger() -> None:
    lg = setup_logging("DEBUG")
    assert lg.name == "ballsimulator"
    assert lg.level == logging.DEBUG


def test_setup_logging_attaches_one_handler() -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    pkg = logging.getLogger("ballsimulator")
    owned = [h for h in pkg.handlers if getattr(h, "_ballsimulator_owned", False)]
    assert len(owned) == 1
    assert isinstance(owned[0], logging.StreamHandler)


def test_setup_logging_replaces_existing_handlers() -> None:
    """Calling setup_logging twice must not stack duplicate handlers."""
    setup_logging("INFO", stream=io.StringIO())
    setup_logging("DEBUG", stream=io.StringIO())
    pkg = logging.getLogger("ballsimulator")
    owned = [h for h in pkg.handlers if getattr(h, "_ballsimulator_owned", False)]
    assert len(owned) == 1


def test_setup_logging_does_not_propagate() -> None:
    setup_logging("INFO", stream=io.StringIO())
    assert logging.getLogger("ballsimulator").propagate is False


def test_setup_logging_accepts_int_level() -> None:
    setup_logging(logging.WARNING)
    assert logging.getLogger("ballsimulator").level == logging.WARNING


def test_setup_logging_writes_to_stream() -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    logging.getLogger("ballsimulator.test").info("hello world")
    out = stream.getvalue()
    assert "hello world" in out
    assert "INFO" in out


def test_setup_logging_respects_level_filter() -> None:
    stream = io.StringIO()
    setup_logging("WARNING", stream=stream)
    child = logging.getLogger("ballsimulator.test")
    child.debug("debug-msg")
    child.warning("warning-msg")
    out = stream.getvalue()
    assert "warning-msg" in out
    assert "debug-msg" not in out


def test_get_logger_namespaces_under_package() -> None:
    lg = get_logger("widget")
    assert lg.name == "ballsimulator.widget"
    lg2 = get_logger("ballsimulator.deeply.nested")
    assert lg2.name == "ballsimulator.deeply.nested"


def test_simulation_init_logs_info() -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    Simulation(SimConfig(num_balls=1, seed=1))
    out = stream.getvalue()
    assert "Simulation initialized" in out
    assert "broad_phase=spatial_hash" in out


def test_generate_balls_logs_count() -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    sim = Simulation(SimConfig(num_balls=10, window_width=500, window_height=500, seed=7))
    sim.generate_balls()
    out = stream.getvalue()
    assert "Generated 10 balls" in out


def test_generate_balls_warns_on_shortfall() -> None:
    stream = io.StringIO()
    setup_logging("DEBUG", stream=stream)
    # 1000 balls in a 50x50 window is impossible; generation will fall short.
    sim = Simulation(SimConfig(num_balls=1000, window_width=50, window_height=50, seed=1))
    sim.generate_balls()
    out = stream.getvalue()
    assert "Generated only" in out
    assert len(sim.balls) < 1000


def test_set_broad_phase_logs_switch() -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    sim = Simulation(SimConfig(num_balls=1, seed=1))
    sim.set_broad_phase("quadrants")
    out = stream.getvalue()
    assert "Broad-phase switched" in out
    assert "spatial_hash -> quadrants" in out


def test_set_broad_phase_no_log_when_unchanged() -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    sim = Simulation(SimConfig(num_balls=1, seed=1, broad_phase="quadrants"))
    sim.set_broad_phase("quadrants")  # same as current
    out = stream.getvalue()
    # Init logs the initial set, but the explicit no-op switch must not log.
    assert "Broad-phase switched" not in out


def test_save_load_logs_round_trip(tmp_path) -> None:
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    balls = [Ball(Vector2D(0, 0), Vector2D(1, 1), 10, "red")]
    path = tmp_path / "balls.pkl"
    save_balls(balls, path)
    out = stream.getvalue()
    assert "Saved 1 balls" in out


def test_no_handler_without_setup_logging() -> None:
    """Without setup_logging, the package logger has no owned handlers
    (stdlib lastResort handles WARNING+ to stderr)."""
    pkg = logging.getLogger("ballsimulator")
    owned = [h for h in pkg.handlers if getattr(h, "_ballsimulator_owned", False)]
    assert owned == []


def test_step_logs_collision_summary_at_debug() -> None:
    """step() emits a DEBUG summary of candidate pairs and collisions."""
    stream = io.StringIO()
    setup_logging("DEBUG", stream=stream)
    sim = Simulation(SimConfig(num_balls=20, window_width=400, window_height=400, seed=3))
    sim.generate_balls()
    sim.step()
    out = stream.getvalue()
    assert "Step 0:" in out
    assert "candidate pairs" in out
    assert "collisions" in out


def test_step_does_not_log_collision_summary_at_info() -> None:
    """The per-step collision summary is DEBUG-only; INFO must not see it."""
    stream = io.StringIO()
    setup_logging("INFO", stream=stream)
    sim = Simulation(SimConfig(num_balls=20, window_width=400, window_height=400, seed=3))
    sim.generate_balls()
    sim.step()
    out = stream.getvalue()
    assert "candidate pairs" not in out


def test_ball_collision_emits_debug_record() -> None:
    """A resolved ball-ball collision emits a DEBUG line from the physics module."""
    stream = io.StringIO()
    setup_logging("DEBUG", stream=stream)
    # Two overlapping balls moving toward each other -> one collision.
    a = Ball(Vector2D(0, 0), Vector2D(1, 0), 10, "red")
    b = Ball(Vector2D(15, 0), Vector2D(-1, 0), 10, "blue")
    from ballsimulator.backend.physics import resolve_ball_collision

    resolve_ball_collision(a, b)
    out = stream.getvalue()
    assert "Ball collision" in out
    assert "impulse=" in out


def test_wall_collision_emits_debug_record() -> None:
    """A wall reflection emits a DEBUG line naming the axis."""
    stream = io.StringIO()
    setup_logging("DEBUG", stream=stream)
    # Ball at x=90 with diameter 20 (radius 10): px+r=100 >= half_width=100 -> X reflection.
    ball = Ball(Vector2D(90, 0), Vector2D(1, 0), 20, "red")
    from ballsimulator.backend.physics import resolve_wall_collision

    reflected = resolve_wall_collision(ball, 100, 100)
    assert reflected
    out = stream.getvalue()
    assert "Wall collision" in out
    assert "reflected on X" in out


def test_no_collision_no_debug_record() -> None:
    """resolve_ball_collision on separating balls must not log a collision."""
    stream = io.StringIO()
    setup_logging("DEBUG", stream=stream)
    # Two overlapping balls moving APART -> speed_along_normal > 0, no resolve.
    a = Ball(Vector2D(0, 0), Vector2D(-1, 0), 10, "red")
    b = Ball(Vector2D(15, 0), Vector2D(1, 0), 10, "blue")
    from ballsimulator.backend.physics import resolve_ball_collision

    resolve_ball_collision(a, b)
    out = stream.getvalue()
    assert "Ball collision" not in out
