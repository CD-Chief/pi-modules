"""The beetle's burrow (phase 16 block 4): its line into a room, and how it closes. No pygame.

The record lies in nest.spurs, so it is saved with the nest and the ants pack it like an old
side passage. Its cells are stored room end first and hold only what the beetle may dig."""
import math

from . import config as C
from . import rooms as RM
from . import world as W

SPOIL_CLEAR = 8         # columns beside the mouth free of keeps and spoil
ROOM_COLUMNS = 18       # open columns a room needs to take the beetle
FAR_GAP = 4             # columns it stops short of the far end
ABOVE_FLOOR = 3         # rows the middle of the line lies above the floor
ALL_S = 300.0           # sim s after the deadline when ants no longer hold it open
FALL_S = 0.5            # sim s between two cells that fall in by themselves

_R2 = C.BURROW_R * C.BURROW_R + 1
_DISC = [(dx, dy) for dy in range(-C.BURROW_R, C.BURROW_R + 1)
         for dx in range(-C.BURROW_R, C.BURROW_R + 1) if dx * dx + dy * dy <= _R2]


def _chamber(world, nest, i):
    """Open chamber cells of pile i (0: the founding chamber), its tunnel left out."""
    if i == 0:
        cells = nest.chamber
    else:
        r = nest.rooms[i - 1]
        if "seed" in r:
            cells = RM.chamber_cells(world, r)
        else:
            cells = r["cells"][r.get("tunnel", 0):]
    return [c for c in cells if world.is_open(*c)]


def _forbidden(col):
    """Cells the disc may not cover."""
    n = col.nest
    out = set(n.shaft)
    out.update(n.plug)
    for e in n.exits:
        out.update(e["cells"])
        out.update(e["plug"])
    keep = {col.home(), col.pantry() or None, n.home_to}
    keep.discard(None)
    for i in keep:
        out.update(n.chamber if i == 0 else n.rooms[i - 1]["cells"])
    for r in n.rooms:
        if not r["done"]:
            out.update(r["cells"])
    return out


def _cover(col, x, y, bad, seen, cells, at, s):
    """Add the solid cells the disc at (x, y) covers to cells, and s (the way along the
    line) to at. False when it may not be there."""
    w, ground = col.world, col.nest.ground
    cx, cy = int(round(x)), int(round(y))
    low = RM.clay_row()
    for dx, dy in _DISC:
        px, py = cx + dx, cy + dy
        if not (1 <= px < C.GRID_W - 1) or py >= C.GRID_H or py > low:
            return False
        if py < 0 or (px, py) in bad or w.material(px, py) == W.STONE:
            return False
        if any(0 <= qy < C.GRID_H and w.material(qx, qy) == W.HOLLOW     # never breaks in
               for qx, qy in ((px, py), (px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1))):
            return False
        if py >= ground[px] and w.is_solid(px, py) and (px, py) not in seen:
            seen.add((px, py))
            cells.append((px, py))
            at.append(s)
    return True


