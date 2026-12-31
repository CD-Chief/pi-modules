"""Runner entry point: hosts one module."""
import argparse
import os
import random
import signal
import sys
import time
from datetime import datetime

from runner import applog, sun
from runner.backlight import Backlight
from runner.gestures import Gestures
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
    p.add_argument("--until-workers", type=int, default=0,
                   help="headless --ticks run: stop at the first stats flush with this many workers")
    p.add_argument("--screenshot", default=None)
    p.add_argument("--settings", default="settings.local.json")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--at", default=None, help="fixed start time for the sky, ISO format")
    p.add_argument("--sky-speed", type=float, default=1.0)
    p.add_argument("--test-workers", type=int, default=0,
                   help="walking workers on the surface, for checks")
    p.add_argument("--new-world", action="store_true",
                   help="start a fresh world, replacing the saved one at the next save")
    p.add_argument("--persist", action="store_true",
                   help="headless --ticks or --screenshot runs load and write the save")
    p.add_argument("--brood-speed", type=float, default=1.0,
                   help="brood grows this many times faster, for checks and screenshots")
    p.add_argument("--spider", action="store_true",
                   help="a hunting spider walks past the nest at once (checks)")
    p.add_argument("--beetle", action="store_true",
                   help="a beetle digs into the nest at once, again and again (checks)")
    p.add_argument("--flood", action="store_true",
                   help="the lowest room floods at once, on a farm of 20 or more workers "
                        "(checks, on a copy only)")
    p.add_argument("--hollow", action="store_true",
                   help="an old burrow with seeds is broken into beside a finished room, once "
                        "(checks, on a copy only)")
    p.add_argument("--worm", action="store_true",
                   help="an earthworm digs through the soil at once, again and again "
                        "(checks, on a copy only)")
    p.add_argument("--flight", action="store_true",
                   help="winged ants fly from the nest at once, again and again; "
                        "some queens come back (checks, on a copy only)")
    p.add_argument("--winged", action="store_true",
                   help="winged brood and waiting ants at once (checks, on a copy only)")
    p.add_argument("--hunt", default=None, choices=("caterpillar", "grub", "worm"),
                   help="a big prey of this kind comes at once, again and again (checks)")
    p.add_argument("--water", action="store_true",
                   help="hold puddles and dew, both at once (screenshots, checks)")
    p.add_argument("--trails", action="store_true",
                   help="draw the trail pheromone over the farm (checks)")
    p.add_argument("--camera", default=None,
                   help="Z,X,Y: hold the camera at zoom Z on frame point X,Y (screenshots, checks)")
    p.add_argument("--weather", default=None, choices=("clear", "cloudy", "rain", "wind", "sim"),
                   help="hold this weather, or sim to skip the live weather")
    p.add_argument("--season", default=None, choices=("spring", "summer", "autumn", "winter"),
                   help="hold this season's look (screenshots, checks); the colony keeps its "
                        "own season")
    args = p.parse_args(argv)
    args.camera_at = None
    if args.camera is not None:
        try:
            z, x, y = (float(v) for v in args.camera.split(","))
        except ValueError:
            p.error(f"--camera: expected Z,X,Y, got {args.camera!r}")
        if z != int(z) or not 1 <= z <= 4:
            p.error("--camera: zoom must be a whole number 1 to 4")
        args.camera_at = (int(z), x, y)
    if args.at is not None:
        try:
            datetime.fromisoformat(args.at)
        except ValueError:
            p.error(f"--at: not an ISO date or time: {args.at!r}")
    return args


