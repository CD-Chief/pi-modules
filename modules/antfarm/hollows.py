"""Old hollows (phase 18 block 1): sealed holes in the soil of a new world. No pygame.

A hollow is a record of world.hollows:
{"kind": "root", "burrow" or "cave", "cells": [(x, y)], "tunnel": int, "seeds": [(x, y)],
"husk": (x, y) or None, "open": bool, "by": (x, y) or None, "room": bool}. The tube's cells
come first in cells and "tunnel" counts them. Its cells are W.HOLLOW until somebody digs
beside them. Placing draws from its own stream of the world's seed, never from col.rng."""
import math
import random

from . import config as C
from . import world as W
from .rooms import clay_row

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
