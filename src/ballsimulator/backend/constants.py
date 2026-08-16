from __future__ import annotations

import numpy as np

NUMPY_REAL_TYPES: tuple[type, ...] = (np.integer, np.floating)

# Color -> density (mass = density * surface area).
# Density is in arbitrary simulation units, not SI.
MATERIAL_DENSITIES: dict[str, float] = {
    "red": 1.2,
    "lime": 1.3,
    "blue": 1.5,
    "yellow": 1.1,
    "cyan": 1.4,
    "magenta": 2.0,
    "orange": 1.0,
    "#826ba8": 1.7,
    "pink": 1.8,
}

AVAILABLE_COLORS: tuple[str, ...] = tuple(MATERIAL_DENSITIES.keys())

# Balls within this many units of an axis are flagged as "on the axis".
AXIS_TOLERANCE: float = 10.0

NUM_QUADRANTS: int = 5  # 0-3 spatial, 4 = on-axis

# Renderer colors (R, G, B).
BG: tuple[int, int, int] = (18, 18, 24)
BORDER: tuple[int, int, int] = (90, 90, 110)
AXIS: tuple[int, int, int] = (55, 55, 75)
TEXT: tuple[int, int, int] = (220, 220, 225)
TEXT_DIM: tuple[int, int, int] = (150, 150, 160)

# Bumped when the on-disk format changes incompatibly.
FORMAT_VERSION: int = 2
