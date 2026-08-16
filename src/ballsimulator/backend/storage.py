from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.constants import FORMAT_VERSION

__all__ = ["load_balls", "save_balls"]


def save_balls(balls: list[Ball], path: str | Path) -> None:
    """Pickle ``balls`` to ``path`` with the current format version."""

    p = Path(path)
    payload: dict[str, Any] = {"version": FORMAT_VERSION, "balls": balls}
    with p.open("wb") as f:
        pickle.dump(payload, f)


def load_balls(path: str | Path) -> list[Ball]:
    """Load balls from ``path``, supporting the current and legacy v1 format."""

    p = Path(path)
    with p.open("rb") as f:
        first = pickle.load(f)

        if isinstance(first, dict) and "version" in first:
            if first["version"] != FORMAT_VERSION:
                raise ValueError(
                    f"unsupported ball file version {first['version']} (expected {FORMAT_VERSION})"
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
