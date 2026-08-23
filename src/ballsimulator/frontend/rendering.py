from __future__ import annotations

import math
from dataclasses import dataclass

import pygame
import pygame.gfxdraw as gfxdraw

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.constants import AREA_BORDER, AXIS, BG, TEXT, TEXT_DIM
from ballsimulator.backend.simulation import SimStats, Simulation

__all__ = ["RenderConfig", "Renderer", "clamp_fps"]


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    """Convert a ``#rrggbb`` string or a pygame color name to an (r,g,b) tuple."""

    if hex_str.startswith("#"):
        h = hex_str.lstrip("#")
        return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))

    try:
        return pygame.Color(hex_str)[:3]

    except (ValueError, TypeError):
        return (200, 200, 200)


def clamp_fps(value: float, lo: float = 1.0, hi: float = 1000.0) -> float:
    """Clamp a measured FPS to a sane range for display."""

    if not math.isfinite(value) or value <= 0:
        return 0.0

    return min(max(value, lo), hi)


def _clamp(value: float, lo: float, hi: float) -> float:
    """Clamp ``value`` to the inclusive range ``[lo, hi]``."""

    return min(max(value, lo), hi)


@dataclass(slots=True)
class Camera:
    """
    Pan/zoom view of the simulation.

    ``pan_x`` / ``pan_y`` are screen-space pixel offsets of the simulation
    origin relative to the screen center. ``zoom`` multiplies the renderer's
    base ``pixel_scale``. A default camera (zoom=1, pan=0) leaves the view
    identical to the no-camera behavior.
    """

    zoom: float = 1.0
    pan_x: float = 0.0
    pan_y: float = 0.0

    def reset(self) -> None:
        """Restore the default (un-panned, un-zoomed) view."""

        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0


@dataclass(slots=True)
class RenderConfig:
    """Tunable rendering options."""

    pixel_scale: float = 1.0  # simulation units -> pixels multiplier
    show_axes: bool = True
    show_stats: bool = True
    font_size: int = 16
    anti_alias: bool = True  # anti-alias ball edges and axes


