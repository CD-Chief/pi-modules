"""Born workers: tasks by role (no pygame). Test workers keep their random walk."""
from . import config as C
from . import world as W
from .ants import DX, Ant, quantise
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
    a.hunger = min(1.0, a.hunger + dt / (C.STARVE_D * C.LIFE_DAY_S))
    if col.nest is None:
        return False
    if a.task == "" and a.hunger >= C.EAT_AT and can_eat(col):
        a.task = "eat"
    if a.task == "eat":
        _run_eat(a, dt, col)
    else:
        if a.task == "":
            START[a.role](a, col)
        if a.task:
            RUN[a.role](a, dt, col)
    return _snap(a) != before


# Eating: a task within any role. From colony.food once open, the queen's reserve while sealed.

def can_eat(col):
    if col.nest.opened:
        return col.food > 0
    return col.queen.reserve > C.FEED_MIN_RESERVE


def eat(a, col):
    """Take a meal for the present hunger from the store; hunger drops in proportion."""
    want = C.MEAL_FOOD * a.hunger
    if col.nest.opened:
        got = min(col.food, want)
        col.food = max(0.0, col.food - got)
    else:
        q = col.queen
        got = max(0.0, min(q.reserve - C.FEED_MIN_RESERVE, want))
        q.reserve = max(0.0, q.reserve - got)
    a.hunger = max(0.0, a.hunger - got / C.MEAL_FOOD)


def _run_eat(a, dt, col):
    f = chamber_field(col)
    if arrived(col.world, f.dist, a.x, a.y):
        a.frame = 0
        if can_eat(col):
            eat(a, col)
        a.task = ""
    else:
        a.seek(dt, col.world, col.rng, f.dist, a.speed)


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


# Forage (a stopgap until phase 4): go out, wander near the entrance, find food by chance.

def entrance_x(nest):
    return (nest.x0 + nest.x1) // 2


def out_field(col):
    world, nest = col.world, col.nest
    cx = entrance_x(nest)

    def sources():
        out = []
        for x in range(max(0, cx - C.FORAGE_RANGE), min(C.GRID_W, cx + C.FORAGE_RANGE + 1)):
            if nest.keep[0] <= x <= nest.keep[1]:
                continue
            y = world.surface[x] - 1
            if y >= 0 and world.walk[y * C.GRID_W + x]:
                out.append((x, y, 0))
        return out
    return col.nav.field(("out",), sources)


def above_ground(world, a):
    return a.y < world.surface[a.x]


def _start_forage(a, col):
    a.task = "out" if col.nest.opened else "home"


def _run_forage(a, dt, col):
    world, rng = col.world, col.rng
    if a.task == "out":
        if above_ground(world, a) and not col.nest.keep[0] <= a.x <= col.nest.keep[1]:
            a.task = "search"
            a.timer = rng.uniform(*C.SEARCH_S)
            a.heading = 0 if a.x >= entrance_x(col.nest) else 4
            return
        f = out_field(col)
        a.seek(dt, world, rng, f.dist, a.speed)
    elif a.task == "search":
        cx = entrance_x(col.nest)
        if abs(a.x - cx) > C.FORAGE_RANGE:
            # Turn back: heading flipped, and walk back inside the range.
            if DX[a.heading] * (a.x - cx) > 0:
                a.heading = (a.heading + 4) % 8
            a.seek(dt, world, rng, out_field(col).dist, a.speed)
        else:
            Ant.update(a, dt, world, rng)
        if (above_ground(world, a) and col.supply >= 1
                and rng.random() < min(1.0, C.FIND_P * dt)):
            col.supply -= 1
            a.carrying = "prey" if rng.random() < C.PREY_P else "crop"
            a.task = "home"
            return
        a.timer -= dt
        if a.timer <= 0:
            a.task = "home"
    else:
        if a.task == "home" and a.carrying is not None:
            f = chamber_field(col)
            if arrived(world, f.dist, a.x, a.y):
                col.food = min(C.FOOD_MAX, col.food + C.FOOD_LOAD)
                col.finds += 1
                if a.carrying == "prey":
                    col.add_husk()
                a.carrying = None
                if a.hunger >= C.EAT_AT and can_eat(col):
                    eat(a, col)
        if _go_rest(a, dt, col):
            done(a, col)


START = {"idle": _start_idle, "dig": _start_dig, "nurse": _start_nurse,
         "forage": _start_forage}
RUN = {"idle": _run_idle, "dig": _run_dig, "nurse": _run_nurse, "forage": _run_forage}
