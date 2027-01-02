"""The ants' alarm (phase 16 block 2): short lived scent puffs that grow and fade. An ant that
senses one reacts once: it runs about wildly, or
rushes at the spider and bites it until it flees. No pygame and nothing is saved; decisions draw
from col.spider_rng, never from col.rng."""
import math

from . import config as C
from . import workers as WK
from .ants import Ant
from .roles import age_days
from .seasons import indoors

SLOT_SLACK = 2      # columns an attacker may be off its place beside a beetle and still bite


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


def opponent(col):
    """What the ants fight: the spider, else a beetle that is inside or leaving."""
    if col.spider is not None:
        return col.spider
    s = getattr(col, "intruder", None)
    return s if s is not None and s.state in ("in", "flee") else None


def _can_react(col, a):
    if (a.role == "test" or a.emerge > 0 or a.share_t > 0 or a.held is not None
            or a.carrying is not None or a.climb > 0 or a.pot is not None
            or a.task in ("plug", "unplug", "alarm", "attack")):
        return False
    s = getattr(col, "intruder", None)
    if a.y - col.world.surface[a.x] > C.ALARM_DEPTH and (s is None or s.state != "in"):
        return False
    return not (indoors(col) or col.rain_plug)


def _react(col, a, sensed):
    col.alarmed.add(id(a))
    a.target = a.stand = None
    a.pause = 0
    a.sip = 0.0
    puff(col, a.x, a.y, C.ALARM_RELAY * sensed)
    s, rng = opponent(col), col.spider_rng
    if s is not None and s.state != "flee" and len(s.foes) < C.ATTACK_MAX \
            and rng.random() < (C.ATTACK_P_OLD if age_days(a) >= C.DIG_AGE_D else C.ATTACK_P):
        s.foes.append(a)
        a.task = "attack"
        a.timer = C.ATTACK_S if s is col.spider else C.BEETLE_FIGHT_S
        return
    a.task = "alarm"
    a.timer = rng.uniform(*C.ALARM_RUN_S)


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


def biting(col, a, s):
    """Whether attacker a can bite spider s from where it stands."""
    return (a.task == "attack" and WK.above_ground(col.world, a)
            and abs(a.x - s.x) <= C.BITE_REACH and abs(a.y - s.y) <= C.BITE_ROWS)


def _face_bite(a, col, s):
    a.pause = 0
    a.dir = a.heading = 0 if s.x >= a.x else 4
    a.hface = 1 if a.dir == 0 else -1


def _floor(col, s):
    """The walkable floor cells of the beetle's room."""
    return WK.room_floor(col, s.room)


def _in_room(a, floor):
    return bool(floor) and min(x for x, _ in floor) <= a.x <= max(x for x, _ in floor) \
        and abs(a.y - max(y for _, y in floor)) <= C.BITE_ROWS


def biting_beetle(col, a, s):
    """Whether attacker a can bite the beetle from where it stands."""
    return (a.task == "attack" and abs(a.x - s.x) <= C.BITE_REACH
            and _in_room(a, _floor(col, s)))


def _attack_beetle(a, dt, col, s):
    """To the beetle's room, then to a place beside it on the floor, and bite."""
    a.timer -= dt
    if a.timer <= 0 or a not in s.foes or s.state != "in":
        if a in s.foes:
            s.foes.remove(a)
        WK.go_home(a, col)
        return
    world, floor = col.world, _floor(col, s)
    if not _in_room(a, floor):
        a.seek(dt, world, col.rng, WK.room_field(col, s.room).dist, a.speed * C.ALARM_PACE)
        return
    want = s.x + C.ATTACK_SLOTS[s.foes.index(a)]
    tx, ty = min(floor, key=lambda c: (abs(c[0] - want), -c[1]))
    if abs(a.x - tx) > SLOT_SLACK:      # it crawls on: near its place is near enough
        if a.walk_to(dt, world, col.rng, tx, ty, a.speed * C.ALARM_PACE) is None and a.x != tx:
            Ant.update(a, dt, world, col.rng)
        return
    _face_bite(a, col, s)
    if biting_beetle(col, a, s):
        s.nerve -= C.BEETLE_BITE_NERVE * dt
        a.frame = int(col.t / C.BITE_FRAME_S) % 2
    else:
        a.frame = 0


def attack(a, dt, col):
    """Task attack: to its place beside the spider or the beetle, then face it and bite."""
    s, world = opponent(col), col.world
    if s is not None and s is getattr(col, "intruder", None):
        _attack_beetle(a, dt, col, s)
        return
    a.timer -= dt
    if (a.timer <= 0 or s is None or a not in s.foes
            or (s.state == "flee" and abs(a.x - s.x) > C.ATTACK_LEAVE)):
        if s is not None and a in s.foes:
            s.foes.remove(a)
        WK.go_home(a, col)
        return
    if not WK.above_ground(world, a):
        a.seek(dt, world, col.rng, WK.out_field(col).dist, a.speed * C.ALARM_PACE)
        return
    tx = max(0, min(C.GRID_W - 1, s.x + C.ATTACK_SLOTS[s.foes.index(a)]))
    ty = int(world.surface[tx]) - 1
    if a.x != tx:
        if a.walk_to(dt, world, col.rng, tx, ty, a.speed * C.ALARM_PACE) is None and a.x != tx:
            Ant.update(a, dt, world, col.rng)
        return
    _face_bite(a, col, s)
    if biting(col, a, s):
        s.nerve -= C.BITE_NERVE * dt
        a.frame = int(col.t / C.BITE_FRAME_S) % 2
    else:
        a.frame = 0
