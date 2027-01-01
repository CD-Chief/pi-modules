"""Measure and judge grown nests (phase 10 block 7).

  python3 tools/nests.py measure DATA_DIR --out DIR   nest.png, nest.json, one metrics line
  python3 tools/nests.py camera DATA_DIR              prints Z,X,Y for main.py --camera
  python3 tools/nests.py judge DIR1 DIR2 [DIR3 ...]   one PASS or FAIL line per check; exit 1 on a FAIL

DATA_DIR is a headless run's data dir (antfarm/save.json and antfarm/stats.jsonl in it).
nest.json keeps the open nest cells as a sorted list of [dx, dy], shifted so the founding
entrance column is 0 and its surface row is 0 (a list in the json: a few thousand pairs, no
extra npy file to carry). Standard library, pygame and numpy.
"""
import json
import os
import statistics
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")   # the camera line must be the only output

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

WORKERS_MIN = 60        # each world reached this many workers
FILL_MAX = 0.90         # a finished grown room fills under this share of its bounding box
MOUTH_MAX = 5           # median born workers at the extra mouths over the last MOUTH_ROWS rows, at most
MOUTH_ROWS = 100
JACCARD_MAX = 0.5       # two worlds' open cells overlap under this (aligned at the entrance); back to the plan value with traits, phase 11 block 6
JACCARD_LOW = 0.3       # under this the worlds differ whatever their room signatures say
ROOM_GROW = 1.5         # room cells at 60 workers over room cells at 20 workers, at least
STEPS = (20, 40, 60)    # worker counts the growth rows are read at


def entrance(nest, world):
    """(column, surface row) of the founding entrance."""
    x = (nest.x0 + nest.x1) // 2
    return x, int(world.surface[x])


def open_cells(world, nest):
    """Open nest cells (TUNNEL) as sorted [dx, dy], shifted to the entrance and its surface."""
    import numpy as np
    from modules.antfarm import world as W
    ex, sy = entrance(nest, world)
    ys, xs = np.nonzero(world.cells == W.TUNNEL)
    out = sorted([int(x) - ex, int(y) - sy] for x, y in zip(xs, ys))
    return out


def room_fill(world, room):
    """Open cells of the room's chamber over its bounding box area, or None without a chamber."""
    from modules.antfarm import rooms as RM
    cells = RM.chamber_cells(world, room)
    if not cells:
        return None
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    box = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
    return len(cells) / box, max(ys) - min(ys) + 1


def row_at(rows, n):
    """The first stats row with workers at n or more, or None."""
    for r in rows:
        if r.get("m_workers", 0) >= n:
            return r
    return None


def metrics(world, nest, rows, backfills=0):
    """The metrics of one world as a dict (json safe)."""
    from modules.antfarm import rooms as RM
    last = rows[-1] if rows else {}
    grown = [r for r in nest.rooms
             if r.get("done") and "seed" in r and r.get("shape") != "hollow"]
    fills, heights = [], []
    for r in grown:
        f = room_fill(world, r)
        if f is not None:
            fills.append(round(f[0], 3))
            heights.append(f[1])
    holes = [h for h in getattr(world, "hollows", []) if h["kind"] != "worm"]
    workers = last.get("m_workers", 0)
    dug = last.get("m_dug", 0)
    steps = {}
    for n in STEPS:
        r = row_at(rows, n)
        steps[str(n)] = ({"dug": r.get("m_dug", 0), "room_cells": r.get("m_room_cells", 0)}
                         if r else None)
    climbs = [sp for sp in getattr(nest, "spurs", ()) if sp.get("climb")]
    paths = [e.get("cells", ()) for e in getattr(nest, "exits", ())] + [sp["cells"] for sp in climbs]
    near = [r.get("m_mouth_n", 0) for r in rows[-MOUTH_ROWS:]]
    return {
        "hollows": len(holes), "hollows_open": sum(1 for h in holes if h["open"]),
        "climb_ends": sum(1 for sp in climbs if sp.get("done")),
        "why": [sp.get("why", "") for sp in climbs],
        "straight": sum(1 for c in paths if RM.straight(c)),
        "mouth_n": statistics.median(near) if near else 0,
        "seed": getattr(world, "seed", None), "workers": workers,
        "day": last.get("m_queen_age_d", 0), "dug": dug,
        "room_cells": last.get("m_room_cells", 0),
        "rooms": sum(1 for r in nest.rooms if r.get("done")),
        "shapes": [r.get("shape", "old") for r in nest.rooms if r.get("done")],
        "fill": fills, "heights": heights,
        "spurs": sum(1 for sp in getattr(nest, "spurs", ()) if sp.get("done")), "exits": last.get("m_exits", 0),
        "pantry": last.get("m_pantry", 0), "backfills": backfills,
        "dug_per_worker": round(dug / workers, 1) if workers else 0,
        "steps": steps,
    }


