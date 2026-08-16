"""The main application window: pygame widget + diagnostics panel + controls."""

from __future__ import annotations

import logging

from qtpy.QtCore import Qt
from qtpy.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.simulation import Simulation
from ballsimulator.backend.storage import load_balls
from ballsimulator.frontend.qt.plots import DiagnosticsPanel
from ballsimulator.frontend.qt.pygame_widget import PygameWidget
from ballsimulator.frontend.rendering import Renderer

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Hosts the embedded pygame canvas and the pyqtgraph diagnostics side panel."""

    def __init__(
        self, config: SimConfig, *, load_path: str | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ball Simulator — Qt + pyqtgraph")
        self.config = config

        balls = load_balls(load_path) if load_path else None
        self.sim = Simulation(config, balls=balls)
        if not self.sim.balls and not load_path:
            self.sim.generate_balls()

        self.renderer = Renderer(self.sim, offscreen=True)
        self.diagnostics = DiagnosticsPanel()

        self._build_ui()
        self.diagnostics.set_broad_phase(self.sim.broad_phase)

    def _build_ui(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)

        # Top control bar.
        bar = QHBoxLayout()
        self.btn_pause = QPushButton("Pause")
        self.btn_pause.setCheckable(True)
        self.btn_pause.toggled.connect(self._on_pause_toggled)
        self.btn_reset = QPushButton("Reset")
        self.btn_reset.clicked.connect(self._on_reset)
        self.combo_broad_phase = QComboBox()
        self.combo_broad_phase.addItems(["spatial_hash", "quadrants"])
        self.combo_broad_phase.setCurrentText(self.sim.broad_phase)
        self.combo_broad_phase.currentTextChanged.connect(self._on_broad_phase_changed)
        bar.addWidget(self.btn_pause)
        bar.addWidget(self.btn_reset)
        bar.addWidget(self.combo_broad_phase, stretch=0)
        bar.addStretch(1)
        outer.addLayout(bar)

        # Splitter: pygame canvas | diagnostics.
        splitter = QSplitter(Qt.Horizontal)
        self.canvas = PygameWidget(self.renderer)
        splitter.addWidget(self.canvas)
        splitter.addWidget(self.diagnostics)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([600, 400])
        outer.addWidget(splitter, stretch=1)

        self.setCentralWidget(central)
        self.resize(1100, 700)

        # Wire frame signals to the diagnostics panel.
        self.canvas.frame_ready.connect(self.diagnostics.append_sample)

    def start(self) -> None:
        """Start the embedded simulation. Call after the window is shown."""
        self.canvas.start()

    # --- control handlers ------------------------------------------------

    def _on_pause_toggled(self, paused: bool) -> None:
        self.canvas.paused = paused
        self.btn_pause.setText("Resume" if paused else "Pause")

    def _on_reset(self) -> None:
        self.sim.generate_balls()
        self.sim.time = 0.0
        self.sim.stats = type(self.sim.stats)()
        self.diagnostics.reset()
        logger.info("Scene reset: %d balls", len(self.sim.balls))

    def _on_broad_phase_changed(self, strategy: str) -> None:
        self.sim.set_broad_phase(strategy)
        self.diagnostics.set_broad_phase(strategy)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        self.canvas.stop()
        super().closeEvent(event)


def run_qt(config: SimConfig, *, load_path: str | None = None) -> int:
    """Create the QApplication, show the main window, and enter the event loop.

    Requires the ``qt`` extra (PySide6, qtpy, pyqtgraph). Importing this module
    without those installed raises ImportError at the qtpy import.
    """

    logger.info("Starting Qt frontend")
    app = QApplication.instance() or QApplication([])
    window = MainWindow(config, load_path=load_path)
    window.show()
    window.start()
    code = int(app.exec())
    logger.info("Qt frontend exited with code %d", code)
    return code
