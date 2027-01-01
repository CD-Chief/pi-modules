"""Old hollows (phase 18 block 1): sealed holes in the soil of a new world. No pygame.

A hollow is a record of world.hollows:
{"kind": "root", "burrow" or "cave", "cells": [(x, y)], "tunnel": int, "seeds": [(x, y)],
"husk": (x, y) or None, "open": bool, "by": (x, y) or None, "room": bool}. The tube's cells
come first in cells and "tunnel" counts them. Its cells are W.HOLLOW until somebody digs
beside them. Placing draws from its own stream of the world's seed, never from col.rng."""
import math
import random

from . import config as C
from . import intruder as IN
from . import rooms as RM
from . import store as ST
from . import workers as WK
from . import world as W
from .nav import arrived
from .rooms import clay_row

EXPLORERS = ("nurse", "idle", "dig")
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _disc(out, x, y, r):
    n = int(math.ceil(r))
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            if dx * dx + dy * dy <= r * r:
                out.add((int(round(x)) + dx, int(round(y)) + dy))


def _tube(out, rng, x, y, angle, length, r0, r1):
    """A winding tube down from (x, y); returns its points."""
    pts, bend = [], 0.0
    for k in range(length):
        bend = max(-0.5, min(0.5, bend + rng.uniform(-0.16, 0.16)))
        x += math.cos(angle + bend)
        y += math.sin(angle + bend)
        _disc(out, x, y, r0 + (r1 - r0) * k / max(1, length - 1))
        pts.append((x, y))
    return pts


def _chamber(out, rng, hw, up, down, wave):
    """A room round (0, 0): a wavy roof over a nearly flat floor."""
    p1, p2 = rng.uniform(0, 6), rng.uniform(0, 6)
    for x in range(-hw, hw + 1):
        t = math.sqrt(max(0.0, 1.0 - (x / (hw + 0.5)) ** 2))
        roof = up * t * (1.0 + wave * math.sin(x * 0.45 + p1))
        floor = down * min(1.0, 1.6 * t) + 0.6 * math.sin(x * 0.3 + p2)
        for y in range(-int(round(roof)), int(round(floor)) + 1):
            out.add((x, y))


def pieces(cells):
    """The sets of cells joined by their sides, the largest first."""
    left, out = set(cells), []
    while left:
        front = [min(left)]
        left.remove(front[0])
        piece = set(front)
        while front:
            x, y = front.pop()
            for dx, dy in N4:
                c = (x + dx, y + dy)
                if c in left:
                    left.remove(c)
                    piece.add(c)
                    front.append(c)
        out.append(piece)
    out.sort(key=lambda p: (-len(p), min(p)))
    return out


