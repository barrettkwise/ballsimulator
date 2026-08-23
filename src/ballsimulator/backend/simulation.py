from __future__ import annotations

import logging
import random
import sys
from dataclasses import dataclass

import numpy as np

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.config import BroadPhase, SimConfig
from ballsimulator.backend.constants import AVAILABLE_COLORS
from ballsimulator.backend.physics import (
    balls_overlap,
    resolve_ball_collision,
    resolve_wall_collision,
)
from ballsimulator.backend.quadrants import build_quadrant_index, candidate_pairs
from ballsimulator.backend.spatial_hash import SpatialHash
from ballsimulator.backend.vector import Vector2D

logger = logging.getLogger(__name__)
_VALID_BROAD_PHASE: tuple[BroadPhase, ...] = ("spatial_hash", "quadrants")

__all__ = ["SimStats", "Simulation"]


@dataclass(slots=True)
class SimStats:
    """Per-step statistics for use by the renderer / debugger."""

    step: int = 0
    elapsed: float = 0.0  # simulated seconds advanced in the last step
    ball_count: int = 0
    ball_memory_bytes: int = 0
    collisions: int = 0


class Simulation:
    """
    A 2D ball physics simulation with elastic collisions.

    Parameters
    ----------
    config
        Simulation configuration.
    balls
        Optional list of balls to use instead of generating new ones.
    """

    def __init__(self, config: SimConfig, balls: list[Ball] | None = None) -> None:
        self.config = config
        self.rng = random.Random(config.seed)
        self.balls: list[Ball] = balls or []
        self.time: float = 0.0
        self.stats = SimStats()
        self._half_w = config.window_width / 2
        self._half_h = config.window_height / 2
        self._cell_size = float(max(config.diameter_range))
        self._spatial_hash = SpatialHash(self._cell_size)
        self.set_broad_phase(config.broad_phase)

        logger.info(
            "Simulation initialized: %dx%d, broad_phase=%s, seed=%s",
            config.window_width,
            config.window_height,
            self._broad_phase,
            config.seed,
        )

    def generate_balls(self) -> None:
        """Generate ``config.num_balls`` balls with non-overlapping positions."""

        self.balls = []
        attempts_per_ball = 1000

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
                break

        if len(self.balls) < self.config.num_balls:
            logger.warning(
                "Generated only %d of %d requested balls (window too crowded?)",
                len(self.balls),
                self.config.num_balls,
            )

        else:
            logger.info("Generated %d balls", len(self.balls))

    def _overlaps_any(self, pos: Vector2D, radius: float) -> bool:
        """``True`` if a ball of ``radius`` at ``pos`` overlaps any existing ball."""

        if not self.balls:
            return False

        xs = np.array([b.position.x for b in self.balls])
        ys = np.array([b.position.y for b in self.balls])
        radii = np.array([b.radius for b in self.balls])
        return bool(np.any(np.hypot(xs - pos.x, ys - pos.y) < radii + radius))

    def step(self, dt: float | None = None) -> SimStats:
        """
        Advance the simulation by one frame.

        Parameters
        ----------
        dt
            Time to advance. Defaults to ``config.time_step``.
        """

        if dt is None:
            dt = self.config.time_step

        if self.balls:
            xs = np.array([b.position.x for b in self.balls])
            ys = np.array([b.position.y for b in self.balls])
            vxs = np.array([b.velocity.x for b in self.balls])
            vys = np.array([b.velocity.y for b in self.balls])
            new_x = xs + vxs * dt
            new_y = ys + vys * dt

            for ball, nx, ny in zip(self.balls, new_x, new_y, strict=True):
                ball.position = Vector2D(nx, ny)

        for ball in self.balls:
            resolve_wall_collision(ball, self._half_w, self._half_h)

        if self._broad_phase == "spatial_hash":
            self._spatial_hash.clear()
            for ball in self.balls:
                self._spatial_hash.insert(ball)

            candidates = self._spatial_hash.candidate_pairs()

        else:
            index = build_quadrant_index(self.balls)
            candidates = candidate_pairs(index)

        collisions = 0
        candidate_count = 0
        for a, b in candidates:
            candidate_count += 1
            if balls_overlap(a, b):
                resolve_ball_collision(a, b)
                collisions += 1

        logger.debug(
            "Step %d: %d candidate pairs, %d collisions",
            self.stats.step,
            candidate_count,
            collisions,
        )

        self.time += dt
        self.stats.step += 1
        self.stats.elapsed = dt
        self.stats.ball_count = len(self.balls)
        self.stats.ball_memory_bytes = sum(
            sys.getsizeof(b)
            + sys.getsizeof(b.position)
            + sys.getsizeof(b.velocity)
            + b.position.x.nbytes
            + b.position.y.nbytes
            + b.velocity.x.nbytes
            + b.velocity.y.nbytes
            for b in self.balls
        )
        self.stats.collisions = collisions

        return self.stats

    @property
    def broad_phase(self) -> BroadPhase:
        """Active broad-phase collision strategy (``"spatial_hash"`` or ``"quadrants"``)."""

        return self._broad_phase

    def set_broad_phase(self, strategy: BroadPhase) -> None:
        """
        Switch the broad-phase collision strategy at runtime.

        Parameters
        ----------
        strategy
            ``"spatial_hash"`` (uniform grid) or ``"quadrants"`` (legacy
            4-quadrant bucketing). Takes effect on the next step in the simulation.

        Raises
        ------
        ValueError
            If ``strategy`` is not one of the supported names.
        """

        if strategy not in _VALID_BROAD_PHASE:
            raise ValueError(f"broad_phase must be one of {_VALID_BROAD_PHASE!r}, got {strategy!r}")

        previous = getattr(self, "_broad_phase", None)
        self._broad_phase: BroadPhase = strategy
        self.config.broad_phase = strategy

        if previous is not None and previous != strategy:
            logger.info("Broad-phase switched: %s -> %s", previous, strategy)

    @property
    def half_width(self) -> float:
        return self._half_w

    @property
    def half_height(self) -> float:
        return self._half_h

    def is_finished(self) -> bool:
        """True if the configured length (in simulated time) has been reached."""

        return self.config.length is not None and self.time >= self.config.length
