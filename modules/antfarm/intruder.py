"""The digging beetle (phase 16 block 4). A few times a year it walks up, digs a slanting burrow
into a room and, once driven off or full, backs out the way it came.

Its head moves along one line: negative s runs along the grass to the digging place, then the
traced burrow. The body lies between two points of that line. No pygame, nothing is saved (only
the burrow is, in nest.spurs), and its decisions draw from col.beetle_rng, never col.rng."""
import math
import random

from . import alarm as AL
from . import brood as B
from . import burrow as BR
from . import config as C
from . import creatures as CR
from . import workers as WK
from . import world as W
from .nav import arrived
from .roles import enough
from .seasons import indoors

DEMO_GAP_S = 5.0
REFUGE_ROWS = 6         # a refuge's floor lies at least this far below the beetle's room
RESCUE_EVERY_S = 1.0
_BUSY = ("alarm", "attack", "plug", "unplug", "rescue", "explore")
GRASS_UP = 3.0          # rows the middle of the body walks above the ground row


class Track:
    """The line of a visit: along the grass before column x0, then the burrow's points."""

    def __init__(self, world, x0, d, points, cells=()):
        self.world, self.x0, self.d = world, x0, d
        self.cells = list(cells)        # (cell, s) to dig, in order along the line
        self.pts, self.at = points, [0.0]
        for a, b in zip(points, points[1:]):
            self.at.append(self.at[-1] + math.dist(a, b))
        self.end = self.at[-1]

    def point(self, s):
        """Where the body is at s: the line, raised where it leaves the grass."""
        if s <= 0 or len(self.pts) < 2:
            x = self.x0 + self.d * s
            col = max(0, min(C.GRID_W - 1, int(round(x))))
            return x, self.world.surface[col] - GRASS_UP
        for i in range(1, len(self.pts)):
            if s <= self.at[i]:
                f = (s - self.at[i - 1]) / max(1e-9, self.at[i] - self.at[i - 1])
                a, b = self.pts[i - 1], self.pts[i]
                up = max(0.0, GRASS_UP - s / 2)
                return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f - up
        return self.pts[-1]


class Intruder:
    __slots__ = ("s", "x", "y", "dir", "state", "timer", "track", "room", "foes", "nerve",
                 "strike", "kills", "ate", "meal_t", "tried", "told", "dug", "params",
                 "start", "way", "reached", "stay", "puff")

    def __init__(self, params, track, start):
        self.params = params        # (x0, angle, d)
        self.track = track
        self.s = self.start = start
        self.x = self.y = 0
        self.dir = params[2]        # the way it faces, +1 east
        self.state = "walk"
        self.timer = 0.0            # sim s since the last bite of earth
        self.stay = 0.0             # sim s inside
        self.puff = 0.0             # sim s until the next alarm puff
        self.room = None
        self.foes = []              # ants biting it
        self.nerve = 1.0
        self.strike = C.BEETLE_STRIKE_S
        self.kills = self.ate = 0
        self.meal_t = C.BEETLE_EAT_S
        self.tried = set()          # ants it has turned
        self.told = False
        self.dug = 0                # cells it has dug
        self.way = 1                # which way along the floor it crawls
        self.reached = 0            # cells of track.cells it has passed

    def pose(self, s=None):
        """(x, y, angle) of the body's middle with its near end at s (default where it is);
        angle in degrees, counter-clockwise, of the line from the far end of the body
        (s - length) to the near one."""
        s = self.s if s is None else s
        a, b = self.track.point(s), self.track.point(s - C.BEETLE_LEN)
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                math.degrees(math.atan2(b[1] - a[1], a[0] - b[0])))


