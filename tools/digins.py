"""Headless dig-in check: restore a save (never written), call the beetle several times and
print what each visit did. Seasons are off, the weather dry, spiders and big prey held off.

Usage: SDL_VIDEODRIVER=dummy python3 tools/digins.py SAVE [--visits 2] [--seed N] [--json PATH]
"""
import argparse
import json
import os
import random
import statistics
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from raids import DT, restore  # noqa: E402

WARM_S = 60.0
FIND_S = 300.0          # sim s it may look for a line before the visit is given up


def _tick(col, ticks):
    t0 = time.perf_counter()
    col.update(DT)
    ticks.append((time.perf_counter() - t0) * 1000)


def _ms(ticks):
    return (round(statistics.mean(ticks), 2), round(max(ticks), 2)) if ticks else (0.0, 0.0)


def visit(col):
    """One visit, stepped until the beetle is gone and its burrow closed."""
    from modules.antfarm import alarm as AL
    from modules.antfarm import config as C
    col.beetle_wait, col.beetle_tries, col.beetle_acc = 0.0, 0, 1.0
    before = col.deaths_beetle, col.beetle_ate, col.rescued
    digging, other = [], []
    t, filled, closed, by = 0.0, None, None, ""
    seen, reached, length, biters, burrow_t = None, False, 0.0, 0, 0.0
    limit = FIND_S + 600.0 + C.BURROW_OPEN_S + 900.0
    while t < limit:
        s = col.intruder
        _tick(col, digging if s is not None and s.state == "dig" else other)
        t += DT
        s = col.intruder
        b = col.nest.burrow()
        if s is not None:
            seen = s
            if s.state == "in":
                reached, length = True, s.track.at[1]
                biters = max(biters, sum(1 for a in s.foes if AL.biting_beetle(col, a, s)))
        elif seen is None:
            if col.beetle_wait > 0:
                col.beetle_wait = 0.0
            if t > FIND_S:
                break
        if b is not None:
            burrow_t = b["t"]
            if b["fill"] and filled is None:
                filled = t
        elif filled is not None and closed is None:
            closed = round(t - filled, 1)
            by = "itself" if burrow_t + DT > C.BURROW_OPEN_S else "ants"
        if seen is not None and col.intruder is None and col.nest.burrow() is None:
            break
    q = col.queen
    return {"reached": reached, "came": seen is not None, "length": round(length, 1),
            "biters": biters, "lost": col.deaths_beetle - before[0],
            "eaten": col.beetle_ate - before[1], "carried": col.rescued - before[2],
            "queen": q.phase, "reserve": round(q.reserve, 2), "closed_s": closed, "by": by,
            "open": col.nest.burrow() is not None,
            "dig_ms": _ms(digging), "other_ms": _ms(other)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--visits", type=int, default=2)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--json")
    args = ap.parse_args()
    col = restore(args.save)
    if args.seed is not None:
        col.beetle_rng = random.Random(args.seed)
    col.spider_wait = col.big_wait = col.beetle_wait = 1e9
    print(f"{len(col.workers)} workers", flush=True)
    for _ in range(int(WARM_S / DT)):
        col.update(DT)
    out = []
    for i in range(args.visits):
        r = visit(col)
        out.append(r)
        what = "reached a room" if r["reached"] else "gave up" if r["came"] else "no line"
        print(f"visit {i + 1}: {what}, length {r['length']}, biters {r['biters']}, "
              f"ants lost {r['lost']}, eaten {r['eaten']}, carried {r['carried']}, queen "
              f"{r['queen']} {r['reserve']}, closed {r['closed_s']} s by {r['by'] or '-'}"
              f"{' STILL OPEN' if r['open'] else ''}, tick digging {r['dig_ms']} "
              f"else {r['other_ms']} ms (mean, worst)", flush=True)
        col.spider_wait = col.big_wait = col.beetle_wait = 1e9
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
