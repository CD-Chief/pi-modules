"""Big prey (phase 16 block 3): a caterpillar, a beetle grub or, after rain, an earthworm
comes up near the nest and crawls; ants bite it to death and it lies as a food item. The
simulation moves one point, the middle of the body. No pygame and nothing is saved; its
decisions draw from col.big_rng, never from col.rng."""
import math
import random

from . import config as C
from . import food as FD
from . import workers as WK
from .ants import Ant, walkable
from .seasons import indoors

PLACE_TRIES = 12
PLACE_WAIT_S = 60.0
DEMO_GAP_S = 5.0


class Quarry:
    __slots__ = ("kind", "fx", "x", "y", "dir", "state", "timer", "life", "foes", "tried",
                 "sent", "still", "thrash", "out", "told", "pace", "bitten", "places")

    def __init__(self, kind, x, direction):
        self.kind = kind
        self.fx = float(x)
        self.x, self.y = x, 0
        self.dir = direction
        self.state = "rise"
        self.timer = 0.0        # sim s since it came
        self.life = 1.0
        self.foes = []          # ants biting it
        self.tried = set()      # ants that have had their roll
        self.sent = set()       # ants that have fetched help
        self.still = 0.0        # sim s since the last bite
        self.thrash = C.BIG_THRASH_S
        self.out = 0.0          # how much of the body is above ground, 0 to 1
        self.told = False       # the camera has been told
        self.pace = 0.0         # sim s before another ant may fetch help
        self.bitten = {}        # ant: sim s it has bitten
        self.places = {}        # ant: its slot on the body (BIG_SLOTS), kept while it bites

    @property
    def half(self):
        return C.BIG_PREY[self.kind][1]


