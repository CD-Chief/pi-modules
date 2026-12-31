"""Big prey (phase 16 block 3): a caterpillar, a beetle grub or, after rain, an earthworm
comes up near the nest and crawls; ants bite it to death and it lies as a food item. The
simulation moves one point, the middle of the body. No pygame and nothing is saved; its
decisions draw from col.big_rng, never from col.rng."""
import math
import random

from . import config as C
from . import workers as WK
from .ants import walkable
from .seasons import indoors

PLACE_TRIES = 12
PLACE_WAIT_S = 60.0
DEMO_GAP_S = 5.0


class Quarry:
    __slots__ = ("kind", "fx", "x", "y", "dir", "state", "timer", "life", "foes", "tried",
                 "sent", "still", "thrash", "out", "told", "pace", "bitten")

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


def spawn(col):
    """One prey at least BIG_NEAR cells from the entrance, inside the forage range, or
    None when no place is found."""
    rng = col.big_rng
    kind = _pick_kind(col)
    half = C.BIG_PREY[kind][1]
    home, far = WK.entrance_x(col.nest), WK.forage_range(col)
    for _ in range(PLACE_TRIES):
        x = home + rng.choice((1, -1)) * rng.randint(C.BIG_NEAR + half, far - half)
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
    q.timer += dt
    if q.state != "leave" and not col.big_demo and (indoors(col) or col.rain_plug):
        q.state = "leave"
    if q.state == "rise":
        q.out = min(1.0, q.out + dt / C.BIG_DIG_S)
        if q.out >= 1.0:
            q.state = "crawl"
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
