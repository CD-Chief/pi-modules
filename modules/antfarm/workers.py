"""Born workers: tasks by role (no pygame). Test workers keep their random walk."""
from . import config as C
from . import world as W
from .ants import quantise
from .nav import arrived
from .nest import next_plug, stand_cells


def _snap(a):
    return (a.x, a.y, a.dir, a.frame, a.carrying)


def chamber_field(col):
    world, nest = col.world, col.nest
    return col.nav.field(("chamber",), lambda: [
        (x, y, 0) for x, y in nest.floor if world.walk[y * C.GRID_W + x]])


def update(a, dt, col):
    """Run one worker's task. True when anything drawn changed."""
    before = _snap(a)
    a.role_t -= dt
    if col.nest is None:
        return False
    if a.task == "":
        START[a.role](a, col)
    if a.task:
        RUN[a.role](a, dt, col)
    return _snap(a) != before


def done(a, col):
    """End of a task: re-pick when due, else start the same role again."""
    if a.role_t <= 0:
        col.pick_role(a)
    else:
        a.task = ""


def _face(a, x):
    a.frame = 0
    a.pause = 0
    a.dir = 0 if x >= a.x else 4
    a.heading = a.dir


# Idle: walk home to the chamber, rest there.

def _start_idle(a, col):
    a.task = "home"


def _go_rest(a, dt, col):
    """Walk to the chamber, then rest IDLE_S. Returns True when the rest is over."""
    if a.task == "home":
        f = chamber_field(col)
        if arrived(col.world, f.dist, a.x, a.y):
            a.task = "rest"
            a.frame = 0
            a.pause = 0
            a.timer = col.rng.uniform(*C.IDLE_S)
        else:
            a.seek(dt, col.world, col.rng, f.dist, a.speed)
        return False
    a.timer -= dt
    return a.timer <= 0


def _run_idle(a, dt, col):
    if _go_rest(a, dt, col):
        done(a, col)


# Dig: open the plug from below, one cell at a time.

def _start_dig(a, col):
    c = next_plug(col.world, col.nest)
    if c is None:
        col.pick_role(a)
        if a.role == "dig":
            a.role = "idle"
        START[a.role](a, col)
        return
    a.target = c
    a.task = "go"


def _run_dig(a, dt, col):
    world = col.world
    x, y = a.target
    if not world.is_solid(x, y):
        a.task = ""
        return
    if a.task == "go":
        f = col.nav.field(("plug_face", x, y), lambda: stand_cells(world, x, y, y + 1))
        if arrived(world, f.dist, a.x, a.y):
            a.task = "dig"
            a.timer = col.rng.uniform(*C.DIG_CELL_S)
            a.frame = 0
            q = quantise(x - a.x, y - a.y)
            if q is not None:
                a.dir = q
        else:
            a.seek(dt, world, col.rng, f.dist, a.speed)
        return
    a.timer -= dt
    if a.timer > 0:
        return
    old = world.dig(x, y)
    if old is not None:
        col.nest.dug += 1
        col.push_out(W.spoil_shade(old))
        col.opened_check()
    done(a, col)


# Nurse: stand at the pile for TEND_S (feeding is counted in brood.step), then rest.

def _start_nurse(a, col):
    a.task = "pile"


def _run_nurse(a, dt, col):
    if a.task == "pile":
        f = col.nav.field(("pile",), lambda: col.pile_stand())
        if arrived(col.world, f.dist, a.x, a.y):
            _face(a, col.pile_anchor()[0])
            a.task = "tend"
            a.timer = col.rng.uniform(*C.TEND_S)
        else:
            a.seek(dt, col.world, col.rng, f.dist, a.speed)
    elif a.task == "tend":
        a.timer -= dt
        if a.timer <= 0:
            a.task = "home"
    elif _go_rest(a, dt, col):
        done(a, col)


START = {"idle": _start_idle, "dig": _start_dig, "nurse": _start_nurse}
RUN = {"idle": _run_idle, "dig": _run_dig, "nurse": _run_nurse}
# Filled in by later roles; until then they behave as idle.
for _r in ("forage",):
    START.setdefault(_r, _start_idle)
    RUN.setdefault(_r, _run_idle)
