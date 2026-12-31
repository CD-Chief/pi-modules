"""The hunting spider (phase 16 block 1: it only walks). Now and then it crosses the surface
from one edge of the world to the other, running and stopping. The simulation moves one point;
the feet live in the renderer (gait.py). Nothing is saved, and it has its own random stream
(col.rng is never drawn here). Positions are cells; fx may lie outside the world."""
import random

from . import config as C
from . import creatures as CR
from . import workers as WK
from .seasons import indoors

DEMO_BEHIND = 40     # --spider: it starts this far left of the entrance
DEMO_AHEAD = 100     # and ends this far right of it
DEMO_GAP_S = 5.0


class Spider:
    __slots__ = ("fx", "x", "y", "dir", "state", "timer", "speed", "tried", "near")

    def __init__(self, fx, direction):
        self.fx = fx
        self.x = self.y = 0
        self.dir = direction
        self.state = "run"
        self.timer = 0.0
        self.speed = 0.0
        self.tried = set()      # ants it has turned
        self.near = False       # the camera has been told


def init(col):
    """Runtime state of a colony (nothing is saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.spider = None
    col.spider_rng = random.Random(seed ^ C.SPIDER_MIX)
    col.spider_wait = col.spider_rng.uniform(*C.SPIDER_FIRST_S)
    col.spiders = 0
    col.spider_demo = False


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
        return s.fx > _home(col) + DEMO_AHEAD
    return s.fx > C.GRID_W + C.SPIDER_EDGE if s.dir > 0 else s.fx < -C.SPIDER_EDGE


def step(col, dt):
    s = col.spider
    if s is None:
        if not allowed(col):
            return
        col.spider_wait -= dt
        if col.spider_wait <= 0:
            spawn(col)
        return
    rng = col.spider_rng
    if s.state == "run":
        s.fx += s.dir * s.speed * dt
    s.timer -= dt
    if s.timer <= 0:
        if s.state == "run":
            s.state = "stop"
            s.timer = rng.uniform(*C.SPIDER_STOP_S)
        else:
            s.state = "run"
            s.timer = rng.uniform(*C.SPIDER_RUN_S)
            s.speed = rng.uniform(*C.SPIDER_SPEED)
    _place(col, s)
    if _gone(col, s):
        col.spider = None
        col.spider_wait = DEMO_GAP_S if col.spider_demo else rng.uniform(*C.SPIDER_GAP_S)
        return
    CR.avoid(col, s, C.SPIDER_AVOID)
    if not s.near and col.nest is not None and abs(s.x - WK.entrance_x(col.nest)) <= C.SPIDER_NEAR:
        s.near = True
        col.events.emit("spider", s.x, s.y, s)
