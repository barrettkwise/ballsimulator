"""Backend: physics, data, and simulation (no pygame dependency)."""

from ballsimulator.backend.ball import Ball
from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.constants import (
    AVAILABLE_COLORS,
    AXIS,
    AXIS_TOLERANCE,
    BG,
    BORDER,
    FORMAT_VERSION,
    MATERIAL_DENSITIES,
    NUM_QUADRANTS,
    NUMPY_REAL_TYPES,
    TEXT,
    TEXT_DIM,
)
from ballsimulator.backend.logging import get_logger, setup_logging
from ballsimulator.backend.physics import (
    balls_overlap,
    distance_between,
    resolve_ball_collision,
    resolve_wall_collision,
)
from ballsimulator.backend.quadrants import build_quadrant_index, candidate_pairs, quadrant_for
from ballsimulator.backend.simulation import SimStats, Simulation
from ballsimulator.backend.spatial_hash import SpatialHash
from ballsimulator.backend.storage import load_balls, save_balls
from ballsimulator.backend.vector import Vector2D

__all__ = [
    "Ball",
    "SimConfig",
    "get_logger",
    "setup_logging",
    "AVAILABLE_COLORS",
    "AXIS",
    "AXIS_TOLERANCE",
    "BG",
    "BORDER",
    "FORMAT_VERSION",
    "MATERIAL_DENSITIES",
    "NUM_QUADRANTS",
    "NUMPY_REAL_TYPES",
    "TEXT",
    "TEXT_DIM",
    "balls_overlap",
    "distance_between",
    "resolve_ball_collision",
    "resolve_wall_collision",
    "build_quadrant_index",
    "candidate_pairs",
    "quadrant_for",
    "SimStats",
    "Simulation",
    "SpatialHash",
    "load_balls",
    "save_balls",
    "Vector2D",
]
