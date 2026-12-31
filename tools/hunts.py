"""Headless hunt check: restore a save (never written), let a big prey of one kind come
several times and print what happened. Seasons are off and the weather dry, so a winter save
works too.

Usage: SDL_VIDEODRIVER=dummy python3 tools/hunts.py SAVE --kind KIND [--hunts 2] [--json PATH]
"""
import argparse
import json
import statistics
import time

from raids import DT, restore

WARM_S = 300.0          # foragers are out before the first hunt
AFTER_S = 900.0         # sim s a dead one is watched
LIMIT_S = 3000.0


def step(col, ticks):
    t0 = time.perf_counter()
    col.update(DT)
    ticks.append((time.perf_counter() - t0) * 1000)


def hunt(col, kind):
    """One prey, stepped until it is gone, or dead and used up (or AFTER_S after its death)."""
    from modules.antfarm import config as C
    col.big_demo, col.big_wait, col.spider_wait = None, 0.0, 1e9
    col.big_wet = C.BIG_WET_S
    before = col.big_kills, col.big_thrown, col.big_reports, col.deaths_spider
    pick = C.BIG_PREY
    C.BIG_PREY = {k: v[:3] + (1.0 if k == kind else 0.0,) for k, v in pick.items()}
    came = col.big_n
    t, biters, ticks, killed, body = 0.0, 0, [], None, None
    try:
        while t < LIMIT_S:
            step(col, ticks)
            t += DT
            q = col.quarry
            if q is not None:
                col.spider_wait = 1e9
                biters = max(biters, len(q.foes))
                continue
            if killed is None:
                if col.big_kills == before[0]:
                    if col.big_n > came:
                        break               # it got away
                    continue
                killed = t
                body = next(f for f in reversed(col.foods) if f["kind"] == kind)
            if body not in col.foods or t - killed >= AFTER_S:
                break
    finally:
        C.BIG_PREY = pick
    loads = C.BIG_PREY[kind][0]
    taken = 0 if body is None else loads - (body["left"] if body in col.foods else 0)
    return {"kind": kind, "killed": killed is not None,
            "kill_s": None if killed is None else round(killed, 1), "biters": biters,
            "thrown": col.big_thrown - before[1], "reports": col.big_reports - before[2],
            "taken": taken, "loads": loads, "spider_deaths": col.deaths_spider - before[3],
            "tick_mean_ms": round(statistics.mean(ticks), 2),
            "tick_worst_ms": round(max(ticks), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--kind", required=True, choices=("caterpillar", "grub", "worm"))
    ap.add_argument("--hunts", type=int, default=2)
    ap.add_argument("--json")
    args = ap.parse_args()
    col = restore(args.save)
    col.big_wait = 1e9
    for _ in range(int(WARM_S / DT)):
        col.update(DT)
    workers = len(col.workers)
    print(f"{workers} workers", flush=True)
    out = []
    for i in range(args.hunts):
        r = hunt(col, args.kind)
        out.append(r)
        print(f"{args.kind} {i + 1}: "
              f"{'killed after ' + str(r['kill_s']) + ' s' if r['killed'] else 'got away'}, "
              f"biters {r['biters']}, thrown {r['thrown']}, reports {r['reports']}, "
              f"loads {r['taken']}/{r['loads']}, tick {r['tick_mean_ms']} ms "
              f"(worst {r['tick_worst_ms']})", flush=True)
    print(f"workers {workers} -> {len(col.workers)}, age {col.deaths_age}, "
          f"hunger {col.deaths_hunger}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
