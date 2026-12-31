"""Look sheet and route prototype for phase 18 block 2 (an earthworm in the soil).

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-18-block-2-sheet.py [SAVE]
Writes docs/design/phase-18-block-2.png. With a save (only read) it first prints how often a
random route fits and how often it touches the nest. `route`, `cover` and `kept` are the
prototype of modules/antfarm/earthworm.py.
"""
import math
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

import pygame  # noqa: E402

from modules.antfarm import brood as B  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import queens as QN  # noqa: E402
from modules.antfarm import rooms as RM  # noqa: E402
from modules.antfarm import world as W  # noqa: E402

NEAR = 90               # columns from the entrance of the highest point of the route
DEPTH = (35, 105)       # rows under the surface of that point
SPAN = (50, 120)        # columns from there to where it comes from and goes to
LEVEL = 60              # columns, at most, it goes level beside the nest
TOP = 25                # rows under the surface that stay whole
TURN = 0.09             # radians it can turn per cell
KEEP = 30               # cells of the way the ants keep on each side of the nest
DISC = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def route(rng, x, y, d, mode="past"):
    """Points one cell apart from under the picture, d-ward. past: up to (x, y) and down
    again; through: level through (x, y) and down again; visit: level up to (x, y), where it
    ends."""
    px, py = x - d * rng.randint(*SPAN), C.GRID_H + 2.0
    out = (x + d * rng.randint(*SPAN), C.GRID_H + 6.0)
    goals = [(x, y), out]
    if mode != "past":
        px -= d * LEVEL
        goals = [(x - d * rng.randint(20, LEVEL), y + rng.randint(0, 6)), (x, y)]
        if mode == "through":
            goals += [(x + d * rng.randint(20, LEVEL), y + rng.randint(0, 6)),
                      (out[0] + d * LEVEL, out[1])]
    a = math.atan2(goals[0][1] - py, goals[0][0] - px)
    pts, bend = [(px, py)], 0.0
    for n, (gx, gy) in enumerate(goals):
        near = 1.5 if (gx, gy) == (x, y) else 6
        for _ in range(600):
            if math.hypot(gx - px, gy - py) < near or (py > C.GRID_H + 2 and len(pts) > 20):
                break
            if n and (gx - px) * d < 0 and mode != "past":
                break
            bend = max(-0.5, min(0.5, bend + rng.uniform(-0.12, 0.12)))
            want = math.atan2(gy - py, gx - px) + (bend if near > 2 else 0.0)
            turn = (want - a + math.pi) % (2 * math.pi) - math.pi
            a += max(-TURN, min(TURN, turn))
            px, py = px + math.cos(a), py + math.sin(a)
            pts.append((px, py))
    return pts


def forbidden(col):
    """Cells the worm keeps a wall of one cell from, and cells it may not dig (soil under
    floors)."""
    n = col.nest
    shut = set(n.shaft) | set(n.plug) | {tuple(c) for c in n.work}
    for e in n.exits:
        shut.update(tuple(c) for c in e["cells"])
        shut.update(tuple(c) for c in e["plug"])
    keep = {col.home(), n.home_to, col.pantry(), col.warm_room()} | QN.rooms_taken(col)
    keep |= {B.pile_of(b, n) for b in col.brood}
    keep.discard(None)
    if 0 in keep:
        shut.update(n.chamber)
    under = {(x, y + k) for x, y in n.chamber for k in (1, 2, 3)}
    for i, r in enumerate(n.rooms, 1):
        cells = [tuple(c) for c in r["cells"]]
        if i in keep or not r["done"]:
            shut.update(cells)
        under.update((x, y + k) for x, y in cells[r.get("tunnel", 0):] for k in (1, 2, 3))
    for h in col.world.hollows:
        shut.update(h["cells"])
    return shut, under


