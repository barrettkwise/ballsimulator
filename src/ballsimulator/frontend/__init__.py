"""Frontend: pygame rendering, app loop, and CLI (depends on backend)."""

from ballsimulator.frontend.app import App
from ballsimulator.frontend.rendering import RenderConfig, Renderer, clamp_fps

__all__ = ["App", "RenderConfig", "Renderer", "clamp_fps"]