def init(col):
    """Runtime state of a colony (nothing is saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.intruder = None
    col.beetle_rng = random.Random(seed ^ C.BEETLE_MIX)
    col.beetle_wait = col.beetle_rng.uniform(*C.BEETLE_FIRST_S)
    col.beetle_tries = 0
    col.beetle_acc = 1.0            # sim s since the last try for a line
    col.beetle_demo = False
    col.beetles = col.beetle_ate = col.rescued = 0
    col.rescue_acc = 0.0


def danger(col):
    """A beetle is digging or inside."""
    s = col.intruder
    return s is not None and s.state in ("dig", "in")


def _depth(col, i):
    """The floor row of pile i."""
    floor = col.nest.rooms[i - 1]["floor"] if i else col.nest.floor
    return max(y for _, y in floor)


def refuge(col):
    """The deepest finished room well below the beetle's, not the pantry; None without one."""
    s = col.intruder
    if s is None or s.room is None:
        return None
    least = _depth(col, s.room) + REFUGE_ROWS
    rooms = [i for i in [0] + col.finished()
             if i != s.room and i not in col.pantries() and _depth(col, i) >= least]
    return max(rooms, key=lambda i: _depth(col, i)) if rooms else None


def threatened(col, to):
    """The piles with brood to carry to `to`: the beetle's room first, then the shallowest."""
    s = col.intruder
    piles = {B.pile_of(b, col.nest) for b in col.brood}
    reach = _depth(col, s.room) + C.BEETLE_FEAR
    out = [p for p in piles
           if p != to and _depth(col, p) < _depth(col, to) and _depth(col, p) <= reach]
    return sorted(out, key=lambda p: (p != s.room, _depth(col, p), p))


def _may_carry(a, roles=("nurse", "idle")):
    return (a.role in roles and a.emerge <= 0 and a.share_t <= 0 and a.held is None
            and a.pot is None and a.carrying is None and a.climb <= 0 and a.task not in _BUSY)


def _call_carriers(col):
    """Send the nearest nurses and idle ants for the brood in the threatened piles."""
    to = refuge(col)
    if to is not None:
        call(col, threatened(col, to), to, C.BEETLE_CARRIERS)


def call(col, piles, to, most):
    """Up to `most` ants carrying from the piles to `to`, the nearest first."""
    at = [a for a in col.workers
          if a.task == "rescue" or (a.task == "move" and a.carrying == "brood"
                                    and a.target and a.target[0] == to)]
    left = most - len(at)
    for p in piles:
        if left <= 0:
            return
        need = sum(1 for b in col.brood if B.pile_of(b, col.nest) == p) \
            - sum(1 for a in at if a.task == "rescue" and a.target[0] == p)
        if need <= 0:
            continue
        x, y = col.pile_anchor(p)
        free = sorted((a for a in col.workers if _may_carry(a)),
                      key=lambda a: abs(a.x - x) + abs(a.y - y))
        for a in free[:min(need, left)]:
            a.task = "rescue"
            a.target = (p, to)
            a.stand = None
            at.append(a)
            left -= 1


def run_rescue(a, dt, col):
    """Task rescue: to the threatened pile, take one item and carry it to the refuge."""
    p, to = a.target
    wet = col.flood is not None and col.flood["room"] == p
    pile = [b for b in col.brood if B.pile_of(b, col.nest) == p] if danger(col) or wet else []
    if not pile:
        WK.go_home(a, col)
        return
    f = col.pile_field(p)
    if not arrived(col.world, f.dist, a.x, a.y):
        a.seek(dt, col.world, col.rng, f.dist, a.speed)
        return
    b = max(pile, key=lambda b: b["age"])
    col.brood.remove(b)
    col.brood_rev += 1
    b.pop("up", None)
    a.held = b
    a.carrying = "brood"
    a.role = "nurse"
    a.target = (to, -1)
    a.task = "move"
    if wet:
        col.flood_carried += 1
    else:
        col.rescued += 1


def demo(col):
    """--beetle: it comes at once, again and again (checks)."""
    col.beetle_demo = True
    col.beetle_wait = 0.0


def allowed(col):
    """Whether a beetle may come. The demo asks only for a living colony, an open nest and
    no burrow."""
    if not C.BEETLE_ON or col.ended() or col.nest is None or not col.nest.opened \
            or col.nest.burrow() is not None:
        return False
    if col.beetle_demo:
        return True
    return (not indoors(col) and not col.rain_plug and col.spider is None and col.quarry is None
            and col.flight is None
            and enough(col.workers, C.BEETLE_MIN_WORKERS))


