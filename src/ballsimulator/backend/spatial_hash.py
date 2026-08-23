from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from math import floor
from typing import TypeVar

import numpy as np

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

        self.cell_size = cell_size
        self._inv_cell_size = 1.0 / cell_size
        # Store Ball objects directly in cells. This is faster than
        # maintaining a separate index counter and doing list lookups
        # to map indices back to balls.
        self._cells: dict[tuple[int, int], list[Ball]] = defaultdict(list)
        # Radii never change between steps for the same ball list, so we
        # cache the radii array keyed on (list identity, length) to avoid
        # rebuilding it every step.
        self._radii_cache: np.ndarray | None = None
        self._radii_cache_key: tuple[int, int] | None = None
        # Cache of id(ball) → index, rebuilt only when the ball list changes.
        # Saves a dictcomp per step in candidate_pair_indices().
        self._index_of_cache: dict[int, int] | None = None
        self._index_of_cache_key: tuple[int, int] | None = None

    def clear(self) -> None:
        """Remove all balls from the grid."""

        self._cells.clear()
        # Invalidate the radii cache — a different ball list may be inserted.
        # NOTE: the id()→index cache is NOT invalidated here because clear()
        # is called every step before insert_many() with the same ball list,
        # and rebuilding the dict costs ~3ms for 20k balls. It's invalidated
        # lazily in candidate_pair_indices() when the ball list identity
        # changes.
        self._radii_cache = None
        self._radii_cache_key = None

    def insert(self, ball: Ball) -> None:
        """
        Insert a ball into every cell its bounding circle touches.

        A ball with radius larger than ``cell_size`` will span multiple
        cells; we insert it into each one so it's found by any neighbor
        query that overlaps its extent.
        """

        pos = ball.position
        r = float(ball.radius)
        inv = self._inv_cell_size
        px = float(pos.x)
        py = float(pos.y)

        min_cx = floor((px - r) * inv)
        min_cy = floor((py - r) * inv)
        max_cx = floor((px + r) * inv)
        max_cy = floor((py + r) * inv)

        cells = self._cells
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                cells[(cx, cy)].append(ball)

    def insert_many(self, balls: list[Ball]) -> None:
        """
        Insert many balls at once using vectorized cell computation.

        This is significantly faster than calling :meth:`insert` in a loop
        for large ball counts because it batch-computes the per-ball cell
        ranges with numpy, then runs a tight Python loop over Python ints
        (avoiding per-ball numpy-scalar access and float() conversions).
        """

        n = len(balls)
        if n == 0:
            return

        inv = self._inv_cell_size
        px = np.fromiter((b.position.x for b in balls), dtype=np.float64, count=n)
        py = np.fromiter((b.position.y for b in balls), dtype=np.float64, count=n)

        cache_key = (id(balls), n)
        radii = self._radii_cache
        if radii is None or self._radii_cache_key != cache_key:
            radii = np.fromiter((float(b.radius) for b in balls), dtype=np.float64, count=n)
            self._radii_cache = radii
            self._radii_cache_key = cache_key

        min_cx = np.floor((px - radii) * inv).astype(np.intp)
        min_cy = np.floor((py - radii) * inv).astype(np.intp)
        max_cx = np.floor((px + radii) * inv).astype(np.intp)
        max_cy = np.floor((py + radii) * inv).astype(np.intp)

        cells = self._cells
        min_cx_list = min_cx.tolist()
        min_cy_list = min_cy.tolist()
        max_cx_list = max_cx.tolist()
        max_cy_list = max_cy.tolist()

        for i in range(n):
            ball = balls[i]
            lo_x = min_cx_list[i]
            lo_y = min_cy_list[i]
            hi_x = max_cx_list[i]
            hi_y = max_cy_list[i]
            if lo_x == hi_x:
                if lo_y == hi_y:
                    cells[(lo_x, lo_y)].append(ball)

                else:
                    for cy in range(lo_y, hi_y + 1):
                        cells[(lo_x, cy)].append(ball)

            else:
                if lo_y == hi_y:
                    for cx in range(lo_x, hi_x + 1):
                        cells[(cx, lo_y)].append(ball)

                else:
                    for cx in range(lo_x, hi_x + 1):
                        for cy in range(lo_y, hi_y + 1):
                            cells[(cx, cy)].append(ball)

    def candidate_pairs(self) -> Iterator[tuple[Ball, Ball]]:
        """
        Yield unique ball pairs that share at least one cell.

        Pairs are deduplicated: if ``(a, b)`` is yielded, ``(b, a)`` is not.
        Each unordered pair is yielded at most once even if the balls share multiple cells.
        """

        seen: set[tuple[int, int]] = set()
        seen_add = seen.add
        for cell in self._cells.values():
            n = len(cell)
            if n < 2:
                continue

            for i in range(n):
                a = cell[i]
                a_id = id(a)
                for j in range(i + 1, n):
                    b = cell[j]
                    b_id = id(b)
                    key = (a_id, b_id) if a_id < b_id else (b_id, a_id)
                    if key in seen:
                        continue

                    seen_add(key)
                    yield a, b

    def candidate_pair_indices(self, balls: list[Ball]) -> list[tuple[int, int]]:
        """
        Return unique index pairs that share at least one cell.

        Pairs are deduplicated: if ``(i, j)`` is returned, ``(j, i)`` is not.
        Each unordered pair is returned at most once even if the balls share multiple cells.
        The returned indices correspond to the input ``balls`` list.
        """

        cache_key = (id(balls), len(balls))
        index_of = self._index_of_cache
        if index_of is None or self._index_of_cache_key != cache_key:
            index_of = {id(b): i for i, b in enumerate(balls)}
            self._index_of_cache = index_of
            self._index_of_cache_key = cache_key

        seen: set[tuple[int, int]] = set()
        seen_add = seen.add
        pairs: list[tuple[int, int]] = []
        pairs_append = pairs.append
        for cell in self._cells.values():
            n = len(cell)
            if n < 2:
                continue

            for i in range(n):
                a = cell[i]
                ai = index_of[id(a)]
                for j in range(i + 1, n):
                    b = cell[j]
                    bi = index_of[id(b)]
                    key = (ai, bi) if ai < bi else (bi, ai)
                    if key in seen:
                        continue

                    seen_add(key)
                    pairs_append(key)

        return pairs

    def _cell_index(self, x: float, y: float) -> tuple[int, int]:
        """
        Convert world coordinates to integer cell indices.

        Python's ``//`` floors toward negative infinity, so cells tile
        the plane consistently across the origin (cell 0 spans
        ``[0, cell_size)``, cell -1 spans ``[-cell_size, 0)``, etc.).
        """

        inv = self._inv_cell_size
        return floor(x * inv), floor(y * inv)

    @property
    def num_cells(self) -> int:
        """Number of currently occupied cells."""

        return len(self._cells)
