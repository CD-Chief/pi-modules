"""Headless earthworm check: restore a save (never written), let one worm come at once (a
visit if a wall allows it) and print what happened up to the end of the fall, at most 60 sim
minutes. Seasons are off and the weather dry, so a winter save works too.

Usage: SDL_VIDEODRIVER=dummy python3 tools/worms.py SAVE [--json PATH]
"""
import argparse
import json
import os
import statistics
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from floods import deaths  # noqa: E402
from raids import restore  # noqa: E402

DT = 0.1
LIMIT_S = 3600.0


def stranded(col):
    """Ants below ground with no way to the queen's pile."""
    from modules.antfarm import config as C
    from modules.antfarm.nav import bfs
    w = col.world
    dist = bfs(w, [(*col.pile_anchor(col.home()), 0)])
    return sum(1 for a in col.bodies()
               if a.y >= w.surface[a.x] and dist[a.y * C.GRID_W + a.x] < 0)


def run(path, limit=LIMIT_S):
    """The result of one worm visit on the save at path, None when none comes."""
    from modules.antfarm import earthworm as EW
    col = restore(path)
    EW.demo(col)
    before = deaths(col)
    t, ticks, hole, visit, dug, explorers, over = 0.0, [], None, None, 0, set(), False
    while t < limit and not over:
        t0 = time.perf_counter()
        col.update(DT)
        ticks.append((time.perf_counter() - t0) * 1000)
        t += DT
        if hole is None:
            if col.worm is None:
                continue
            hole, visit = col.worm.hole, col.worm.route.visit
        dug = max(dug, len(hole["cells"]))
        explorers.update(id(a) for a in col.workers if a.task == "explore")
        over = col.worm is None and not EW.falling(col, hole)
    if hole is None:
        return None
    return {"visit": visit, "workers": len(col.workers), "cells": dug,
            "open_at_end": len(hole["cells"]) if hole["open"] else 0,
            "broke_in": hole["open"], "finished": over, "sim_s": round(t),
            "explorers": len(explorers), "stranded": stranded(col),
            "deaths_before": before, "deaths_after": deaths(col),
            "tick_mean_ms": round(statistics.mean(ticks), 2),
            "tick_worst_ms": round(max(ticks), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--json")
    ap.add_argument("--limit", type=float, default=LIMIT_S, help="sim s")
    args = ap.parse_args()
    r = run(args.save, args.limit)
    if r is None:
        print("no worm")
        sys.exit(1)
    died = {k: r["deaths_after"][k] - r["deaths_before"][k] for k in r["deaths_after"]}
    print(f"{'visit' if r['visit'] else 'past'} ({'broke in' if r['broke_in'] else 'sealed'}), "
          f"{r['workers']} workers, {r['cells']} cells dug, {r['open_at_end']} open at the end, "
          f"explorers {r['explorers']}, stranded {r['stranded']}, {r['sim_s']} sim s, "
          f"finished {r['finished']}\n"
          f"deaths during it {died}, tick {r['tick_mean_ms']} ms (worst {r['tick_worst_ms']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)


if __name__ == "__main__":
    main()