def passages(col):
    """Open cells of the ways between rooms it may cross: tunnels of finished rooms and done
    side passages (never the shaft or an entrance)."""
    n, w = col.nest, col.world
    out = [tuple(c) for r in n.rooms if r["done"] for c in r["cells"][:r.get("tunnel", 0)]]
    out += [tuple(c) for sp in n.spurs if sp["done"] and not sp.get("beetle")
            for c in sp["cells"]]
    shut, _ = forbidden(col)
    return sorted(c for c in out if w.is_open(*c) and c not in shut)


def walls(col):
    """(cell, side) of the open cells it may break in at: side walls of passages and of rooms
    without queen, brood or store; side +1: it comes from the west."""
    w = col.world
    shut, _ = forbidden(col)
    cells = set(passages(col))
    for r in col.nest.rooms:
        if r["done"]:
            cells.update(tuple(c) for c in r["cells"])
    out = []
    for x, y in sorted(cells):
        if (x, y) in shut or not w.is_open(x, y):
            continue
        for d in (1, -1):
            if w.is_solid(x - d, y):
                out.append(((x, y), d))
    return out


def cover(col, pts, zones=None, stop=False):
    """([(cell, index along the route)], [index of each touch of the nest]) or (None, why)."""
    w = col.world
    shut, under = zones or forbidden(col)
    seen, out, touch = set(), [], []
    for k, (x, y) in enumerate(pts):
        if stop and touch:
            break
        cx, cy = int(round(x)), int(round(y))
        for dx, dy in DISC:
            c = (cx + dx, cy + dy)
            if c in seen or c[1] >= C.GRID_H:
                continue
            seen.add(c)
            if not C.ROOM_EDGE <= c[0] < C.GRID_W - C.ROOM_EDGE:
                return None, "edge"
            if c[1] < w.surface[c[0]] + TOP:
                return None, "top"
            if w.material(*c) == W.STONE:
                return None, "stone"
            if c in shut or any((c[0] + a, c[1] + b) in shut for a, b in DISC):
                return None, "shut"
            if w.is_open(*c):
                touch.append(k)
                continue
            if c in under:
                return None, "floor"
            if any(w.is_open(c[0] + a, c[1] + b) for a, b in N4):
                touch.append(k)
            out.append((c, k))
    return out, touch


def kept(cells, touch):
    """The cells that stay open for good."""
    return [c for c, k in cells if any(abs(k - t) <= KEEP for t in touch)]


def find(col, rng, zones=None, mode="past", aims=()):
    """One random try. aims: passages() for "through", walls() for "visit"."""
    from modules.antfarm.workers import entrance_x
    d = rng.choice((1, -1))
    if mode == "visit":
        (x, y), d = rng.choice(aims)
    elif mode == "through":
        x, y = rng.choice(aims)
    else:
        x = entrance_x(col.nest) + rng.randint(-NEAR, NEAR)
        y = col.world.surface[x] + rng.randint(*DEPTH)
    pts = route(rng, x, y, d, mode)
    return (pts,) + cover(col, pts, zones, mode == "visit")


def rates(col, mode="past", aims=(), n=200):
    import collections
    import statistics
    why, good, hit, size, ends, keep = collections.Counter(), 0, 0, [], [], []
    zones = forbidden(col)
    for s in range(n):
        pts, cells, touch = find(col, random.Random(s), zones, mode, aims)
        if cells is None:
            why[touch] += 1
            continue
        good += 1
        size.append(len(cells))
        ends.append(len(pts))
        if touch:
            hit += 1
            keep.append(len(kept(cells, touch)))
    print(f"{mode}, {n} routes: {good} fit, {hit} of them touch the nest; refused {dict(why)}")
    if size:
        print("cells", min(size), statistics.median(size), max(size), "length",
              min(ends), statistics.median(ends), max(ends))
    if keep:
        print("kept cells", min(keep), statistics.median(keep), max(keep))


def plans(col, n=16):
    """How many of n room plans succeed."""
    return sum(1 for s in range(n)
               if RM.plan_room(col.world, col.nest, random.Random(s), traits=col.traits))


