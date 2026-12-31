"""Headless check of the entrances: restore a save (never written), run it and count what ants
arriving at each mouth from outside do: cross, turn back or go in. Seasons are off and the
weather dry, so a winter save works too.

Usage: SDL_VIDEODRIVER=dummy python3 tools/crossings.py SAVE [--limit 900] [--json PATH]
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

from raids import restore  # noqa: E402

DT = 0.1
LIMIT_S = 900.0
DEEP = 7                    # rows below the surface that still belong to a mouth
WANDER = ("search", "trail", "dump")
ENDS = ("crossed", "back", "in")


def mouths(nest):
    """(name, x0, x1) of every open entrance."""
    out = [("founding", nest.x0, nest.x1)] if nest.opened else []
    return out + [(f"exit at {e['x0']}", e["x0"], e["x1"]) for e in nest.open_exits()]


class Count:
    def __init__(self):
        self.before = {}        # id(ant): (x, task) while above ground outside every mouth
        self.inside = {}        # id(ant): (mouth, side, task) of an arrival not yet ended
        self.table = {}         # (mouth, task): {end: count}

    def see(self, col):
        surf, where = col.world.surface, mouths(col.nest)
        for a in col.workers:
            key, above = id(a), a.y < surf[a.x]
            zone = next((m for m in where if m[1] - 1 <= a.x <= m[2] + 1
                         and a.y - surf[a.x] < DEEP), None)
            if key in self.inside:
                (name, x0, x1), side, task = self.inside[key]
                # An ant still on its way across has not left, however far the wall is.
                if (zone is None or zone[0] != name) and getattr(a, "over", None) is None:
                    end = "in" if not above else \
                        "crossed" if (a.x > (x0 + x1) / 2) != (side > 0) else "back"
                    row = self.table.setdefault((name, task), dict.fromkeys(ENDS, 0))
                    row[end] += 1
                    del self.inside[key]
            elif zone is not None and key in self.before:
                x, task = self.before[key]
                self.inside[key] = (zone, -1 if x < zone[1] else 1, task)
            if zone is None and above:
                self.before[key] = (a.x, a.task)
            else:
                self.before.pop(key, None)

    def share(self, name):
        """Share of the wandering arrivals at mouth name that crossed, None without any."""
        rows = [r for (m, t), r in self.table.items() if m == name and t in WANDER]
        n = sum(sum(r.values()) for r in rows)
        return sum(r["crossed"] for r in rows) / n if n else None


def run(path, limit=LIMIT_S):
    col = restore(path)
    count, ticks = Count(), []
    food_in, food_used, workers = col.food_in, col.food_used, len(col.workers)
    count.see(col)
    for _ in range(int(round(limit / DT))):
        t0 = time.perf_counter()
        col.update(DT)
        ticks.append((time.perf_counter() - t0) * 1000)
        count.see(col)
    return {"sim_s": limit,
            "arrivals": [{"mouth": m, "task": t, **r} for (m, t), r in sorted(count.table.items())],
            "crossed_share": {m[0]: count.share(m[0]) for m in mouths(col.nest)},
            "food_in": round(col.food_in - food_in, 3),
            "food_used": round(col.food_used - food_used, 3),
            "workers_before": workers, "workers_after": len(col.workers),
            "tick_mean_ms": round(statistics.mean(ticks), 2),
            "tick_worst_ms": round(max(ticks), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--json")
    ap.add_argument("--limit", type=float, default=LIMIT_S, help="sim s")
    args = ap.parse_args()
    r = run(args.save, args.limit)
    for row in r["arrivals"]:
        print(f"{row['mouth']}, {row['task']}: crossed {row['crossed']}, back {row['back']}, "
              f"in {row['in']}")
    for name, share in r["crossed_share"].items():
        print(f"{name}: {'no' if share is None else f'{share:.0%} of'} wandering arrivals crossed")
    print(f"food in {r['food_in']}, used {r['food_used']}, workers {r['workers_before']} to "
          f"{r['workers_after']}, tick {r['tick_mean_ms']} ms (worst {r['tick_worst_ms']}), "
          f"{r['sim_s']:.0f} sim s")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)


if __name__ == "__main__":
    main()
