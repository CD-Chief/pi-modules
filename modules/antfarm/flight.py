"""The flight day (phase 15 blocks 1 and 2): on a dry light day in colony summer the winged
queens and males waiting in the nest walk out, take off, meet males from elsewhere in the air
and fly away. --flight flies made-up ones instead.

Nothing here touches the colony's food, brood or numbers (winged.py raises the ants). No
pygame. Only `flight_year` is saved, and every draw comes from col.flight_rng, never col.rng. Cells are x, y; fx, fy are frame px of a flyer's feet."""
import math
import random

from . import aphids as AP
from . import config as C
from . import queens as QN
from . import seasons as SE
from . import workers as WK
from .ants import Ant
from .nav import arrived

ON_FOOT = ("out", "go")
FRAME_W = C.GRID_W * C.SCALE
CHASE = 1.5             # a chosen male flies this much faster, so that he reaches her
MEET_PX = 8.0
STEM_GAP_PX = 30.0      # a queen waits at the foot while another is this low on her stem


class Flyer(Ant):
    __slots__ = ("sex", "own", "state", "fx", "fy", "goal", "mate", "air_t", "wait", "beat",
                 "side_x", "raised")

    def __init__(self, sex, x, y, rng, world=None, own=True):
        queen = sex == "queen"
        super().__init__("gyne" if queen else "male", x, y, rng.choice((0, 4)),
                         C.QUEEN_SPEED if queen else C.WORKER_SPEED, rng, world)
        self.sex = sex
        self.own = own
        self.raised = False     # raised from the colony's brood (winged.py)
        self.state = "out"
        self.fx, self.fy = 2.0 * x + 1, 2.0 * y + 2
        self.goal = (self.fx, self.fy)
        self.mate = None
        self.air_t = 0.0        # sim s in this state (in the air: since take-off)
        self.wait = 0.0         # this state's timer
        self.beat = rng.randrange(4)
        self.side_x = x         # column it takes off from


class Flight:
    __slots__ = ("t", "queue", "next_t", "guests", "guest_t", "guest_side", "x", "stems",
                 "queens", "over", "back")

    def __init__(self, queue, guests, x, stems):
        self.t = 0.0
        self.queue = queue          # own winged ants still to come: the waiting ants, or
        #                             (--flight) made-up "queen" and "male"
        self.next_t = 0.0
        self.guests = guests        # males from elsewhere still to come
        self.guest_t = None         # sim s to the next one, None before the first climb
        self.guest_side = 1
        self.x = x                  # entrance column
        self.stems = stems          # stem indices for the queens, nearest first
        self.queens = 0             # own queens that have come out
        self.over = False           # called off: nobody new, everyone leaves
        self.back = 0               # queens of this flight that come back to the nest


def init(col):
    """Runtime state of a colony (only flight_year is saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.flyers = []
    col.flight = None
    col.flight_rng = random.Random(seed ^ C.FLIGHT_MIX)
    col.flight_wait = col.flight_rng.uniform(*C.FLIGHT_WAIT_S)
    col.flight_demo = False
    col.flight_year = 0         # the last colony year with a flight
    col.flights = col.mated = 0


def demo(col):
    """--flight: a flight at once, again and again (checks)."""
    col.flight_demo = True
    col.flight_wait = 0.0


def allowed(col):
    """Whether a flight may start. The demo asks only for a living colony, an open nest,
    no rain and nobody kept indoors."""
    if not C.FLIGHT_ON or col.ended() or col.nest is None or not col.nest.opened \
            or SE.indoors(col) or col.wx["rain"] > 0:
        return False
    if col.flight_demo:
        return True
    season, day, _ = SE.at(col.t)
    return (season == "summer" and day >= C.FLIGHT_FROM_D and bool(col.winged)
            and (day >= C.FLIGHT_LATE_D or not _winged_brood(col))
            and not col.rain_plug and (col.day is None or col.day >= C.FLIGHT_DAY)
            and col.spider is None and col.quarry is None and col.intruder is None
            and col.nest.burrow() is None)


def _winged_brood(col):
    """Winged brood still to come out, also in a carrier's jaws."""
    return (any("caste" in b for b in col.brood)
            or any(a.held is not None and "caste" in a.held for a in col.workers))


