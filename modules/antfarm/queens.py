"""Queens that come back (phase 15 block 3): after a flight a few mated queens come down near
the entrance, shed their wings and walk into a free room each, where the ants feed and tend
them. They lay there, sharing one laying pace with the founding queen (block 4). No pygame.
Cells are x, y."""
from . import config as C
from .nav import arrived
from .nest import fall

LANDING = ("down", "shed")      # flyer states on the way in (flight.py)


def init(col):
    """Runtime state of a colony (all saved)."""
    col.extra_queens = []
    col.queens_back = 0         # totals: came back, died
    col.queens_lost = 0
    col.laid_gone = 0           # eggs of queens who are gone
    col.heirs = 0               # extra queens who took over


def coming(col):
    """Flyers on their way down or shedding (one who has joined has no room left)."""
    return [f for f in col.flyers if f.state in LANDING and f.room]


def piles(col):
    """The piles of queens: the home pile, then the rooms of the extra queens in the nest."""
    return [col.home()] + [q.room for q in getattr(col, "extra_queens", ())
                           if q.phase == "colony"]


def layers(col):
    """Queens who share the laying pace: the living ones in the nest, at least 1."""
    queens = [col.queen] + list(getattr(col, "extra_queens", ()))
    return max(1, sum(1 for q in queens if q.phase == "colony"))


def rooms_taken(col):
    """Rooms of the extra queens and of those on their way."""
    return {q.room for q in col.extra_queens} | {f.room for f in coming(col)}


def free_room(col):
    """A finished room for one more queen: not the founding queen's (now or where she moves)
    or the pantry, nor another extra queen's; the warm room only without another, then the
    largest floor, ties the lowest index. None: 0."""
    if col.nest is None:
        return 0
    skip = rooms_taken(col) | {col.home(), col.nest.home_to, *col.pantries()}
    free = [i for i in col.finished() if i not in skip]
    if not free:
        return 0
    warm = col.warm_room()
    rest = [i for i in free if i != warm]
    return min(rest or free, key=lambda i: (-len(col.nest.rooms[i - 1]["floor"]), i))


def takes(col, f):
    """Asked where a pair parts: whether queen f comes down to the nest; then she is set on
    her way. Draws only from col.flight_rng."""
    fl = col.flight
    if not f.own or fl.over or fl.back >= C.RETURN_MAX \
            or len(col.extra_queens) + len(coming(col)) >= C.EXTRA_QUEENS_MAX:
        return False
    room = free_room(col)
    if not room:
        return False
    fl.back += 1
    f.room = room
    f.state, f.mate = "down", None
    lo, hi = col.nest.keep
    off = col.flight_rng.randint(*C.RETURN_NEAR)
    x = lo - off if f.fx < 2 * fl.x + 1 else hi + off
    f.side_x = max(0, min(C.GRID_W - 1, x))
    f.goal = (2.0 * f.side_x + 1, 2.0 * int(col.world.surface[f.side_x]))
    return True


def join(col, f):
    """The wings are off: she is one of the colony's queens and walks in."""
    from .colony import Queen      # colony.py imports this module
    rng = col.flight_rng
    q = Queen("queen", f.x, f.y, f.dir, C.QUEEN_SPEED, rng, col.world)
    q.phase = "enter"
    q.room = f.room
    f.room = 0              # she is counted once, among the queens
    q.fx, q.fy = float(q.x), float(q.y)
    q.sx, q.sy = q.x, float(q.y)
    q.lx, q.ly = q.x, q.y
    q.side = 1 if f.dir == 0 else -1
    q.winged = False
    q.wing_frame = 0
    q.extra = q.delay = q.t = q.sealed_t = q.age = q.alone_t = q.walk_at = q.next_lay = 0.0
    q.next_lay = C.LAY_START_D  # she rests two days first
    q.site = q.shed_at = None
    q.dx = 0
    q.task_speed = C.QUEEN_TASK_SPEED * q.speed / C.QUEEN_SPEED
    q.pause = 0.0
    q.reserve = C.RETURN_RESERVE
    q.laid = q.eaten = 0
    q.life_d = rng.uniform(*C.QUEEN_LIFE_D)
    q.cause = ""
    col.extra_queens.append(q)
    col.items.append({"kind": "wings", "x": q.x, "y": q.y})
    col.refuse_rev += 1
    col.queens_back += 1
    col.events.emit("return", q.x, q.y, q)


def step(col, dt):
    """One update of the extra queens: the walk in, rests and short walks, age and hunger.
    True when something drawn changed. Draws from col.rng."""
    changed = heir(col, dt)
    if not col.extra_queens:
        return changed
    for q in list(col.extra_queens):
        before = q._snap()
        laid = q.laid
        if q.phase == "enter":
            _enter(col, q, dt)
        else:
            q._sealed(dt, col.world, col.rng, col)   # rest, walk and laying, as hers
        if q._snap() != before:
            changed = True
        if q.laid > laid:
            col.brood_rev += 1
            col.events.emit("lay", q.x, q.y, q)
            changed = True
        cause = col.queen_toll(q, dt)
        if cause:
            _die(col, q, cause)
            changed = True
    return changed


def heir(col, dt):
    """With col.queen dead, after HEIR_AFTER_D the longest-serving extra queen in the nest
    takes her place (none there yet: as soon as one is). Draws nothing. True when she does."""
    old = col.queen
    if old.phase != "dead":
        return False
    old.alone_t += dt
    if old.alone_t < C.HEIR_AFTER_D * C.LIFE_DAY_S:
        return False
    q = next((q for q in col.extra_queens if q.phase == "colony"), None)
    if q is None:
        return False
    col.extra_queens.remove(q)
    col.laid_gone += old.laid
    col.queen = q
    col.nest.home, col.nest.home_to = q.room, None
    for a in col.workers:
        if a.whom == q.room:
            a.whom = 0
    for it in col.items:
        if it.get("queen"):
            it["extra"] = True      # the colony goes on: the old body fades
    col.heirs += 1
    col.events.emit("heir", q.x, q.y, q)
    return True


def _enter(col, q, dt):
    f = col.pile_field(q.room)
    if arrived(col.world, f.dist, q.x, q.y):
        q.phase = "colony"
        q._rest(col.rng)
    else:
        q.seek(dt, col.world, col.rng, f.dist, q.speed)


def _die(col, q, cause):
    """An extra queen dies and leaves a queen's body; it fades, since the colony goes on."""
    col.extra_queens.remove(q)
    col.laid_gone += q.laid
    q.phase, q.cause = "dead", cause
    x, y = fall(col.world, q.x, q.y)
    col.add_refuse("body", x, y, False, dir=0 if q.hface > 0 else 4, queen=True, extra=True)
    col.queens_lost += 1
