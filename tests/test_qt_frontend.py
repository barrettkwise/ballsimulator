"""Tests for the SimStats.collisions counter and the offscreen renderer that
the Qt widget relies on. The Qt widget itself is smoke-tested via the CLI."""

from __future__ import annotations

import pytest

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.simulation import Simulation
from ballsimulator.backend.vector import Vector2D
from ballsimulator.frontend.rendering import Renderer


def test_stats_collisions_starts_zero() -> None:
    sim = Simulation(SimConfig(num_balls=1, seed=1))
    assert sim.stats.collisions == 0


def test_step_records_a_collision() -> None:
    """Two overlapping equal-mass balls moving head-on must collide once."""
    cfg = SimConfig(num_balls=0, window_width=200, window_height=200, seed=1)
    sim = Simulation(cfg)
    sim.balls = [
        Ball(Vector2D(-4, 0), Vector2D(100, 0), 10, "red"),
        Ball(Vector2D(4, 0), Vector2D(-100, 0), 10, "red"),
    ]
    stats = sim.step()
    assert stats.collisions == 1


def test_step_records_zero_collisions_when_apart() -> None:
    cfg = SimConfig(num_balls=0, window_width=200, window_height=200, seed=1)
    sim = Simulation(cfg)
    sim.balls = [
        Ball(Vector2D(-50, 0), Vector2D(0, 0), 10, "red"),
        Ball(Vector2D(50, 0), Vector2D(0, 0), 10, "red"),
    ]
    stats = sim.step()
    assert stats.collisions == 0


def test_collisions_counted_under_both_broad_phases() -> None:
    """The parity test: both strategies must resolve the same collision."""

    def build() -> Simulation:
        cfg = SimConfig(num_balls=0, window_width=200, window_height=200, seed=1)
        sim = Simulation(cfg)
        sim.balls = [
            Ball(Vector2D(-4, 0), Vector2D(100, 0), 10, "red"),
            Ball(Vector2D(4, 0), Vector2D(-100, 0), 10, "red"),
        ]
        return sim

    sim_a = build()
    sim_a.set_broad_phase("spatial_hash")
    assert sim_a.step().collisions == 1

    sim_b = build()
    sim_b.set_broad_phase("quadrants")
    assert sim_b.step().collisions == 1


# --- Offscreen renderer --------------------------------------------------
# These exercise the code path the Qt widget uses: draw to a hidden surface
# without a real SDL window, then read the buffer back.


@pytest.fixture
def offscreen_renderer() -> Renderer:
    cfg = SimConfig(num_balls=10, window_width=200, window_height=200, seed=7)
    sim = Simulation(cfg)
    sim.generate_balls()
    r = Renderer(sim, offscreen=True)
    r.init()
    yield r
    r.close()


def test_offscreen_renderer_has_surface(offscreen_renderer: Renderer) -> None:
    surf = offscreen_renderer.surface
    assert surf.get_size() == (200, 200)


def test_offscreen_renderer_draws_without_flip(offscreen_renderer: Renderer) -> None:
    # Should not raise; draws to the hidden surface.
    offscreen_renderer.draw(offscreen_renderer.sim.stats, paused=False, fps=60.0)


def test_offscreen_process_events_is_noop(offscreen_renderer: Renderer) -> None:
    # No SDL event pump in offscreen mode: always returns (False, False).
    assert offscreen_renderer.process_events() == (False, False)


def test_surface_raises_before_init() -> None:
    cfg = SimConfig(num_balls=1, window_width=100, window_height=100, seed=1)
    sim = Simulation(cfg)
    r = Renderer(sim, offscreen=True)
    with pytest.raises(RuntimeError, match="init"):
        _ = r.surface


# --- Qt widget smoke test (skipped without the qt extra) ----------------


def test_qt_main_window_constructs() -> None:
    """Construct the Qt MainWindow and pump one frame to ensure the wiring
    (pygame widget + pyqtgraph panel + controls) doesn't blow up. Skipped if
    the qt extra isn't installed."""
    pytest.importorskip("qtpy")
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")

    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from qtpy.QtWidgets import QApplication

    from ballsimulator.frontend.qt.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    cfg = SimConfig(num_balls=10, window_width=200, window_height=200, seed=7)
    win = MainWindow(cfg)
    win.show()
    win.canvas.start()
    # Pump one frame synchronously.
    win.canvas._tick()  # noqa: SLF001
    win.canvas.stop()
    win.close()
    app.processEvents()
