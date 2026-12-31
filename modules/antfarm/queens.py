"""Queens that come back (phase 15 block 3): after a flight a few mated queens come down near
the entrance, shed their wings and walk into a free room each, where the ants feed and tend
them. They do not lay (block 4). No pygame. Cells are x, y."""
from . import config as C
from .nav import arrived
from .nest import fall

LANDING = ("down", "shed")      # flyer states on the way in (flight.py)


def init(col):
    """Runtime state of a colony (all saved)."""
    col.extra_queens = []
    col.queens_back = 0         # totals: came back, died
    col.queens_lost = 0


def coming(col):
    """Flyers on their way down or shedding."""
    return [f for f in col.flyers if f.state in LANDING]


def rooms_taken(col):
    """Rooms of the extra queens and of those on their way."""
    return {q.room for q in col.extra_queens} | {f.room for f in coming(col)}


def free_room(col):
    """A finished room for one more queen: not the founding queen's (now or where she moves)
    or the pantry, nor another extra queen's; the warm room only without another, then the
    largest floor, ties the lowest index. None: 0."""
    if col.nest is None:
        return 0
    skip = rooms_taken(col) | {col.home(), col.pantry(), col.nest.home_to}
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
    q.fx, q.fy = float(q.x), float(q.y)
    q.sx, q.sy = q.x, float(q.y)
    q.lx, q.ly = q.x, q.y
    q.side = 1 if f.dir == 0 else -1
    q.winged = False
    q.wing_frame = 0
    q.extra = q.delay = q.t = q.sealed_t = q.age = q.alone_t = q.walk_at = q.next_lay = 0.0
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
    if not col.extra_queens:
        return False
    changed = False
    for q in list(col.extra_queens):
        before = q._snap()
        if q.phase == "enter":
            _enter(col, q, dt)
        else:
            _live(col, q, dt)
        if q._snap() != before:
            changed = True
        cause = col.queen_toll(q, dt)
        if cause:
            _die(col, q, cause)
            changed = True
    return changed


def _enter(col, q, dt):
    f = col.pile_field(q.room)
    if arrived(col.world, f.dist, q.x, q.y):
        q.phase = "colony"
        q._rest(col.rng)
    else:
        q.seek(dt, col.world, col.rng, f.dist, q.speed)


def _live(col, q, dt):
    """Never Queen.update: its rest lays eggs."""
    w, rng = col.world, col.rng
    q.sealed_t += dt
    q.timer -= dt
    if q.task == "walk":
        tx, ty = q.target
        if q.timer <= 0 or q.walk_to(dt, w, rng, tx, ty, C.QUEEN_WALK_SPEED) is None:
            q._rest(rng)
    elif q.timer <= 0 and not q._start_walk(w, rng, col, col.room_floor(q.room)):
        q.dir = 4 if q.dir == 0 else 0
        q.heading = q.dir
        q.timer = rng.uniform(*C.SEALED_REST_S)


def _die(col, q, cause):
    """An extra queen dies and leaves a queen's body; it fades, since the colony goes on."""
    col.extra_queens.remove(q)
    q.phase, q.cause = "dead", cause
    x, y = fall(col.world, q.x, q.y)
    col.add_refuse("body", x, y, False, dir=0 if q.hface > 0 else 4, queen=True, extra=True)
    col.queens_lost += 1
