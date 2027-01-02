"""Rain shelter and the storm plug (no pygame).

While it rains the colony stays in: no foraging or refuse trips, ants outside go home. In a
storm a few workers fill the top plug cell of every shaft column once everyone is inside,
and dig it open again PLUG_HOLD_S sim s after the shelter ends.
"""
from . import config as C
from . import flight as FL
from . import world as W
from . import workers as WK
from .nest import next_plug, plug_open_column, stand_cells

RECRUIT_S = 1.0     # sim s between recruit checks


def plug_tops(nest):
    """The plug cell with the smallest y of each shaft column (columns without plug cells
    skipped): the rain plug, one cell per column."""
    tops = {}
    for x, y in nest.plug:
        if nest.x0 <= x <= nest.x1 and (x not in tops or y < tops[x]):
            tops[x] = y
    for e in nest.open_exits():         # every open exit: its topmost plug cell per column
        for x, y in e["plug"]:
            if e["x0"] <= x <= e["x1"] and (x not in tops or y < tops[x]):
                tops[x] = y
    return sorted(tops.items())


def _born(col):
    return [a for a in col.workers if a.role != "test"]


def hungry(col):
    return (col.food < C.MEAL_FOOD
            and any(a.hunger >= C.SHELTER_BRAVE_HUNGER for a in _born(col)))


def storm(col):
    wx = col.wx
    return (wx["state"] == "rain" and wx["strength"] >= C.STORM_AT
            and wx["rain"] >= C.PLUG_RAIN)


def everyone_in(col):
    """No born worker or queen above ground or in a mouth above its plug, no worker standing
    in a plug top cell and no digger carrying spoil out."""
    w = col.world
    tops = set(plug_tops(col.nest))
    for e in col.nest.open_exits():
        if e["plug"]:
            high = min(y for _, y in e["plug"])
            tops.update((x, y) for x, y in e["cells"] if y < high)
    for a in [col.queen] + col.extra_queens + _born(col):
        if (a.y < w.surface[a.x] or (a.x, a.y) in tops
                or (a.task == "carry" and a.carrying is not None)):
            return False
    for f in col.flyers:        # winged ants still in the nest or over a mouth
        if f.state in ("out", "down", "shed") or FL.in_mouth(col, f):
            return False
    return True


def recall(col):
    """Foragers and cleaners outside go home; refuse above ground is dropped where the ant
    is; a cleaner on its way out drops at the chamber corner. Food carriers walk on."""
    w = col.world
    for a in _born(col):
        if a.role == "forage" and a.task in ("out", "search", "trail", "climb", "milk"):
            WK.go_home(a, col)
        elif a.task in ("grip", "report", "rescue"):
            WK.go_home(a, col)
        elif a.task in ("alarm", "attack") and WK.above_ground(w, a):
            WK.go_home(a, col)
        elif a.role == "clean" and a.task == "fetch" and WK.above_ground(w, a):
            WK.go_home(a, col)
        elif a.role == "clean" and a.task == "dump" and WK.above_ground(w, a):
            WK._drop_refuse(a, col)
        elif a.role == "clean" and a.task == "out" and not WK.above_ground(w, a):
            a.task = "corner"


def _place(col):
    nest = col.nest
    x = WK.entrance_x(nest) if nest is not None else C.GRID_W // 2
    return x, max(0, col.world.surface[x] - 1)


def events(col):
    """Director events on rising edges of the weather (flags in memory only)."""
    wx, prev = col.wx, col.wx_prev
    rain = wx["rain"]
    if rain >= C.SHELTER_RAIN and not prev["rain"]:
        prev["rain"] = True
        col.events.emit("rain", *_place(col))
    elif rain < C.SHELTER_END_RAIN:
        prev["rain"] = False
    if storm(col):
        if not prev["storm"]:
            prev["storm"] = True
            col.events.emit("storm", *_place(col))
    elif rain < C.SHELTER_END_RAIN or wx["strength"] < C.STORM_AT:
        prev["storm"] = False
    if wx["wind"] >= C.WIND_EVENT_AT:
        if not prev["wind"]:
            prev["wind"] = True
            col.events.emit("wind", *_place(col))
    else:
        prev["wind"] = False


def _recruit(col, task):
    """Up to PLUG_ANTS born workers on `task`, nearest the entrance first."""
    born = _born(col)
    n = C.PLUG_ANTS - sum(1 for a in born if a.task == task)
    if n <= 0:
        return
    ex, ey = _place(col)
    free = [a for a in born if a.carrying is None and a.held is None and a.emerge <= 0
            and a.pot is None and a.task not in ("eat", "plug", "unplug")]
    free.sort(key=lambda a: max(abs(a.x - ex), abs(a.y - ey)))
    for a in free[:n]:
        a.task = task
        a.target = None
        a.timer = -1.0
        a.sip = 0.0


def _send_home(col, task):
    for a in _born(col):
        if a.task == task:
            a.target = None
            WK.go_home(a, col)


def _plug_done(col):
    """The entrance is open again: some column fully open and no top solid."""
    w = col.world
    return (plug_open_column(w, col.nest)
            and not any(w.is_solid(x, y) for x, y in plug_tops(col.nest)))