def _sex(q):
    return q if isinstance(q, str) else q.sex


def stems_for(col, cx):
    """The stems queens take off from: shown, bare of aphids, tall enough, near the entrance
    and outside every keep, the nearest first."""
    out = [(abs(st["x"] - cx), i) for i, st in enumerate(col.stems)
           if i not in col.stem_cluster and st["len"] >= C.FLIGHT_STEM_MIN
           and abs(st["x"] - cx) <= C.FLIGHT_NEAR and 0 <= st["x"] < C.GRID_W
           and not col.nest.in_keep(st["x"]) and AP.shown(col.world, st)]
    return [i for _, i in sorted(out)[:C.FLIGHT_STEMS]]


def start(col):
    rng = col.flight_rng
    cx = WK.entrance_x(col.nest)
    if col.flight_demo:
        queue = (["queen"] * rng.randint(*C.FLIGHT_QUEENS)
                 + ["male"] * rng.randint(*C.FLIGHT_MALES))
    else:
        queue = list(col.winged)
    rng.shuffle(queue)
    col.flight = Flight(queue, rng.randint(*C.FLIGHT_GUESTS), cx, stems_for(col, cx))
    col.flights += 1
    if not col.flight_demo:
        col.flight_year = SE.at(col.t)[2]


def room_cells(col):
    """Where a winged ant waits: the floor of the finished room nearest the surface by path
    that is not the queen's or the pantry, else of the founding chamber."""
    w = col.world
    sides = [WK.out_field(col, s).dist for s in (1, -1)]    # the fields the walk uses
    best, near = None, None
    for i in col.finished():
        if i == col.home() or i in col.pantries():
            continue
        cells = [(x, y) for x, y in col.nest.rooms[i - 1]["floor"] if w.walk[y * C.GRID_W + x]]
        d = min((f[y * C.GRID_W + x] for f in sides for x, y in cells
                 if f[y * C.GRID_W + x] >= 0), default=None)
        if d is not None and (near is None or d < near):
            best, near = cells, d
    if best is None:
        best = [(x, y) for x, y in col.nest.floor if w.walk[y * C.GRID_W + x]]
    return best


def _target(col, f, fl):
    """The column it takes off from: a stem for a queen in turn, else 6 to 30 cells past the
    keep on either side."""
    if f.sex == "queen" and fl.stems:
        f.perch = fl.stems[fl.queens % len(fl.stems)]
        f.side_x = col.stems[f.perch]["x"]
        return
    rng = col.flight_rng
    lo, hi = col.nest.keep
    off = rng.randint(6, 30)
    x = lo - off if rng.random() < 0.5 else hi + off
    f.side_x = max(0, min(C.GRID_W - 1, x))


def _come_out(col, fl):
    """The next of the queue sets out: a waiting ant from where it stands, a made-up one
    from the waiting room."""
    q = fl.queue[0]
    if isinstance(q, str):
        cells = room_cells(col)
        if not cells:
            return False
        rng = col.flight_rng
        x, y = rng.choice(cells)
        f = Flyer(fl.queue.pop(0), x, y, rng, col.world)
    else:
        f = fl.queue.pop(0)
        if f not in col.winged:
            return False
        col.winged.remove(f)
        f.state, f.task = "out", ""
        f.air_t = f.share_t = f.timer = f.acc = 0.0
        f.share_food = False
    _target(col, f, fl)
    if f.sex == "queen":
        fl.queens += 1
    col.flyers.append(f)
    return True


def _face(f, sign):
    f.dir = f.heading = 0 if sign >= 0 else 4


def _walk_out(col, f, dt):
    """State out: up through the nest to the surface outside the keep. True when drawn
    things changed."""
    f.air_t += dt
    side = 1 if f.side_x > col.flight.x else -1
    dist = WK.out_field(col, side).dist
    if arrived(col.world, dist, f.x, f.y):
        f.state, f.air_t, f.acc = "go", 0.0, 0.0
        f.normal = (0, -1)
        if col.flight.over:             # called off: it takes off right here
            f.side_x, f.perch = f.x, -1
        return True
    return f.seek(dt, col.world, col.flight_rng, dist, f.speed)


