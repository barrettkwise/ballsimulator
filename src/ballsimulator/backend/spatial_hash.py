from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from typing import TypeVar

from ballsimulator.backend.ball import Ball

__all__ = ["SpatialHash"]

T = TypeVar("T")


class SpatialHash:
    """
    A uniform-grid spatial hash for broad-phase collision detection.

    Parameters
    ----------
    cell_size
        Width/height of each grid cell. Must be >= the largest ball
        diameter so that balls can't tunnel past each other between
        adjacent cells without sharing a cell.
    """

    def __init__(self, cell_size: float) -> None:
        if cell_size <= 0:
            raise ValueError(f"cell_size must be positive, got {cell_size!r}")
        self.cell_size: float = float(cell_size)
        self._cells: dict[tuple[int, int], list[Ball]] = defaultdict(list)

    def clear(self) -> None:
        """Remove all balls from the grid."""

        self._cells.clear()

    def insert(self, ball: Ball) -> None:
        """
        Insert a ball into every cell its bounding circle touches.

        A ball with radius larger than ``cell_size`` will span multiple
        cells; we insert it into each one so it's found by any neighbor
        query that overlaps its extent.
        """

        r = float(ball.radius)
        min_cx, min_cy = self._cell_index(ball.position.x - r, ball.position.y - r)
        max_cx, max_cy = self._cell_index(ball.position.x + r, ball.position.y + r)

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                self._cells[(cx, cy)].append(ball)

    def candidate_pairs(self) -> Iterator[tuple[Ball, Ball]]:
        """
        Yield unique ball pairs that share at least one cell.

        Pairs are deduplicated: if (a, b) is yielded, (b, a) is not.
        Each unordered pair is yielded at most once even if the balls
        share multiple cells.
        """

        seen: set[tuple[int, int]] = set()
        for cell_balls in self._cells.values():
            n = len(cell_balls)
            if n < 2:
                continue

            for i in range(n):
                a = cell_balls[i]
                for j in range(i + 1, n):
                    b = cell_balls[j]
                    key = (id(a), id(b)) if id(a) < id(b) else (id(b), id(a))
                    if key in seen:
                        continue

                    seen.add(key)
                    yield a, b

    def _cell_index(self, x: float, y: float) -> tuple[int, int]:
        """
        Convert world coordinates to integer cell indices.

        Python's ``//`` floors toward negative infinity, so cells tile
        the plane consistently across the origin (cell 0 spans
        ``[0, cell_size)``, cell -1 spans ``[-cell_size, 0)``, etc.).
        """

        return int(x // self.cell_size), int(y // self.cell_size)

    @property
    def num_cells(self) -> int:
        """Number of currently occupied cells (for debugging/metrics)."""

        return len(self._cells)
