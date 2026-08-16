from __future__ import annotations

import argparse
import logging

from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.logging import setup_logging
from ballsimulator.frontend.app import App

logger = logging.getLogger(__name__)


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
    p.add_argument(
        "--qt",
        action="store_true",
        help="launch the PySide6 + pyqtgraph GUI instead of the plain pygame window "
        "(requires the 'qt' extra: pip install ballsimulator[qt])",
    )
    p.add_argument(
        "--broad-phase",
        choices=["spatial_hash", "quadrants"],
        default=SimConfig().broad_phase,
        help="broad-phase collision strategy (default: %(default)s)",
    )
    p.add_argument(
        "--log-level",
        choices=["debug", "info", "warning", "error", "critical"],
        default="info",
        help="logging verbosity for the ballsimulator logger (default: %(default)s)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)
    logger.debug("CLI args: %s", vars(args))
    config = SimConfig(
        window_width=args.width,
        window_height=args.height,
        num_balls=args.num_balls,
        time_step=args.time_step,
        target_fps=args.fps,
        length=args.length,
        seed=args.seed,
        broad_phase=args.broad_phase,
    )
    if args.qt:
        # Lazy import so the qt extra isn't required for the pygame path.
        try:
            from ballsimulator.frontend.qt import run_qt
        except ImportError as exc:
            logger.error(
                "The --qt GUI needs the 'qt' extra (PySide6, qtpy, pyqtgraph): %s. "
                "Install it with: pip install ballsimulator[qt]",
                exc,
            )
            return 1
        try:
            return run_qt(config, load_path=args.load)
        except KeyboardInterrupt:
            logger.warning("Interrupted")
            return 130

    app = App(config, load_path=args.load, save_path=args.save, headless=args.headless)
    try:
        app.run()
    except KeyboardInterrupt:
        logger.warning("Interrupted")
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
