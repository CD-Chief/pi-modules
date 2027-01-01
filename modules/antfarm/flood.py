"""Controlled flooding (phase 17 block 2): after a long heavy rain water stands in the lowest
room for a few hours. The water is a set of cells beside the world, as the puddles are: it
touches no other room and cuts no way to one. No pygame, no draw from col.rng. Cells are x, y."""
import math

from . import brood as B
from . import config as C
from . import intruder as IN
from . import queens as QN
from . import seasons as SE
from . import winged as WG
from . import workers as WK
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


def demo(col):
    """--flood: the first one at once, without rain or soak (checks)."""
    col.flood_demo = True
    col.flood_try = float(C.FLOOD_TRY_S)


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
    if n is None or not n.opened or col.ended() \
            or (getattr(col, "winter", False) and not col.flood_demo) \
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


def done(col):
    """All finished rooms' indices, a flooded one included."""
    return [i + 1 for i, r in enumerate(col.nest.rooms) if r["done"]]


def lowest(col):
    """The finished room with the deepest floor cell, not the pantry or an extra queen's and
    never the founding chamber; None unless two other rooms stay dry."""
    skip = QN.rooms_taken(col) | set(col.pantries())
    rooms = [i for i in done(col) if i not in skip and col.nest.rooms[i - 1]["floor"]]
    if not rooms:
        return None
    best = max(rooms, key=lambda i: (max(y for _, y in col.nest.rooms[i - 1]["floor"]), -i))
    dry = 1 + sum(1 for i in done(col) if i != best and i not in col.pantries())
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
    total = len(_open_cells(col, 0)) + sum(len(_open_cells(col, i)) for i in done(col))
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
    """Whether the water cuts another finished room off from the shaft. The search walks the
    ground but leaves the sky out, and stops once every room is reached."""
    w = col.world
    surface = [int(v) - 1 for v in w.surface]
    left = [c for c in (_open_cells(col, i) for i in [0] + done(col) if i != room) if c]
    seen = {tuple(c) for c in col.nest.shaft if w.is_open(*c) and tuple(c) not in wet}
    left = [cells for cells in left if not cells & seen]
    todo = list(seen)
    while todo and left:
        x, y = todo.pop()
        for dx, dy in _AROUND:
            c = (x + dx, y + dy)
            if c not in seen and c not in wet and w.is_open(*c) and c[1] >= surface[c[0]]:
                seen.add(c)
                todo.append(c)
                left = [cells for cells in left if c not in cells]
    return bool(left)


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
    skip = QN.rooms_taken(col) | {room, *col.pantries()}
    rooms = [i for i in done(col) if i not in skip and col.nest.rooms[i - 1]["floor"]]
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


def _set_cells(col, cells):
    if cells != col.flood_cells:
        col.flood_cells = cells
        col.flood_rev += 1
        col.refuse_rev += 1
        col.version += 1


def _end(col):
    col.flood = None
    col.flood_key = None
    _set_cells(col, frozenset())


def _drain(f, level):
    f["state"], f["level"], f["top"], f["t"] = "drain", level, level, 0.0


def _cells(col):
    """Make the wet cells again when the level or the world changed. Something dug into the
    water, or too much of it: one row less and it soaks away. False when no water is left."""
    f = col.flood
    key = (f["room"], f["level"], col.world.version)
    if key == col.flood_key:
        return True
    got = _rooms(col, f["room"])
    while got is not None and f["level"] > 0:
        src, other, most = got
        wet = basin(col.world, src, src[1] - f["level"] + 1, most)
        if len(wet) <= most and not wet & other:
            col.flood_key = (f["room"], f["level"], col.world.version)
            _set_cells(col, frozenset(wet))
            return True
        _drain(f, f["level"] - 1)
    return False


def _may_rise(col, level):
    """Above FLOOD_WET rows the water waits until no brood lies in the room, it is not the
    queen's home and she stands clear of it."""
    f = col.flood
    room, q = f["room"], col.queen
    if level <= C.FLOOD_WET:
        return True
    if any(B.pile_of(b, col.nest) == room for b in col.brood):
        return False
    if q.phase == "dead":
        return True
    if col.home() == room:
        return False
    got = _rooms(col, room)
    return got is None or (q.x, q.y) not in basin(col.world, got[0], got[0][1] - level + 1)


def _course(col, dt):
    """The flood's state over dt sim s. False when it is over."""
    f = col.flood
    rain_over = col.wx["rain"] < C.SHELTER_END_RAIN
    f["t"] += dt
    if f["state"] == "rise":
        if f["level"] >= f["rows"] or (rain_over and not col.flood_demo):
            f["state"], f["t"] = "stand", 0.0
        elif f["t"] >= C.FLOOD_ROW_S:
            if _may_rise(col, f["level"] + 1):
                f["level"] += 1
                f["top"], f["t"], f["wait"] = f["level"], 0.0, 0.0
                if f["level"] >= f["rows"]:
                    f["state"] = "stand"
            else:
                f["wait"] += dt
                if f["wait"] >= C.FLOOD_WAIT_S:
                    _drain(f, f["level"])
    elif f["state"] == "stand":
        least, most = C.FLOOD_STAND_S
        if f["t"] >= most or (f["t"] >= least and rain_over):
            _drain(f, f["level"])
    else:
        left = 1.0 - f["t"] / C.FLOOD_SOAK_S
        f["level"] = max(0, min(f["level"], math.ceil(f["top"] * left - 1e-9)))
        if f["level"] <= 0:
            return False
    return True


def _clear_out(col):
    """Call everyone out of the flooded room: the resting and the winged ants, the queen and
    the brood."""
    f, n = col.flood, col.nest
    room, wet = f["room"], col.flood_cells

    def leaving(a, tasks):
        return a.task in tasks and (a.room == room or (a.task != "home" and (a.x, a.y) in wet))

    for a in col.workers:
        if leaving(a, ("home", "settle", "rest")):
            WK.go_home(a, col)
    for a in col.winged:
        if leaving(a, ("home", "settle", "rest")):
            WG.go(col, a)
    to = f["to"] = refuge(col, room)
    q = col.queen
    if col.home() == room and q.phase == "colony" and to != room:
        if n.home_to is None:
            n.home_to = to          # again if she gave up
        if q.task == "rest":
            q.timer = 0.0
    if to == room:
        return
    for a in col.workers:
        if a.task == "move" and a.held is not None and a.target and a.target[0] == room:
            a.target = (to, -1)
    if any(B.pile_of(b, n) == room for b in col.brood):
        IN.call(col, [room], to, C.FLOOD_CARRIERS)


def step(col, dt):
    """One update: count the rain, try to start, or run the flood once a sim second."""
    soak(col, dt)
    if col.flood is None:
        col.flood_try += dt
        if col.flood_try >= C.FLOOD_TRY_S:
            col.flood_try = 0.0
            if allowed(col) and start(col):
                _cells(col)
                _clear_out(col)
        return
    fresh = col.flood_key is None          # a loaded save: the cells are made at once
    col.flood_acc += dt
    if col.flood_acc < 1.0 and not fresh:
        return
    passed, col.flood_acc = col.flood_acc, 0.0
    r = col.flood["room"]
    if not (0 < r <= len(col.nest.rooms) and col.nest.rooms[r - 1]["done"]) \
            or not _course(col, passed) or not _cells(col):
        _end(col)
    else:
        _clear_out(col)
