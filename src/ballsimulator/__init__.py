"""ballsimulator: a 2D ball physics simulator with elastic collisions.

The package is split into two subpackages:

- :mod:`ballsimulator.backend` — physics, data, and simulation (no pygame).
- :mod:`ballsimulator.frontend` — pygame rendering, app loop, and CLI.

This top-level module re-exports the most commonly used symbols so that
``from ballsimulator import Ball`` keeps working for external callers.
"""

from ballsimulator.backend import (
    Ball,
    SimConfig,
    SimStats,
    Simulation,
    SpatialHash,
    Vector2D,
    balls_overlap,
    build_quadrant_index,
    candidate_pairs,
    distance_between,
    quadrant_for,
    resolve_ball_collision,
    resolve_wall_collision,
)
from ballsimulator.frontend import App, RenderConfig, Renderer, clamp_fps

__all__ = [
    # backend
    "Ball",
    "SimConfig",
    "SimStats",
    "Simulation",
    "SpatialHash",
    "Vector2D",
    "balls_overlap",
    "build_quadrant_index",
    "candidate_pairs",
    "distance_between",
    "quadrant_for",
    "resolve_ball_collision",
    "resolve_wall_collision",
    # frontend
    "App",
    "RenderConfig",
    "Renderer",
    "clamp_fps",
]
