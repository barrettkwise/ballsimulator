"""A QWidget that hosts an offscreen pygame surface and paints it via Qt.

Adapted from https://github.com/RedEgs/pygame-qt, which demonstrates driving a
pygame game loop from a QTimer and blitting the resulting surface into a Qt
widget with a QPainter + QImage. This version:

* uses qtpy so it works under PySide6 (or PyQt5/6),
* runs our existing :class:`ballsimulator.frontend.rendering.Renderer` in
  offscreen mode so no real SDL window is created,
* yields control back to Qt each frame via a QTimer (cooperative, not a tight
  ``while`` loop), keeping the UI responsive.
"""

from __future__ import annotations

import logging
import time

import pygame
from qtpy.QtCore import Qt, QTimer, Signal
from qtpy.QtGui import QImage, QPainter
from qtpy.QtWidgets import QWidget

from ballsimulator.frontend.rendering import Renderer, clamp_fps

logger = logging.getLogger(__name__)


class PygameWidget(QWidget):
    """Embeds the ball simulator's pygame surface into Qt.

    The widget owns a :class:`Renderer` (in offscreen mode) and drives the
    simulation one step at a time on a QTimer. Each tick: step physics, draw
    to the offscreen surface, convert the surface buffer to a ``QImage`` and
    trigger a repaint. The widget also tracks FPS and emits :attr:`frame_ready`
    with the latest stats so sibling widgets (e.g. pyqtgraph plots) can update.
    """

    # Emitted every rendered frame with (stats, fps) so diagnostic panels can
    # append to their plots.
    frame_ready = Signal(object, float)

    def __init__(self, renderer: Renderer, *, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._renderer = renderer
        self._sim = renderer.sim
        self._image: QImage | None = None
        self._raw: bytes | None = None  # keep the buffer alive for QImage's lifetime
        self._running = False
        self._paused = False
        self._clock = time.perf_counter
        self._last_tick = self._clock()
        self._target_fps = self._sim.config.target_fps or 60
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self.setMinimumSize(
            max(1, int(self._sim.config.window_width * renderer.rc.pixel_scale)),
            max(1, int(self._sim.config.window_height * renderer.rc.pixel_scale)),
        )
        self.setFocusPolicy(Qt.StrongFocus)

    @property
    def paused(self) -> bool:
        return self._paused

    @paused.setter
    def paused(self, value: bool) -> None:
        self._paused = bool(value)

    def start(self) -> None:
        """Initialize the offscreen renderer and begin ticking."""

        self._renderer.init()
        self._running = True
        self._last_tick = self._clock()
        interval = int(1000 / self._target_fps) if self._target_fps else 0
        self._timer.start(max(0, interval))
        logger.debug(
            "PygameWidget started: target_fps=%d -> interval=%dms", self._target_fps, interval
        )

    def stop(self) -> None:
        """Stop the tick timer and tear down pygame."""

        self._timer.stop()
        self._running = False
        self._renderer.close()
        logger.debug("PygameWidget stopped")

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        """Toggle pause on P / Escape; quit on Q."""

        from qtpy.QtCore import QEvent

        if event.type() != QEvent.KeyPress:
            return
        key = event.key()
        if key in (Qt.Key_P, Qt.Key_Space):
            self._paused = not self._paused
            logger.debug("Pause toggled: %s", self._paused)
        elif key in (Qt.Key_Q, Qt.Key_Escape):
            logger.debug("Quit requested via keypress")
            self.window().close()
        else:
            super().keyPressEvent(event)

    def _tick(self) -> None:
        """Advance one frame: step physics, draw, convert surface, repaint."""

        if not self._running:
            return

        now = self._clock()
        real_dt = now - self._last_tick
        self._last_tick = now
        fps = clamp_fps(1.0 / real_dt if real_dt > 0 else 0.0)

        stats = self._sim.step() if not self._paused else self._sim.stats

        self._renderer.draw(stats, self._paused, fps)
        self._blit_surface()

        self.frame_ready.emit(stats, fps)

    def _blit_surface(self) -> None:
        """Copy the current pygame surface into a QImage for painting."""

        surface = self._renderer.surface
        w, h = surface.get_size()
        # ARGB8888 keeps the alpha; pygame surfaces are typically 32-bit. We
        # must hold a reference to the raw buffer for the lifetime of the
        # QImage, since QImage does not copy the data by default.
        pixels = pygame.image.tobytes(surface, "RGBA")
        self._raw = pixels
        self._image = QImage(pixels, w, h, QImage.Format_RGBA8888)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        qp = QPainter(self)
        qp.fillRect(self.rect(), Qt.black)
        if self._image is not None:
            # Scale the surface to fit the widget while keeping aspect ratio.
            scaled = self._image.scaled(self.size(), Qt.KeepAspectRatio, Qt.FastTransformation)
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            qp.drawImage(x, y, scaled)
        if self._paused:
            qp.setPen(Qt.yellow)
            qp.setFont(self.font())
            qp.drawText(self.rect(), Qt.AlignCenter, "[PAUSED]")
        qp.end()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        self.stop()
        super().closeEvent(event)
