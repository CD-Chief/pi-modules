"""Headless flood check: restore a save (never written), flood its lowest room once and print
what happened. Seasons are off and the weather dry, so a winter save works too. The water
stands and soaks away faster than on the farm.

Usage: SDL_VIDEODRIVER=dummy python3 tools/floods.py SAVE [--home] [--json PATH]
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
LIMIT_S = 7200.0
START_S = 120.0
STAND_S, SOAK_S = 120, 600
CAUSES = ("age", "hunger", "spider", "beetle")


def deaths(col):
    d = {c: getattr(col, "deaths_" + c) for c in CAUSES}
    d["brood"] = col.dead_eggs + col.dead_larvae + col.dead_pupae
    return d


def move_home(col):
    """Put the queen and all brood into the room that will flood."""
    from modules.antfarm import flood as FO
    room = FO.lowest(col)
    if room is None:
        return
    n, q = col.nest, col.queen
    n.home, n.home_to = room, None
    q.x, q.y = col.pile_anchor(room)
    q.task, q.timer = "rest", 1.0
    for b in col.brood:
        b["pile"] = room


def out(col):
    """Whether the queen, the brood and the resting ants have left the flooded room."""
    from modules.antfarm import brood as B
    room = col.flood["room"]
    if any(B.pile_of(b, col.nest) == room for b in col.brood):
        return False
    q = col.queen
    if q.phase != "dead" and (col.home() == room or (q.x, q.y) in col.flood_cells):
        return False
    return not any(a.task in ("home", "settle", "rest") and a.room == room
                   or a.held is not None and a.target and a.target[0] == room
                   for a in col.workers)


def run(path, home=False, limit=LIMIT_S):
    """The result of one flood on the save at path, None when none starts."""
    from modules.antfarm import config as C
    from modules.antfarm import flood as FO
    keep = C.FLOOD_STAND_S, C.FLOOD_SOAK_S
    C.FLOOD_STAND_S, C.FLOOD_SOAK_S = (STAND_S, STAND_S), SOAK_S
    try:
        col = restore(path)
        col.flood = None
        if home:
            move_home(col)
        FO.demo(col)
        before = deaths(col)
        carried = col.flood_carried
        workers = len(col.workers)
        t, ticks, started, out_s, share, rows, room = 0.0, [], False, None, 0.0, (0, 0), 0
        cells = 0
        while t < limit:
            t0 = time.perf_counter()
            col.update(DT)
            ticks.append((time.perf_counter() - t0) * 1000)
            t += DT
            f = col.flood
            if f is None:
                if started or t >= START_S:
                    break
                continue
            if not started:
                started, room = True, f["room"]
                start_t = t
                cells = sum(len(FO._open_cells(col, i)) for i in [0] + FO.done(col))
            rows = max(rows[0], f["top"]), f["rows"]
            share = max(share, len(col.flood_cells) / max(1, cells))
            if out_s is None and out(col):
                out_s = round(t - start_t, 1)
    finally:
        C.FLOOD_STAND_S, C.FLOOD_SOAK_S = keep
    if not started:
        return None
    after = deaths(col)
    return {"room": room, "workers": workers, "workers_after": len(col.workers),
            "rows": rows[0], "rows_possible": rows[1], "share": round(share, 3),
            "out_s": out_s, "over": col.flood is None,
            "flood_carried": col.flood_carried - carried,
            "deaths_before": before, "deaths_after": after,
            "tick_mean_ms": round(statistics.mean(ticks), 2),
            "tick_worst_ms": round(max(ticks), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--home", action="store_true",
                    help="put the queen and all brood into the lowest room first")
    ap.add_argument("--json")
    args = ap.parse_args()
    r = run(args.save, args.home)
    if r is None:
        print("no flood started")
        sys.exit(1)
    died = {k: r["deaths_after"][k] - r["deaths_before"][k] for k in r["deaths_after"]}
    print(f"room {r['room']}, {r['workers']} workers ({r['workers_after']} after), "
          f"rows {r['rows']} of {r['rows_possible']}, largest share {r['share']:.1%}, "
          f"out after {r['out_s']} s, carried {r['flood_carried']}, "
          f"{'over' if r['over'] else 'still running'}\n"
          f"deaths during it {died}, tick {r['tick_mean_ms']} ms (worst {r['tick_worst_ms']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)


if __name__ == "__main__":
    main()
