"""Command-line entry point for the ball simulator.

Usage::

    ballsimulator                    # 50 balls, 1000x1000, 60fps
    ballsimulator -n 200 --seed 42   # deterministic run with 200 balls
    ballsimulator --load balls.pkl   # replay a saved state
    ballsimulator --headless -n 1000 # benchmark, no window
"""

from __future__ import annotations

import argparse
import sys

from ballsimulator.app import App
from ballsimulator.config import SimConfig


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ballsimulator", description="A 2D ball physics simulator with elastic collisions."
    )
    p.add_argument(
        "-n",
        "--num-balls",
        type=int,
        default=SimConfig().num_balls,
        help="number of balls to generate (default: %(default)s)",
    )
    p.add_argument(
        "-W",
        "--width",
        type=int,
        default=SimConfig().window_width,
        help="window width in simulation units (default: %(default)s)",
    )
    p.add_argument(
        "-H",
        "--height",
        type=int,
        default=SimConfig().window_height,
        help="window height in simulation units (default: %(default)s)",
    )
    p.add_argument(
        "--fps",
        type=int,
        default=SimConfig().target_fps or 60,
        help="target frames per second (default: %(default)s)",
    )
    p.add_argument(
        "--time-step",
        type=float,
        default=SimConfig().time_step,
        help="simulated seconds per frame (default: %(default)s)",
    )
    p.add_argument(
        "--length",
        type=float,
        default=None,
        help="stop after this many wall-clock seconds (default: run forever)",
    )
    p.add_argument(
        "--seed",
        type=int,
        default=None,
        help="RNG seed for deterministic generation (default: random)",
    )
    p.add_argument(
        "--load", type=str, default=None, help="load balls from this file instead of generating"
    )
    p.add_argument(
        "--save", type=str, default=None, help="save final ball state to this file on exit"
    )
    p.add_argument(
        "--headless", action="store_true", help="run without a window (benchmarking / tests)"
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = SimConfig(
        window_width=args.width,
        window_height=args.height,
        num_balls=args.num_balls,
        time_step=args.time_step,
        target_fps=args.fps,
        length=args.length,
        seed=args.seed,
    )
    app = App(config, load_path=args.load, save_path=args.save, headless=args.headless)
    try:
        app.run()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
