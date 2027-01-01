"""An earthworm that digs through the soil (phase 18 block 2). No pygame.

It comes up from under the picture along a route, and either goes down again or, when it
aims at the nest, breaks in through a side wall and draws back. Its tunnel is a record of
world.hollows of kind "worm"."""
import math
import random

from . import brood as B
from . import config as C
from . import hollows as HO
from . import queens as QN
from . import workers as WK
from . import world as W
from .seasons import indoors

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
    keep = {col.home(), n.home_to, col.warm_room(), *(col.pantries() or [0])} | QN.rooms_taken(col)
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


# The tunnel

def extend(world, h, cells):
    """Add the solid cells [(cell, index)] to the tunnel h. Sealed, they become HOLLOW; the
    first one beside an open cell of the nest opens the whole tunnel."""
    own = set(h["cells"])
    new = []
    for c, k in cells:
        if c not in own and world.is_solid(*c):
            own.add(c)
            new.append(c)
            h["cells"].append(c)
            h["at"].append(k)
    h["tunnel"] = len(h["cells"])
    if h["open"]:
        for c in new:
            world.set_cell(*c, W.TUNNEL)
        world.hollow_open.update(new)
        return
    for c in new:
        world.swap(*c, W.HOLLOW)
    for x, y in new:
        for a, b in N4:
            if world.is_open(x + a, y + b):
                world._open_hollow((x, y), (x + a, y + b))
                return


def _beside(world, h):
    """[(index into cells, open cell beside it that is not its own)]."""
    own = set(h["cells"])
    out = []
    for i, (x, y) in enumerate(h["cells"]):
        for a, b in N4:
            c = (x + a, y + b)
            if c not in own and world.is_open(*c):
                out.append((i, c))
    return out


def contacts(world, h):
    """Indices of its cells with an open cell on a side that is not its own."""
    return sorted({i for i, _ in _beside(world, h)})


def mark(col, h):
    """Side passages that lead to the tunnel are never packed."""
    by = {c for _, c in _beside(col.world, h)}
    for sp in col.nest.spurs:
        if any(tuple(c) in by for c in sp["cells"]):
            sp["hollow"] = True


def _drop(world, h, i):
    c = h["cells"].pop(i)
    h["at"].pop(i)
    h["tunnel"] = len(h["cells"])
    world.hollow_open.discard(c)
    return c


def _nest_cells(nest):
    out = set(nest.chamber) | set(nest.shaft)
    for r in list(nest.rooms) + list(nest.exits) + list(nest.spurs):
        out.update(tuple(c) for c in r["cells"])
    return out


def _loose(col, h):
    """[(cells of the way from the nearest contact, index)] of an open tunnel's cells that
    are too far to be kept."""
    ends = [h["at"][i] for i in contacts(col.world, h)]
    out = []
    for i, k in enumerate(h["at"]):
        d = min((abs(k - e) for e in ends), default=C.GRID_W)
        if d > C.WORM_KEEP:
            out.append((d, i))
    return out


def falling(col, h):
    """Whether cells of the tunnel are still to fall."""
    return bool(_loose(col, h)) if h["open"] else bool(h["cells"])


def fall(col, h):
    """One cell of the tunnel falls in. True when it did (never onto an ant or an item)."""
    w = col.world
    if not h["cells"]:
        return False
    if not h["open"]:
        i = min(range(len(h["at"])), key=h["at"].__getitem__)
        c = _drop(w, h, i)
        w.swap(*c, W.SPOIL, w.fill_shade(*c))
        return True
    nest = _nest_cells(col.nest)
    for i in reversed(range(len(h["cells"]))):     # the nest has made these its own
        if h["cells"][i] in nest:
            _drop(w, h, i)
    mark(col, h)
    loose = _loose(col, h)
    col.worm_left[id(h)] = bool(loose)
    if not loose:
        return False
    far, i = max(loose)
    busy = {(a.x, a.y) for a in col.bodies()} | {(it["x"], it["y"]) for it in col.items}
    if any(h["cells"][j] in busy for d, j in loose if d >= far):
        return False
    c = _drop(w, h, i)
    w.set_cell(*c, W.SPOIL, w.fill_shade(*c))
    col.version += 1
    return True


def new_tunnel():
    """An empty record of kind "worm" for world.hollows."""
    return dict(HO.record("worm", [], []), at=[], t=0.0)


# The visit

class Worm:
    __slots__ = ("route", "s", "state", "hole", "x", "y", "timer", "told")

    def __init__(self, route, hole):
        self.route, self.hole = route, hole
        self.s = 0.0                # how far along the route its head is, cells
        self.state = "dig"          # or "back"
        self.x = self.y = 0
        self.timer = 0.0            # sim s since the last bite
        self.told = False