class Recorder:
    """Writes one stats record per module stats_interval of sim time."""

    def __init__(self, module, path, speed, tps, brightness=None, persist=False,
                 keep_all=False):
        self.module = module
        self.writer = StatsWriter(path)
        if keep_all:                # a bounded run is judged from its first row
            self.writer.keep = None
        self.speed = speed
        self.tps = tps
        self.interval = float(getattr(module, "stats_interval", 60.0))
        self.brightness = brightness
        self.total_ticks = 0
        self.interval_ticks = max(1, round(self.interval * tps))
        self.flips = 0
        self.ticks = 0
        self.tick_s = 0.0
        self.draw_s = 0.0
        self.draws = 0
        self.frames_t0 = time.monotonic()
        self.cpu_t0 = time.process_time()
        self.wall_t0 = time.monotonic()
        self.live = False
        interval = getattr(module, "save_interval", None)
        self.save_ticks = max(1, round(interval * tps)) if (interval and persist) else None

    def add_draw(self, seconds):
        self.draw_s += seconds
        self.draws += 1

    @property
    def sim_time(self):
        return self.total_ticks / self.tps

    def add_flip(self):
        self.flips += 1

    def run_ticks(self, n, dt, until=None):
        """Run n ticks; with until, stop after the first flush where until() is true."""
        for _ in range(n):
            t0 = time.perf_counter()
            self.module.update(dt)
            self.tick_s += time.perf_counter() - t0
            self.ticks += 1
            self.total_ticks += 1
            stop = False
            if self.total_ticks % self.interval_ticks == 0:
                self.flush()
                stop = until is not None and until()
            if self.save_ticks and self.total_ticks % self.save_ticks == 0:
                self.module.save()
            if stop:
                break

    def flush(self):
        now = time.monotonic()
        fps = self.draws / (now - self.frames_t0) if self.live and now > self.frames_t0 else 0
        cpu = time.process_time()
        dwall = now - self.wall_t0
        cpu_pct = round(100 * (cpu - self.cpu_t0) / dwall, 1) if dwall > 0 else 0.0
        self.cpu_t0 = cpu
        self.wall_t0 = now
        rec = build_record(
            time.strftime("%Y-%m-%dT%H:%M:%S"), self.sim_time, self.speed, self.tps,
            self.ticks,
            self.tick_s / self.ticks * 1000 if self.ticks else 0,
            self.draw_s / self.draws * 1000 if self.draws else 0,
            fps, self.module.stats(),
            extra={"flips": self.flips, "cpu_pct": cpu_pct,
                   "brightness": self.brightness() if self.brightness else None})
        self.flips = 0
        self.writer.write(rec)
        self.ticks = 0
        self.tick_s = 0.0
        self.draw_s = 0.0
        self.draws = 0
        self.frames_t0 = now


class Dimmer:
    """Runner-side backlight control driven by the sun's elevation."""

    UPDATE_S = 10.0

    def __init__(self, settings, backlight):
        self.backlight = backlight
        loc = settings.get("location")
        if loc:
            self.location = (loc["lat"], loc["lon"])
        else:
            self.location = sun.default_location(sun.local_offset_hours())
        self.clock = sun.SkyClock(settings.get("sky_at"), settings.get("sky_speed", 1.0))
        self.next_at = 0.0

    def tick(self):
        now = time.monotonic()
        if now >= self.next_at:
            self.next_at = now + self.UPDATE_S
            when = self.clock.now()
            self.backlight.update(sun.solar_elevation(when, *self.location),
                                  when.hour * 60 + when.minute)


def make_dimmer(settings, args, headless):
    cfg = settings.get("backlight", {})
    if (args.windowed or headless or args.ticks is not None or args.screenshot
            or not cfg.get("enabled")):
        return None
    bl = Backlight(cfg["path"], cfg["day"], cfg["night"], cfg["wake_seconds"],
                   evening=cfg.get("evening"), night_from=cfg.get("night_from", "22:00"))
    if not bl.open():
        return None
    return Dimmer(settings, bl)


def dispatch(ev, gestures, module, dimmer):
    """One input event: a press that wakes the dimmed screen is used up whole; every other
    event goes through the gesture recognizer to the module."""
    import pygame
    start = ((ev.type == pygame.MOUSEBUTTONDOWN and getattr(ev, "button", 0) == 1)
             or (ev.type == pygame.FINGERDOWN and not gestures.raw))
    if start and dimmer is not None and dimmer.backlight.wake():
        if ev.type == pygame.FINGERDOWN:
            gestures.raw.add(ev.finger_id)
        gestures.cancel()
        return
    for g in gestures.feed(ev):
        module.handle_gesture(*g)
        if g[0] == "tap":
            module.handle_touch(g[1], g[2])


def live_loop(pygame, module, screen, args, rec, dimmer=None, gestures=None):
    clock = Clock(tps=args.tps, speed=args.speed)
    dt = 1.0 / args.tps
    fps_clock = pygame.time.Clock()
    if gestures is None:
        gestures = Gestures(size=SCREEN)
    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                running = False
            else:
                dispatch(ev, gestures, module, dimmer)
        if dimmer is not None:
            dimmer.tick()
        real_dt = fps_clock.get_time() / 1000.0
        rec.run_ticks(clock.ticks_due(real_dt), dt)
        t0 = time.perf_counter()
        changed = module.draw(screen)
        rec.add_draw(time.perf_counter() - t0)
        if changed is not False:
            pygame.display.flip()
            rec.add_flip()
        fps_clock.tick(args.fps)


