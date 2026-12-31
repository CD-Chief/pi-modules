"""Controlled flooding (phase 17 block 2): after a long heavy rain water stands in the lowest
room for a few hours. The water is a set of cells beside the world, as the puddles are: it
touches no other room and cuts no way to one. No pygame, no draw from col.rng. Cells are x, y."""
from . import config as C
from . import queens as QN
from . import seasons as SE
from .rooms import chamber_cells

_AROUND = ((1, 0), (-1, 0), (0, 1), (0, -1))


def init(col):
    """Runtime state of a colony (flood, flood_year, floods and flood_carried are saved)."""
    col.flood = None            # the running flood, see start()
    col.flood_soak = 0.0        # s of full rain soaked in
    col.flood_try = 0.0         # sim s since the last look whether one starts
    col.flood_year = 0          # colony year of the last one
    col.floods = col.flood_carried = 0      # totals
    col.flood_cells = frozenset()
    col.flood_rev = 0           # bumped when the wet cells change (not saved)
    col.flood_demo = False
    col.flood_fresh = True      # --flood: the first one does not ask for the year
    col.flood_acc = 0.0
    col.flood_key = None        # what flood_cells was made from


def soak(col, dt):
    """Count the rain that has soaked in, as seconds of full rain."""
    rain = col.wx["rain"]
    if rain >= C.SHELTER_RAIN:
        col.flood_soak += rain * dt
    else:
        col.flood_soak -= C.FLOOD_DRY * dt
    col.flood_soak = max(0.0, min(float(C.FLOOD_RAIN_S), col.flood_soak))


def allowed(col):
    """Whether a flood may start now."""
    n = col.nest
    if n is None or not n.opened or col.ended() or getattr(col, "winter", False) \
            or col.flood is not None or col.intruder is not None or n.burrow() is not None \
            or n.home_to is not None or QN.coming(col) \
            or any(q.phase == "enter" for q in col.extra_queens):
        return False
    born = sum(1 for a in col.workers if a.role != "test")
    if born < (C.FLOOD_DEMO_WORKERS if col.flood_demo else C.FLOOD_WORKERS):
        return False
    if not col.flood_demo and (col.flood_soak < C.FLOOD_RAIN_S
                               or col.wx["rain"] < C.SHELTER_END_RAIN):
        return False
    return (col.flood_demo and col.flood_fresh) or col.flood_year != SE.at(col.t)[2]


def _done(col):
    """All finished rooms' indices, a flooded one included."""
    return [i + 1 for i, r in enumerate(col.nest.rooms) if r["done"]]


def lowest(col):
    """The finished room with the deepest floor cell, not the pantry or an extra queen's and
    never the founding chamber; None unless two other rooms stay dry."""
    skip = QN.rooms_taken(col) | {col.pantry()}
    rooms = [i for i in _done(col) if i not in skip and col.nest.rooms[i - 1]["floor"]]
    if not rooms:
        return None
    best = max(rooms, key=lambda i: (max(y for _, y in col.nest.rooms[i - 1]["floor"]), -i))
    dry = 1 + sum(1 for i in _done(col) if i != best and i != col.pantry())
    return best if dry >= 2 else None


def _open_cells(col, i):
    """Open cells of room i (0: the founding chamber); of an unfinished room what is dug."""
    w, n = col.world, col.nest
    if not i:
        cells = n.chamber
    else:
        r = n.rooms[i - 1]
        cells = chamber_cells(w, r) if "seed" in r else r["cells"][r.get("tunnel", 0):]
    return {tuple(c) for c in cells if w.is_open(*c)}


def _rooms(col, room):
    """(source cell, other rooms' cells, most wet cells) for a flood of room, None when the
    room has no open cell."""
    own = _open_cells(col, room)
    if not own:
        return None
    total = len(_open_cells(col, 0)) + sum(len(_open_cells(col, i)) for i in _done(col))
    other = set()
    for i in range(len(col.nest.rooms) + 1):
        if i != room:
            other |= _open_cells(col, i)
    src = max(own, key=lambda c: (c[1], -c[0]))
    return src, other, C.FLOOD_SHARE * total


def basin(world, src, row, most=None):
    """Open cells joined to src at or below `row` (sides and up and down, not corners). With
    most the search stops once it holds more."""
    seen, todo = {src}, [src]
    while todo and (most is None or len(seen) <= most):
        x, y = todo.pop()
        for dx, dy in _AROUND:
            c = (x + dx, y + dy)
            if c not in seen and c[1] >= row and world.is_open(*c):
                seen.add(c)
                todo.append(c)
    return seen


def _cuts(col, room, wet):
    """Whether the water cuts another finished room off from the shaft."""
    w = col.world
    seen = {tuple(c) for c in col.nest.shaft if w.is_open(*c) and tuple(c) not in wet}
    todo = list(seen)
    while todo:
        x, y = todo.pop()
        for dx, dy in _AROUND:
            c = (x + dx, y + dy)
            if c not in seen and c not in wet and w.is_open(*c):
                seen.add(c)
                todo.append(c)
    for i in [0] + _done(col):
        if i != room:
            cells = _open_cells(col, i)
            if cells and not cells & seen:
                return True
    return False


def levels(col, room):
    """The wet cells per level, lowest first, while they stay under FLOOD_SHARE of the rooms'
    cells, reach no other room and cut no way to one; [] with fewer than FLOOD_MIN_ROWS."""
    got = _rooms(col, room)
    if got is None:
        return []
    src, other, most = got
    out = []
    for row in range(src[1], 0, -1):
        wet = basin(col.world, src, row, most)
        if len(wet) > most or wet & other:
            break
        out.append(wet)
    while out and _cuts(col, room, out[-1]):
        out.pop()
    return out if len(out) >= C.FLOOD_MIN_ROWS else []


def refuge(col, room):
    """Where the brood and the queen go: her pile, or when that is the flooded room the deepest
    dry room that is not the pantry or an extra queen's, else 0."""
    h = col.home()
    if h != room:
        return h
    skip = QN.rooms_taken(col) | {col.pantry(), room}
    rooms = [i for i in _done(col) if i not in skip and col.nest.rooms[i - 1]["floor"]]
    if not rooms:
        return 0
    return max(rooms, key=lambda i: (max(y for _, y in col.nest.rooms[i - 1]["floor"]), -i))


def start(col):
    """Flood the lowest room if it can hold water. True when it starts."""
    room = lowest(col)
    wets = levels(col, room) if room is not None else []
    if not wets:
        return False
    col.flood = {"room": room, "to": refuge(col, room), "state": "rise", "level": 1,
                 "rows": len(wets), "top": 1, "t": 0.0, "wait": 0.0}
    col.flood_year = SE.at(col.t)[2]
    col.floods += 1
    col.flood_fresh = False
    cells = _open_cells(col, room)
    xs, ys = sorted(c[0] for c in cells), sorted(c[1] for c in cells)
    col.events.emit("flood", xs[len(xs) // 2], ys[len(ys) // 2])
    return True


def step(col, dt):
    """One update: count the rain, try to start."""
    soak(col, dt)
    if col.flood is None:
        col.flood_try += dt
        if col.flood_try >= C.FLOOD_TRY_S:
            col.flood_try = 0.0
            if allowed(col):
                start(col)