def step(col, dt):
    """Shelter and plug for one update. True when anything drawn changed."""
    events(col)
    nest = col.nest
    if nest is None or not nest.opened:
        return False
    rain = col.wx["rain"]
    changed = False
    if rain < C.SHELTER_END_RAIN:
        col.brave = False
    if not col.shelter:
        if not col.brave and rain >= C.SHELTER_RAIN:
            col.shelter = True
            col.shelter_t = 0.0
            col.shelters += 1
            col.plug_hold = 0.0
            _send_home(col, "unplug")
            recall(col)
            changed = True
    else:
        col.shelter_t += dt
        end = rain < C.SHELTER_END_RAIN
        if not end and (col.shelter_t >= C.SHELTER_MAX_S or hungry(col)):
            col.brave = True
            end = True
        if end:
            col.shelter = False
            if col.rain_plug:
                col.plug_hold = C.PLUG_HOLD_S
            changed = True
    col.recruit_acc += dt
    due = col.recruit_acc >= RECRUIT_S
    if due:
        col.recruit_acc = 0.0
    w = col.world
    if col.shelter:
        if (due and storm(col)
                and not all(w.is_solid(x, y) for x, y in plug_tops(nest))):
            _recruit(col, "plug")
    elif col.rain_plug:
        if col.plug_hold > 0:
            col.plug_hold = max(0.0, col.plug_hold - dt)
        elif _plug_done(col):
            col.rain_plug = False
            col.unplug_said = False
            _send_home(col, "unplug")
            changed = True
        elif due:
            _recruit(col, "unplug")
    return changed


def _work(a, dt, col, key, stands):
    """Walk to a stand cell of a.target (a.timer < 0), then work DIG_CELL_S facing it.
    True once the work is done (a.timer held at 0)."""
    x, y = a.target
    if a.timer < 0:
        f = col.nav.field(key, stands)
        if WK.arrived(col.world, f.dist, a.x, a.y):
            a.timer = col.rng.uniform(*C.DIG_CELL_S) * col.world.dig_mult(x, y)
            a.frame = 0
            q = WK.quantise(x - a.x, y - a.y)
            if q is not None:
                a.dir = q
        else:
            a.seek(dt, col.world, col.rng, f.dist, a.speed)
        return False
    if a.timer > 0:
        a.timer = max(0.0, a.timer - dt)
    return a.timer <= 0


def _plug_stands(w, x, y, tops):
    """Stand cells below a plug top, leaving out other top cells: a worker standing in a
    top cell keeps everyone_in false, and on a sloped entrance the stand for one top can
    be the next top, so two pluggers would wait on each other for good."""
    cells = stand_cells(w, x, y, y + 1)
    top = set(tops)
    return [c for c in cells if (c[0], c[1]) not in top] or cells


def run_plug(a, dt, col):
    """Fill the open plug top cells with soil, lowest first, once everyone is inside."""
    w, nest = col.world, col.nest
    if not col.shelter:
        a.target = None
        WK.go_home(a, col)
        return
    if a.target is not None:
        a.target = tuple(a.target)
    tops = plug_tops(nest)
    if a.target is None or a.target not in tops or w.is_solid(*a.target):
        taken = {tuple(b.target) for b in col.workers
                 if b is not a and b.task == "plug" and b.target is not None}
        open_ = [(x, y) for x, y in tops if not w.is_solid(x, y) and (x, y) not in taken]
        if not open_:
            if all(w.is_solid(x, y) for x, y in tops):
                col.rain_plug = True
            a.target = None
            WK.go_home(a, col)
            return
        a.target = max(open_, key=lambda c: c[1])
        a.timer = -1.0
    x, y = a.target
    if not _work(a, dt, col, ("plug_fill", x, y), lambda: _plug_stands(w, x, y, tops)):
        return
    if not everyone_in(col):
        return
    w.set_cell(x, y, W.SPOIL, W.spoil_shade(W.TOPSOIL))
    col.lift()
    col.rain_plug = True
    col.plugs += 1
    col.version += 1
    col.events.emit("plug", x, y, a)
    a.target = None


def run_unplug(a, dt, col):
    """Dig the rain plug open from below; grains pushed out beside the entrance."""
    w, nest = col.world, col.nest
    if col.shelter or not col.rain_plug:
        a.target = None
        WK.go_home(a, col)
        return
    if a.target is not None:
        a.target = tuple(a.target)
    if a.target is None or not w.is_solid(*a.target):
        cells = list(nest.plug)
        for e in nest.open_exits():
            cells.extend(e["plug"])
        c = next_plug(w, nest, cells)
        if c is None:
            a.target = None
            WK.go_home(a, col)
            return
        a.target = c
        a.timer = -1.0
    x, y = a.target
    if not _work(a, dt, col, ("plug_face", x, y), lambda: stand_cells(w, x, y, y + 1)):
        return
    old = w.dig(x, y)
    a.target = None
    if old is not None:
        col.push_out(W.spoil_shade(old), x)
        col.version += 1
        if not col.unplug_said:
            col.unplug_said = True
            col.events.emit("unplug", *_place(col))
