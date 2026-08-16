# ballsimulator

A 2D ball physics simulator with elastic collisions, rendered with **pygame**.

Balls bounce off the walls and off each other using a proper 2D elastic-collision
model (the original version only used the x coordinate, producing wrong off-axis
bounces — see [Bugs fixed](#bugs-fixed-from-the-original)).

## Features

- 🎯 **Correct 2D elastic collisions** along the contact normal (momentum conserved).
- 🧱 **Wall collisions** with velocity reflection.
- 🗂️ **Quadrant spatial index** so far-apart balls skip collision checks.
- 💾 **Save / load** ball state to disk (with a backward-compatible legacy reader).
- ⏯️ **Pause** (`P`), **quit** (`ESC` / `Q` / window-close) — no more `os.kill`.
- 🎲 **Deterministic runs** via `--seed`.
- 🖥️ **Headless mode** (`--headless`) for benchmarks / CI without a window.
- 🧪 **Test suite** (61 tests) covering vectors, balls, physics, quadrants, storage.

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

The split enforces a one-way dependency: `frontend` imports from `backend`,
but `backend` never imports from `frontend`. This keeps the physics core
usable headless (e.g. for benchmarks or server-side runs) without pulling
in pygame.

## Running the tests

```bash
pytest
```

## Bugs fixed from the original

The rewrite corrects several issues in the original high-school-era codebase:

1. **Wrong ball-on-ball physics.** `Simulator.__ball_to_ball_physics` computed
   the post-collision velocity using only the x coordinate
   (`ball1.position[0]`, `ball2.position[0]`), so any collision that wasn't
   perfectly horizontal produced visibly incorrect bounces. The new
   `physics.resolve_ball_collision` uses the full 2D contact normal and
   conserves momentum. See `tests/test_physics.py::test_off_axis_collision_changes_both_components`.

2. **Dropped balls on load.** `file_handler.load_from_file` only loaded 4 of
   the 5 quadrant buckets, silently discarding every ball near an axis
   (quadrant 4). The new `storage.load_balls` reads all frames and flattens
   them; a regression test (`test_load_legacy_v1_format_includes_all_quadrants`)
   guards against this.

3. **Force-killed the process to stop.** `simulator.start` ended the run with
   `os.kill(self.pid, 9)`. The new `App.run` exits its loop cleanly on
   window-close / `ESC` / `Q` / `--length`, and saves state on exit if asked.

4. **Recreated every ball every frame.** The old `__move_balls` built fresh
   `BallObject` instances each step (recomputing mass, etc.), which was slow
   and threw away object identity. Balls are now mutable dataclasses updated
   in place via `Ball.step` / `reflect_x` / `reflect_y`.

5. **No type safety on ball construction.** The original `BallObject`
   accepted `color` as a free-form string and looked it up in a materials
   dict at access time. `Ball` now validates the color against
   `MATERIAL_DENSITIES` in `__post_init__`.

## License

MIT
