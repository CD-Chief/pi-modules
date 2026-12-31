"""Headless performance check of the ant farm: tick and draw times, CPU, memory.

Builds the module on a dummy screen, fast-forwards, then runs the real loop pace (10 ticks
and 15 draws per second, camera on auto) and prints one JSON object. No window, no saves,
no network.

Usage: SDL_VIDEODRIVER=dummy python3 tools/perf.py [--warm N] [--seconds S] [--weather W] [--save FILE]
"""
import argparse
import json
import os
import resource
import statistics
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

TPS = 10
FPS = 15


def rss_mb():
    """Resident set size now, in MB (Linux)."""
    with open("/proc/self/statm") as f:
        pages = int(f.read().split()[1])
    return pages * os.sysconf("SC_PAGE_SIZE") / 1048576


def peak_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def pct(vals, p):
    if not vals:
        return 0.0
    s = sorted(vals)
    return s[min(len(s) - 1, int(p * len(s)))]


def build(args):
    import pygame
    from modules import load_module
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    from modules.antfarm import config
    config.SEASONS_ON = False     # the test save is in winter; keep numbers comparable
    save_path = None
    if args.save:
        # a mature colony from a save file (plain JSON or .gz), copied so it is never written
        import gzip
        import shutil
        import tempfile
        save_path = os.path.join(tempfile.mkdtemp(prefix="perf-"), "save.json")
        opener = gzip.open if args.save.endswith(".gz") else open
        with opener(args.save, "rb") as src, open(save_path, "wb") as dst:
            shutil.copyfileobj(src, dst)
    settings = {"seed": args.seed, "save_path": save_path, "new_world": save_path is None,
                "data_dir": "data",
                "sky_at": args.at, "sky_speed": 1.0, "weather_fixed": args.weather,
                "weather_live": False, "brood_speed": args.brood_speed, "season": args.season,
                "touch": {"gestures": "fallback"}, "location": None, "spider": args.spider,
                "flight": args.flight}
    module = load_module("antfarm", settings)
    module.start()
    return pygame, screen, module


def nest_point(module):
    """Frame pixel centre on the nest entrance, or the frame centre before a nest exists."""
    from modules.antfarm import camera, config as C
    from modules.antfarm import workers as WK
    col = module.colony
    if col.nest is not None:
        x = WK.entrance_x(col.nest) * C.SCALE
        y = int(module.world.surface[WK.entrance_x(col.nest)]) * C.SCALE
        return x, y
    return camera.FRAME_W / 2, camera.FRAME_H / 2


def paced(module, screen, seconds, tick_ms, draws, zoom_of):
    """Run the real loop pace for seconds; returns process cpu percent over it."""
    dt = 1.0 / TPS
    cpu0, wall0 = time.process_time(), time.perf_counter()
    start = wall0
    n_tick = 0
    frame = 0
    while True:
        now = time.perf_counter()
        if now - start >= seconds:
            break
        due = int((now - start) * TPS) - n_tick
        for _ in range(due):
            t0 = time.perf_counter()
            module.update(dt)
            tick_ms.append((time.perf_counter() - t0) * 1000)
            n_tick += 1
        t0 = time.perf_counter()
        module.draw(screen)
        draws.append((zoom_of(), (time.perf_counter() - t0) * 1000))
        frame += 1
        wait = start + frame / FPS - time.perf_counter()
        if wait > 0:
            time.sleep(wait)
    wall = time.perf_counter() - wall0
    return 100 * (time.process_time() - cpu0) / wall if wall > 0 else 0.0


def follow_part(args, module, screen):
    """A plain zoom 3 view on a working ant, then the director following the same ant."""
    from modules.antfarm.director import ant_point
    out = {"draw3_med": 0.0, "cpu3_pct": 0.0, "drawf_med": 0.0, "cpuf_pct": 0.0}
    col, cam = module.colony, module.camera
    ant = module.director.pick(col)
    if ant is None:
        return out
    secs = max(1.0, args.seconds / 4)
    for draw_key, cpu_key in (("draw3_med", "cpu3_pct"), ("drawf_med", "cpuf_pct")):
        if draw_key == "draw3_med":
            cam.set_view(3, *ant_point(ant, col))
        else:
            cam.to_auto()
            module.director.start_follow(ant, module.sim_time, col)
            cam.set_target(*module.director.target())
        draws = []
        cpu = paced(module, screen, secs, [], draws, lambda: cam.zoom)
        out[draw_key] = round(statistics.median(ms for _, ms in draws), 3) if draws else 0.0
        out[cpu_key] = round(cpu, 2)
    return out


def run(args):
    from modules.antfarm import config as C
    from modules.antfarm import nav
    pygame, screen, module = build(args)
    dt = 1.0 / TPS
    for _ in range(args.warm):
        module.update(dt)
    module.draw(screen)
    tick_ms, draws = [], []
    cam = module.camera
    cpu = paced(module, screen, args.seconds, tick_ms, draws, lambda: cam.zoom)
    d1 = [ms for z, ms in draws if z == 1] or [ms for _, ms in draws]
    x, y = nest_point(module)
    cam.set_view(2, x, y)
    d2 = []
    paced(module, screen, max(1.0, args.seconds / 2), [], d2, lambda: cam.zoom)
    d2 = [ms for _, ms in d2]
    follow = follow_part(args, module, screen)
    st = module.stats()
    out = {
        "grid": f"{C.GRID_W}x{C.GRID_H}",
        "weather": args.weather,
        "native": nav._native is not None,
        "ticks_med": round(statistics.median(tick_ms), 3) if tick_ms else 0.0,
        "ticks_p95": round(pct(tick_ms, 0.95), 3),
        "draw1_med": round(statistics.median(d1), 3) if d1 else 0.0,
        "draw1_p95": round(pct(d1, 0.95), 3),
        "draw2_med": round(statistics.median(d2), 3) if d2 else 0.0,
        "draw2_p95": round(pct(d2, 0.95), 3),
        "cpu_pct": round(cpu, 2),
        **follow,
        "rss_mb": round(rss_mb(), 1),
        "peak_mb": round(peak_mb(), 1),
        "nav_ms": st.get("nav_ms", 0.0),
        "trail_ms": st.get("trail_ms", 0.0),
        "workers": st.get("workers", 0),
    }
    module.stop()
    pygame.quit()
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--warm", type=int, default=60000)
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--weather", default="rain", choices=("clear", "cloudy", "rain", "wind"))
    p.add_argument("--brood-speed", type=float, default=200.0)
    p.add_argument("--at", default="2026-06-21T12:00:00")
    p.add_argument("--save", default=None,
                   help="start from this save (json or json.gz) instead of a new world")
    p.add_argument("--season", default=None, choices=("spring", "summer", "autumn", "winter"),
                   help="hold this season's look")
    p.add_argument("--spider", action="store_true",
                   help="a hunting spider walks past the nest all the time")
    p.add_argument("--flight", action="store_true",
                   help="winged ants fly from the nest all the time")
    p.add_argument("--json", default=None)
    args = p.parse_args(argv)
    out = run(args)
    text = json.dumps(out)
    print(text)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