def init(col):
    """Runtime state of a colony (the worm itself is not saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.worm = None
    col.worm_rng = random.Random(seed ^ C.WORM_MIX)
    col.worm_wait = col.worm_rng.uniform(*C.WORM_FIRST_S)
    col.worm_tries = 0
    col.worm_acc = 1.0              # sim s since the last try for a route
    col.worm_kind = None            # True a visit, False past, None not chosen
    col.worm_demo = False
    col.worm_left = {}              # id of an opened tunnel: still to fall, as last worked out
    col.worms = 0


def demo(col):
    """--worm: one comes at once, again and again (checks)."""
    col.worm_demo = True
    col.worm_wait = 0.0


def tunnels(col):
    return [h for h in col.world.hollows if h["kind"] == "worm"]


def allowed(col):
    """Whether a worm may come."""
    if not (col.world.worms or col.worm_demo) or col.ended() or col.nest is None \
            or not col.nest.opened:
        return False
    if indoors(col) or col.rain_plug or col.intruder is not None or col.nest.burrow() is not None \
            or col.flood is not None or col.flight is not None or col.worm is not None:
        return False
    return not any(_still(col, h) for h in tunnels(col))


def _still(col, h):
    """falling(), without walking an opened tunnel every tick: worked out once, then by
    fall."""
    if not h["open"]:
        return bool(h["cells"])
    left = col.worm_left.get(id(h))
    if left is None:
        left = col.worm_left[id(h)] = falling(col, h)
    return left


def _come(col, dt):
    if not allowed(col):
        return
    if col.worm_wait > 0.0:
        col.worm_wait -= dt
        return
    col.worm_acc += dt
    if col.worm_acc < 1.0:
        return
    col.worm_acc = 0.0
    rng = col.worm_rng
    if col.worm_kind is None:
        kept = sum(1 for h in tunnels(col) if h["open"])
        col.worm_kind = (bool(walls(col)) and kept < C.WORM_KEPT
                         and (col.worm_demo or rng.random() < C.WORM_VISIT_P))
    route = find(col, rng, col.worm_kind)
    if route is not None:
        spawn(col, route)
        return
    col.worm_tries += 1
    if col.worm_tries >= C.WORM_TRIES:
        col.worm_tries = 0
        col.worm_kind = None
        col.worm_wait = C.WORM_DEMO_GAP_S if col.worm_demo else C.WORM_RETRY_S
        col.worm_acc = 1.0


def spawn(col, route):
    hole = new_tunnel()
    col.world.hollows.append(hole)
    col.worm = Worm(route, hole)
    col.worms += 1
    col.worm_tries = 0
    col.worm_kind = None
    col.worm_acc = 1.0
    _place(col.worm)
    return col.worm


def _place(s):
    x, y = s.route.point(s.s)
    s.x = max(0, min(C.GRID_W - 1, int(round(x))))
    s.y = max(0, min(C.GRID_H - 1, int(round(y))))


def _bite(col, s):
    """Dig on by one bite; turns it back when a cell may not be dug."""
    w, end = col.world, len(s.route.points) - 1
    head = s.s + C.WORM_BITE_S * C.WORM_DIG
    own = set(s.hole["cells"])
    new = [(c, k) for c, k in s.route.cells
           if s.s < k <= head and c not in own and w.is_solid(*c)]
    if new:
        zones = forbidden(col, skip=s.hole)
        if any(refused(w, c, zones) or w.material(*c) not in W.DIGGABLE
               or w.material(*c) == W.HOLLOW for c, _ in new):
            s.state, s.timer = "back", 0.0
            return
        extend(w, s.hole, new)
        if s.hole["open"]:
            mark(col, s.hole)
    s.s = head
    if not s.told and head >= end / 3:
        s.told = True
        _place(s)
        col.events.emit("worm", s.x, s.y, s)
    if s.route.visit and head >= end:
        s.s, s.state, s.timer = float(end), "back", 0.0


def _gone(col):
    col.worm = None
    col.worm_wait = (C.WORM_DEMO_GAP_S if col.worm_demo
                     else col.worm_rng.uniform(*C.WORM_GAP_S))


def _move(col, dt):
    s = col.worm
    if s.state == "dig":
        s.timer += dt
        while s.state == "dig" and s.timer >= C.WORM_BITE_S:
            s.timer -= C.WORM_BITE_S
            _bite(col, s)
        if not s.route.visit and s.s >= len(s.route.points) - 1 + C.WORM_LEN:
            _gone(col)
            return
    else:
        s.s -= C.WORM_BACK * dt
        if s.s <= 0.0:
            _gone(col)
            return
    _place(s)


def _age(col, dt):
    """The tunnels the worm has left fall in; an empty record goes."""
    w = col.world
    live = None if col.worm is None else col.worm.hole
    stand = C.WORM_DEMO_STAND_S if col.worm_demo else C.WORM_STAND_S
    empty = False
    for h in w.hollows:
        if h["kind"] != "worm" or h is live:
            continue
        was = h["t"]
        h["t"] = was + dt
        # opened tunnels fall some cells at once (each time builds new nav fields); a
        # finished stump is only looked at now and then
        n = C.WORM_FALL_N if h["open"] else 1
        every = n * C.WORM_FALL_S
        if h["open"] and col.worm_left.get(id(h)) is False:
            every = C.WORM_CHECK_S
        if h["t"] >= stand and (was < stand
                                or int((h["t"] - stand) / every)
                                > int((was - stand) / every)):
            if col.nest is not None:
                for _ in range(n):
                    if not fall(col, h):
                        break
        empty = empty or not h["cells"]
    if empty and not w.breaches and not any(a.task == "explore" for a in col.workers):
        for i in range(len(w.hollows)):
            col.nav.cache.pop(("hollow", i), None)
        col.worm_left.clear()       # keyed by id
        w.hollows[:] = [h for h in w.hollows if h["cells"] or h["kind"] != "worm" or h is live]


def step(col, dt):
    """Before hollows.step, which clears world.breaches."""
    w = col.world
    if col.nest is not None:
        for i in w.breaches:
            if w.hollows[i]["kind"] == "worm":
                mark(col, w.hollows[i])     # a digger may have opened it
    _age(col, dt)
    if col.worm is None:
        _come(col, dt)
    else:
        _move(col, dt)
