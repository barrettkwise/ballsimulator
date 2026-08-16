"""The simulation: owns the balls, advances physics, tracks stats.

This module is renderer-agnostic. ``Simulation.step`` mutates ball state;
a separate renderer reads that state to draw. This separation makes the
physics testable without spinning up a window.
"""

from __future__ import annotations

import random
import sys
from dataclasses import dataclass

import numpy as np

from ballsimulator.ball import Ball
from ballsimulator.config import SimConfig
from ballsimulator.constants import AVAILABLE_COLORS
from ballsimulator.physics import balls_overlap, resolve_ball_collision, resolve_wall_collision
from ballsimulator.quadrants import build_quadrant_index, candidate_pairs
from ballsimulator.vector import Vector2D


@dataclass(slots=True)
class SimStats:
    """Per-step statistics surfaced to the renderer / debugger."""

    step: int = 0
    elapsed: float = 0.0  # wall-clock seconds of the last step
    ball_count: int = 0
    ball_memory_bytes: int = 0


class Simulation:
    """Owns the list of balls and advances the physics each step.

    The window is centered at the origin with half-extents
    ``config.window_width / 2`` and ``config.window_height / 2``.
    """

    def __init__(self, config: SimConfig, balls: list[Ball] | None = None) -> None:
        self.config = config
        self.rng = random.Random(config.seed)
        self.balls: list[Ball] = balls if balls is not None else []
        self.time: float = 0.0
        self.stats = SimStats()
        self._half_w = config.window_width / 2
        self._half_h = config.window_height / 2

    # --- lifecycle --------------------------------------------------------

    def generate_balls(self) -> None:
        """Generate ``config.num_balls`` balls with non-overlapping positions."""

        self.balls = []
        attempts_per_ball = 1000  # avoid infinite loops on a crowded window

        min_d, max_d = self.config.diameter_range
        min_s, max_s = self.config.speed_range

        while len(self.balls) < self.config.num_balls:
            placed = False
            for _ in range(attempts_per_ball):
                diameter = self.rng.randint(min_d, max_d)
                radius = diameter / 2
                pos = Vector2D(
                    self.rng.uniform(-self._half_w + radius, self._half_w - radius),
                    self.rng.uniform(-self._half_h + radius, self._half_h - radius),
                )
                if self._overlaps_any(pos, radius):
                    continue
                velocity = Vector2D(self.rng.uniform(min_s, max_s), self.rng.uniform(min_s, max_s))
                color = self.rng.choice(AVAILABLE_COLORS)
                self.balls.append(Ball(pos, velocity, diameter, color))
                placed = True
                break
            if not placed:
                # Window too crowded to place this ball; stop early rather
                # than spin forever.
                break

    def _overlaps_any(self, pos: Vector2D, radius: float) -> bool:
        """True if a ball of ``radius`` at ``pos`` overlaps any existing ball."""

        if not self.balls:
            return False
        xs = np.array([b.position.x for b in self.balls])
        ys = np.array([b.position.y for b in self.balls])
        radii = np.array([b.radius for b in self.balls])
        return bool(np.any(np.hypot(xs - pos.x, ys - pos.y) < radii + radius))

    # --- stepping ---------------------------------------------------------

    def step(self, dt: float | None = None) -> SimStats:
        """Advance the simulation by one frame.

        Parameters
        ----------
        dt
            Time to advance. Defaults to ``config.time_step``.
        """

        if dt is None:
            dt = self.config.time_step

        # 1. Wall collisions: reflect velocity, then move. Doing walls first
        #    means a ball pressed against a wall doesn't tunnel through it.
        for ball in self.balls:
            resolve_wall_collision(ball, self._half_w, self._half_h)

        # 2. Ball-ball collisions: resolve in place. We rebuild the quadrant
        #    index each frame because balls move between quadrants constantly.
        index = build_quadrant_index(self.balls)
        for a, b in candidate_pairs(index):
            if balls_overlap(a, b):
                resolve_ball_collision(a, b)

        # 3. Integrate positions (vectorized: p += v * dt).
        if self.balls:
            xs = np.array([b.position.x for b in self.balls])
            ys = np.array([b.position.y for b in self.balls])
            vxs = np.array([b.velocity.x for b in self.balls])
            vys = np.array([b.velocity.y for b in self.balls])
            new_x = xs + vxs * dt
            new_y = ys + vys * dt
            for ball, nx, ny in zip(self.balls, new_x, new_y, strict=True):
                ball.position = Vector2D(float(nx), float(ny))

        self.time += dt
        self.stats.step += 1
        self.stats.ball_count = len(self.balls)
        self.stats.ball_memory_bytes = sum(sys.getsizeof(b) for b in self.balls)
        return self.stats

    # --- queries ----------------------------------------------------------

    @property
    def half_width(self) -> float:
        return self._half_w

    @property
    def half_height(self) -> float:
        return self._half_h

    def is_finished(self, wall_clock_elapsed: float) -> bool:
        """True if the configured length has been reached."""

        return self.config.length is not None and wall_clock_elapsed >= self.config.length