def trace(col, x0, angle, d):
    """The burrow from the surface of column x0, `angle` degrees down, d-ward, or None.
    points: the mouth, the break-in, the end of the straight line, then along the floor.
    at: for each cell how far along the points the disc first covers it."""
    w, n = col.world, col.nest
    if not (SPOIL_CLEAR <= x0 < C.GRID_W - SPOIL_CLEAR):
        return None
    for x in range(x0 - SPOIL_CLEAR, x0 + SPOIL_CLEAR + 1):
        if n.in_keep(x) or w.material(x, n.ground[x] - 1) == W.SPOIL:
            return None
    bad = _forbidden(col)
    rooms = {}
    for i in [0] + col.finished():
        for c in _chamber(w, n, i):
            rooms[c] = i
    y0 = n.ground[x0]
    ux = d * math.cos(math.radians(angle))
    uy = math.sin(math.radians(angle))
    seen, cells, at = set(), [], []
    room = None
    for k in range(C.BURROW_LEN[1] + 1):
        x, y = x0 + ux * k, y0 + uy * k
        if not _cover(col, x, y, bad, seen, cells, at, float(k)):
            return None
        cx, cy = int(round(x)), int(round(y))
        for dx, dy in _DISC:
            room = rooms.get((cx + dx, cy + dy))
            if room is not None:
                break
        if room is not None:
            break
    if room is None or k < C.BURROW_LEN[0]:
        return None
    floor = {}
    for cx, cy in _chamber(w, n, room):
        floor[cx] = max(cy, floor.get(cx, 0))
    if len(floor) < ROOM_COLUMNS:
        return None
    points = [(float(x0), float(y0)), (x, y)]
    low = max(floor.values()) - ABOVE_FLOOR
    run = float(k)
    while y < low:
        step = min(1.0, (low - y) / uy)
        x, y, run = x + ux * step, y + uy * step, run + step
        if not _cover(col, x, y, bad, seen, cells, at, run):
            return None
    points.append((x, y))
    end = max(floor) - FAR_GAP if d > 0 else min(floor) + FAR_GAP
    cx, cy = int(round(x)), y
    if (end - cx) * d < 1:
        return None
    while (end - cx) * d >= 1:
        cx += d
        px, py = points[-1]
        want = floor.get(cx, int(round(cy)) + ABOVE_FLOOR) - ABOVE_FLOOR
        cy += max(-1.0, min(1.0, want - cy))
        run += math.hypot(cx - px, cy - py)
        if not _cover(col, cx, cy, bad, seen, cells, at, run):
            return None
        points.append((float(cx), float(cy)))
    return {"points": points, "cells": cells, "at": at, "room": room}


def find(col, rng):
    """One random try: (x0, angle, d, trace) or None."""
    from .workers import entrance_x
    side = rng.choice((1, -1))
    x0 = entrance_x(col.nest) + side * rng.randint(*C.BURROW_NEAR)
    angle = rng.uniform(*C.BURROW_ANGLE)
    d = rng.choice((1, -1))
    t = trace(col, x0, angle, d)
    return None if t is None else (x0, angle, d, t)


def record(nest, traced):
    """Put the burrow of a traced line into nest.spurs and return it."""
    cells = traced["cells"]
    mouth = [x for x, y in cells if y == nest.ground[x]]
    if not mouth:
        mouth = [int(round(traced["points"][0][0]))]
    b = {"cells": list(reversed(cells)), "room": traced["room"], "done": True, "fill": False,
         "beetle": True, "keep": (min(mouth) - 1, max(mouth) + 1), "t": 0.0}
    nest.spurs.append(b)
    return b


def pack(col, x, y):
    """Close one cell: grass on the old ground row, else spoil."""
    w, ground = col.world, col.nest.ground
    b = col.nest.burrow()
    if b is not None and y == ground[x] and (x, y) in b["cells"]:
        w.set_cell(x, y, W.GRASS, (x * 7 + y) % W.VARIANTS[W.GRASS])
    else:
        w.set_cell(x, y, W.SPOIL, w.fill_shade(x, y))
    col.lift()
    col.version += 1


def _fall_cell(col, b, force):
    """The next cell that falls in by itself; ants hold it open until `force`."""
    busy = set() if force else {(a.x, a.y) for a in col.bodies()}
    for c in b["cells"]:
        c = tuple(c)
        if col.world.is_open(*c):
            return None if c in busy else c
    return None


def step(col, dt):
    """Once the burrow fills: after BURROW_OPEN_S cells fall in by themselves."""
    n = col.nest
    b = n.burrow() if n is not None else None
    if b is None or not b["fill"]:
        return
    before = b["t"]
    b["t"] = before + dt
    over = b["t"] - C.BURROW_OPEN_S
    if over > 0:
        due = int(over / FALL_S) - int(max(0.0, before - C.BURROW_OPEN_S) / FALL_S)
        for _ in range(due):
            c = _fall_cell(col, b, over > ALL_S)
            if c is None:
                break
            pack(col, *c)
    if not any(col.world.is_open(*c) for c in b["cells"]):
        n.spurs.remove(b)
        col.backfills += 1
        col.version += 1