def measure(paths):
    from raids import restore
    for path in paths:
        col = restore(path)
        print(path, len(col.workers), "workers", len(col.nest.rooms), "rooms", "home", col.home())
        zones = forbidden(col)
        rates(col)
        for mode, aims in (("through", passages(col)), ("visit", walls(col))):
            print(len(aims), "cells to aim at")
            if aims:
                rates(col, mode, aims)
        before = plans(col)
        for s in range(400 if aims else 0):
            pts, cells, touch = find(col, random.Random(s), zones, "visit", aims)
            if cells and touch:
                for c in kept(cells, touch):
                    col.world.set_cell(*c, W.TUNNEL)
                print("seed", s, "room plans of 16:", before, "then", plans(col))
                break


LENGTH = 20             # cells
LOOKS = (("A (chosen): earthworm", "worm"),
         ("B: small pale worm", "pale"), ("C: mole cricket", "cricket"))
PALE = {"top": (226, 205, 190), "body": (198, 172, 156), "under": (150, 124, 110),
        "mark": (226, 205, 190)}


def draw_worm(surf, pts, phase, cols, r):
    """pts from tail to head, in px, two per cell of length. Rings of r px that swell in a
    wave; the band a third behind the head."""
    n = len(pts)
    for part, dy in (("under", 1), ("body", 0), ("top", -1)):
        for i, (x, y) in enumerate(pts):
            t = i / (n - 1)
            q = r * min(1.0, 0.45 + 5 * t, 0.5 + 5 * (1 - t))
            q += 0.45 * math.sin(i * 0.75 - phase)
            c = cols[part]
            if 0.66 < t < 0.76:
                c = cols["mark"]
            elif i % 3 == 0:
                c = tuple(int(v * 0.88) for v in c)
            k = max(1, int(round(q if part != "top" else q * 0.45)))
            pygame.draw.circle(surf, c, (int(round(x)), int(round(y + dy))), k)


