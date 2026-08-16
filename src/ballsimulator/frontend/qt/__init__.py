"""Qt frontend: embeds the pygame simulation in a PySide6 window and plots
diagnostics with pyqtgraph. Uses qtpy for backend-agnostic imports."""

from ballsimulator.frontend.qt.app import run_qt

__all__ = ["run_qt"]
