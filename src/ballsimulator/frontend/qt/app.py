"""Entry point for the Qt frontend. Re-exports :func:`run_qt` for a clean
import path parallel to :mod:`ballsimulator.frontend.app`."""

from ballsimulator.frontend.qt.main_window import run_qt

__all__ = ["run_qt"]
