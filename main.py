"""Runner entry point: hosts one module."""
import argparse
import os
import random

from runner.loop import Clock
from runner.settings import load_settings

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
    return p.parse_args(argv)


def run_ticks(module, n, dt):
    for _ in range(n):
        module.update(dt)


def live_loop(pygame, module, screen, args):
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
        run_ticks(module, clock.ticks_due(real_dt), dt)
        module.draw(screen)
        pygame.display.flip()
        fps_clock.tick(args.fps)


def main(argv=None):
    args = parse_args(argv)
    settings = load_settings(args.settings)
    if args.data_dir:
        settings["data_dir"] = args.data_dir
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
        if args.ticks is not None:
            run_ticks(module, args.ticks, dt)
        if args.screenshot:
            module.draw(screen)
            os.makedirs(os.path.dirname(os.path.abspath(args.screenshot)), exist_ok=True)
            pygame.image.save(screen, args.screenshot)
        elif args.ticks is None:
            live_loop(pygame, module, screen, args)
    finally:
        if module is not None:
            module.stop()
        pygame.quit()


if __name__ == "__main__":
    main()
