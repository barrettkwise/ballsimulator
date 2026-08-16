"""Save / load balls to disk.

The original ``file_handler`` saved each quadrant as a separate pickle frame
but only loaded the first four — silently dropping the on-axis bucket
(quadrant 4) on reload. This module writes a single pickled list of balls
plus a small header, so round-tripping is lossless.
"""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

from ballsimulator.ball import Ball

# Bumped when the on-disk format changes incompatibly.
_FORMAT_VERSION = 2


def save_balls(balls: list[Ball], path: str | Path) -> None:
    """Serialize ``balls`` to ``path`` as a single pickle stream.

    A header with the format version is written first so future loaders can
    detect and reject incompatible files.
    """
    p = Path(path)
    payload: dict[str, Any] = {"version": _FORMAT_VERSION, "balls": balls}
    with p.open("wb") as f:
        pickle.dump(payload, f)


def load_balls(path: str | Path) -> list[Ball]:
    """Load balls previously written by :func:`save_balls`.

    Supports both the new v2 format (dict payload) and the legacy v1 format
    (concatenated quadrant lists) by reading until EOF.
    """
    p = Path(path)
    with p.open("rb") as f:
        first = pickle.load(f)

        if isinstance(first, dict) and "version" in first:
            if first["version"] != _FORMAT_VERSION:
                raise ValueError(
                    f"unsupported ball file version {first['version']} (expected {_FORMAT_VERSION})"
                )
            balls = first["balls"]
            if not isinstance(balls, list):
                raise ValueError("malformed ball file: 'balls' is not a list")
            return balls

        # Legacy v1: ``first`` is the first quadrant's list; keep reading
        # frames until EOF. Must stay inside the open file context.
        quadrants: list[list[Ball]] = [first]
        while True:
            try:
                quadrants.append(pickle.load(f))
            except EOFError:
                break

    # Flatten all quadrants (this fixes the dropped-quadrant-4 bug).
    return [ball for q in quadrants for ball in q]