class Renderer:
    """
    A pygame-based renderer for the ball simulator.

    Parameters
    ----------
    sim
        The simulation to render.
    title
        Window title.
    render_config
        Optional rendering configuration. If None, defaults are used.
    """

    def __init__(
        self,
        sim: Simulation,
        title: str = "Ball Simulator",
        render_config: RenderConfig | None = None,
        *,
        offscreen: bool = False,
    ) -> None:
        self.sim = sim
        self.title = title
        self.rc = render_config or RenderConfig()
        self.offscreen = offscreen
        self._initialized = False
        self._screen: pygame.Surface | None = None
        self._font: pygame.font.Font | None = None
        self._ball_color_cache: dict[str, tuple[int, int, int]] = {}
        self.camera = Camera()

    def init(self) -> None:
        """Initialize pygame and create the window. Call once before drawing."""

        if self._initialized:
            return

        pygame.init()
        sim_w = self.sim.config.window_width
        sim_h = self.sim.config.window_height
        if self.offscreen:
            screen_w, screen_h = sim_w, sim_h
            flags = pygame.HIDDEN

        else:
            screen_w, screen_h = self._fit_to_desktop(sim_w, sim_h)
            flags = pygame.RESIZABLE

        self._screen = pygame.display.set_mode((screen_w, screen_h), flags)
        pygame.display.set_caption(self.title)
        self._font = pygame.font.SysFont("monospace", self.rc.font_size)
        self._initialized = True

    @staticmethod
    def _fit_to_desktop(sim_w: int, sim_h: int) -> tuple[int, int]:
        """
        Return an initial window size that fits the desktop.

        Defaults to the sim size (1:1) but scales down if the sim is larger
        than the monitor so the window doesn't open off-screen.
        """

        try:
            desktops = pygame.display.get_desktop_sizes()

        except pygame.error:
            return max(1, sim_w), max(1, sim_h)

        if not desktops:
            return max(1, sim_w), max(1, sim_h)

        dw, dh = desktops[0]
        avail_w = max(1, dw - 40)
        avail_h = max(1, dh - 80)
        if sim_w <= avail_w and sim_h <= avail_h:
            return max(1, sim_w), max(1, sim_h)

        scale = min(avail_w / sim_w, avail_h / sim_h)
        return max(1, int(sim_w * scale)), max(1, int(sim_h * scale))

    def close(self) -> None:
        """Tear down pygame."""

        if self._initialized:
            pygame.quit()
            self._initialized = False

    def process_events(self) -> tuple[bool, bool]:
        """Process pygame events and return (quit_requested, pause_toggled)."""

        quit_requested = False
        pause_toggled = False

        if self.offscreen:
            return quit_requested, pause_toggled

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_requested = True

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    quit_requested = True

                elif event.key == pygame.K_p:
                    pause_toggled = True

                elif event.key == pygame.K_r:
                    self.camera.reset()

                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS):
                    self._zoom_toward_center(1.1)

                elif event.key == pygame.K_MINUS:
                    self._zoom_toward_center(1.0 / 1.1)

            elif event.type == pygame.MOUSEWHEEL:
                mx, my = pygame.mouse.get_pos()
                direction = event.y
                if direction != 0:
                    factor = 1.1 if direction > 0 else 1.0 / 1.1
                    self._zoom_toward(mx, my, factor)

            elif event.type == pygame.VIDEORESIZE:
                assert self._screen is not None
                self._screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)

            elif event.type == pygame.MOUSEMOTION and pygame.mouse.get_pressed()[0]:
                self.camera.pan_x += event.rel[0]
                self.camera.pan_y += event.rel[1]

        return quit_requested, pause_toggled

    def _zoom_toward(self, mx: int, my: int, factor: float) -> None:
        """
        Zoom by ``factor`` keeping the world point under (mx, my) fixed.

        Solves for the new pan offset so the cursor anchors the same world
        coordinate before and after the zoom change.
        """

        assert self._screen is not None

        old_zoom = self.camera.zoom
        new_zoom = _clamp(old_zoom * factor, 0.1, 20.0)
        if new_zoom == old_zoom:
            return

        ratio = new_zoom / old_zoom
        w, h = self._screen.get_size()
        dx = mx - w / 2
        dy = my - h / 2
        self.camera.pan_x = dx * (1 - ratio) + self.camera.pan_x * ratio
        self.camera.pan_y = dy * (1 - ratio) + self.camera.pan_y * ratio
        self.camera.zoom = new_zoom

    def _zoom_toward_center(self, factor: float) -> None:
        """Zoom by ``factor`` anchored to the screen center (keyboard zoom)."""

        assert self._screen is not None
        w, h = self._screen.get_size()
        self._zoom_toward(w // 2, h // 2, factor)

    def draw(self, stats: SimStats, paused: bool, fps: float) -> None:
        """Render one frame. Must be called after :meth:`init`."""

        assert self._screen is not None
        assert self._font is not None

        self._screen.fill(BG)
        self._draw_border()
        if self.rc.show_axes:
            self._draw_axes()

        self._draw_balls()

        if self.rc.show_stats:
            self._draw_stats(stats, paused, fps)
            if not self.offscreen:
                self._draw_help()

        if not self.offscreen:
            pygame.display.flip()

    @property
    def surface(self) -> pygame.Surface:
        """The current draw target. Raises if ``init`` has not been called yet."""

        if self._screen is None:
            raise RuntimeError("Renderer.init() must be called before accessing the surface")

        return self._screen

    def _to_screen(self, x: float, y: float) -> tuple[int, int]:
        """Convert simulation coords (origin center) to screen coords (origin TL).

        Applies the current camera pan/zoom on top of the base ``pixel_scale``.
        """

        assert self._screen is not None

        scale = self.rc.pixel_scale * self.camera.zoom
        sx = int(self._screen.get_width() / 2 + self.camera.pan_x + x * scale)
        sy = int(self._screen.get_height() / 2 + self.camera.pan_y - y * scale)

        return sx, sy

    def _draw_border(self) -> None:
        assert self._screen is not None

        hw = self.sim.config.window_width / 2
        hh = self.sim.config.window_height / 2
        tl = self._to_screen(-hw, hh)
        br = self._to_screen(hw, -hh)
        rect = pygame.Rect(tl, (br[0] - tl[0], br[1] - tl[1]))
        pygame.draw.rect(self._screen, AREA_BORDER, rect, width=2)

    def _draw_axes(self) -> None:
        assert self._screen is not None

        w, h = self._screen.get_size()
        cx, cy = self._to_screen(0.0, 0.0)
        if self.rc.anti_alias:
            pygame.draw.aaline(self._screen, AXIS, (0, cy), (w, cy))
            pygame.draw.aaline(self._screen, AXIS, (cx, 0), (cx, h))

        else:
            pygame.draw.line(self._screen, AXIS, (0, cy), (w, cy))
            pygame.draw.line(self._screen, AXIS, (cx, 0), (cx, h))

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

        cx, cy = self._to_screen(ball.position.x, ball.position.y)
        radius = max(1, int(ball.radius * self.rc.pixel_scale * self.camera.zoom))

        sw, sh = self._screen.get_size()
        if cx + radius < 0 or cx - radius > sw or cy + radius < 0 or cy - radius > sh:
            return

        if self.rc.anti_alias:
            rgba = (*color, 255)
            gfxdraw.filled_circle(self._screen, cx, cy, radius, rgba)
            gfxdraw.aacircle(self._screen, cx, cy, radius, rgba)

        else:
            pygame.draw.circle(self._screen, color, (cx, cy), radius)

    def _draw_stats(self, stats: SimStats, paused: bool, fps: float) -> None:
        assert self._screen is not None
        assert self._font is not None
        lines = [
            f"step:    {stats.step}",
            f"balls:   {stats.ball_count}",
            f"fps:     {fps:5.1f}",
            f"zoom:    {self.camera.zoom:.2f}x",
            f"mem:     {stats.ball_memory_bytes} B",
            f"time:    {self.sim.time:7.2f}s",
        ]
        if paused:
            lines.append("[PAUSED]")

        x, y = 12, 10
        for i, line in enumerate(lines):
            surface = self._font.render(line, True, TEXT if i == 0 else TEXT_DIM)
            self._screen.blit(surface, (x, y + i * (self.rc.font_size + 2)))

    def _draw_help(self) -> None:
        """Draw a small controls hint at the bottom-left of the window."""

        assert self._screen is not None
        assert self._font is not None

        hint = "drag=pan  wheel=zoom  r=reset  +/-=zoom"
        surface = self._font.render(hint, True, TEXT_DIM)
        x = 12
        y = self._screen.get_height() - surface.get_height() - 10
        self._screen.blit(surface, (x, y))
