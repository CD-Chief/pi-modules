"""The flight day (phase 15 block 1): once a colony year, on a dry light day in colony summer,
winged queens and males walk out, take off, meet males from elsewhere in the air and fly away.

The winged ants are not raised from brood: nothing here touches the colony's food, brood or
numbers. No pygame. Only `flight_year` is saved, and every draw comes from col.flight_rng,
never col.rng. Cells are x, y; fx, fy are frame px of a flyer's feet."""
import random

from . import aphids as AP
from . import config as C
from . import seasons as SE
from . import workers as WK
from .ants import Ant
from .nav import arrived

ON_FOOT = ("out", "go")


class Flyer(Ant):
    __slots__ = ("sex", "own", "state", "fx", "fy", "goal", "mate", "air_t", "wait", "beat",
                 "side_x")

    def __init__(self, sex, x, y, rng, world=None, own=True):
        queen = sex == "queen"
        super().__init__("gyne" if queen else "male", x, y, rng.choice((0, 4)),
                         C.QUEEN_SPEED if queen else C.WORKER_SPEED, rng, world)
        self.sex = sex
        self.own = own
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
                 "queens", "over")

    def __init__(self, queue, guests, x, stems):
        self.t = 0.0
        self.queue = queue          # own winged ants still to come: "queen" or "male"
        self.next_t = 0.0
        self.guests = guests        # males from elsewhere still to come
        self.guest_t = None         # sim s to the next one, None before the first climb
        self.guest_side = 1
        self.x = x                  # entrance column
        self.stems = stems          # stem indices for the queens, nearest first
        self.queens = 0             # own queens that have come out
        self.over = False           # called off: nobody new, everyone leaves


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
    season, day, year = SE.at(col.t)
    return (season == "summer" and day >= C.FLIGHT_FROM_D and year > col.flight_year
            and not col.rain_plug and (col.day is None or col.day >= C.FLIGHT_DAY)
            and sum(1 for a in col.workers if a.role != "test") >= C.FLIGHT_MIN_WORKERS
            and col.spider is None and col.quarry is None and col.intruder is None
            and col.nest.burrow() is None)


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
    queue = ["queen"] * rng.randint(*C.FLIGHT_QUEENS) + ["male"] * rng.randint(*C.FLIGHT_MALES)
    rng.shuffle(queue)
    col.flight = Flight(queue, rng.randint(*C.FLIGHT_GUESTS), cx, stems_for(col, cx))
    col.flights += 1
    if not col.flight_demo:
        col.flight_year = SE.at(col.t)[2]


def room_cells(col):
    """Where a winged ant waits: the floor of the finished room nearest the surface by path
    that is not the queen's or the pantry, else of the founding chamber."""
    w = col.world
    dist = WK.out_field(col).dist
    best, near = None, None
    for i in col.finished():
        if i == col.home() or i == col.pantry():
            continue
        cells = [(x, y) for x, y in col.nest.rooms[i - 1]["floor"] if w.walk[y * C.GRID_W + x]]
        d = min((dist[y * C.GRID_W + x] for x, y in cells if dist[y * C.GRID_W + x] >= 0),
                default=None)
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
    cells = room_cells(col)
    if not cells:
        return False
    rng = col.flight_rng
    x, y = rng.choice(cells)
    f = Flyer(fl.queue.pop(0), x, y, rng, col.world)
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
    if fl.queue:
        fl.next_t -= dt
        if fl.next_t <= 0:
            fl.next_t = col.flight_rng.uniform(*C.FLIGHT_OUT_S)
            if _come_out(col, fl):
                changed = True
    gone = []
    for f in col.flyers:
        if f.state == "out":
            if _walk_out(col, f, dt):
                changed = True
            if f.state == "out" and f.air_t >= C.FLIGHT_LOST_S:
                gone.append(f)
        elif f.state == "go":
            if _walk_to_target(col, f, dt):
                changed = True
    for f in gone:
        col.flyers.remove(f)
        changed = True
    if not fl.queue and not fl.guests and not col.flyers:
        _end(col)
    return changed


def _end(col):
    col.flight = None
    col.flight_wait = (C.FLIGHT_DEMO_GAP_S if col.flight_demo
                       else col.flight_rng.uniform(*C.FLIGHT_WAIT_S))
