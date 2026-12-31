"""The ants' alarm (phase 16 block 2): short lived scent puffs that grow and fade. An ant that
senses one reacts once: it runs about wildly. No pygame and nothing is saved; decisions draw
from col.spider_rng, never from col.rng."""
import math

from . import config as C
from . import workers as WK
from .ants import Ant
from .seasons import indoors


def init(col):
    """Runtime state of a colony."""
    col.alarms = []             # puffs [x, y, age, strength]
    col.alarmed = set()         # ids of the ants that have reacted
    col.alarm_acc = 0.0
    col.alarms_n = 0


def _faded(p):
    return p[3] * 0.5 ** (p[2] / C.ALARM_HALF_S)


def level(col, x, y):
    """The strongest scent at (x, y)."""
    best = 0.0
    for p in col.alarms:
        r = min(C.ALARM_R, C.ALARM_R0 + C.ALARM_GROW * p[2])
        d = math.hypot(x - p[0], y - p[1])
        if d < r:
            best = max(best, _faded(p) * (1 - d / r))
    return best


def puff(col, x, y, strength):
    """A new puff, unless a young one lies close by."""
    for p in col.alarms:
        if p[2] < C.ALARM_YOUNG_S and math.hypot(x - p[0], y - p[1]) <= C.ALARM_APART:
            return
    if len(col.alarms) >= C.ALARM_MAX:
        col.alarms.remove(min(col.alarms, key=_faded))
    col.alarms.append([x, y, 0.0, strength])
    col.alarms_n += 1


def _can_react(col, a):
    if (a.role == "test" or a.emerge > 0 or a.share_t > 0 or a.held is not None
            or a.carrying is not None or a.climb > 0
            or a.task in ("plug", "unplug", "alarm", "attack")):
        return False
    if a.y - col.world.surface[a.x] > C.ALARM_DEPTH:
        return False
    return not (indoors(col) or col.rain_plug)


def _react(col, a, sensed):
    col.alarmed.add(id(a))
    a.target = a.stand = None
    a.pause = 0
    puff(col, a.x, a.y, C.ALARM_RELAY * sensed)
    a.task = "alarm"
    a.timer = col.spider_rng.uniform(*C.ALARM_RUN_S)


def step(col, dt):
    """Age the puffs; every ALARM_CHECK_S the ants that sense one react."""
    if not col.alarms:
        col.alarmed.clear()
        return
    for p in col.alarms:
        p[2] += dt
    col.alarms = [p for p in col.alarms if _faded(p) >= C.ALARM_FLOOR]
    if not col.alarms:
        col.alarmed.clear()
        return
    col.alarm_acc += dt
    if col.alarm_acc < C.ALARM_CHECK_S:
        return
    col.alarm_acc %= C.ALARM_CHECK_S
    for a in col.workers:
        if id(a) in col.alarmed or not _can_react(col, a):
            continue
        sensed = level(col, a.x, a.y)
        if sensed >= C.ALARM_SENSE:
            _react(col, a, sensed)


def run(a, dt, col):
    """Task alarm: a fast, wild walk until the timer ends."""
    a.timer -= dt
    if a.timer <= 0:
        WK.go_home(a, col)
        return
    rng = col.spider_rng
    if rng.random() < dt / C.ALARM_TURN_S:
        a.heading = (a.heading + rng.choice((1, -1)) * rng.randint(1, 3)) % 8
    Ant.update(a, dt * C.ALARM_PACE, col.world, col.rng)
