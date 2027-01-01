"""Passing creatures (phase 11 block 3): one at a time crosses the surface now and then.
A springtail hops and can be caught as prey, a woodlouse walks slowly and is ignored, a
ladybird climbs a stem with aphids and is chased off by an ant, a beetle is quick and ants
turn away from it. Creatures are not cells, not saved, and use their own random stream
(col.rng is never drawn here). Columns are floats on the surface row; sizes are frame px."""
import random

from . import aphids as AP
from . import config as C
from . import store as ST
from .seasons import indoors
from . import food as FD

CREATURE_MIX = 0xC2EA


class Creature:
    __slots__ = ("kind", "fx", "x", "y", "dir", "left", "state", "timer", "lift", "stem",
                 "tried", "hop_left", "hop_len", "target")

    def __init__(self, kind, fx, direction):
        self.kind = kind
        self.fx = fx
        self.x = int(fx)
        self.y = 0
        self.dir = direction
        self.left = 0.0
        self.state = "walk"
        self.timer = 0.0
        self.lift = 0.0
        self.stem = -1
        self.tried = set()
        self.hop_left = 0.0
        self.hop_len = 0.0
        self.target = 0.0


def init(col):
    """Runtime state of a colony (nothing is saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.creature = None
    col.creature_rng = random.Random(seed ^ CREATURE_MIX)
    col.creature_wait = col.creature_rng.uniform(*C.CREATURE_FIRST_S)
    col.creatures = 0
    col.caught = 0
    col.chased = 0
    col.avoids = 0


def _place(col, c):
    surf = col.world.surface
    c.x = max(0, min(C.GRID_W - 1, int(c.fx)))
    c.y = int(surf[c.x]) - 1


def _ground_column(col, rng):
    nest = col.nest
    for _ in range(8):
        x = rng.randint(2, C.GRID_W - 3)
        if nest is None or not nest.in_keep(x):
            return x
    x = rng.randint(2, C.GRID_W - 3)
    return FD._outside_keep(nest, x) if nest is not None else x


def spawn(col):
    rng = col.creature_rng
    names = list(C.CREATURE_KINDS)
    kind = rng.choices(names, weights=[C.CREATURE_KINDS[k]["w"] for k in names])[0]
    shown = [i for i in col.stem_cluster
             if AP.shown(col.world, col.stems[i])] if getattr(col, "stem_cluster", None) else []
    if kind == "ladybird" and not shown:
        kind = "woodlouse"
    spec = C.CREATURE_KINDS[kind]
    d = rng.choice((1, -1))
    if kind == "ladybird":
        i = rng.choice(shown)
        st = col.stems[i]
        fx = max(1.0, min(C.GRID_W - 2.0, st["x"] + d * rng.uniform(*spec["dist"])))
        c = Creature(kind, fx, 1 if st["x"] > fx else -1)
        c.stem = i
        c.target = float(st["x"])
        c.left = abs(st["x"] - fx)
    else:
        c = Creature(kind, float(_ground_column(col, rng)), d)
        c.left = float(rng.uniform(*spec["dist"]))
        if kind == "springtail":
            c.state = "rest"
            c.timer = rng.uniform(*C.SPRINGTAIL_REST_S)
    _place(col, c)
    col.creature = c
    col.creatures += 1
    col.events.emit("creature", c.x, c.y, c)


def _end(col):
    col.creature = None
    col.creature_wait = col.creature_rng.uniform(*C.CREATURE_GAP_S)


def step(col, dt):
    if not C.CREATURES_ON or col.ended():
        return
    c = col.creature
    if c is None:
        if indoors(col) or col.rain_plug:
            return
        col.creature_wait -= dt
        if col.creature_wait <= 0:
            spawn(col)
        return
    _move(col, c, dt)
    if c.state == "gone":
        _end(col)
        return
    if c.kind == "beetle":
        _avoid(col, c)
    elif c.kind == "ladybird" and c.state in ("climb", "wait"):
        _chase(col, c)


def _walk(col, c, dist):
    c.fx += c.dir * dist
    c.left -= abs(dist)
    if c.fx < 0 or c.fx >= C.GRID_W or c.left <= 0:
        c.fx = max(0.0, min(C.GRID_W - 0.01, c.fx))
        c.state = "gone"
    _place(col, c)


def _move(col, c, dt):
    spec = C.CREATURE_KINDS[c.kind]
    k = c.kind
    if k in ("woodlouse", "beetle"):
        _walk(col, c, spec["speed"] * dt)
    elif k == "springtail":
        if c.state == "rest":
            c.lift = 0.0
            c.timer -= dt
            if c.timer <= 0:
                rng = col.creature_rng
                c.hop_len = float(rng.randint(*C.SPRINGTAIL_HOP))
                c.hop_left = c.hop_len
                c.state = "hop"
        else:
            step_d = min(c.hop_left, spec["speed"] * dt)
            c.hop_left -= step_d
            frac = 1.0 - c.hop_left / c.hop_len if c.hop_len > 0 else 1.0
            c.lift = 4.0 * C.SPRINGTAIL_HOP_PX * frac * (1.0 - frac)
            _walk(col, c, step_d)
            if c.hop_left <= 0 and c.state == "hop":
                c.state = "rest"
                c.lift = 0.0
                c.timer = col.creature_rng.uniform(*C.SPRINGTAIL_REST_S)
    else:
        _ladybird(col, c, spec, dt)


def _ladybird(col, c, spec, dt):
    st = col.stems[c.stem]
    if c.state == "walk":
        step_d = spec["speed"] * dt
        if abs(c.target - c.fx) <= step_d:
            c.fx = c.target
            _place(col, c)
            c.state = "climb"
            c.lift = 0.0
            return
        c.fx += c.dir * step_d
        _place(col, c)
    elif c.state == "climb":
        top = max(0.0, col.clusters[col.stem_cluster[c.stem]]["s"] - 6.0)
        c.lift = min(top, c.lift + C.LADYBIRD_CLIMB_PX * dt)
        if c.lift >= top:
            c.state = "wait"
            c.timer = col.creature_rng.uniform(*C.LADYBIRD_STAY_S)
    elif c.state == "wait":
        c.timer -= dt
        if c.timer <= 0:
            _fly(c)
    elif c.state == "fly":
        c.timer -= dt
        c.lift += C.LADYBIRD_FLY_PX * dt
        if c.timer <= 0:
            c.state = "gone"
    c.x = st["x"] if c.state in ("climb", "wait", "fly") else c.x


def _fly(c):
    c.state = "fly"
    c.timer = C.LADYBIRD_FLY_S


def _chase(col, c):
    for a in col.workers:
        on_col = a.x == c.x and a.y < col.world.surface[a.x] and a.climb <= 0
        on_stem = a.task in ("climb", "milk") and a.perch == c.stem
        if on_col or on_stem:
            _fly(c)
            col.chased += 1
            col.events.emit("chase", c.x, c.y)
            return


def avoid(col, c, reach):
    """Searchers outside within reach cells ahead of c turn away, once each; returns how many
    turned now. Shared with the spider."""
    surf = col.world.surface
    n = 0
    for a in col.workers:
        if a.task not in ("search", "out") or a.y >= surf[a.x] or id(a) in c.tried:
            continue
        ahead = (a.x - c.x) * c.dir
        if 0 < ahead <= reach and abs(a.y - c.y) <= 2:
            c.tried.add(id(a))
            a.heading = (a.heading + 4) % 8
            n += 1
    return n


def _avoid(col, c):
    col.avoids += avoid(col, c, C.BEETLE_AVOID)


def catch(a, col):
    """A searcher beside a resting springtail may catch it (one roll per ant)."""
    c = col.creature
    if c is None or c.kind != "springtail" or c.state != "rest":
        return False
    if abs(a.x - c.fx) > C.SPRINGTAIL_TOUCH or abs(a.y - c.y) > 2 or id(a) in c.tried:
        return False
    c.tried.add(id(a))
    if col.creature_rng.random() >= C.SPRINGTAIL_CATCH_P:
        return False
    a.carrying = "prey"
    a.load = ST.found(col.world.seed, {"kind": "insect", "x": a.x, "y": a.y, "left": 1, "t": a.age})
    a.trail_t = 0.0
    col.caught += 1
    col.version += 1
    col.events.emit("prey", a.x, a.y, a)
    _end(col)
    return True
