"""The hunting spider (phase 16). Now and then it crosses the surface from one edge of the
world to the other, running and stopping; it may stalk, leap on and eat an ant (block 2).
The simulation moves one point;
the feet live in the renderer (gait.py). Nothing is saved, and it has its own random stream
(col.rng is never drawn here). Positions are cells; fx may lie outside the world."""
import random

from . import alarm as AL
from . import config as C
from . import creatures as CR
from . import workers as WK
from .nest import fall
from .seasons import indoors

DEMO_BEHIND = 40     # --spider: it starts this far left of the entrance
DEMO_AHEAD = 100     # and ends this far right of it
DEMO_GAP_S = 5.0
PREY_ROWS = 6        # prey is at most this many rows above or below it
CATCH_REACH = 8      # cells from its landing place in which a leap can still catch
LAND_SHORT = 5       # cells short of the prey where it lands
MEAL_AHEAD = 6       # cells in front of it where it drops the body


class Spider:
    __slots__ = ("fx", "x", "y", "dir", "state", "timer", "speed", "tried", "near",
                 "way", "prey", "leaps", "kills", "look", "start", "to", "frac", "meal",
                 "nerve", "foes", "tried_prey", "strike")

    def __init__(self, fx, direction):
        self.fx = fx
        self.x = self.y = 0
        self.dir = direction
        self.state = "run"
        self.timer = 0.0
        self.speed = 0.0
        self.tried = set()      # ants it has turned
        self.near = False       # the camera has been told
        self.way = direction    # the way it leaves; dir is only where it faces
        self.prey = None        # the ant it stalks or leaps at
        self.leaps = 0
        self.kills = 0
        self.look = 0.0         # sim s until it looks for prey again
        self.start = self.to = fx       # a leap, in cells
        self.frac = 0.0
        self.meal = None        # None or {"small": bool}
        self.nerve = 1.0
        self.foes = []          # ants attacking it
        self.tried_prey = set()         # ants it has missed
        self.strike = C.SPIDER_STRIKE_S


def init(col):
    """Runtime state of a colony (nothing is saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.spider = None
    col.spider_rng = random.Random(seed ^ C.SPIDER_MIX)
    col.spider_wait = col.spider_rng.uniform(*C.SPIDER_FIRST_S)
    col.spiders = 0
    col.spider_demo = False
    col.raids = 0               # visits with a leap (not saved)
    col.routs = 0               # spiders driven off (not saved)


def demo(col):
    """--spider: one walks past the nest at once, again and again (checks)."""
    col.spider_demo = True
    col.spider_wait = 0.0


def allowed(col):
    """Whether a spider may come. The demo asks only for a living colony."""
    if not C.SPIDER_ON or col.ended():
        return False
    if col.spider_demo:
        return True
    if getattr(col, "intruder", None) is not None or col.flight is not None:
        return False
    return (col.nest is not None and col.nest.opened and not indoors(col) and not col.rain_plug
            and sum(1 for a in col.workers if a.role != "test") >= C.SPIDER_MIN_WORKERS)


def _home(col):
    return WK.entrance_x(col.nest) if col.nest is not None else C.GRID_W // 2


def _place(col, s):
    s.x = max(0, min(C.GRID_W - 1, int(s.fx)))
    s.y = int(col.world.surface[s.x]) - 1


def spawn(col):
    rng = col.spider_rng
    if col.spider_demo:
        s = Spider(float(_home(col) - DEMO_BEHIND), 1)
    else:
        d = rng.choice((1, -1))
        s = Spider(float(-C.SPIDER_EDGE if d > 0 else C.GRID_W + C.SPIDER_EDGE), d)
    s.timer = rng.uniform(*C.SPIDER_RUN_S)
    s.speed = rng.uniform(*C.SPIDER_SPEED)
    _place(col, s)
    col.spider = s
    col.spiders += 1


def _gone(col, s):
    if col.spider_demo:
        if s.state not in ("run", "stop", "flee"):
            return False            # it finishes a stalk, leap or meal first
        return (s.fx > _home(col) + DEMO_AHEAD if s.way > 0
                else s.fx < _home(col) - DEMO_AHEAD)
    return s.fx > C.GRID_W + C.SPIDER_EDGE if s.way > 0 else s.fx < -C.SPIDER_EDGE


def _hunting(col, s):
    """Whether it may look for prey now."""
    if s.leaps >= C.SPIDER_LEAPS_MAX or s.kills >= C.SPIDER_KILLS_MAX:
        return False
    return col.spider_demo or not (indoors(col) or col.rain_plug)


def _outside(col, a):
    return a.y < col.world.surface[a.x] and a.climb == 0


def _may_take(col, s, a):
    return (a.role != "test" and a.emerge <= 0 and _outside(col, a)
            and abs(a.y - s.y) <= PREY_ROWS and a not in s.tried_prey)


def _find_prey(col, s):
    best, near = None, C.SPIDER_SEE
    for a in col.workers:
        d = abs(a.x - s.fx)
        if d <= near and _may_take(col, s, a):
            best, near = a, d
    return best


def _run(col, s):
    rng = col.spider_rng
    s.state, s.dir, s.prey = "run", s.way, None
    s.timer = rng.uniform(*C.SPIDER_RUN_S)
    s.speed = rng.uniform(*C.SPIDER_SPEED)


def _stop(col, s):
    s.state, s.dir, s.prey = "stop", s.way, None
    s.timer = col.spider_rng.uniform(*C.SPIDER_STOP_S)


def _rest_look(col, s):
    s.look = col.spider_rng.uniform(*C.SPIDER_REST_S)


def _stalk(col, s, dt):
    a = s.prey
    s.timer -= dt
    if s.timer <= 0 or a not in col.workers or not _outside(col, a):
        if a is not None:
            s.tried_prey.add(a)
        _rest_look(col, s)
        _stop(col, s)
        return
    d = a.x - s.fx
    s.dir = 1 if d >= 0 else -1
    if abs(d) <= C.SPIDER_LEAP:
        _leap_off(col, s, a)
        return
    s.fx += s.dir * min(C.SPIDER_STALK_SPEED * dt, abs(d))
    if abs(a.x - s.fx) <= C.SPIDER_LEAP:
        _leap_off(col, s, a)


def _leap_off(col, s, a):
    if not s.leaps:
        col.raids += 1
        col.events.emit("raid", s.x, s.y, s)
    s.state = "leap"
    s.leaps += 1
    s.frac = 0.0
    s.start = s.fx
    s.to = a.x - s.dir * LAND_SHORT


def _leap(col, s, dt):
    s.frac = min(1.0, s.frac + dt / C.SPIDER_LEAP_S)
    s.fx = s.to if s.frac >= 1.0 else s.start + (s.to - s.start) * s.frac
    if s.frac < 1.0:
        return
    _place(col, s)
    a, rng = s.prey, col.spider_rng
    if (a in col.workers and _outside(col, a) and abs(a.x - s.fx) <= CATCH_REACH
            and s.kills < C.SPIDER_KILLS_MAX and rng.random() < C.SPIDER_CATCH_P):
        x, y = a.x, a.y
        s.meal = {"small": a.small}
        col.kill(a, "spider", body=False)
        AL.puff(col, x, y, 1.0)
        s.kills += 1
        s.state, s.prey = "eat", None
        s.timer = rng.uniform(*C.SPIDER_EAT_S)
    else:
        if a is not None:
            s.tried_prey.add(a)
        AL.puff(col, s.x, s.y, 0.6)
        _rest_look(col, s)
        _stop(col, s)


def drop_meal(col, s):
    """Let go of the ant in its jaws: the body falls in front of it."""
    if s.meal is None:
        return
    x = max(0, min(C.GRID_W - 1, int(s.fx) + s.dir * MEAL_AHEAD))
    x, y = fall(col.world, x, int(col.world.surface[x]) - 1)
    it = col.add_refuse("body", x, y, True, dir=0 if s.dir > 0 else 4, small=s.meal["small"])
    col.mark_fallen(it)
    s.meal = None


def _eat(col, s, dt):
    s.timer -= dt
    if s.timer <= 0:
        drop_meal(col, s)
        _rest_look(col, s)
        _run(col, s)


def _cross(col, s, dt):
    """Run and stop: block 1's walk, looking for prey meanwhile."""
    if s.state == "run":
        s.fx += s.way * s.speed * dt
    s.timer -= dt
    if s.timer <= 0:
        if s.state == "run":
            _stop(col, s)
        else:
            _run(col, s)
    s.look -= dt
    if s.look > 0 or not _hunting(col, s):
        return
    s.look = C.SPIDER_LOOK_S
    a = _find_prey(col, s)
    if a is not None:
        s.state, s.prey = "stalk", a
        s.timer = C.SPIDER_STALK_S
        s.dir = 1 if a.x >= s.fx else -1