def _place(s):
    x, y, _ = s.pose()
    s.x = max(0, min(C.GRID_W - 1, int(round(x))))
    s.y = max(0, min(C.GRID_H - 1, int(round(y))))


def _come(col, dt):
    if not allowed(col):
        return
    col.beetle_wait -= dt
    if col.beetle_wait > 0:
        return
    col.beetle_acc += dt
    if col.beetle_acc < 1.0:
        return
    col.beetle_acc = 0.0
    found = BR.find(col, col.beetle_rng)
    if found is not None:
        spawn(col, *found[:3])
        return
    col.beetle_tries += 1
    if col.beetle_tries >= C.BEETLE_TRIES:
        col.beetle_tries = 0
        col.beetle_wait = C.BEETLE_RETRY_S
        col.beetle_acc = 1.0


def spawn(col, x0, angle, d):
    """A beetle past the world's edge, walking to column x0."""
    track = Track(col.world, x0, d, [(float(x0), float(col.nest.ground[x0]))])
    start = -float((x0 if d > 0 else C.GRID_W - x0) + C.SPIDER_EDGE)
    s = col.intruder = Intruder((x0, angle, d), track, start)
    _place(s)
    col.beetles += 1
    col.beetle_tries = 0
    col.beetle_acc = 1.0
    return s


def flee(col, s):
    """Back out the way it came, nose first."""
    if s.state != "flee":
        s.state = "flee"
        s.dir = -s.params[2]


def _start_dig(col, s):
    x0, angle, d = s.params
    t = BR.trace(col, x0, angle, d)
    if t is None:
        flee(col, s)
        return
    BR.record(col.nest, t)
    s.track = Track(col.world, x0, d, t["points"], zip(t["cells"], t["at"]))
    s.room = t["room"]
    s.state = "dig"
    s.timer = 0.0
    _place(s)
    col.events.emit("beetle", s.x, s.y, s)


def _dig_to(col, s, head):
    """Dig the burrow's cells up to `head` along the line. False when one of them may no
    longer be dug."""
    b = col.nest.burrow()
    if b is None:
        return False
    w, ground = col.world, col.nest.ground
    bad = None
    lo, hi = b["keep"]
    cells = s.track.cells
    while s.reached < len(cells) and cells[s.reached][1] <= head:
        c = cells[s.reached][0]
        if w.is_solid(*c):
            if bad is None:
                bad = BR._forbidden(col)
            if c in bad or w.material(*c) not in W.DIGGABLE or w.material(*c) == W.HOLLOW:
                return False
            old = w.dig(*c)
            s.dug += 1
            if s.dug <= C.BURROW_HEAP:
                gx = max(0, min(C.GRID_W - 1, lo - 1 if s.params[2] > 0 else hi + 1))
                col.spawn_grain(gx, ground[gx] - 1, W.spoil_shade(old))
            col.version += 1
        s.reached += 1
    return True


def _dig(col, s, dt):
    s.timer += dt
    while s.state == "dig" and s.timer >= C.BEETLE_BITE_S:
        s.timer -= C.BEETLE_BITE_S
        x, y = s.track.point(s.s)
        cx = max(0, min(C.GRID_W - 1, int(round(x))))
        cy = max(0, min(C.GRID_H - 1, int(round(y))))
        head = min(s.track.at[1],
                   s.s + C.BEETLE_BITE_S * C.BEETLE_DIG / col.world.dig_mult(cx, cy))
        if not _dig_to(col, s, head):
            flee(col, s)
            return
        s.s = head
        if head >= s.track.at[1]:
            _enter(col, s)


def _enter(col, s):
    s.state = "in"
    s.stay = 0.0
    s.way = 1
    _place(s)
    _alarm(col, s)
    col.events.emit("breakin", s.x, s.y, s)