def _walk_to_target(col, f, dt):
    """State go: along the ground, a column at a time. True when it moved."""
    f.air_t += dt
    f.acc += f.speed * dt
    moved = False
    while f.acc >= 1.0 and f.x != f.side_x:
        f.acc -= 1.0
        sign = 1 if f.side_x > f.x else -1
        f.x += sign
        f.y = int(col.world.surface[f.x]) - 1
        f.normal = (0, -1)
        f.frame ^= 1
        _face(f, sign)
        moved = True
    if f.x == f.side_x:
        f.acc = 0.0
    return moved


def _foot(col, f):
    """Frame px of the feet of a flyer standing on the ground."""
    return 2.0 * f.x + 1, 2.0 * int(col.world.surface[f.x])


def _stem_point(col, f):
    """Frame px of a climber at its height up its stem."""
    st = col.stems[f.perch]
    px, py = AP.point(st, f.climb)
    return 2 * st["x"] + st["bx"] + px, 2 * int(col.world.surface[st["x"]]) + 1 + py


def _first_up(col):
    """The first queen at her take-off: the males from elsewhere start coming."""
    fl = col.flight
    if fl.guest_t is None:
        fl.guest_t = 0.0
        col.events.emit("swarm", fl.x, max(0, int(col.world.surface[fl.x]) - C.FLIGHT_SWARM_UP))


def _beat(col, f):
    f.state, f.air_t = "beat", 0.0
    f.wait = col.flight_rng.uniform(*C.FLIGHT_BEAT_S)
    f.frame = 0
    if f.sex == "queen":
        _first_up(col)


def _arrived_at_target(col, f):
    """At the column it takes off from. True when its state changed. A queen waits while
    another is still low on her stem."""
    if f.sex == "male" or f.perch < 0:
        f.perch = -1
        _beat(col, f)
        return True
    if any(o is not f and o.perch == f.perch and o.state in ("climb", "beat")
           and o.climb < STEM_GAP_PX for o in col.flyers):
        return False
    st = col.stems[f.perch]
    f.state, f.air_t, f.climb = "climb", 0.0, 0.0
    f.climb_to = min(col.flight_rng.uniform(*C.FLIGHT_PERCH), 0.8 * st["len"])
    _first_up(col)
    return True