def init(col):
    """Runtime state of a colony (nothing is saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.quarry = None
    col.big_rng = random.Random(seed ^ C.BIG_MIX)
    col.big_wait = col.big_rng.uniform(*C.BIG_FIRST_S)
    col.big_wet = 0.0               # sim s the ground stays wet enough for a worm
    col.big_demo = None             # --hunt: the kind that comes again and again
    col.big_n = col.big_kills = col.big_away = 0
    col.big_thrown = col.big_reports = 0


def demo(col, kind):
    """--hunt KIND: it comes at once, again and again (checks)."""
    col.big_demo = kind
    col.big_wait = 0.0


def allowed(col):
    """Whether a prey may come. The demo asks only for a living colony and a nest."""
    if not C.BIG_ON or col.ended() or col.nest is None:
        return False
    if col.big_demo:
        return True
    if getattr(col, "intruder", None) is not None or col.flight is not None:
        return False
    return (col.nest.opened and not indoors(col) and not col.rain_plug and col.spider is None
            and sum(1 for a in col.workers if a.role != "test") >= C.BIG_MIN_WORKERS)


def _ground(col, x):
    return int(col.world.surface[x]) - 1


def _free(col, c):
    """Whether the body may lie over column c."""
    return (0 <= c < C.GRID_W and not col.nest.in_keep(c)
            and walkable(col.world, c, _ground(col, c)))


def _pick_kind(col):
    if col.big_demo:
        return col.big_demo
    names = [k for k in C.BIG_PREY if k != "worm" or col.big_wet > 0]
    return col.big_rng.choices(names, weights=[C.BIG_PREY[k][3] for k in names])[0]


def _sides(col, half):
    """(side, nearest, farthest) distances from the entrance a middle may be placed at:
    in front of the open mouths, since no forager walks beyond one. A side whose mouth is
    too close for BIG_NEAR counts only when neither side has that much room."""
    home, far = WK.entrance_x(col.nest), WK.forage_range(col)
    out = []
    for side in (1, -1):
        lim = far - half
        for e in col.nest.open_exits():
            near = min((k - home) * side for k in e["keep"])
            if near > 0:
                lim = min(lim, near - 1 - half)
        out.append((side, C.BIG_NEAR + half, lim))
    roomy = [s for s in out if s[2] >= s[1]]
    return roomy or [(side, half + 1, lim) for side, _, lim in out if lim > half]


def spawn(col):
    """One prey at least BIG_NEAR cells from the entrance (closer when open mouths leave no
    such room), inside the forage range and not behind a mouth, or None when no place is
    found."""
    rng = col.big_rng
    kind = _pick_kind(col)
    half = C.BIG_PREY[kind][1]
    home = WK.entrance_x(col.nest)
    sides = _sides(col, half)
    for _ in range(PLACE_TRIES if sides else 0):
        side, lo, hi = rng.choice(sides)
        x = home + side * rng.randint(lo, hi)
        if all(_free(col, c) for c in range(x - half, x + half + 1)):
            q = col.quarry = Quarry(kind, x, rng.choice((1, -1)))
            q.y = _ground(col, x)
            col.big_n += 1
            return q
    col.big_wait = PLACE_WAIT_S
    return None


def _wait(col):
    col.quarry = None
    col.big_wait = DEMO_GAP_S if col.big_demo else col.big_rng.uniform(*C.BIG_GAP_S)


def _crawl(col, q, dt):
    """Creep ahead, at most a cell at a time; turn round before a keep, the world's edge or
    the end of the forage range."""
    home, far = WK.entrance_x(col.nest), WK.forage_range(col)
    left = C.BIG_PREY[q.kind][2] * dt
    while left > 0:
        step_ = min(1.0, left)
        left -= step_
        fx = q.fx + q.dir * step_
        lead = math.floor(fx) + q.dir * q.half
        if not _free(col, lead) or (abs(lead - home) > far and (lead - home) * q.dir > 0):
            q.dir = -q.dir
            continue
        q.fx = fx
    q.x = max(0, min(C.GRID_W - 1, math.floor(q.fx)))


def step(col, dt):
    if col.wx["rain"] > 0:
        col.big_wet = C.BIG_WET_S
    else:
        col.big_wet = max(0.0, col.big_wet - dt)
    q = col.quarry
    if q is None:
        if not allowed(col):
            return
        col.big_wait -= dt
        if col.big_wait <= 0:
            spawn(col)
        return
    q.foes = [a for a in q.foes if a.task == "grip" and a in col.workers]
    if q.life <= 0:
        _die(col, q)
        return
    q.timer += dt
    q.still += dt
    q.pace = max(0.0, q.pace - dt)
    q.life = min(1.0, q.life + C.BIG_HEAL * dt)
    if q.state != "leave" and not col.big_demo and (indoors(col) or col.rain_plug):
        q.state = "leave"
    if q.state == "rise":
        q.out = min(1.0, q.out + dt / C.BIG_DIG_S)
        if q.out >= 1.0:
            q.state = "crawl"
    elif q.state == "fight":
        if q.still >= C.BIG_HOLD_S:
            q.state = "crawl"
        else:
            _thrash(col, q, dt)
    elif q.state == "crawl":
        if q.timer >= C.BIG_STAY_S:
            q.state = "leave"
        else:
            _crawl(col, q, dt)
    elif q.state == "leave":
        q.out -= dt / C.BIG_DIG_S
        if q.out <= 0:
            col.big_away += 1
            _wait(col)
            return
    q.y = _ground(col, q.x)


def _die(col, q):
    """It is dead: a food item of its kind; its biters stay and take a load."""
    FD.lay_prey(col, q.kind, q.x, q.dir)
    col.big_kills += 1
    for a in q.foes:
        a.task = "search"
        a.timer = max(a.timer, 60.0)
        a.far = 0.0
    col.events.emit("felled", q.x, q.y)
    col.version += 1
    _wait(col)


def _at_body(col, q, a):
    return abs(a.x - q.x) <= q.half + 1 and WK.above_ground(col.world, a)


def _thrash(col, q, dt):
    """Now and then it throws one biter off, to land beside the body."""
    q.thrash -= dt
    rng = col.big_rng
    while q.thrash <= 0:
        q.thrash += C.BIG_THRASH_S
        near = [a for a in q.foes if _at_body(col, q, a)]
        if not near or rng.random() >= C.BIG_THRASH_P:
            continue
        a = rng.choice(near)
        side = 1 if a.x > q.x else -1 if a.x < q.x else rng.choice((1, -1))
        x = q.x + side * (q.half + rng.randint(*C.BIG_THROW))
        if _free(col, x):
            a.x, a.y = x, _ground(col, x)
            col.version += 1
        a.pause = 1.0
        col.big_thrown += 1
        _fetch(col, q, a)


def _fetch(col, q, a):
    """Ant a leaves to fetch help, once a prey and not right after another."""
    if a in q.sent or q.pace > 0:
        return False
    q.sent.add(a)
    q.pace = C.BIG_REPORT_S
    q.foes.remove(a)
    a.task = "report"
    a.trail_t = 0.0
    col.big_reports += 1
    return True


def touch(a, col):
    """A searching or following ant at a living prey grabs on. True when it did."""
    q = col.quarry
    if (q is None or q.state not in ("crawl", "fight") or a.carrying is not None
            or len(q.foes) >= C.BIG_FOES or abs(a.x - q.x) > q.half + 1
            or not WK.above_ground(col.world, a)
            or abs(_ground(col, a.x) - a.y) > C.FOOD_TOUCH):
        return False
    if a.task != "trail" and a not in q.sent:
        if a in q.tried:
            return False
        q.tried.add(a)
        if col.big_rng.random() >= C.BIG_GRIP_P:
            return False
    a.task = "grip"
    a.timer = C.BIG_GRIP_S
    a.target = None
    a.climb = 0.0
    a.pause = 0
    taken = {q.places[b] for b in q.foes}
    q.places[a] = next(i for i in range(C.BIG_FOES) if i not in taken)
    q.foes.append(a)
    q.bitten[a] = 0.0
    q.state = "fight"
    q.still = 0.0
    if len(q.foes) >= 3 and not q.told:
        q.told = True
        col.events.emit("hunt", q.x, q.y, q)
    return True


def run_grip(a, dt, col):
    """Task grip: to its place on the body, then face the middle and bite."""
    q, world = col.quarry, col.world
    a.timer -= dt
    if (q is None or q.state == "leave" or a.timer <= 0 or a not in q.foes
            or WK._hungry_out(a, col)):
        if q is not None and a in q.foes:
            q.foes.remove(a)
        WK.go_home(a, col)
        return
    share = C.BIG_SLOTS[q.places[a] % len(C.BIG_SLOTS)]
    tx = max(0, min(C.GRID_W - 1, round(q.x + share * q.half)))
    ty = _ground(col, tx)
    if (a.x, a.y) != (tx, ty):
        if a.walk_to(dt, world, col.rng, tx, ty, a.speed) is None and (a.x, a.y) != (tx, ty):
            Ant.update(a, dt, world, col.rng)
        return
    if a.pause > 0:
        a.pause = max(0, a.pause - dt)
        return
    a.dir = a.heading = 0 if q.x >= a.x else 4
    a.hface = 1 if a.dir == 0 else -1
    q.life -= C.BIG_BITE * dt
    q.still = 0.0
    a.frame = int(col.t / C.BITE_FRAME_S) % 2
    q.bitten[a] = q.bitten.get(a, 0.0) + dt
    if q.bitten[a] >= C.BIG_ALONE_S and len(q.foes) < C.BIG_ENOUGH:
        _fetch(col, q, a)


def run_report(a, dt, col):
    """Task report: home laying trail, then out again towards the prey."""
    world = col.world
    if not WK.above_ground(world, a):
        if indoors(col) or col.rain_plug:
            WK.go_home(a, col)
            return
        if col.quarry is not None:
            a.side = 1 if col.quarry.x >= WK.entrance_x(col.nest) else -1
        a.far = 0.0
        a.timer = C.SEARCH_S[1]
        a.task = "out"
        return
    a.trail_t += dt
    x0, y0 = a.x, a.y
    a.seek(dt, world, col.rng, WK.chamber_field(col).dist, a.speed)
    if (a.x, a.y) != (x0, y0):
        WK._lay_trail(col, a, x0, y0)
