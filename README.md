# ballsimulator

A 2D ball physics simulator with elastic collisions, rendered with pygame.

## Installation

```bash
git clone https://github.com/barrettkwise/ballsimulator.git
cd ballsimulator
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Requires Python 3.10+.

## Usage

```bash
# 50 balls, 1000x1000 window, 60 fps
ballsimulator

# deterministic run with 200 balls
ballsimulator -n 200 --seed 42

# replay a saved state
ballsimulator --load balls.pkl

# benchmark without a window
ballsimulator --headless -n 1000 --length 5
```

### CLI flags

| Flag           | Default | Description                                     |
| -------------- | ------- | ----------------------------------------------- |
| `-n`           | `50`    | Number of balls to generate                     |
| `-W` / `-H`    | `1000`  | Window width / height (simulation units)        |
| `--fps`        | `60`    | Target frames per second                        |
| `--time-step`  | `1/60`  | Simulated seconds per frame                     |
| `--length`     | —       | Stop after this many wall-clock seconds         |
| `--seed`       | —       | RNG seed for deterministic generation           |
| `--load`       | —       | Load balls from this file instead of generating |
| `--save`       | —       | Save final ball state to this file on exit      |
| `--headless`   | off     | Run without a window                            |

### Keyboard controls

| Key         | Action          |
| ----------- | --------------- |
| `P`         | Pause / resume  |
| `ESC` / `Q` | Quit            |

## Project structure

```
src/ballsimulator/
├── __init__.py        # public API re-exports (flat `from ballsimulator import ...`)
├── backend/           # physics, data, simulation — no pygame dependency
│   ├── __init__.py    # backend public API
│   ├── vector.py      # Vector2D dataclass
│   ├── ball.py        # Ball dataclass (position, velocity, mass)
│   ├── physics.py     # collision detection + resolution
│   ├── quadrants.py   # legacy spatial bucketing (kept for serialization compat)
│   ├── spatial_hash.py  # uniform-grid broad-phase (replaces quadrants at runtime)
│   ├── simulation.py  # owns balls, advances physics each step
│   ├── storage.py     # save/load balls to disk
│   ├── config.py      # SimConfig dataclass (all tuning knobs)
│   └── constants.py   # material densities, colors, format version
├── frontend/          # pygame rendering + app loop + CLI — depends on backend
│   ├── __init__.py    # frontend public API
│   ├── rendering.py   # pygame renderer (window, axes, balls, stats)
│   ├── app.py         # App: wires simulation + renderer, runs the loop
│   └── cli.py         # argparse entry point (the `ballsimulator` script)
tests/                 # pytest suite
pyproject.toml         # packaging, deps, pytest config
```

## Running the tests

```bash
pytest
```
