"""Runner entry point: hosts one module."""
import argparse
import os
import random
import time
from datetime import datetime

from runner.loop import Clock
from runner.settings import load_settings
from runner.telemetry import StatsWriter, build_record

SCREEN = (800, 480)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Run a display module")
    p.add_argument("--module", default="antfarm")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--tps", type=int, default=10)
    p.add_argument("--fps", type=int, default=15)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--windowed", action="store_true")
    p.add_argument("--ticks", type=int, default=None)
    p.add_argument("--screenshot", default=None)
    p.add_argument("--settings", default="settings.local.json")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--at", default=None, help="fixed start time for the sky, ISO format")
    p.add_argument("--sky-speed", type=float, default=1.0)
    args = p.parse_args(argv)
    if args.at is not None:
        try:
            datetime.fromisoformat(args.at)
        except ValueError:
            p.error(f"--at: not an ISO date or time: {args.at!r}")
    return args


class Recorder:
    """Writes one stats record per module stats_interval of sim time."""

    def __init__(self, module, path, speed, tps):
        self.module = module
        self.writer = StatsWriter(path)
        self.speed = speed
        self.tps = tps
        self.interval = float(getattr(module, "stats_interval", 60.0))
        self.sim_time = 0.0
        self.next_at = self.interval
        self.ticks = 0
        self.tick_s = 0.0
        self.draw_s = 0.0
        self.draws = 0
        self.frames_t0 = time.monotonic()
        self.live = False

    def add_draw(self, seconds):
        self.draw_s += seconds
        self.draws += 1

    def run_ticks(self, n, dt):
        for _ in range(n):
            t0 = time.perf_counter()
            self.module.update(dt)
            self.tick_s += time.perf_counter() - t0
            self.ticks += 1
            self.sim_time += dt
            if self.sim_time >= self.next_at:
                self.flush()
                self.next_at += self.interval

    def flush(self):
        now = time.monotonic()
        fps = self.draws / (now - self.frames_t0) if self.live and now > self.frames_t0 else 0
        rec = build_record(
            time.strftime("%Y-%m-%dT%H:%M:%S"), self.sim_time, self.speed, self.tps,
            self.ticks,
            self.tick_s / self.ticks * 1000 if self.ticks else 0,
            self.draw_s / self.draws * 1000 if self.draws else 0,
            fps, self.module.stats())
        self.writer.write(rec)
        self.ticks = 0
        self.tick_s = 0.0
        self.draw_s = 0.0
        self.draws = 0
        self.frames_t0 = now


def live_loop(pygame, module, screen, args, rec):
    clock = Clock(tps=args.tps, speed=args.speed)
    dt = 1.0 / args.tps
    fps_clock = pygame.time.Clock()
    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                running = False
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                module.handle_touch(*ev.pos)
        real_dt = fps_clock.get_time() / 1000.0
        rec.run_ticks(clock.ticks_due(real_dt), dt)
        t0 = time.perf_counter()
        module.draw(screen)
        rec.add_draw(time.perf_counter() - t0)
        pygame.display.flip()
        fps_clock.tick(args.fps)


def main(argv=None):
    args = parse_args(argv)
    settings = load_settings(args.settings)
    if args.data_dir:
        settings["data_dir"] = args.data_dir
    settings["sky_at"] = args.at
    settings["sky_speed"] = args.sky_speed
    settings["seed"] = args.seed if args.seed is not None else random.randrange(2**31)

    import pygame
    from modules import load_module

    pygame.init()
    module = None
    try:
        headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
        flags = 0 if (args.windowed or headless) else pygame.FULLSCREEN
        screen = pygame.display.set_mode(SCREEN, flags)
        if flags:
            pygame.mouse.set_visible(False)
        module = load_module(args.module, settings)
        module.start()
        dt = 1.0 / args.tps
        path = os.path.join(settings["data_dir"], args.module, "stats.jsonl")
        rec = Recorder(module, path, args.speed, args.tps)
        rec.live = args.ticks is None and not args.screenshot
        if args.ticks is not None:
            rec.run_ticks(args.ticks, dt)
        if args.screenshot:
            module.draw(screen)
            os.makedirs(os.path.dirname(os.path.abspath(args.screenshot)), exist_ok=True)
            pygame.image.save(screen, args.screenshot)
        elif args.ticks is None:
            live_loop(pygame, module, screen, args, rec)
    finally:
        if module is not None:
            module.stop()
        pygame.quit()


if __name__ == "__main__":
    main()
