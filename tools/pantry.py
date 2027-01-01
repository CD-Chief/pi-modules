"""Headless check of the food store: restore a save (never written), run it and print what was
found, put down, fed and eaten by kind, and the food rooms. Seasons are off and the weather dry;
--winter then moves the copy to the first day of winter and runs to its end.

Usage: SDL_VIDEODRIVER=dummy python3 tools/pantry.py SAVE [--limit 3000] [--winter] [--json PATH]
"""
import argparse
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import food as FD  # noqa: E402
from modules.antfarm import rooms as RM  # noqa: E402
from modules.antfarm import seasons as SE  # noqa: E402
from raids import restore  # noqa: E402

DT = 0.25
LIMIT_S = 3000.0


def view(col):
    """The store now."""
    out = {"workers": sum(1 for a in col.workers if a.role != "test"), "brood": len(col.brood),
           "food": round(col.food, 3),
           "food_rooms": [len(RM.chamber_cells(col.world, r)) for r in col.nest.rooms
                          if r.get("shape") == "pantry" and r["done"]],
           "digging": [[len(RM.chamber_cells(col.world, r)), r["target"]] for r in col.nest.rooms
                       if r.get("shape") == "pantry" and not r["done"]]}
    if hasattr(col, "pieces"):
        from modules.antfarm import store as ST
        out.update(pieces=len(col.pieces), honey=round(col.honey, 3), cap=round(ST.cap(col), 2),
                   need=round(ST.need(col), 2))
    return out


def winter_t(t):
    """The first colony time after t on which a winter begins."""
    length = sum(n for _, n in C.SEASON_DAYS)
    first = sum(n for name, n in C.SEASON_DAYS if name != "winter") - C.SEASON_START_D
    k = 0
    while (first + k * length) * C.LIFE_DAY_S <= t:
        k += 1
    return (first + k * length) * C.LIFE_DAY_S


def run(path, limit=LIMIT_S, winter=False, say=print):
    col = restore(path)
    found, take = {}, FD.take

    def counted(c, item):
        found[item["kind"]] = found.get(item["kind"], 0) + 1
        return take(c, item)

    FD.take = counted
    try:
        start = {k: getattr(col, k) for k in ("food_in", "food_used", "food_over", "deaths_hunger")}
        out = {"before": view(col)}
        say("before", out["before"])
        most = col.food
        for _ in range(int(limit / DT)):
            col.update(DT)
            most = max(most, col.food)
        out["after"] = view(col)
        out["found"] = dict(sorted(found.items()))
        out["most_food"] = round(most, 3)
        out.update({k: round(getattr(col, k) - v, 3) for k, v in start.items()})
        say("after", out["after"])
        say("loads found", out["found"])
        say("food in", out["food_in"], "used", out["food_used"], "no place", out["food_over"],
            "most in store", out["most_food"], "starved", out["deaths_hunger"])
        if winter:
            C.SEASONS_ON = True
            col.t = winter_t(col.t)
            died, rows = col.deaths_hunger, []
            days = dict(C.SEASON_DAYS)["winter"]
            for d in range(days):
                for _ in range(int(C.LIFE_DAY_S / DT)):
                    col.update(DT)
                if d % 7 == 0 or d == days - 1:
                    rows.append({"day": d + 1, "season": SE.at(col.t)[0], "food": round(col.food, 2),
                                 "workers": view(col)["workers"],
                                 "starved": col.deaths_hunger - died})
                    say("winter", rows[-1])
            out["winter"] = rows
    finally:
        FD.take = take
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--limit", type=float, default=LIMIT_S, help="sim s before the winter")
    ap.add_argument("--winter", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()
    out = run(args.save, args.limit, args.winter, lambda *a: print(*a, flush=True))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
