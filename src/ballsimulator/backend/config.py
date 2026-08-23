from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

__all__ = ["SimConfig", "BroadPhase"]

BroadPhase = Literal["spatial_hash", "quadrants"]


@dataclass(slots=True)
class SimConfig:
    """
    Tunable parameters for a single simulation run.

    Attributes
    ----------
    window_width, window_height
        Width and height of the simulation space in simulation units. These
        define the physics bounds (the area balls move in), not the on-screen
        window size (which is scaled to fit the simulation space).
    num_balls
        Number of balls to generate if not loading from a file.
    time_step
        Seconds of simulated time advanced per frame.
    target_fps
        Frames per second the renderer aims for.
    length
        Optional max simulated time in seconds.
    seed
        Optional RNG seed for deterministic generation.
    diameter_range
        Inclusive (min, max) diameter for randomly generated balls.
    speed_range
        Inclusive (min, max) magnitude for random initial velocities.
    broad_phase
        Broad-phase collision strategy. One of ``"spatial_hash"`` or ``"quadrants"``.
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