def draw_map(world, nest, path):
    """A GRID_W x GRID_H picture of the cells, 1 px a cell, rooms tinted, marks on the
    founding chamber and the exits."""
    import numpy as np
    import pygame
    from modules.antfarm import palette, rooms as RM
    from modules.antfarm import world as W
    P = palette.WORLD
    table = np.zeros((10, 3), dtype=np.uint8)
    table[W.AIR] = P["sky"]
    table[W.GRASS] = P["grass"][0]
    table[W.TOPSOIL] = P["topsoil"][0]
    table[W.DIRT] = P["dirt"][0]
    table[W.CLAY] = P["clay"][0]
    table[W.STONE] = P["stone"][0]
    table[W.TUNNEL] = (236, 224, 196)
    table[W.SPOIL] = P["spoil"][1]
    table[W.HOLLOW] = (143, 116, 89)
    img = table[world.cells]                  # (h, w, 3)
    tint = {"gallery": (150, 200, 255), "hall": (255, 190, 120), "pantry": (150, 230, 150)}
    for r in nest.rooms:
        colour = np.array(tint.get(r.get("shape"), (220, 150, 220)), dtype=np.uint8)
        cells = RM.chamber_cells(world, r) if "seed" in r else [
            c for c in r.get("cells", ()) if world.is_open(*c)]
        for x, y in cells:
            img[y, x] = colour
    for ex_ in getattr(nest, "exits", ()):
        for c in ex_.get("cells", ())[-1:]:
            x, y = c
            img[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = (255, 0, 0)
    ex, sy = entrance(nest, world)
    img[max(0, sy - 3):sy + 1, max(0, ex - 2):ex + 3] = (255, 255, 0)
    surf = pygame.Surface((img.shape[1], img.shape[0]))
    pygame.surfarray.blit_array(surf, np.ascontiguousarray(img.swapaxes(0, 1)))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pygame.image.save(surf, path)


def load(data_dir, with_backfills=False):
    """(world, nest, stats rows) of a data dir; with_backfills adds the colony's count."""
    from runner import savefile
    from modules.antfarm import state
    import lifecycle
    base = os.path.join(data_dir, "antfarm")
    got, _src = savefile.read(os.path.join(base, "save.json"),
                              lambda d: (state.restore(d), state.end_of(d)))
    if got is None:
        raise SystemExit(f"no usable save in {base}")
    (world, colony, _t), _end = got
    if colony.nest is None:             # the run ended while a new queen had not dug yet
        from modules.antfarm.nest import Nest
        colony.nest = Nest()
    rows = lifecycle.load(os.path.join(base, "stats.jsonl"))
    if with_backfills:
        return world, colony.nest, rows, colony.backfills
    return world, colony.nest, rows


def measure(data_dir, out):
    world, nest, rows, backfills = load(data_dir, True)
    m = metrics(world, nest, rows, backfills)
    m["cells"] = open_cells(world, nest)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "nest.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, separators=(",", ":"))
    draw_map(world, nest, os.path.join(out, "nest.png"))
    return m


def line(m):
    return (f"seed {m['seed']} workers {m['workers']} day {m['day']} dug {m['dug']} "
            f"rooms {m['rooms']} room_cells {m['room_cells']} shapes {','.join(m['shapes'])} "
            f"spurs {m['spurs']} exits {m['exits']} pantry {m['pantry']} backfills {m['backfills']} "
            f"climb_ends {m.get('climb_ends', 0)} why {','.join(m.get('why', [])) or '-'} "
            f"straight {m.get('straight', 0)} mouth_n {m.get('mouth_n', 0)} "
            f"hollows {m.get('hollows', 0)} hollows_open {m.get('hollows_open', 0)}")


def jaccard(a, b):
    sa = {tuple(c) for c in a}
    sb = {tuple(c) for c in b}
    union = len(sa | sb)
    return len(sa & sb) / union if union else 1.0


def checks(worlds):
    """[(name, ok, detail)] for a list of nest.json dicts."""
    out = []
    ws = [m["workers"] for m in worlds]
    out.append(("workers", all(w >= WORKERS_MIN for w in ws),
                f"workers {ws}, need {WORKERS_MIN}"))
    bad, detail = False, []
    for m in worlds:
        mx = max(m["fill"], default=0.0)
        flat = len(m["heights"]) > 1 and len(set(m["heights"])) == 1
        if not m["fill"] or mx >= FILL_MAX or flat:
            bad = True
        detail.append(f"max fill {mx:.2f} heights {sorted(set(m['heights']))}")
    out.append(("irregular", not bad, "; ".join(detail) + f"; need fill under {FILL_MAX}"))
    ok, detail = True, []
    for i in range(len(worlds)):
        for j in range(i + 1, len(worlds)):
            a, b = worlds[i], worlds[j]
            jac = jaccard(a["cells"], b["cells"])
            diff = (a["rooms"] != b["rooms"] or a["shapes"] != b["shapes"]
                    or a["heights"] != b["heights"])
            if jac >= JACCARD_MAX or (not diff and jac >= JACCARD_LOW):
                ok = False
            detail.append(f"{i + 1}v{j + 1} jaccard {jac:.2f} {'differs' if diff else 'same rooms'}")
    out.append(("different", ok, "; ".join(detail) + f"; need jaccard under {JACCARD_MAX}"))
    ok, detail = True, []
    for k, m in enumerate(worlds):
        s = [m["steps"].get(str(n)) for n in STEPS]
        if any(x is None for x in s):
            ok = False
            detail.append(f"world {k + 1} missing a step")
            continue
        dug = [x["dug"] for x in s]
        rising = dug[0] < dug[1] < dug[2]
        grow = s[2]["room_cells"] >= ROOM_GROW * s[0]["room_cells"] and s[0]["room_cells"] > 0
        if not (rising and grow):
            ok = False
        detail.append(f"world {k + 1} dug {dug} room_cells {s[0]['room_cells']}->{s[2]['room_cells']}")
    out.append(("grows", ok, "; ".join(detail) + f"; need room_cells x{ROOM_GROW}"))
    st = [m.get("straight", 0) for m in worlds]
    mn = [m.get("mouth_n", 0) for m in worlds]
    out.append(("exits", all(s == 0 for s in st) and all(n <= MOUTH_MAX for n in mn),
                f"straight {st}, mouth_n {mn}; need 0 and {MOUTH_MAX} or less"))
    return out


def judge(dirs):
    worlds = []
    for d in dirs:
        with open(os.path.join(d, "nest.json"), encoding="utf-8") as f:
            worlds.append(json.load(f))
    res = checks(worlds)
    for name, ok, detail in res:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    return 0 if all(ok for _n, ok, _d in res) else 1


def main(argv):
    if len(argv) >= 3 and argv[1] == "measure" and "--out" in argv:
        out = argv[argv.index("--out") + 1]
        print(line(measure(argv[2], out)))
        return 0
    if len(argv) == 3 and argv[1] == "camera":
        world, nest, _rows = load(argv[2])
        x, y = entrance(nest, world)
        from modules.antfarm import config as C
        print(f"1,{x * C.SCALE + C.SCALE // 2},{y * C.SCALE + C.SCALE // 2}")
        return 0
    if len(argv) >= 2 and argv[1] == "judge":
        if len(argv) < 4:
            print("judge needs two or more directories", file=sys.stderr)
            return 2
        return judge(argv[2:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
