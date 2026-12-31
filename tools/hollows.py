"""Headless old-hollow check: restore a save (never written), break into one burrow beside a
finished room and print what happened in 15 sim minutes. Seasons are off and the weather dry,
so a winter save works too.

Usage: SDL_VIDEODRIVER=dummy python3 tools/hollows.py SAVE [--json PATH]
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
LIMIT_S = 900.0


def run(path, limit=LIMIT_S):
    """The result of one break-in on the save at path, None when none happens."""
    from modules.antfarm import hollows as HO
    col = restore(path)
    HO.demo(col)
    before = deaths(col)
    workers = len(col.workers)
    t, ticks, found, hole, seeds = 0.0, [], None, None, 0
    open_ms, explorers, resting = None, set(), 0
    count = len(col.world.hollows)
    while t < limit:
        t0 = time.perf_counter()
        col.update(DT)
        ticks.append((time.perf_counter() - t0) * 1000)
        t += DT
        if hole is None and len(col.world.hollows) > count:
            hole = col.world.hollows[-1]
            seeds = len(hole["seeds"])
        if hole is None or not hole["open"]:
            continue
        if found is None:
            found, open_ms = round(t, 1), round(ticks[-1], 2)
        cells = set(hole["cells"])
        explorers.update(id(a) for a in col.workers if a.task == "explore")
        resting = max(resting, sum(1 for a in col.workers
                                   if a.task == "rest" and (a.x, a.y) in cells))
    if found is None:
        return None
    carried = sum(1 for a in col.workers if a.carrying == "seed" and a.task == "home")
    return {"workers": workers, "workers_after": len(col.workers), "cells": len(hole["cells"]),
            "break_in_s": found, "open_tick_ms": open_ms, "explorers": len(explorers),
            "seeds": seeds, "seeds_left": len(hole["seeds"]), "seeds_carried": carried,
            "adopted": any(r.get("shape") == "hollow" for r in col.nest.rooms),
            "resting_most": resting, "deaths_before": before, "deaths_after": deaths(col),
            "tick_mean_ms": round(statistics.mean(ticks), 2),
            "tick_worst_ms": round(max(ticks), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--json")
    args = ap.parse_args()
    r = run(args.save)
    if r is None:
        print("no break-in")
        sys.exit(1)
    died = {k: r["deaths_after"][k] - r["deaths_before"][k] for k in r["deaths_after"]}
    print(f"{r['workers']} workers ({r['workers_after']} after), burrow of {r['cells']} cells, "
          f"break-in after {r['break_in_s']} s (that tick {r['open_tick_ms']} ms), "
          f"explorers {r['explorers']}, seeds {r['seeds']} (left {r['seeds_left']}, "
          f"still carried {r['seeds_carried']}), room {r['adopted']}, "
          f"most resting {r['resting_most']}\n"
          f"deaths during it {died}, tick {r['tick_mean_ms']} ms (worst {r['tick_worst_ms']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)


if __name__ == "__main__":
    main()
