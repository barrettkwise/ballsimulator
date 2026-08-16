"""Pygame renderer for the ball simulation.

Pygame uses a top-left-origin screen coordinate system, while the simulation
works in centered-origin coordinates. This class handles the conversion and
draws:

- a border around the play area,
- the x and y axes,
- each ball as a filled circle,
- an overlay with step / time / ball-count stats.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from ballsimulator.ball import Ball
from ballsimulator.simulation import SimStats, Simulation

# Colors (R, G, B).
_BG = (18, 18, 24)
_BORDER = (90, 90, 110)
_AXIS = (55, 55, 75)
_TEXT = (220, 220, 225)
_TEXT_DIM = (150, 150, 160)


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    """Convert a ``#rrggbb`` string or a pygame color name to an (r,g,b) tuple."""
    if hex_str.startswith("#"):
        h = hex_str.lstrip("#")
        return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    try:
        return pygame.Color(hex_str)[:3]
    except (ValueError, TypeError):
        return (200, 200, 200)


@dataclass(slots=True)
class RenderConfig:
    """Tunable rendering options."""

    pixel_scale: float = 1.0  # simulation units -> pixels multiplier
    show_axes: bool = True
    show_stats: bool = True
    font_size: int = 16


class Renderer:
    """Renders a :class:`Simulation` to a pygame window.

    Call :meth:`process_events` each frame to handle window-close and
    pause/quit keys, then :meth:`draw` to paint the current state.
    """

    def __init__(
        self,
        sim: Simulation,
        title: str = "Ball Simulator",
        render_config: RenderConfig | None = None,
    ) -> None:
        self.sim = sim
        self.title = title
        self.rc = render_config or RenderConfig()
        self._initialized = False
        self._screen: pygame.Surface | None = None
        self._font: pygame.font.Font | None = None
        self._ball_color_cache: dict[str, tuple[int, int, int]] = {}

    # --- setup ------------------------------------------------------------

    def init(self) -> None:
        """Initialize pygame and create the window. Call once before drawing."""
        if self._initialized:
            return
        pygame.init()
        sim_w = self.sim.config.window_width
        sim_h = self.sim.config.window_height
        screen_w = max(1, int(sim_w * self.rc.pixel_scale))
        screen_h = max(1, int(sim_h * self.rc.pixel_scale))
        self._screen = pygame.display.set_mode((screen_w, screen_h))
        pygame.display.set_caption(self.title)
        # SysFont returns a usable font even if the name isn't found.
        self._font = pygame.font.SysFont("monospace", self.rc.font_size)
        self._initialized = True

    def close(self) -> None:
        """Tear down pygame."""
        if self._initialized:
            pygame.quit()
            self._initialized = False

    # --- main loop helpers ------------------------------------------------

    def process_events(self) -> tuple[bool, bool]:
        """Pump the pygame event queue.

        Returns
        -------
        (quit_requested, pause_toggled)
            ``quit_requested`` is True on window-close or ESC/Q.
            ``pause_toggled`` is True on P (toggle pause).
        """
        quit_requested = False
        pause_toggled = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_requested = True
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    quit_requested = True
                elif event.key == pygame.K_p:
                    pause_toggled = True
        return quit_requested, pause_toggled

    # --- drawing ----------------------------------------------------------

    def draw(self, stats: SimStats, paused: bool, fps: float) -> None:
        """Render one frame. Must be called after :meth:`init`."""
        assert self._screen is not None
        assert self._font is not None

        self._screen.fill(_BG)
        self._draw_border()
        if self.rc.show_axes:
            self._draw_axes()
        self._draw_balls()
        if self.rc.show_stats:
            self._draw_stats(stats, paused, fps)
        pygame.display.flip()

    def _to_screen(self, x: float, y: float) -> tuple[int, int]:
        """Convert simulation coords (origin center) to screen coords (origin TL)."""
        sx = int(self._screen.get_width() / 2 + x * self.rc.pixel_scale)  # type: ignore[union-attr]
        # Invert y: simulation +y is up, screen +y is down.
        sy = int(self._screen.get_height() / 2 - y * self.rc.pixel_scale)  # type: ignore[union-attr]
        return sx, sy

    def _draw_border(self) -> None:
        assert self._screen is not None
        w, h = self._screen.get_size()
        pygame.draw.rect(self._screen, _BORDER, (0, 0, w, h), width=2)

    def _draw_axes(self) -> None:
        assert self._screen is not None
        w, h = self._screen.get_size()
        cx, cy = w // 2, h // 2
        pygame.draw.line(self._screen, _AXIS, (0, cy), (w, cy))
        pygame.draw.line(self._screen, _AXIS, (cx, 0), (cx, h))

    def _draw_balls(self) -> None:
        assert self._screen is not None
        for ball in self.sim.balls:
            self._draw_ball(ball)

    def _draw_ball(self, ball: Ball) -> None:
        assert self._screen is not None
        color = self._ball_color_cache.get(ball.color)
        if color is None:
            color = _hex_to_rgb(ball.color)
            self._ball_color_cache[ball.color] = color
        center = self._to_screen(ball.position.x, ball.position.y)
        radius = max(1, int(ball.radius * self.rc.pixel_scale))
        pygame.draw.circle(self._screen, color, center, radius)

    def _draw_stats(self, stats: SimStats, paused: bool, fps: float) -> None:
        assert self._screen is not None
        assert self._font is not None
        lines = [
            f"step:    {stats.step}",
            f"balls:   {stats.ball_count}",
            f"fps:     {fps:5.1f}",
            f"mem:     {stats.ball_memory_bytes} B",
            f"time:    {self.sim.time:7.2f}s",
        ]
        if paused:
            lines.append("[PAUSED]")

        x, y = 12, 10
        for i, line in enumerate(lines):
            surface = self._font.render(line, True, _TEXT if i == 0 else _TEXT_DIM)
            self._screen.blit(surface, (x, y + i * (self.rc.font_size + 2)))


def clamp_fps(value: float, lo: float = 1.0, hi: float = 1000.0) -> float:
    """Clamp a measured FPS to a sane range for display."""
    if not math.isfinite(value) or value <= 0:
        return 0.0
    return min(max(value, lo), hi)