def _alarm(col, s):
    x, y = s.track.point(s.s)
    AL.puff(col, int(round(x)), int(round(y)), 1.0)
    s.puff = C.BEETLE_PUFF_S


def _strike(col, s, dt):
    """Drop the ants that have left the fight; strike at a biting one now and then."""
    s.foes = [a for a in s.foes if a.task == "attack" and a in col.workers]
    if s.kills >= C.BEETLE_KILLS_MAX:
        return
    near = [a for a in s.foes if AL.biting_beetle(col, a, s)]
    if not near:
        return
    s.strike -= dt
    if s.strike > 0:
        return
    s.strike = C.BEETLE_STRIKE_S
    rng = col.beetle_rng
    if rng.random() < C.BEETLE_STRIKE_P:
        a = rng.choice(near)
        s.foes.remove(a)
        col.kill(a, "beetle")
        s.kills += 1


def _eat(col, s, dt):
    """Now and then one brood item of the room's pile."""
    s.meal_t -= dt
    while s.meal_t <= 0:
        s.meal_t += C.BEETLE_EAT_S
        if s.ate >= C.BEETLE_BROOD_MAX:
            return
        pile = [i for i, b in enumerate(col.brood) if B.pile_of(b, col.nest) == s.room]
        if not pile:
            continue
        stage = col.brood.pop(col.beetle_rng.choice(pile))["stage"]
        if stage == "egg":
            col.dead_eggs += 1
        elif stage == "larva":
            col.dead_larvae += 1
        else:
            col.dead_pupae += 1
        s.ate += 1
        col.beetle_ate += 1
        col.brood_rev += 1


def _inside(col, s, dt):
    """To and fro along the floor part of the line until it has had enough."""
    s.stay += dt
    lo, hi = s.track.at[2], s.track.end
    left = C.BEETLE_CRAWL * dt
    pos = s.s
    if pos < lo:                        # still on the way down
        step = min(left, lo - pos)
        pos, left = pos + step, left - step
    if pos >= lo and hi - lo >= 1.0:
        left %= 2 * (hi - lo)
        while left > 0:
            room = hi - pos if s.way > 0 else pos - lo
            if left <= room:
                pos += s.way * left
                break
            pos, left, s.way = (hi if s.way > 0 else lo), left - room, -s.way
    if not _dig_to(col, s, pos):
        flee(col, s)
        return
    s.s = pos
    if s.stay >= C.BEETLE_STAY_S:
        flee(col, s)


def _leave(col, s, dt):
    s.s -= C.BEETLE_FLEE_SPEED * dt
    b = col.nest.burrow() if col.nest is not None else None
    if b is not None and s.s < 0:
        b["fill"] = True
    if s.s <= s.start:
        col.intruder = None
        col.beetle_wait = (DEMO_GAP_S if col.beetle_demo
                           else col.beetle_rng.uniform(*C.BEETLE_GAP_S))


def step(col, dt):
    s = col.intruder
    if danger(col):
        col.rescue_acc += dt
        if col.rescue_acc >= RESCUE_EVERY_S:
            col.rescue_acc %= RESCUE_EVERY_S
            _call_carriers(col)
    else:
        col.rescue_acc = RESCUE_EVERY_S
    if s is None:
        _come(col, dt)
        return
    if s.state in ("dig", "in") and (indoors(col) or col.rain_plug):
        flee(col, s)
    if s.state == "walk":
        s.s = min(0.0, s.s + C.BEETLE_SPEED * dt)
        if s.s >= 0.0:
            _start_dig(col, s)
    elif s.state == "dig":
        _dig(col, s, dt)
    elif s.state == "in":
        _strike(col, s, dt)
        _eat(col, s, dt)
        s.puff -= dt
        if s.puff <= 0:
            _alarm(col, s)
        if s.nerve <= 0:
            flee(col, s)
        else:
            _inside(col, s, dt)
    else:
        _leave(col, s, dt)
    if col.intruder is None:
        return
    _place(s)
    if s.state == "walk":
        CR.avoid(col, s, C.SPIDER_AVOID)
