"""Tests for save/load round-tripping and legacy format compat."""

from __future__ import annotations

import pickle
from pathlib import Path

import pytest

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.storage import load_balls, save_balls
from ballsimulator.backend.vector import Vector2D


def make_balls(n=3) -> list[Ball]:
    return [Ball(Vector2D(i, i), Vector2D(1, 1), 10, "red", quadrant=i % 5) for i in range(n)]


def test_save_then_load_round_trips(tmp_path: Path) -> None:
    balls = make_balls(5)
    path = tmp_path / "balls.pkl"
    save_balls(balls, path)
    loaded = load_balls(path)
    assert len(loaded) == 5
    for orig, got in zip(balls, loaded, strict=True):
        assert got.position == orig.position
        assert got.velocity == orig.velocity
        assert got.color == orig.color
        assert got.quadrant == orig.quadrant


def test_save_writes_single_file(tmp_path: Path) -> None:
    balls = make_balls(3)
    path = tmp_path / "balls.pkl"
    save_balls(balls, path)
    assert path.exists()
    # Should be a single pickle stream, not multiple frames.
    with path.open("rb") as f:
        payload = pickle.load(f)
    assert isinstance(payload, dict)
    assert payload["version"] == 2
    assert isinstance(payload["balls"], list)


def test_load_legacy_v1_format_includes_all_quadrants(tmp_path: Path) -> None:
    """Legacy format wrote one pickle frame per quadrant but only loaded 4.

    The new loader must flatten ALL frames (including quadrant 4) so no
    balls are silently dropped on reload.
    """
    legacy_balls = {
        0: [Ball(Vector2D(50, 50), Vector2D(0, 0), 10, "red", 0)],
        1: [Ball(Vector2D(-50, 50), Vector2D(0, 0), 10, "red", 1)],
        2: [Ball(Vector2D(-50, -50), Vector2D(0, 0), 10, "red", 2)],
        3: [Ball(Vector2D(50, -50), Vector2D(0, 0), 10, "red", 3)],
        4: [Ball(Vector2D(0, 0), Vector2D(0, 0), 10, "red", 4)],  # on-axis
    }
    path = tmp_path / "legacy.pkl"
    with path.open("wb") as f:
        for q in range(5):
            pickle.dump(legacy_balls[q], f)

    loaded = load_balls(path)
    assert len(loaded) == 5  # all five quadrants, not four
    assert {b.quadrant for b in loaded} == {0, 1, 2, 3, 4}


def test_load_rejects_unknown_version(tmp_path: Path) -> None:
    path = tmp_path / "bad.pkl"
    with path.open("wb") as f:
        pickle.dump({"version": 999, "balls": []}, f)
    with pytest.raises(ValueError, match="unsupported ball file version"):
        load_balls(path)
