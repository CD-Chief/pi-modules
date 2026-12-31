"""An earthworm that digs through the soil (phase 18 block 2). No pygame.

It comes up from under the picture along a route, and either goes down again or, when it
aims at the nest, breaks in through a side wall and draws back. Its tunnel is a record of
world.hollows of kind "worm"."""
import math

from . import brood as B
from . import config as C
from . import queens as QN
from . import workers as WK
from . import world as W

DISC = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Route:
    """points one cell apart from under the picture; cells [(cell, index along points)]."""
    __slots__ = ("points", "cells", "visit")

    def __init__(self, points, cells, visit):
        self.points, self.cells, self.visit = points, cells, visit

    def point(self, s):
        """Where the body is s cells along the route (clamped to its ends)."""
        pts = self.points
        s = max(0.0, min(len(pts) - 1.0, s))
        i = min(len(pts) - 2, int(s))
        f = s - i
        a, b = pts[i], pts[i + 1]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f


def path(rng, x, y, d, visit):
    """Points one cell apart from under the picture, d-ward: up to (x, y) and down again, or
    for a visit level up to (x, y), where it ends."""
    px, py = x - d * rng.randint(*C.WORM_SPAN), C.GRID_H + 2.0
    out = (x + d * rng.randint(*C.WORM_SPAN), C.GRID_H + 6.0)
    goals = [(x, y), out]
    if visit:
        px -= d * C.WORM_LEVEL
        goals = [(x - d * rng.randint(20, C.WORM_LEVEL), y + rng.randint(0, 6)), (x, y)]
    a = math.atan2(goals[0][1] - py, goals[0][0] - px)
    pts, bend = [(px, py)], 0.0
    for n, (gx, gy) in enumerate(goals):
        near = 1.5 if (gx, gy) == (x, y) else 6
        for _ in range(600):
            if math.hypot(gx - px, gy - py) < near or (py > C.GRID_H + 2 and len(pts) > 20):
                break
            if n and visit and (gx - px) * d < 0:
                break
            bend = max(-0.5, min(0.5, bend + rng.uniform(-0.12, 0.12)))
            want = math.atan2(gy - py, gx - px) + (bend if near > 2 else 0.0)
            turn = (want - a + math.pi) % (2 * math.pi) - math.pi
            a += max(-C.WORM_TURN, min(C.WORM_TURN, turn))
            px, py = px + math.cos(a), py + math.sin(a)
            pts.append((px, py))
    return pts


def forbidden(col, skip=None):
    """(cells it keeps a wall of one cell from, soil under floors it may not dig). skip: a
    record of world.hollows that does not count (its own tunnel)."""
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
        if h is not skip:
            shut.update(h["cells"])
    return shut, under


def passages(col, zones=None):
    """Open cells of the ways between rooms it may cross: tunnels of finished rooms and done
    side passages (never the shaft or an entrance)."""
    n, w = col.nest, col.world
    out = [tuple(c) for r in n.rooms if r["done"] for c in r["cells"][:r.get("tunnel", 0)]]
    out += [tuple(c) for sp in n.spurs if sp["done"] and not sp.get("beetle")
            for c in sp["cells"]]
    shut, _ = zones or forbidden(col)
    return sorted(c for c in out if w.is_open(*c) and c not in shut)


def walls(col, zones=None):
    """(cell, side) of the open cells it may break in at: side walls of passages and of rooms
    without queen, brood or store; side +1: it comes from the west."""
    w = col.world
    zones = zones or forbidden(col)
    shut = zones[0]
    cells = set(passages(col, zones))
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


def refused(world, c, zones):
    """Why the worm may not have cell c in its tunnel, or None."""
    shut, under = zones
    x, y = c
    if not C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE:
        return "edge"
    if y < world.surface[x] + C.WORM_TOP:
        return "top"
    if world.material(x, y) == W.STONE:
        return "stone"
    if c in shut or any((x + a, y + b) in shut for a, b in DISC):
        return "shut"
    if c in under and not world.is_open(x, y):
        return "floor"
    return None


def cover(col, pts, zones=None, stop=False):
    """([(cell, index along the route)], [index of each touch of the nest]) or (None, why).
    stop: end at the first touch."""
    w = col.world
    zones = zones or forbidden(col)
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
            why = refused(w, c, zones)
            if why:
                return None, why
            if w.is_open(*c):
                touch.append(k)
                continue
            if any(w.is_open(c[0] + a, c[1] + b) for a, b in N4):
                touch.append(k)
            out.append((c, k))
    return out, touch


def _at_wall(col, pts, k, aims):
    """Whether the disc at point k touches an allowed side wall."""
    cx, cy = int(round(pts[k][0])), int(round(pts[k][1]))
    open_ = {c for c, _ in aims}
    return any((cx + dx + e, cy + dy) in open_ for dx, dy in DISC for e in (-1, 0, 1))


def find(col, rng, visit):
    """One random try of a route, or None."""
    zones = forbidden(col)
    if visit:
        aims = walls(col, zones)
        if not aims:
            return None
        (x, y), d = rng.choice(aims)
    else:
        d = rng.choice((1, -1))
        x = WK.entrance_x(col.nest) + rng.randint(-C.WORM_NEAR, C.WORM_NEAR)
        x = max(0, min(C.GRID_W - 1, x))
        y = col.world.surface[x] + rng.randint(*C.WORM_DEPTH)
    pts = path(rng, x, y, d, visit)
    cells, touch = cover(col, pts, zones, visit)
    if cells is None:
        return None
    if visit:
        if not touch or not _at_wall(col, pts, touch[0], aims):
            return None
        pts = pts[:touch[0] + 1]
    elif pts[-1][1] < C.GRID_H or touch:
        return None
    if len(pts) < 2 or not cells:
        return None
    return Route(pts, cells, visit)