def draw_cricket(surf, x, y, d, up):
    """A mole cricket, 30 px, nose d-ward and `up` px higher than its tail."""
    body, dark, legs = (122, 84, 48), (84, 56, 32), (70, 46, 28)
    for i in range(-13, 14):
        t = (i + 13) / 26
        cy = y - int(round(up * (t - 0.5)))
        h = 4 if t < 0.6 else 5 if t < 0.85 else 3
        pygame.draw.line(surf, dark if (t < 0.6 and i % 3 == 0) or 0.6 < t < 0.66 else body,
                         (x + d * i, cy - h), (x + d * i, cy + h - 1))
    for i, k in ((-6, 5), (0, 5), (10, 6)):
        cy = y - int(round(up * i / 26))
        pygame.draw.line(surf, legs, (x + d * i, cy + 3), (x + d * (i + k - 3), cy + 8),
                         4 if i == 10 else 2)
    pygame.draw.line(surf, legs, (x - d * 13, y + up // 2), (x - d * 20, y + up // 2 - 3))


def sheet():
    from modules import load_module
    from modules.antfarm import hollows as HO
    from modules.antfarm import palette as PAL
    from modules.antfarm.ants import Ant, surface_normal
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    font = pygame.font.Font(None, 28)
    C.SEASONS_ON = False
    C.HOLLOWS_ON = False
    m = load_module("antfarm", {"seed": 5, "save_path": None, "new_world": True, "data_dir": "data",
                                "sky_at": "2026-06-21T12:00:00+00:00", "sky_speed": 1.0,
                                "weather_fixed": "clear", "weather_live": False,
                                "touch": {"gestures": "fallback"},
                                "location": {"lat": 51.5, "lon": 0.0}})
    m.start()
    w, col = m.world, m.colony
    for s in range(400):                    # a place without stones for a room and a route
        rng = random.Random(s)
        rx = rng.randint(300, 900)
        ry = w.surface[rx] + 60
        _, room = HO.shape("cave", rng)
        room = [(rx + a, ry + b) for a, b in room]
        left = min(x for x, y in room if y == ry)
        pts = route(rng, left, ry, 1, "visit")
        tube, seen = [], set(room)
        for k, (x, y) in enumerate(pts):
            for dx, dy in DISC:
                c = (int(round(x)) + dx, int(round(y)) + dy)
                if c not in seen and c[1] < C.GRID_H:
                    seen.add(c)
                    tube.append((c, k))
        if all(0 <= c[0] < C.GRID_W and w.material(*c) in W.DIGGABLE
               for c in room + [c for c, _ in tube]):
            break
    else:
        raise SystemExit("no place")
    print("seed", s, "route", len(pts), "cells", len(tube))
    n = len(pts)
    cw, ch, z = 440, 300, 4
    out = pygame.Surface((3 * (cw + 12) + 12, 3 * (ch + 42) + 8))
    out.fill((32, 34, 40))
    for c in room:
        w.set_cell(*c, W.TUNNEL)
    floor = [c for c in room if not w.is_open(c[0], c[1] + 1)]
    for x, y in rng.sample(floor, 6):
        a = Ant("worker", x, y, rng.choice((0, 4)), C.WORKER_SPEED, rng, w)
        a.normal = a.prev_n = surface_normal(w, x, y)
        col.workers.append(a)

    def stage(i):
        """0 half way, sealed; 1 broken in; 2 later, the far part falling in."""
        head = int(n * 0.72) if i == 0 else n - 1
        for c, k in tube:
            if i < 2 and k <= head:
                w.set_cell(*c, W.HOLLOW if i == 0 else W.TUNNEL)
            elif i == 2 and n - 1 - k > KEEP + 8:
                w.set_cell(*c, W.SPOIL, w.fill_shade(*c))
        col.version += 1
        return head

    for i in range(3):
        head = stage(i)
        at = [(2 * x + 1, 2 * y + 1) for x, y in pts]
        mx, my = at[max(0, head - (10 if i < 2 else 30))]
        m.renderer.draw(screen, (int(mx) - 100, int(my) - 60, 200, 120, z))
        base = screen.subsurface((400 - cw // 2, 240 - ch // 2, cw, ch)).copy()
        for r, (label, look) in enumerate(LOOKS):
            view = base.copy()
            if i < 2:
                small = pygame.Surface((cw // z + 1, ch // z + 1))
                small.fill(C.COLORKEY)
                ox, oy = int(mx) - cw // z // 2, int(my) - ch // z // 2
                way = []
                for j in range(2 * LENGTH + 1):
                    f = max(0.0, head - LENGTH + j / 2)
                    p, q = at[int(f)], at[min(n - 1, int(f) + 1)]
                    way.append((p[0] + (q[0] - p[0]) * (f % 1) - ox,
                                p[1] + (q[1] - p[1]) * (f % 1) - oy))
                if look == "cricket":
                    (x0, y0), (x1, y1) = way[8], way[-1]
                    draw_cricket(small, int(x0 + x1) // 2, int(y0 + y1) // 2, 1, int(y0 - y1))
                else:
                    draw_worm(small, way, 1.0, PAL.BIG_PREY["worm"] if look == "worm" else PALE,
                              2.6 if look == "worm" else 1.6)
                big = pygame.transform.scale(small, (small.get_width() * z, small.get_height() * z))
                big.set_colorkey(C.COLORKEY)
                view.blit(big, (0, 0))
            x, y = 12 + i * (cw + 12), 8 + r * (ch + 42)
            text = label if i == 0 else ("breaking into a side room", "later: the far part falls in")[i - 1]
            out.blit(font.render(text, True, (235, 235, 235)), (x, y + 8))
            out.blit(view, (x, y + 34))
    pygame.image.save(out, os.path.join(HERE, "phase-18-block-2.png"))


if __name__ == "__main__":
    measure(sys.argv[1:]) if len(sys.argv) > 1 else sheet()
