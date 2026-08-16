"""High-level runner: wires the simulation to the renderer and runs the loop.

This is the glue between :mod:`ballsimulator.simulation` and
:mod:`ballsimulator.rendering`. It owns the frame loop, timing, pause state,
and optional auto-save on exit.
"""

from __future__ import annotations

import time
from pathlib import Path

from ballsimulator.config import SimConfig
from ballsimulator.rendering import Renderer, clamp_fps
from ballsimulator.simulation import Simulation
from ballsimulator.storage import load_balls, save_balls


class App:
    """Run a simulation with a pygame window until the user quits.

    Parameters
    ----------
    config
        Simulation tuning parameters.
    load_path
        If given, load balls from this file instead of generating.
    save_path
        If given, write the final ball state here on clean exit.
    headless
        If True, run without a window (useful for benchmarks / tests).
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
        """Run the main loop until quit. Blocks."""
        if not self.sim.balls and not self._try_load_or_generate():
            return

        if self.renderer is not None:
            self.renderer.init()

        self._running = True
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

                if not self.paused:
                    stats = self.sim.step()
                else:
                    stats = self.sim.stats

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

    def _try_load_or_generate(self) -> bool:
        """Generate balls if we have none. Returns False if generation failed."""
        self.sim.generate_balls()
        if not self.sim.balls:
            print("Failed to generate any balls (window too small?).")
            return False
        return True