def save_settings(args, data_dir, module):
    """Save file path for the module settings, or None when this run does not persist."""
    persist = args.persist or (args.ticks is None and not args.screenshot)
    path = os.path.join(data_dir, module, "save.json") if persist else None
    return path


_stop = {"signal": None}


def _terminate(signum, frame):
    _stop["signal"] = signum
    raise SystemExit(0)


def main(argv=None):
    args = parse_args(argv)
    settings = load_settings(args.settings)
    if args.data_dir:
        settings["data_dir"] = args.data_dir
    settings["sky_at"] = args.at
    settings["sky_speed"] = args.sky_speed
    settings["test_workers"] = args.test_workers
    settings["brood_speed"] = args.brood_speed
    settings["camera_at"] = args.camera_at
    settings["trails"] = args.trails
    settings["water"] = args.water
    settings["spider"] = args.spider
    settings["hunt"] = args.hunt
    settings["beetle"] = args.beetle
    settings["flood"] = args.flood
    settings["hollow"] = args.hollow
    settings["worm"] = args.worm
    settings["flight"] = args.flight
    settings["winged"] = args.winged
    settings["season"] = args.season
    settings["weather_fixed"] = None if args.weather == "sim" else args.weather
    settings["weather_live"] = (args.weather is None and args.ticks is None
                                and not args.screenshot and args.at is None
                                and args.sky_speed == 1.0
                                and settings.get("weather", {}).get("live") is True)
    settings["seed"] = args.seed if args.seed is not None else random.randrange(2**31)
    settings["save_path"] = save_settings(args, settings["data_dir"], args.module)
    persist = settings["save_path"] is not None
    settings["new_world"] = args.new_world
    signal.signal(signal.SIGTERM, _terminate)
    _stop["signal"] = None
    log = None
    if persist:
        log = applog.open_log(settings["data_dir"])
        log.info("start pid=%d commit=%s args=%s", os.getpid(), applog.commit(),
                 list(sys.argv[1:] if argv is None else argv))

    pygame = None
    module = None
    dimmer = None
    clean = False
    try:
        import pygame
        from modules import load_module

        pygame.init()
        headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
        flags = 0 if (args.windowed or headless) else pygame.FULLSCREEN
        screen = pygame.display.set_mode(SCREEN, flags)
        if flags:
            pygame.mouse.set_visible(False)
        module = load_module(args.module, settings)
        module.start()
        clean = True
        dt = 1.0 / args.tps
        path = os.path.join(settings["data_dir"], args.module, "stats.jsonl")
        dimmer = make_dimmer(settings, args, headless)
        rec = Recorder(module, path, args.speed, args.tps,
                       brightness=(lambda: dimmer.backlight.level) if dimmer else None,
                       persist=persist, keep_all=args.ticks is not None)
        rec.live = args.ticks is None and not args.screenshot
        if args.ticks is not None:
            until = None
            if args.until_workers > 0:
                until = lambda: module.stats().get("workers", 0) >= args.until_workers
            rec.run_ticks(args.ticks, dt, until=until)
        if args.screenshot:
            module.draw(screen)
            os.makedirs(os.path.dirname(os.path.abspath(args.screenshot)), exist_ok=True)
            pygame.image.save(screen, args.screenshot)
        elif args.ticks is None:
            live_loop(pygame, module, screen, args, rec, dimmer,
                      Gestures(settings["touch"]["gestures"], SCREEN))
        if log is not None:
            log.info("stop clean")
    except KeyboardInterrupt:
        if log is not None:
            log.info("stop interrupt")
        raise
    except SystemExit:
        if log is not None:
            sig = _stop["signal"]
            log.info("stop signal %d" % sig if sig is not None else "stop exit")
        raise
    except BaseException:
        clean = False
        if log is not None:
            log.exception("crash")
        raise
    finally:
        if log is not None:
            for h in log.handlers:
                h.flush()
        if dimmer is not None:
            dimmer.backlight.restore()
        if module is not None:
            if persist and clean:
                module.save()
            module.stop()
        if pygame is not None:
            pygame.quit()


if __name__ == "__main__":
    main()
