from __future__ import annotations

import logging
import time
from pathlib import Path

from ballsimulator.backend.config import SimConfig
from ballsimulator.backend.simulation import Simulation
from ballsimulator.backend.storage import load_balls, save_balls
from ballsimulator.frontend.rendering import Renderer, clamp_fps

logger = logging.getLogger(__name__)


class App:
    """
    Run the simulation until the user quits or the time limit is reached.

    Parameters
    ----------
    config
        Simulation tuning parameters.
    load_path
        If given, load balls from this file instead of generating.
    save_path
        If given, write the final ball state here on clean exit.
    headless
        If ``True``, run without a window (useful for benchmarks / tests).
        The loop still advances physics but draws nothing.
    """

    def __init__(
        self,
        config: SimConfig,
        *,
        load_path: str | Path | None = None,
        save_path: str | Path | None = None,
        headless: bool = False,
    ) -> None:
        self.config = config
        self.save_path = Path(save_path) if save_path else None
        self.headless = headless

        balls = load_balls(load_path) if load_path else None
        self.sim = Simulation(config, balls=balls)
        self.renderer: Renderer | None = None if headless else Renderer(self.sim)
        self.paused = False
        self._running = False

    def run(self) -> None:
        if not self.sim.balls and not self._try_load_or_generate():
            return

        if self.renderer is not None:
            self.renderer.init()

        self._running = True
        logger.info(
            "Running simulation: headless=%s, target_fps=%s, length=%s",
            self.headless,
            self.config.target_fps,
            self.config.length,
        )
        target_fps = self.config.target_fps
        frame_duration = 1.0 / target_fps if target_fps else 0.0
        clock = time.perf_counter
        last_frame = clock()
        wall_elapsed = 0.0

        try:
            while self._running:
                now = clock()
                real_dt = now - last_frame
                last_frame = now
                wall_elapsed += real_dt

                if self.renderer is not None:
                    quit_requested, pause_toggled = self.renderer.process_events()
                    if pause_toggled:
                        self.paused = not self.paused

                    if quit_requested:
                        break

                stats = self.sim.step() if not self.paused else self.sim.stats

                if self.renderer is not None:
                    fps = clamp_fps(1.0 / real_dt if real_dt > 0 else 0.0)
                    self.renderer.draw(stats, self.paused, fps)

                if self.sim.is_finished(wall_elapsed):
                    break

                if target_fps:
                    sleep_for = frame_duration - (clock() - now)
                    if sleep_for > 0:
                        time.sleep(sleep_for)
        finally:
            if self.save_path is not None:
                save_balls(self.sim.balls, self.save_path)

            if self.renderer is not None:
                self.renderer.close()
            logger.info(
                "Simulation stopped after %.2fs wall time, %d steps",
                wall_elapsed,
                self.sim.stats.step,
            )

    def _try_load_or_generate(self) -> bool:
        """Generate balls if we have none. Returns ``False`` if generation failed."""

        self.sim.generate_balls()
        if not self.sim.balls:
            logger.error("Failed to generate any balls (window too small?).")
            return False

        return True