def _flee(col, s):
    """Driven off: away from the entrance, after turning on the spot."""
    drop_meal(col, s)
    s.way = s.dir = 1 if s.fx >= _home(col) else -1
    s.state, s.prey = "flee", None
    s.timer = C.SPIDER_TURN_S
    col.routs += 1


def _defence(col, s, dt):
    """Drop the ants that have left the fight; strike back now and then."""
    s.foes = [a for a in s.foes if a.task == "attack" and a in col.workers]
    if s.state in ("leap", "flee") or s.kills >= C.SPIDER_KILLS_MAX:
        return
    near = [a for a in s.foes if AL.biting(col, a, s)]
    if not near:
        return
    s.strike -= dt
    if s.strike > 0:
        return
    s.strike = C.SPIDER_STRIKE_S
    rng = col.spider_rng
    if rng.random() < C.SPIDER_STRIKE_P:
        a = rng.choice(near)
        s.foes.remove(a)
        col.kill(a, "spider")
        s.kills += 1


def step(col, dt):
    s = col.spider
    if s is None:
        if not allowed(col):
            return
        col.spider_wait -= dt
        if col.spider_wait <= 0:
            spawn(col)
        return
    _defence(col, s, dt)
    if s.nerve <= 0 and s.state not in ("leap", "flee"):
        _flee(col, s)
    if s.state == "flee":
        s.timer -= dt
        if s.timer < 0:
            s.fx += s.way * C.SPIDER_FLEE_SPEED * min(dt, -s.timer)
    elif s.state == "stalk":
        _stalk(col, s, dt)
    elif s.state == "leap":
        _leap(col, s, dt)
    elif s.state == "eat":
        _eat(col, s, dt)
    else:
        _cross(col, s, dt)
    _place(col, s)
    if _gone(col, s):
        col.spider = None
        col.spider_wait = (DEMO_GAP_S if col.spider_demo
                           else col.spider_rng.uniform(*C.SPIDER_GAP_S))
        return
    if s.state in ("run", "stop"):
        CR.avoid(col, s, C.SPIDER_AVOID)
    if not s.near and col.nest is not None and abs(s.x - WK.entrance_x(col.nest)) <= C.SPIDER_NEAR:
        s.near = True
        col.events.emit("spider", s.x, s.y, s)
