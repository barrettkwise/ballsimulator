from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

__all__ = ["SimConfig", "BroadPhase"]

# Broad-phase collision strategy selectable at construction or at runtime.
BroadPhase = Literal["spatial_hash", "quadrants"]


@dataclass(slots=True)
class SimConfig:
    """
    Tunable parameters for a single simulation run.

    Attributes
    ----------
    window_width, window_height
        Logical window size in simulation units. The window is centered at
        the origin, so x ranges over ``[-w/2, w/2]``.
    num_balls
        Number of balls to generate if not loading from a file.
    time_step
        Seconds of simulated time advanced per frame (a.k.a. dt).
    target_fps
        Frames per second the renderer aims for. ``None`` means uncapped.
    length
        Optional max simulated time in seconds. ``None`` = run forever.
    seed
        Optional RNG seed for deterministic generation. ``None`` = random.
    diameter_range
        Inclusive (min, max) diameter for randomly generated balls.
    speed_range
        Inclusive (min, max) magnitude for random initial velocities.
    broad_phase
        Broad-phase collision strategy: ``"spatial_hash"`` (uniform grid,
        the default) or ``"quadrants"`` (legacy 4-quadrant bucketing). The
        active strategy can also be switched at runtime via
        :meth:`Simulation.set_broad_phase`.
    """

    window_width: int = 1000
    window_height: int = 1000
    num_balls: int = 50
    time_step: float = 1 / 60
    target_fps: int | None = 60
    length: float | None = None
    seed: int | None = None
    diameter_range: tuple[int, int] = (10, 15)
    speed_range: tuple[float, float] = (-100, 100)
    broad_phase: BroadPhase = "spatial_hash"