def shape(kind, rng):
    """(tube cells, chamber cells) of a hollow round (0, 0), each sorted, together one piece."""
    tube, room = set(), set()
    if kind == "root":              # a rotted root: thin, steep, with one side root
        a = math.pi / 2 + rng.uniform(-0.5, 0.5)
        n = rng.randint(26, 40)
        pts = _tube(tube, rng, 0.0, -n / 2.0, a, n, 1.9, 1.0)
        x, y = pts[rng.randint(n // 4, n // 2)]
        side = rng.choice((1, -1))
        _tube(tube, rng, x, y, math.pi / 2 + side * rng.uniform(0.7, 1.0), rng.randint(10, 16),
              1.3, 1.0)
    elif kind == "burrow":          # an old animal's room with the stump of its way in
        hw = rng.randint(11, 15)
        _chamber(room, rng, hw, rng.uniform(3.5, 4.5), 2.5, 0.05)
        side = rng.choice((1, -1))
        _tube(tube, rng, side * (hw - 3), -2.0, -math.pi / 2 + side * rng.uniform(0.5, 0.9),
              rng.randint(9, 14), 2.0, 1.4)
    else:                           # a small cave: wider, higher, uneven
        _chamber(room, rng, rng.randint(14, 19), rng.uniform(6.0, 8.0), 3.5, 0.18)
    one = pieces(tube | room)[0]
    return sorted((tube - room) & one), sorted(room & one)


def fits(world, cells, taken):
    """The box of the cells when a hollow may lie there, else None."""
    low = clay_row()
    top = C.HOLLOW_DEPTH[0]
    for x, y in cells:
        if not (C.ROOM_EDGE + 2 <= x < C.GRID_W - C.ROOM_EDGE - 2):
            return None
        if y < world.surface[x] + top or y >= low or world.material(x, y) == W.STONE:
            return None
    xs, ys = [x for x, _ in cells], [y for _, y in cells]
    box = (min(xs), min(ys), max(xs), max(ys))
    g = C.HOLLOW_GAP
    if all(box[0] - g > b[2] or b[0] - g > box[2]
           or box[1] - g > b[3] or b[1] - g > box[3] for b in taken):
        return box
    return None


def _floor(cells):
    """The lowest cell of every column, by column."""
    low = {}
    for x, y in cells:
        low[x] = max(y, low.get(x, 0))
    return sorted(low.items())


def _finds(rng, kind, room):
    """(seed cells, husk cell or None) on floor cells of the chamber, a column each."""
    seeds, husk = 0, False
    if kind == "burrow":
        if rng.random() < 0.7:
            seeds = rng.randint(*C.HOLLOW_SEEDS)
        else:
            husk = rng.random() < 0.5
    elif kind == "cave":
        if rng.random() < 0.5:
            husk = True
        elif rng.random() < 0.3:
            seeds = rng.randint(*C.HOLLOW_SEEDS)
    spots = rng.sample(_floor(room), seeds + husk) if seeds or husk else []
    return sorted(spots[:seeds]), spots[seeds] if husk else None


def record(kind, tube, room, seeds=(), husk=None):
    return {"kind": kind, "cells": list(tube) + list(room), "tunnel": len(tube),
            "seeds": list(seeds), "husk": husk, "open": False, "by": None, "room": False}


def place(world, x0, count=None):
    """Sealed hollows for a new world whose queen lands at column x0."""
    rng = random.Random(world.seed ^ C.HOLLOW_MIX)
    taken = []
    for _ in range(rng.randint(*C.HOLLOW_N) if count is None else count):
        kind = rng.choice(C.HOLLOW_KINDS)
        for _ in range(C.HOLLOW_TRIES):
            tube, room = shape(kind, rng)
            x = x0 + rng.randint(-C.HOLLOW_NEAR, C.HOLLOW_NEAR)
            if not 0 <= x < C.GRID_W:
                continue
            y = world.surface[x] + rng.randint(*C.HOLLOW_DEPTH)
            tube = [(x + a, y + b) for a, b in tube]
            room = [(x + a, y + b) for a, b in room]
            box = fits(world, tube + room, taken)
            if box:
                taken.append(box)
                for c in tube + room:
                    world.set_cell(*c, W.HOLLOW)
                world.hollows.append(record(kind, tube, room, *_finds(rng, kind, room)))
                break


# The break-in

def step(col, dt):
    """After a break-in: tell the director, keep the passage to it open, fetch the husk and
    send explorers; later one more ant now and then while seeds still lie there."""
    w = col.world
    if col.hollow_demo is not None:
        _demo_step(col, dt)
    if w.breaches:
        for i in w.breaches:
            _found(col, i)
        w.breaches.clear()
    i = next((i for i, h in enumerate(w.hollows) if h["open"] and h["seeds"]), None)
    if i is None or col.nest is None:
        col.hollow_acc = 0.0
        return
    col.hollow_acc += dt
    if col.hollow_acc < C.HOLLOW_AGAIN_S:
        return
    col.hollow_acc = 0.0
    if col.rain_plug or any(a.task in ("alarm", "attack", "explore") for a in col.workers):
        return
    call(col, i, 1)


def _found(col, i):
    h, nest = col.world.hollows[i], col.nest
    x, y = h["by"]
    col.events.emit("hollow", x, y)
    if nest is None:
        return
    for sp in nest.spurs:
        if h["by"] in sp["cells"]:
            sp["hollow"] = True         # the way in is never packed
    if h["husk"] is not None:           # cleaners fetch it
        col.add_refuse("husk", h["husk"][0], h["husk"][1], False)
        h["husk"] = None
    col.version += 1
    call(col, i, C.HOLLOW_EXPLORERS)


def call(col, i, most):
    """Up to `most` workers below ground go and look round hollow i, the nearest first."""
    x, y = col.world.hollows[i]["by"]
    surf = col.world.surface
    free = sorted((a for a in col.workers if IN._may_carry(a, EXPLORERS) and a.y >= surf[a.x]),
                  key=lambda a: abs(a.x - x) + abs(a.y - y))
    for a in free[:most]:
        a.task = "explore"
        a.target = (i, -1, -1)          # hollow, the cell it goes to next (-1: none yet)
        a.climb_t = col.rng.uniform(*C.HOLLOW_EXPLORE_S)     # sim s left
        a.timer = 0.0                   # sim s left looking round
        a.stand = None


def _walkable(world, h):
    return [c for c in h["cells"] if world.walk[c[1] * C.GRID_W + c[0]]]


def run(a, dt, col):
    """Task explore: to the hollow, then from cell to cell with a look round at each, taking
    a seed it comes to."""
    w = col.world
    i, gx, gy = a.target
    a.climb_t -= dt
    cells = _walkable(w, w.hollows[i]) if i < len(w.hollows) else []
    if a.climb_t <= 0 or not cells:
        a.climb_t = 0.0
        WK.done(a, col)
        return
    if gx < 0:
        f = col.nav.field(("hollow", i), lambda: [(x, y, 0) for x, y in cells])
        if arrived(w, f.dist, a.x, a.y):
            _next(a, col, i, cells)
        else:
            a.seek(dt, w, col.rng, f.dist, a.speed)
        return
    if (gx, gy) not in cells:           # it has fallen in (a worm's tunnel)
        _next(a, col, i, cells)
        return
    if _take(a, col, w.hollows[i]):
        return
    if a.timer > 0:
        a.timer -= dt
        a.frame = 0
        if a.timer <= 0:
            _next(a, col, i, cells)
    elif a.walk_to(dt, w, col.rng, gx, gy, a.speed) is None:
        a.timer = col.rng.uniform(*C.HOLLOW_LOOK_S)


def _next(a, col, i, cells):
    a.target = (i, *col.rng.choice(cells))
    a.timer = 0.0


def _take(a, col, h):
    """A seed within a cell of the ant goes home with it."""
    for s in h["seeds"]:
        if abs(s[0] - a.x) <= 1 and abs(s[1] - a.y) <= 1 and a.carrying is None:
            h["seeds"].remove(s)
            a.carrying = "seed"
            a.load = ST.found(col.world.seed, {"kind": "seed", "x": s[0], "y": s[1],
                                               "left": 1, "t": col.t})
            a.role = "forage"
            a.trail_t = 0.0
            WK.go_home(a, col)
            col.version += 1
            return True
    return False


# As a room

def adopt(col):
    """An opened burrow or cave becomes a room of the nest, once no room is being dug (a
    new entry would hide the growing one). Too small or cut up, it is left alone. True when
    one was added."""
    nest, w = col.nest, col.world
    if any(not r["done"] for r in nest.rooms):
        return False
    for h in w.hollows:
        if not h["open"] or h["room"] or h["kind"] in ("root", "worm"):
            continue
        h["room"] = True
        site = _site(col, h)
        if site is None:
            continue
        nest.rooms.append(site)
        RM.grow_finish(w, site)
        col.version += 1
        return True
    return False


def _site(col, h):
    """The room of an opened hollow, as a grown site before grow_finish, or None."""
    nest = col.nest
    taken = set(nest.chamber) | set(nest.shaft)
    for r in list(nest.rooms) + list(nest.exits) + list(nest.spurs):
        taken.update(tuple(c) for c in r["cells"])
    free = [c for c in h["cells"] if c not in taken and col.world.is_open(*c)]
    if not free:
        return None
    one = pieces(free)[0]
    tube = [c for c in h["cells"][:h["tunnel"]] if c in one]
    body = [c for c in h["cells"][h["tunnel"]:] if c in one]
    floor = {x for x, y in body if not col.world.is_open(x, y + 1)}     # cut along it: none
    if len(one) < C.HOLLOW_ROOM_CELLS or len(floor) < C.HOLLOW_ROOM_COLS:
        return None
    bx, by = h["by"]
    if not tube:
        body.sort(key=lambda c: (abs(c[0] - bx) + abs(c[1] - by), c))
    xs, ys = [x for x, _ in body], [y for _, y in body]
    wide = max(xs) - min(xs) + 1
    mid = ((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2)
    near = min(RM.parents(nest), key=lambda p: min(
        abs(c[0] - mid[0]) + abs(c[1] - mid[1]) for c in p["cells"]))
    return {"kind": "hollow", "shape": "hollow", "cells": tube + body, "tunnel": len(tube),
            "floor": [], "side": 1 if mid[0] >= bx else -1, "seed": mid,
            "half": [wide / 2, (max(ys) - min(ys) + 1) / 2], "target": len(one),
            "path": near["path"] + wide, "done": False}


# The --hollow flag (checks)

DEMO_DIG_S = 10.0       # sim s between the burrow being there and the wall going


def demo(col):
    """A burrow with seeds comes to lie beside a finished room, and is broken into."""
    col.hollow_demo = {"t": 0.0, "wall": None,
                       "rng": random.Random(col.world.seed ^ C.HOLLOW_MIX ^ 1)}


def _demo_step(col, dt):
    d, nest = col.hollow_demo, col.nest
    if d["wall"] is not None:
        d["t"] -= dt
        if d["t"] <= 0:
            for c in d["wall"]:
                col.world.dig(*c)
            col.hollow_demo = None
            col.version += 1
        return
    d["t"] += dt
    if d["t"] < 1.0 or nest is None or not nest.opened or not col.finished():
        return
    d["t"] = 0.0
    for _ in range(C.HOLLOW_TRIES):
        wall = _demo_try(col, d["rng"])
        if wall is not None:
            d["wall"], d["t"] = wall, DEMO_DIG_S
            col.version += 1
            return


def _demo_try(col, rng):
    """One try: place the burrow one or two cells beside a finished room; the wall cells to
    dig, from the room's side, or None."""
    w = col.world
    room = {c for c in col.nest.rooms[rng.choice(col.finished()) - 1]["cells"] if w.is_open(*c)}
    if not room:
        return None
    side, thick = rng.choice((1, -1)), rng.randint(1, 2)
    y = rng.choice(sorted({y for _, y in room}))
    ax = (max if side > 0 else min)(x for x, yy in room if yy == y)
    tube, body = shape("burrow", rng)
    cells = tube + body
    rows = sorted({b for _, b in body})
    row = rng.choice(rows)
    edge = (min if side > 0 else max)(a for a, b in cells if b == row)
    dx, dy = ax + side * (thick + 1) - edge, y - row
    tube = [(a + dx, b + dy) for a, b in tube]
    body = [(a + dx, b + dy) for a, b in body]
    wall = [(ax + side * k, y) for k in range(1, thick + 1)]
    if not _demo_fits(w, tube + body, wall, room):
        return None
    for c in tube + body:
        w.set_cell(*c, W.HOLLOW)
    floor = [c for c in _floor(body)]
    w.hollows.append(record("burrow", tube, body, sorted(rng.sample(floor, 3))))
    return wall


def _demo_fits(world, cells, wall, room):
    """Solid ground round about: under the surface, above the clay, no stone or other hollow,
    no open cell beside it, and none but the room's nearer than the gap."""
    low, g = clay_row(), C.ROOM_GAP
    for x, y in cells + wall:
        if not (C.ROOM_EDGE + g <= x < C.GRID_W - C.ROOM_EDGE - g):
            return False
        if y < world.surface[x] + C.ROOM_TOP or y >= low:
            return False
        if world.material(x, y) not in W.DIGGABLE or world.material(x, y) == W.HOLLOW:
            return False
    own = set(cells)
    for x, y in cells:
        for dx, dy in N4:
            c = (x + dx, y + dy)
            if c not in own and (world.is_open(*c) or world.material(*c) == W.HOLLOW):
                return False
        for yy in range(y - g, y + g + 1):
            for xx in range(x - g, x + g + 1):
                if world.is_open(xx, yy) and (xx, yy) not in room:
                    return False
    return True