def _climb(col, f, dt):
    f.climb = min(f.climb_to, f.climb + C.CLIMB_SPEED * dt)
    f.frame = int(f.climb // 3) % 2
    if f.climb >= f.climb_to:
        _beat(col, f)


def _box_point(col):
    fl, rng = col.flight, col.flight_rng
    across, up = C.FLIGHT_BOX
    x = 2 * fl.x + 1 + rng.uniform(-across, across)
    y = 2 * int(col.world.surface[fl.x]) - rng.uniform(*up)
    return min(max(x, 0.0), FRAME_W - 1.0), max(y, 0.0)


def _in_box(col, f):
    across, _ = C.FLIGHT_BOX
    return abs(f.fx - (2 * col.flight.x + 1)) <= across and 0 <= f.fx < FRAME_W


def _cell(f):
    f.x = max(0, min(C.GRID_W - 1, int(f.fx // C.SCALE)))
    f.y = max(0, min(C.GRID_H - 1, int(f.fy // C.SCALE)))


def _take_off(col, f):
    """Into the air from where it stands or climbs; at once on the way out when called off."""
    f.fx, f.fy = _stem_point(col, f) if f.perch >= 0 and f.climb > 0 else _foot(col, f)
    f.perch, f.climb, f.climb_to = -1, 0.0, 0.0
    f.state, f.air_t = "air", 0.0
    f.speed = col.flight_rng.uniform(*C.FLIGHT_SPEED)
    f.wait = col.flight_rng.uniform(*(C.FLIGHT_COURT_S if f.sex == "queen"
                                      else C.FLIGHT_MALE_S))
    f.goal = _box_point(col)
    _cell(f)
    if col.flight.over:
        _leave(col, f)


def _leave(col, f):
    """Past the nearer side edge and above the box."""
    f.state, f.mate = "leave", None
    x = -40.0 if f.fx < FRAME_W / 2 else FRAME_W + 40.0
    y = 2 * int(col.world.surface[col.flight.x]) - C.FLIGHT_BOX[1][1] - 60
    f.goal = (x, max(0.0, y))


def _guest(col):
    """A male from elsewhere flies in from one edge, the two edges in turn."""
    fl, rng = col.flight, col.flight_rng
    fl.guest_side = -fl.guest_side
    f = Flyer("male", fl.x, 0, rng, own=False)
    f.fx = -20.0 if fl.guest_side < 0 else FRAME_W + 20.0
    f.fy = max(0.0, 2 * int(col.world.surface[fl.x]) - rng.uniform(*C.FLIGHT_BOX[1]))
    f.state = "air"
    f.speed = rng.uniform(*C.FLIGHT_SPEED)
    f.wait = rng.uniform(*C.FLIGHT_MALE_S)
    f.goal = _box_point(col)
    _face(f, -fl.guest_side)
    _cell(f)
    col.flyers.append(f)


def _move(f, dt, speed):
    """Towards the goal. The distance left after the move."""
    dx, dy = f.goal[0] - f.fx, f.goal[1] - f.fy
    d = math.hypot(dx, dy)
    step_px = speed * dt
    if d <= step_px:
        f.fx, f.fy = f.goal
        d = 0.0
    else:
        f.fx += dx / d * step_px
        f.fy += dy / d * step_px
        d -= step_px
    if abs(dx) > 1.0:
        _face(f, dx)
    _cell(f)
    return d


def _pair(col, q):
    """A courting queen takes the nearest free male from elsewhere inside the box."""
    free = [m for m in col.flyers
            if not m.own and m.state == "air" and m.mate is None and _in_box(col, m)]
    if free:
        m = min(free, key=lambda m: math.hypot(m.fx - q.fx, m.fy - q.fy))
        q.mate, m.mate = m, q


def _fly(col, f, dt):
    """In the air (air or mate). A mating male only rides along."""
    f.air_t += dt
    if f.state == "mate":
        q = f if f.sex == "queen" else None
        if q is None:
            return
        m = q.mate
        if _move(q, dt, q.speed / 2) <= 10:
            q.goal = _box_point(col)
        m.fx = q.fx + (5 if q.dir == 0 else -5)
        m.fy = q.fy - 7
        m.dir = q.dir
        _cell(m)
        q.wait -= dt
        if q.wait <= 0:
            col.mated += 1
            if not QN.takes(col, q):
                _leave(col, q)
            _leave(col, m)
        return
    if f.sex == "male" and f.mate is not None:      # chosen: after her
        q = f.mate
        f.goal = (q.fx, q.fy)
        _move(f, dt, f.speed * CHASE)
        if math.hypot(q.fx - f.fx, q.fy - f.fy) <= MEET_PX:
            f.state = q.state = "mate"
            q.wait = col.flight_rng.uniform(*C.FLIGHT_MATE_S)
            col.events.emit("pair", q.x, q.y, q)
        return
    if _move(f, dt, f.speed) <= 10:
        f.goal = _box_point(col)
    if f.sex == "queen":
        if f.mate is None and f.air_t >= f.wait:
            _pair(col, f)
        if f.mate is None and f.air_t >= C.FLIGHT_QUEEN_S:
            _leave(col, f)
    elif f.air_t >= f.wait:
        _leave(col, f)


def _come_down(col, f, dt):
    """State down: gliding to her landing place."""
    if _move(f, dt, f.speed) > 0:
        return False
    f.x = f.side_x
    f.y = int(col.world.surface[f.x]) - 1
    f.normal = (0, -1)
    f.state, f.air_t, f.frame = "shed", 0.0, 0
    f.wait = col.flight_rng.uniform(*C.QUEEN_SHED_S)
    f.timer = col.flight_rng.uniform(*C.QUEEN_GROOM_TURN_S)
    return True


def _shed(col, f, dt):
    """State shed: rubbing her wings off, turning round. True when they are off."""
    f.air_t += dt
    f.frame = int(f.air_t / 0.3) % 2
    f.timer -= dt
    if f.timer <= 0:
        _face(f, -1 if f.dir == 0 else 1)
        f.timer = col.flight_rng.uniform(*C.QUEEN_GROOM_TURN_S)
    f.wait -= dt
    return f.wait <= 0


def _back(col, f):
    """A raised ant still inside goes back to waiting (col.flyers is left to the caller)."""
    f.state, f.task = "wait", "home"
    f.air_t = f.acc = 0.0
    f.perch, f.climb, f.climb_to = -1, 0.0, 0.0
    col.winged.append(f)


def _call_off(col):
    """Rain, winter or the time limit: nobody new, pairs part, everyone leaves."""
    fl = col.flight
    fl.over = True
    fl.queue = []
    fl.guests = 0
    for f in list(col.flyers):
        if f.state in ("air", "mate"):
            _leave(col, f)
        elif f.state == "out" and f.raised:
            col.flyers.remove(f)
            _back(col, f)


def in_mouth(col, f):
    """On foot over a shaft column."""
    n = col.nest
    return f.state == "go" and (n.x0 <= f.x <= n.x1
                                or any(e["x0"] <= f.x <= e["x1"] for e in n.open_exits()))


def step(col, dt):
    """One update. True when a flyer on foot or on a stem changed."""
    if col.flight is None:
        if not allowed(col):
            return False
        col.flight_wait -= dt
        if col.flight_wait > 0:
            return False
        start(col)
    fl = col.flight
    changed = False
    fl.t += dt
    if not fl.over and (col.wx["rain"] > 0 or SE.indoors(col) or fl.t >= C.FLIGHT_MAX_S):
        _call_off(col)
    if fl.queue:
        fl.next_t -= dt
        if fl.next_t <= 0:
            fl.next_t = col.flight_rng.uniform(*C.FLIGHT_OUT_S)
            if _come_out(col, fl):
                changed = True
    queens = any(_sex(q) == "queen" for q in fl.queue) or any(f.sex == "queen"
                                        and f.state not in ("leave",) + QN.LANDING
                                        for f in col.flyers)
    if not queens:
        fl.guests = 0
    if fl.guests and fl.guest_t is not None:
        fl.guest_t -= dt
        if fl.guest_t <= 0:
            fl.guest_t = col.flight_rng.uniform(*C.FLIGHT_GUEST_S)
            fl.guests -= 1
            _guest(col)
    gone = []
    for f in col.flyers:
        if f.mate is not None and f.mate not in col.flyers:     # its partner is gone
            f.mate = None
            if f.state == "mate":
                f.state = "air"
        if not queens and f.sex == "male" and f.state == "air":
            _leave(col, f)
        if f.state == "out":
            if _walk_out(col, f, dt):
                changed = True
            if f.state == "out" and f.air_t >= C.FLIGHT_LOST_S:
                gone.append(f)
                if f.raised:
                    _back(col, f)
                changed = True
        elif f.state == "go":
            if fl.over:
                _take_off(col, f)
                changed = True
                continue
            if _walk_to_target(col, f, dt):
                changed = True
            if f.x == f.side_x and _arrived_at_target(col, f):
                changed = True
        elif f.state in ("climb", "beat"):
            changed = True
            f.air_t += dt
            if fl.over:
                _take_off(col, f)
            elif f.state == "climb":
                _climb(col, f, dt)
            else:
                f.wait -= dt
                if f.wait <= 0:
                    _take_off(col, f)
        elif f.state == "down":
            if _come_down(col, f, dt):
                changed = True
        elif f.state == "shed":
            changed = True
            if _shed(col, f, dt):
                QN.join(col, f)
                gone.append(f)
        elif f.state == "leave":
            _move(f, dt, f.speed)
            if not -20 <= f.fx <= FRAME_W + 20 or (f.fx, f.fy) == f.goal:
                gone.append(f)
        else:
            _fly(col, f, dt)
    for f in gone:
        col.flyers.remove(f)
    if not fl.queue and not fl.guests and not col.flyers:
        _end(col)
    return changed


def _end(col):
    col.flight = None
    col.flight_wait = (C.FLIGHT_DEMO_GAP_S if col.flight_demo
                       else col.flight_rng.uniform(*C.FLIGHT_WAIT_S))
