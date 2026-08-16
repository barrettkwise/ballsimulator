"""pyqtgraph diagnostic panels for the ball simulator.

Two rolling-time-series plots are maintained, driven by :meth:`append_sample`:

* **FPS over time** — the measured render rate, clamped to a sane range.
* **Collisions per step** — how many narrow-phase collisions were resolved
  each frame (a proxy for how crowded the scene is).

A third read-only panel shows live numeric stats (ball count, total collisions,
sim time, broad-phase strategy) so you can eyeball the current state without
scrubbing the plots.
"""

from __future__ import annotations

from collections import deque

import numpy as np
import pyqtgraph as pg
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QFormLayout, QGroupBox, QLabel, QVBoxLayout, QWidget

from ballsimulator.backend.simulation import SimStats

# How many recent samples to keep on screen. At 60 FPS this is ~17s of history.
WINDOW_SAMPLES = 1024


class DiagnosticsPanel(QWidget):
    """A widget holding the pyqtgraph plots and a numeric stats readout."""

    def __init__(self, *, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        pg.setConfigOptions(antialias=True, useOpenGL=False)

        self._steps = deque(maxlen=WINDOW_SAMPLES)
        self._fps = deque(maxlen=WINDOW_SAMPLES)
        self._collisions = deque(maxlen=WINDOW_SAMPLES)
        self._total_collisions = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self._fps_plot = self._make_plot("FPS", pen=pg.mkPen("#56b4e9", width=2))
        self._collisions_plot = self._make_plot(
            "Collisions / step", pen=pg.mkPen("#d55e00", width=2)
        )
        layout.addWidget(self._fps_plot)
        layout.addWidget(self._collisions_plot)
        layout.addWidget(self._stats_box(), stretch=0)

    def _make_plot(self, title: str, *, pen) -> pg.PlotWidget:
        plot = pg.PlotWidget()
        plot.setBackground("#121218")
        plot.setTitle(title, color="#dcdce1", bold=True)
        plot.setLabel("left", "value")
        plot.setLabel("bottom", "step")
        plot.showGrid(x=True, y=True, alpha=0.2)
        plot.setMouseEnabled(x=False, y=False)
        curve = plot.plot(pen=pen, clear=True)
        # Stash the curve object so we can call setData on it each frame.
        plot._curve = curve  # type: ignore[attr-defined]
        return plot

    def _stats_box(self) -> QGroupBox:
        box = QGroupBox("Current state")
        form = QFormLayout(box)
        form.setLabelAlignment(Qt.AlignRight)
        self._lbl_balls = QLabel("0")
        self._lbl_total = QLabel("0")
        self._lbl_time = QLabel("0.00s")
        self._lbl_broad_phase = QLabel("spatial_hash")
        self._lbl_fps = QLabel("0.0")
        for label, widget in (
            ("balls:", self._lbl_balls),
            ("total collisions:", self._lbl_total),
            ("sim time:", self._lbl_time),
            ("broad phase:", self._lbl_broad_phase),
            ("fps:", self._lbl_fps),
        ):
            form.addRow(label, widget)
        return box

    def set_broad_phase(self, strategy: str) -> None:
        self._lbl_broad_phase.setText(strategy)

    def reset(self) -> None:
        """Clear all history (e.g. after a scene reset)."""

        self._steps.clear()
        self._fps.clear()
        self._collisions.clear()
        self._total_collisions = 0
        self._fps_plot._curve.setData([], [])  # type: ignore[attr-defined]
        self._collisions_plot._curve.setData([], [])  # type: ignore[attr-defined]
        self._lbl_balls.setText("0")
        self._lbl_total.setText("0")
        self._lbl_time.setText("0 steps")
        self._lbl_fps.setText("0.0")

    def append_sample(self, stats: SimStats, fps: float) -> None:
        """Add one frame's worth of data to the plots and readout."""

        self._steps.append(stats.step)
        self._fps.append(fps)
        self._collisions.append(stats.collisions)
        self._total_collisions += stats.collisions

        xs = np.fromiter(self._steps, dtype=float, count=len(self._steps))
        ys_fps = np.fromiter(self._fps, dtype=float, count=len(self._fps))
        ys_col = np.fromiter(self._collisions, dtype=float, count=len(self._collisions))

        self._fps_plot._curve.setData(xs, ys_fps)  # type: ignore[attr-defined]
        self._collisions_plot._curve.setData(xs, ys_col)  # type: ignore[attr-defined]

        self._lbl_balls.setText(str(stats.ball_count))
        self._lbl_total.setText(str(self._total_collisions))
        self._lbl_time.setText(f"{stats.step} steps")
        self._lbl_fps.setText(f"{fps:.1f}")
