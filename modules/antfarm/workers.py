"""Born workers: tasks by role (no pygame). Test workers keep their random walk."""
import random

from . import aphids as AP
from . import brood as B
from . import burrow as BR
from . import config as C
from . import store as ST
from . import water as WA
from . import creatures as CR
from . import crossing as CX
from . import food as FD
from . import honeypot as HP
from . import mouths as MO
from . import queens as QN
from . import seasons as SE
from . import trails as TR
from . import world as W
from .ants import DX, Ant, quantise, walkable
from .nav import arrived
from .nest import fall, next_plug, stand_cells
from .roles import on_midden, outings, refuse_inside
from .rooms import chamber_cells, faces, grow_note


def _snap(a):
    return (a.x, a.y, a.dir, a.frame, a.carrying, a.share_t > 0, a.share_food,
            a.sip > 0)


def chamber_field(col):
    world, nest = col.world, col.nest
    return col.nav.field(("chamber",), lambda: [
        (x, y, 0) for x, y in nest.floor if world.walk[y * C.GRID_W + x]])


def pick_room(a, col):
    """A finished chamber, drawn by size over the ants already there or on the way (0, the
    founding one, included; the queen's room weighs HOME_REST). In winter one of the
    deepest half (and one more)."""
    pans = col.pantries()
    rooms = [0] + [i for i in col.finished() if i not in pans]
    if getattr(col, "winter", False):
        nest = col.nest
        rooms.sort(key=lambda i: max(y for _, y in (nest.rooms[i - 1]["floor"] if i
                                                    else nest.floor)))
        rooms = rooms[-(len(rooms) // 2 + 1):]
    if col.nest is None:
        a.room = col.rng.choice(rooms)
        return
    there = dict.fromkeys(rooms, 0)
    for b in col.workers:
        if b is not a and b.task in ("home", "settle", "rest") and b.room in there:
            there[b.room] += 1
    h = col.home()
    theirs = QN.piles(col)[1:]
    weights = [len(rest_cells(col, i)) * (C.HOME_REST if i == h or i in theirs else 1.0)
               / (1 + there[i])
               for i in rooms]
    if sum(weights) > 0:
        a.room = col.rng.choices(rooms, weights)[0]
    else:
        a.room = col.rng.choice(rooms)


def go_home(a, col):
    """Task home: walk to a chamber picked at random, then rest (and eat) there."""
    a.task = "home"
    a.climb = 0.0              # a climber drops back to the ground
    a.perch = -1
    a.climb_to = 0.0
    a.climb_t = 0.0
    a.sip = 0.0
    pick_room(a, col)


def room_field(col, i):
    """Nav field to the walkable floor cells of room i (0: the founding chamber). A room
    missing or not finished falls back to 0."""
    rooms = col.nest.rooms
    if not (0 < i <= len(rooms) and rooms[i - 1]["done"]):
        return chamber_field(col)
    world, floor = col.world, rooms[i - 1]["floor"]
    return col.nav.field(("room", i), lambda: [
        (x, y, 0) for x, y in floor if world.walk[y * C.GRID_W + x]])


def store_field(col):
    """Nav field to the store: the pantry floor once it is finished, else the founding chamber."""
    return room_field(col, col.pantry())


def unload_room(a, col):
    """Where a goes with its load: a piece to the first food room with a place, honeydew to a
    honeypot with space, and what has no place to the first food room."""
    if a.carrying == "crop" and col.pots:
        p = HP.fill_target(col)
        if p is not None:
            return HP.room_of(col, p)
    return (ST.open_room(col) or col.pantry()) if a.carrying in ("seed", "prey") else col.pantry()


def hunger_step(a, dt):
    """Hunger rises over STARVE_D base days: --brood-speed does not make workers hungrier."""
    a.hunger = min(1.0, a.hunger + dt / (C.STARVE_D * C.LIFE_DAY_BASE))


def update(a, dt, col):
    """Run one worker's task. True when anything drawn changed."""
    if a.emerge > 0:
        a.emerge = max(0.0, a.emerge - dt)      # a new worker stands still while it comes out
        return False
    a.role_t -= dt
    pace = getattr(col, "pace", 1.0)    # winter slows hunger and ageing
    if a.held is not None:
        a.held["age"] += dt * pace      # a carried pupa keeps ageing
    h = a.hunger + dt * pace / (C.STARVE_D * C.LIFE_DAY_BASE)       # hunger_step
    a.hunger = h if h < 1.0 else 1.0
    t = a.thirst + dt * pace / C.THIRST_S
    a.thirst = t if t < 1.0 else 1.0
    if a.share_t > 0:
        # In a share or an ask: stand still, head to head, until it ends.
        a.share_t -= dt
        if a.share_t <= 0:
            a.share_t = 0.0
            a.share_food = False
            return True
        return False
    if a.pot is not None and col.nest is not None:
        before = _snap(a)
        HP.run(a, dt, col)
        return _snap(a) != before
    if a.task == "rest" and a.timer > dt and a.sip <= 0 and col.nest is not None \
            and (a.crop <= 0 or a.hunger < C.EAT_AT):
        # At rest, and not over yet: nothing but its timers moves.
        a.timer -= dt
        a.stand = a.over = None
        return False
    before = _snap(a)
    if a.sip > 0:
        # Drinking: stand still; the trip timer waits.
        a.sip = max(0.0, a.sip - dt)
        a.frame = 0
        return _snap(a) != before
    if col.nest is None:
        return False
    if a.hunger >= C.EAT_AT and a.crop > 0:
        eat_crop(a, col)
        if a.task == "eat" and a.hunger < C.EAT_AT:
            a.task = ""
    if a.task == "" and a.hunger >= C.EAT_AT and can_eat(col):
        p = HP.drink_target(col, C.MEAL_FOOD * a.hunger) if col.pots else None
        if p is not None:
            HP.visit(col, a, p)
        else:
            a.task = "eat"
            a.asks = C.ASK_MAX
            pick_room(a, col)
    if a.task == "drink":
        HP.run_drink(a, dt, col)
    elif a.task == "eat":
        _run_eat(a, dt, col)
    elif a.task in ("plug", "unplug"):
        from . import shelter as SH
        (SH.run_plug if a.task == "plug" else SH.run_unplug)(a, dt, col)
    elif a.task == "alarm":
        from . import alarm as AL
        AL.run(a, dt, col)
    elif a.task == "attack":
        from . import alarm as AL
        AL.attack(a, dt, col)
    elif a.task == "rescue":
        from . import intruder as IN
        IN.run_rescue(a, dt, col)
    elif a.task == "explore":
        from . import hollows as HO
        HO.run(a, dt, col)
    elif a.task in ("grip", "report"):
        from . import bigprey as BP
        (BP.run_grip if a.task == "grip" else BP.run_report)(a, dt, col)
    else:
        if a.task == "":
            START[a.role](a, col)
        if a.task:
            RUN[a.role](a, dt, col)
    if a.task not in ("feed", "tend", "prey"):
        a.stand = None
    if a.task not in ("search", "trail", "dump"):
        a.over = None                       # recalled, alarmed or going home: stop crossing
    return _snap(a) != before


# Eating: a task within any role. From colony.food once open, the queen's reserve while sealed.

def can_eat(col):
    if col.nest.opened:
        return col.food > 0
    return col.queen.reserve > C.FEED_MIN_RESERVE


def eat_crop(a, col):
    """Eat from the ant's own crop first. A forager still carrying its load counts what it
    eats as come in and used; other crops were counted when they were filled."""
    got = min(a.crop, C.MEAL_FOOD * a.hunger)
    if got <= 0:
        return 0.0
    a.crop -= got
    col.food_used += got
    if a.carrying == "crop":
        col.food_in += got
    a.hunger = max(0.0, a.hunger - got / C.MEAL_FOOD)
    return got


def eat(a, col):
    """Take a meal for the present hunger: from the ant's own crop, then the store; hunger
    drops in proportion."""
    eat_crop(a, col)
    want = C.MEAL_FOOD * a.hunger
    if col.nest.opened:
        got = ST.eat(col, want)
        col.food_used += got
    else:
        q = col.queen
        got = max(0.0, min(q.reserve - C.FEED_MIN_RESERVE, want))
        q.reserve = max(0.0, q.reserve - got)
    a.hunger = max(0.0, a.hunger - got / C.MEAL_FOOD)


def _run_eat(a, dt, col):
    f = room_field(col, a.room)
    if arrived(col.world, f.dist, a.x, a.y):
        a.frame = 0
        if can_eat(col):
            eat(a, col)
        a.task = ""
    else:
        a.seek(dt, col.world, col.rng, f.dist, a.speed)


def done(a, col):
    """End of a task: re-pick when due, else start the same role again."""
    if a.role_t <= 0:
        col.pick_role(a)
    else:
        a.task = ""


def _face(a, x):
    a.frame = 0
    a.pause = 0
    a.dir = 0 if x >= a.x else 4
    a.heading = a.dir


# Idle: walk home to the chamber, rest there.

def _start_idle(a, col):
    go_home(a, col)


def room_floor(col, i):
    """Walkable floor cells of room i (0, or a room not finished: the founding chamber)."""
    rooms = col.nest.rooms
    if 0 < i <= len(rooms) and rooms[i - 1]["done"]:
        floor = rooms[i - 1]["floor"]
    else:
        floor = col.nest.floor
    walk = col.world.walk
    return [(x, y) for x, y in floor if walk[y * C.GRID_W + x]]


def _room_index(col, i):
    """i when it names a finished room, else 0 (the founding chamber)."""
    rooms = col.nest.rooms
    return i if 0 < i <= len(rooms) and rooms[i - 1]["done"] else 0


def rest_cells(col, i):
    """Walkable cells of room i's chamber, its tunnel left out: floor, side walls and back
    wall (0, or a room not finished: the founding chamber). The list is kept: do not change it."""
    i = _room_index(col, i)
    r = col.nest.rooms[i - 1] if i else None
    src = col.nest.chamber if r is None else r["cells"]
    world = col.world
    kept = getattr(col, "_rest_cells", None)    # {room: answer}, until a cell changes
    if kept is None or kept[0] is not world or kept[1] != world.version:
        kept = col._rest_cells = (world, world.version, {})
    hit = kept[2].get(i)
    if hit is not None and hit[0] is src and hit[1] == len(src):
        return hit[2]
    if r is None:
        cells = src
    elif "seed" in r:
        cells = chamber_cells(world, r)
    else:                               # a room saved before grown rooms
        cells = src[r.get("tunnel", 0):]
    walk = world.walk
    out = [(x, y) for x, y in cells if walk[y * C.GRID_W + x]]
    kept[2][i] = (src, len(src), out)
    return out


LOOK_KEYS = ("shape", "flip", "tone", "spot", "order", "stray", "stray_at")


def heap(col, i):
    """[(item, left, top)] of pile i, laid out again only when what it depends on changed.
    Copies of the brood with their own looks: the places never depend on whether the farm
    was drawn (the drawn looks are not the simulation's), so a loaded save runs the same."""
    nest = col.nest
    key = (bool(col.pantry()), tuple(
        (b["stage"], B.pile_of(b, nest), B.larva_size(b) if b["stage"] == "larva" else 0,
         b.get("caste"))
        for b in col.brood))
    hit = getattr(col, "_heap", None)
    if hit is None or hit[0] != key:
        items = [{k: v for k, v in b.items() if k not in LOOK_KEYS} for b in col.brood]
        B.dress(items, random.Random(col.world.seed))
        hit = col._heap = (key, B.pile_layout(items, nest))
    return [e for e in hit[1] if B.pile_of(e[0], nest) == i]


def _heap_span(col, i):
    """(first, last) column of the item edges of pile i, None without brood."""
    xs = [left // 2 for _, left, _ in heap(col, i)]
    return (min(xs), max(xs)) if xs else None


def _off_heap(col, i, cells):
    """The cells clear of pile i's heap: the air over the brood is left to the nurses."""
    span = _heap_span(col, i)
    if span is None:
        return cells
    lo, hi = span[0] - C.HEAP_CLEAR[0], span[1] + C.HEAP_CLEAR[1]
    return [c for c in cells if not lo <= c[0] <= hi]


def _places(a, col):
    """The cells other resting and working ants take."""
    out = []
    for b in [*col.workers, *getattr(col, "winged", ())]:
        if b is a:
            continue
        if b.task == "settle":
            if b.target is not None:
                out.append(tuple(b.target))
        elif b.task in ("rest", "court"):
            out.append((b.x, b.y))
        elif b.task in ("feed", "tend", "prey"):
            out.append(b.stand if b.stand is not None else (b.x, b.y))
    return out


def _crowding(places, x, y):
    return (sum(1 for sx, sy in places
                if abs(sx - x) <= C.SETTLE_R and abs(sy - y) <= C.SETTLE_RY),
            sum(1 for s in places if s == (x, y)))


def rest_spot(a, col, i=None):
    """The least crowded of SETTLE_SAMPLE cells of room i (the ant's room), ties at random,
    away from the brood heap: crowding counts the places of resting and working ants within
    SETTLE_R columns and SETTLE_RY rows, then those on the cell itself."""
    i = _room_index(col, a.room if i is None else i)
    cells = rest_cells(col, i)
    if not cells:
        return (a.x, a.y)
    cells = _off_heap(col, i, cells) or cells
    rng = col.rng
    picks = rng.sample(cells, min(C.SETTLE_SAMPLE, len(cells)))
    places = _places(a, col)
    counts = [_crowding(places, x, y) for x, y in picks]
    best = min(counts)
    return rng.choice([c for c, n in zip(picks, counts) if n == best])


def brood_spot(a, col, i):
    """The ant's place round pile i: on the back wall BROOD_UP rows over an item, a free one
    at random (none free: a resting spot); in a low room the least crowded floor cell beside
    the heap. Without brood, where it stands."""
    i = _room_index(col, i)
    items = heap(col, i)
    if not items:
        return (a.x, a.y)
    cells = set(rest_cells(col, i))
    over = set()
    for b, left, top in items:
        x, y = (left + B.sprite_size(b)[0] // 2) // 2, top // 2 - C.BROOD_UP
        if (x, y) in cells and (x, y - C.BROOD_HEAD) in cells:
            over.add((x, y))
    places = _places(a, col)
    if over:
        dx, dy = C.PLACE_GAP
        free = [o for o in sorted(over)
                if not any(abs(sx - o[0]) <= dx and abs(sy - o[1]) <= dy for sx, sy in places)]
        return col.rng.choice(free) if free else rest_spot(a, col, i)
    floor = room_floor(col, i)
    floor = _off_heap(col, i, floor) or floor
    if not floor:
        return (a.x, a.y)
    lo, hi = _heap_span(col, i)
    rank = {c: (_crowding(places, *c), max(lo - c[0], c[0] - hi, 0)) for c in floor}
    best = min(rank.values())
    return col.rng.choice([c for c in floor if rank[c] == best])


def _face_brood(a, col, i):
    """Face the pile; on the back wall, head down to a larva."""
    _face(a, col.pile_anchor(i)[0])
    if a.normal == (0, 0):
        a.dir = a.heading = 2


def _to_stand(a, dt, col, i):
    """Walk to the ant's own place round pile i (chosen on the first call). True once it
    stands there, or where it is when it cannot get closer."""
    if a.stand is None:
        a.stand = tuple(brood_spot(a, col, i))
    if (a.x, a.y) != a.stand:
        if a.walk_to(dt, col.world, col.rng, a.stand[0], a.stand[1], a.speed) is not None:
            return False
        a.stand = (a.x, a.y)
    _face_brood(a, col, i)
    return True


def _brood_pile(a, col):
    """The pile a nurse works at: the one it walked to (target (i, -1)), else home."""
    t = a.target
    if t is not None and t[1] == -1 and 0 <= t[0] <= len(col.nest.rooms):
        return t[0]
    return col.home()


def _rest(a, col):
    a.task = "rest"
    a.frame = 0
    a.pause = 0
    a.target = None
    a.timer = col.rng.uniform(*C.IDLE_S)
    if getattr(col, "winter", False):
        a.timer *= C.WINTER_REST


def _go_rest(a, dt, col):
    """Walk to the chamber, settle on a quiet cell, then rest IDLE_S. Returns True
    when the rest is over."""
    if a.task == "home":
        f = room_field(col, a.room)
        if arrived(col.world, f.dist, a.x, a.y):
            a.task = "settle"
            a.target = tuple(rest_spot(a, col))
            a.timer = C.SETTLE_MAX_S
        else:
            a.seek(dt, col.world, col.rng, f.dist, a.speed)
        return False
    if a.task == "settle":
        a.timer -= dt
        tx, ty = a.target if a.target is not None else (a.x, a.y)
        if a.timer <= 0 or a.walk_to(dt, col.world, col.rng, tx, ty, a.speed) is None:
            _rest(a, col)
        return False
    a.timer -= dt
    return a.timer <= 0


def _run_idle(a, dt, col):
    if _go_rest(a, dt, col):
        done(a, col)


# Dig: open the plug from below, then dig the planned chamber and carry the spoil out.

def _start_dig(a, col):
    if col.rain_plug or getattr(col, "winter", False):   # no spoil trips in rain plug or winter
        go_home(a, col)
        return
    c = next_plug(col.world, col.nest)
    if c is not None:
        a.target = c
        a.task = "go"
        return
    b = col.nest.burrow()
    if b is not None and b["fill"]:
        c = col.fill_target()
        if c is not None:
            a.target = c
            a.task = "pack"
            a.timer = -1.0
            return
    fs = faces(col.world, col.nest, C.DIG_FACES, col.grow_cache, col.rng)
    if not fs:
        c = col.fill_target()
        if c is not None:
            a.target = c
            a.task = "pack"
            a.timer = -1.0
            return
    if fs:
        a.target = col.rng.choice(fs)
        a.task = "face"
    else:
        go_home(a, col)


def _dig_at(a, dt, col, key, stands):
    """Walk to a stand cell of the target, then dig it for DIG_CELL_S. Returns
    (finished, old material or None)."""
    world = col.world
    x, y = a.target
    if a.task in ("go", "face"):
        f = col.nav.field(key, stands)
        if arrived(world, f.dist, a.x, a.y):
            a.task = "dig" if a.task == "go" else "cut"
            a.timer = col.rng.uniform(*C.DIG_CELL_S) * world.dig_mult(x, y)
            a.frame = 0
            q = quantise(x - a.x, y - a.y)
            if q is not None:
                a.dir = q
        else:
            a.seek(dt, world, col.rng, f.dist, a.speed)
        return False, None
    a.timer -= dt
    if a.timer > 0:
        return False, None
    return True, world.dig(x, y)


def _run_pack(a, dt, col):
    """Walk to a stand cell beside the offered spur cell, work on it, then pack it with spoil
    if it is still the colony's fill target."""
    world = col.world
    x, y = a.target = tuple(a.target)
    if world.is_solid(x, y):
        a.task = ""
        return
    if a.timer < 0:
        f = col.nav.field(("pack", x, y), lambda: stand_cells(world, x, y))
        if not arrived(world, f.dist, a.x, a.y):
            a.seek(dt, world, col.rng, f.dist, a.speed)
            return
        a.timer = col.rng.uniform(*C.DIG_CELL_S)
        a.frame = 0
        q = quantise(x - a.x, y - a.y)
        if q is not None:
            a.dir = q
        return
    a.timer -= dt
    if a.timer > 0:
        return
    if col.fill_target() == (x, y):
        b = col.nest.burrow()
        ours = b is not None and (x, y) in b["cells"]
        BR.pack(col, x, y)
        col.fill_wait = C.BURROW_GAP_S if ours else C.BACKFILL_GAP_S
    done(a, col)


def _run_dig(a, dt, col):
    world, nest = col.world, col.nest
    if a.task in ("go", "dig"):
        x, y = a.target
        if not world.is_solid(x, y):
            a.task = ""
            return
        fin, old = _dig_at(a, dt, col, ("plug_face", x, y),
                           lambda: stand_cells(world, x, y, y + 1))
        if fin:
            if old is not None:
                nest.dug += 1
                col.push_out(W.spoil_shade(old))
                col.opened_check()
            done(a, col)
    elif a.task == "pack":
        _run_pack(a, dt, col)
    elif a.task in ("face", "cut"):
        x, y = a.target
        if not world.is_solid(x, y):
            a.task = ""
            return
        fin, old = _dig_at(a, dt, col, ("face", x, y), lambda: stand_cells(world, x, y))
        if fin:
            if old is None:
                done(a, col)
                return
            col.events.emit("dig", x, y)
            nest.dug += 1
            if a.role != "test":
                col.dug_by += 1
                col.dug_keen += a.keen
            grow_note(nest, col.grow_cache, x, y)
            a.carrying = W.spoil_shade(old)
            e = col.exit_digging()
            if e is not None and (x, y) in e["cells"] and MO.broken(world, nest, e):
                a.target = (col.exit_drop_x(e), -1)
            else:
                a.target = (col.drop_x(nest), -1)
            a.task = "carry"
    elif a.task == "carry":
        f = col.drop_field(a.target[0])
        if col.rain_plug or arrived(world, f.dist, a.x, a.y):
            col.spawn_grain(a.x, a.y, a.carrying)
            a.carrying = None
            a.heading = (a.heading + 4) % 8
            done(a, col)
        else:
            a.seek(dt, world, col.rng, f.dist, a.speed)
    elif _go_rest(a, dt, col):
        done(a, col)


# Nurse: fill the crop at the store, feed the larvae at the pile and the queen, then tend and rest.

def hungry_larvae(col):
    winter = getattr(col, "winter", False)
    return any(B.wants_now(b, winter) for b in col.brood)


def queen_of(col, i):
    """The queen a worker's `whom` names: 0 the founding one, else the extra queen of room i,
    or None when she is gone."""
    if not i:
        return col.queen
    return next((q for q in getattr(col, "extra_queens", ()) if q.room == i), None)


def _wants_food(q):
    return q is not None and q.phase == "colony" and q.reserve < C.QUEEN_FEED_AT


def hungry_queen(col):
    """Of the queens who want food the one with the least reserve, ties the founding queen
    first; None."""
    queens = [col.queen] + list(getattr(col, "extra_queens", ()))
    return min((q for q in queens if _wants_food(q)), key=lambda q: q.reserve, default=None)


def queen_hungry(col):
    return hungry_queen(col) is not None


def _to_queen(a, col):
    """Off to feed the hungriest queen."""
    q = hungry_queen(col)
    a.task = "queen"
    a.timer = C.FEED_MAX_S
    a.whom = 0 if q is col.queen else q.room


def _start_nurse(a, col):
    a.task = "pile"
    if a.crop < C.SHARE_MIN and col.nest.opened and col.food > 0 \
            and (hungry_larvae(col) or (queen_hungry(col) and col.food > C.FOOD_SPARE)):
        a.task = "fill"


def _fill(a, dt, col):
    """At the store (the pantry once finished, else the founding chamber) take a crop of NURSE_CROP from colony.food. A
    crop for the queen alone leaves FOOD_SPARE behind for the larvae."""
    if col.pots and (not hungry_larvae(col) or all(p["kind"] == "seed" for p in col.pieces)):
        p = HP.drink_target(col, C.SHARE_MIN)
        if p is not None:
            HP.visit(col, a, p)
            return
    f = store_field(col)
    if not arrived(col.world, f.dist, a.x, a.y):
        a.seek(dt, col.world, col.rng, f.dist, a.speed)
        return
    take_crop(a, col)


def take_crop(a, col):
    """A nurse at the store takes its crop."""
    larvae = hungry_larvae(col)
    keep = 0.0 if larvae else C.FOOD_SPARE
    take = min(C.NURSE_CROP - a.crop, col.food - keep)
    if take >= C.SHARE_MIN:
        a.crop += ST.eat(col, take, "prey" if larvae else "honey")
    a.frame = 0
    a.task = "pile"


def _beetle(col):
    """A beetle is digging or inside: nobody carries brood back."""
    s = getattr(col, "intruder", None)
    return s is not None and s.state in ("dig", "in")


def _flooded_home(col):
    """The queen's pile is still in a flooded room: nobody carries brood to it."""
    f = getattr(col, "flood", None)
    return f is not None and f["room"] == col.home()


def _take_pupa(a, col):
    """After tending: carry the oldest pupa of a queen's pile to the nearest finished room with
    room in its pile (into a queen's room only from the home pile). False when there is none to move, or a beetle is about."""
    if _beetle(col) or _flooded_home(col):
        return False
    i = col.pupa_target()
    if i is None:
        return False
    piles = QN.piles(col)
    if i in piles:
        piles = piles[:1]       # nothing goes back and forth between queens' rooms
    pupae = [b for b in col.brood if b["stage"] == "pupa" and B.pile_of(b, col.nest) in piles]
    if not pupae:
        return False
    b = max(pupae, key=lambda b: b["age"])
    col.brood.remove(b)
    col.brood_rev += 1
    a.held = b
    a.carrying = "pupa"
    a.target = (i, -1)
    a.task = "move"
    return True


def _take_brood(a, col):
    """After tending, carry one egg, larva or pupa (CARRY_MAX in flight at most):
    (a) an egg off every queen's pile, or a larva off them that is not on the warm room
    while warm, goes to the queen's pile with the fewest brood (a queen moved or died, or
    the warmth ended);
    (b) while warm, with room on the warm room (WARM_CAP), the oldest pupa else larva
    goes up to it;
    (c) while not warm, pupae on the warm room go to a pupa room else home.
    False when there is nothing to move, or a beetle is about."""
    if _beetle(col) or _flooded_home(col):
        return False
    if sum(1 for w in col.workers if w.carrying == "brood") >= C.CARRY_MAX:
        return False
    nest, h, wr = col.nest, col.home(), col.warm_room()
    up = col.warm and wr is not None
    dest = None
    pool = []
    piles = QN.piles(col)
    for b in col.brood:
        st, p = b["stage"], B.pile_of(b, nest)
        if st == "egg" and p not in piles:
            pool.append(b)
        elif st == "larva" and p not in piles and not (up and p == wr):
            pool.append(b)
    if pool:
        n = [sum(1 for b in col.brood if B.pile_of(b, nest) == i)
             + sum(1 for w in col.workers if w.held is not None and w.target
                   and w.target[0] == i) for i in piles]
        dest = piles[n.index(min(n))]
    elif up:
        n = sum(1 for b in col.brood if B.pile_of(b, nest) == wr)
        n += sum(1 for w in col.workers if w.held is not None and w.target and w.target[0] == wr)
        if n < C.WARM_CAP:
            for stage in ("pupa", "larva"):
                pool = [b for b in col.brood if b["stage"] == stage and B.pile_of(b, nest) != wr]
                if pool:
                    dest = wr
                    break
    elif wr is not None:
        pool = [b for b in col.brood if b["stage"] == "pupa" and b.get("up")
                and B.pile_of(b, nest) == wr]
        if pool:
            dest = col.pupa_target()
            if dest is None:
                dest = h
    if dest is None or not pool:
        return False
    b = max(pool, key=lambda b: b["age"])
    col.brood.remove(b)
    col.brood_rev += 1
    if dest == wr and up:
        b["up"] = True          # brought up by warmth: goes down again when it ends
    else:
        b.pop("up", None)
    a.held = b
    a.carrying = "brood"
    a.target = (dest, -1)
    a.task = "move"
    return True


def feed_pile(a, col):
    """The pile a nurse walks to: with a crop and hungry larvae, the pile of the larva
    first in feed_order; else one of the queens' piles, by her liberty (fixed per ant)."""
    if a.crop >= C.SHARE_MIN:
        order = B.feed_order(col.brood)
        if order:
            return B.pile_of(order[0], col.nest)
    piles = QN.piles(col)
    return piles[min(len(piles) - 1, max(0, int(a.liberty / C.PHER_LIBERTY_MAX * len(piles))))]


def _hold_feed(a, col, kind):
    """Start a hold at the pile (larvae) or with the queen: stand still with a drop."""
    a.share_t = C.SHARE_S
    a.timer -= C.SHARE_S          # update() skips the run while holding: count the hold here
    a.share_food = True
    if kind == "larva":
        col.nurse_feeds += 1
        _face_brood(a, col, _brood_pile(a, col))
    else:
        col.queen_feeds += 1


def _after_feed(a, col):
    """A nurse done feeding: refill when out of crop and the store has food, else go on to
    the queen, else tend for a while (then move a pupa or rest)."""
    if a.crop < C.SHARE_MIN:
        if col.food > 0 and (hungry_larvae(col)
                             or (queen_hungry(col) and col.food > C.FOOD_SPARE)):
            a.task = "fill"
            return
    elif queen_hungry(col):
        _to_queen(a, col)
        return
    a.task = "tend"
    a.timer = col.rng.uniform(*C.TEND_S)


def _run_queen(a, dt, col):
    """Walk to the queen and give her a meal from the crop, face to face."""
    q = queen_of(col, a.whom)
    a.timer -= dt
    if a.crop < C.SHARE_MIN or not _wants_food(q) or a.timer <= 0:
        a.task = "tend"
        a.timer = col.rng.uniform(*C.TEND_S)
        return
    if abs(a.x - q.x) <= C.SHARE_DX and abs(a.y - q.y) <= C.SHARE_DY:
        if q.task != "rest":
            a.frame = 0           # she is busy: wait beside her
            return
        g = min(a.crop, C.QUEEN_MEAL, 1.0 - q.reserve)
        a.crop -= g
        q.reserve += g
        col.food_used += g
        col.nurse_food += g
        q.timer = max(q.timer, C.SHARE_S)
        dx = q.x - a.x
        if dx:
            a.dir = 0 if dx > 0 else 4
            a.hface = 1 if dx > 0 else -1
            q.dir = 4 if dx > 0 else 0
            q.hface = -a.hface
            q.heading = q.dir
        a.heading = a.dir
        a.frame = 0
        _hold_feed(a, col, "queen")
        col.events.emit("feed", a.x, a.y, a)
        return
    f = col.nav.field(("queen", q.x, q.y), lambda: [(q.x, q.y, 0)])
    a.seek(dt, col.world, col.rng, f.dist, a.speed)


def _run_feed(a, dt, col):
    """At the pile: hold after hold, the feeding itself is in brood.feed_open."""
    a.timer -= dt
    if a.crop < C.SHARE_MIN or a.timer <= 0 or not hungry_larvae(col):
        _after_feed(a, col)
        return
    if not _to_stand(a, dt, col, _brood_pile(a, col)):
        return
    _hold_feed(a, col, "larva")


def court_cap(col):
    """Tenders the queen may have round her: 2 to 4 by the workers, none below
    COURT_PER workers or outside the colony phase."""
    if col.queen.phase != "colony":
        return 0
    lo, hi = C.COURT_N
    n = len(col.workers) // C.COURT_PER
    if n < 1:
        return 0            # a tiny colony keeps its nurses at the pile
    return min(hi, max(lo, n))


def _danger(col):
    return any(b["stage"] == "larva" and b.get("hunger", 0.0) >= C.LARVA_DANGER
               for b in col.brood)


def _court_for(col):
    """The queen with a free place for one more tender, as `whom`: the founding queen first,
    then the extra queens in order; None."""
    if _danger(col):
        return None
    n = {}
    for x in col.workers:
        if x.task == "court":
            n[x.whom] = n.get(x.whom, 0) + 1
    if n.get(0, 0) < court_cap(col):
        return 0
    if len(col.workers) >= C.COURT_PER:
        for q in getattr(col, "extra_queens", ()):
            if q.phase == "colony" and n.get(q.room, 0) < C.COURT_EXTRA:
                return q.room
    return None


def court_slot(col, k, q=None):
    """The cell of slot k round queen q (None: the founding queen), on her row: 0 her head side near, 1 behind her
    near, 2 head side far, 3 behind far. A cell that is not walkable takes the nearest
    walkable one within 2 columns, else None."""
    q = col.queen if q is None else q
    head = 1 if q.dir == 0 else -1
    d = C.COURT_DX[k // 2]
    x0 = q.x + (head if k % 2 == 0 else -head) * d
    world = col.world
    for off in (0, 1, -1, 2, -2):
        x = x0 + off
        if 0 <= x < C.GRID_W and world.walk[q.y * C.GRID_W + x]:
            return x, q.y
    return None


def _run_court(a, dt, col):
    """A tender stands in its slot round the queen facing her, grooming (a one-tick frame
    twitch every GROOM_S), and feeds her when she is hungry and its crop has food."""
    q = queen_of(col, a.whom)
    a.timer -= dt
    if a.timer <= 0 or _danger(col) or q is None or q.phase != "colony":
        go_home(a, col)
        return
    if a.crop >= C.SHARE_MIN and _wants_food(q):
        a.task = "queen"
        a.timer = C.FEED_MAX_S
        return
    rank = 0
    for x in col.workers:
        if x is a:
            break
        if x.task == "court" and x.whom == a.whom:
            rank += 1
    slot = court_slot(col, rank, q) if rank < C.COURT_N[1] else None
    if slot is not None and (a.x, a.y) != slot:
        if a.walk_to(dt, col.world, col.rng, slot[0], slot[1], a.speed) is not None:
            return
    if a.frame == 1:
        a.frame = 0
        return
    _face(a, q.x)
    a.trail_wait -= dt
    if a.trail_wait <= 0:
        a.frame = 1
        a.trail_wait = col.rng.uniform(*C.GROOM_S)


def _run_nurse(a, dt, col):
    if a.task == "fill":
        _fill(a, dt, col)
    elif a.task == "queen":
        _run_queen(a, dt, col)
    elif a.task == "feed":
        _run_feed(a, dt, col)
    elif a.task == "pile":
        i = feed_pile(a, col)
        f = col.pile_field(i)
        if arrived(col.world, f.dist, a.x, a.y):
            _face(a, col.pile_anchor(i)[0])
            a.target = (i, -1)
            if a.crop >= C.SHARE_MIN and hungry_larvae(col):
                a.task = "feed"
                a.timer = C.FEED_MAX_S
                col.events.emit("feed", a.x, a.y, a)
            elif a.crop >= C.SHARE_MIN and queen_hungry(col):
                _to_queen(a, col)
            else:
                a.task = "tend"
                a.timer = col.rng.uniform(*C.TEND_S)
        else:
            a.seek(dt, col.world, col.rng, f.dist, a.speed)
    elif a.task == "court":
        _run_court(a, dt, col)
    elif a.task == "tend":
        a.timer -= dt
        if a.timer <= 0 and not _take_brood(a, col) and not _take_pupa(a, col):
            whom = _court_for(col)
            if whom is not None:
                a.whom = whom
                a.task = "court"
                a.timer = col.rng.uniform(*C.COURT_S)
                a.trail_wait = col.rng.uniform(*C.GROOM_S)
            else:
                go_home(a, col)
        if a.task == "tend" and a.timer > 0:
            _to_stand(a, dt, col, _brood_pile(a, col))
    elif a.task == "move":
        i = a.target[0]
        f = col.pile_field(i)
        if arrived(col.world, f.dist, a.x, a.y):
            b = a.held
            b["pile"] = i
            B.undress(b)
            col.brood.append(b)
            col.brood_rev += 1
            if a.carrying == "brood":
                col.brood_carried += 1
            else:
                col.pupae_moved += 1
            a.held = None
            a.carrying = None
            _face(a, col.pile_anchor(i)[0])
            go_home(a, col)
        else:
            a.seek(dt, col.world, col.rng, f.dist, a.speed)
    elif _go_rest(a, dt, col):
        done(a, col)


# Forage: go out, wander near the entrance, find food only by touching an item.

def entrance_x(nest):
    return (nest.x0 + nest.x1) // 2


def forage_range(col):
    """Cells each side of the entrance foragers cover: 2 per worker, at least FORAGE_RANGE,
    at most FORAGE_MAX, rounded down to a multiple of FORAGE_STEP."""
    r = min(C.FORAGE_MAX, max(C.FORAGE_RANGE, C.FORAGE_PER_WORKER * len(col.workers)))
    return int(r) // C.FORAGE_STEP * C.FORAGE_STEP


def out_field(col, side=0, rng_x=None):
    """Nav field to the surface outside keep; side +1 or -1 keeps only that side of the
    entrance (a forager's side), 0 both. rng_x limits it to that many cells each side
    (dumpers keep the forage range); None takes the whole surface."""
    world, nest = col.world, col.nest
    cx = entrance_x(nest)

    def sources():
        out = []
        lo, hi = (0, C.GRID_W) if rng_x is None else (max(0, cx - rng_x),
                                                     min(C.GRID_W, cx + rng_x + 1))
        for x in range(lo, hi):
            if nest.in_keep(x):
                continue
            if (side > 0 and x < nest.keep[0]) or (side < 0 and x > nest.keep[1]):
                continue
            y = world.surface[x] - 1
            if y >= 0 and world.walk[y * C.GRID_W + x]:
                out.append((x, y, 0))
        return out
    key = ("out", side) if rng_x is None else ("out", rng_x, side)
    return col.nav.field(key, sources)


def above_ground(world, a):
    return a.y < world.surface[a.x]


def _start_forage(a, col):
    if col.nest.opened and not SE.indoors(col) and not col.rain_plug:
        a.task = "out"
        a.timer = 0.0                   # no trip running: task out draws one
    else:
        go_home(a, col)


FOOD_CARRIES = ("seed", "prey", "crop")


def _lay_trail(col, a, x0, y0):
    half = C.PHER_FAR_HALF_S if a.reach >= C.SCOUT_FAR[0] else C.PHER_LAY_HALF_S
    amount = C.PHER_LAY * 0.5 ** (a.trail_t / half)
    if amount <= 0:
        return
    surf = col.world.surface
    for x, y in TR.line(x0, y0, a.x, a.y)[1:]:
        if y < surf[x]:
            col.trails.lay(x, y, amount)


def _lost(a, col):
    """Off the trail: search on from here."""
    a.task = "search"
    a.trail_wait = C.PHER_RECHECK_S


def new_trip(a, col):
    """A searcher's trip starts: keep the side or switch, and draw the search time (now and
    then a scout's, longer). There is no reach limit; reach records the trip's farthest point."""
    rng = col.rng
    if a.side == 0:
        a.side = rng.choice((1, -1))
    elif rng.random() >= C.SIDE_KEEP:
        a.side = -a.side
    a.timer = rng.uniform(*C.SEARCH_S) * col.traits["trip_len"]
    a.far = 0.0
    if rng.random() < col.traits["scout_p"]:
        a.timer *= rng.uniform(*C.SCOUT_TIME)
        col.scouts += 1
        # A scout passes food by until it is this far out, capped by the room on its side.
        cx = entrance_x(col.nest)
        edge = C.GRID_W - 1 - cx if a.side > 0 else cx
        far = min(rng.uniform(*C.SCOUT_FAR), edge - 20)
        if far >= C.SCOUT_FAR[0] / 2:
            a.far = float(far)
    a.reach = 0.0


def _hungry_out(a, col):
    """A searcher with nothing in its crop and nothing carried ends its trip when hungry,
    only if it can eat at home; with the store empty it searches on (famine)."""
    return a.hunger >= C.EAT_AT and a.crop <= 0 and a.carrying is None and can_eat(col)


def fill_crop(a, col):
    """A honeydew take fills the crop. A residual crop kept from feeding was already counted
    in food_in; it joins the load and comes out of food_in, which the load counts again when
    it is eaten, shared or unloaded (books balance)."""
    col.food_in -= a.crop
    a.crop += C.FOOD_LOAD


def _start_climb(a, col, i):
    """Start up stem i from its foot: to the cluster's height, else part way up."""
    st = col.stems[i]
    ci = col.stem_cluster.get(i)
    a.task = "climb"
    a.perch = i
    a.climb = 0.0
    a.climb_t = 0.0
    a.climb_to = col.clusters[ci]["s"] if ci is not None \
        else st["len"] * col.rng.uniform(*C.CLIMB_TO)
    col.climbs += 1


def _try_climb(a, col, following):
    """At the foot of a shown stem (a.x is a column with stems). A trail follower climbs
    when the stem has a cluster with honeydew; a searcher rolls the climb_p trait once per visit to
    the column. True when a climb started."""
    ids = [i for i in col.stem_at[a.x] if AP.shown(col.world, col.stems[i])]
    if not ids:
        return False
    if following:
        ids = [i for i in ids if col.stem_cluster.get(i) is not None
               and col.aphid_dew[col.stem_cluster[i]] >= 1.0]
        if not ids:
            return False
        if a.perch == a.x:
            return False                # rolled on this visit already
        a.perch = a.x
        fc = col.traits["follow_climb"]
        if fc < 1.0 and (fc <= 0 or col.rng.random() >= fc):
            return False
        _start_climb(a, col, ids[0])
        return True
    if a.perch == a.x:
        return False                    # rolled on this visit already
    a.perch = a.x
    p = col.traits["climb_p"]
    if p <= 0 or col.rng.random() >= p:
        return False
    with_c = [i for i in ids if i in col.stem_cluster]
    _start_climb(a, col, with_c[0] if with_c else col.rng.choice(ids))
    return True


def _run_climb(a, dt, col):
    """A climber goes up its stem (the cell stays at the foot), milks the aphids when the
    cluster has a load, waits a little at the top and comes down. The trip timer waits;
    hunger does not."""
    if a.perch < 0 or a.perch >= len(col.stems):
        a.climb, a.perch, a.climb_to = 0.0, -1, 0.0
        a.task = "search"
        return
    if a.carrying is None and _hungry_out(a, col):
        go_home(a, col)
        return
    ci = col.stem_cluster.get(a.perch)
    if a.task == "milk":
        a.frame = 0
        a.climb_t -= dt
        if a.climb_t <= 0:
            if col.aphid_dew[ci] >= 1.0:
                col.aphid_dew[ci] -= 1.0
                a.carrying = "crop"
                fill_crop(a, col)
                a.trail_t = 0.0
                col.milks += 1
                col.version += 1
                cx, cy = a.x, a.y
                col.events.emit("aphids", cx, cy)
            a.task = "climb"
            a.climb_to = 0.0
        return
    if a.climb_to > 0:
        if a.climb < a.climb_to:
            a.climb = min(a.climb_to, a.climb + C.CLIMB_SPEED * dt)
            a.frame = int(a.climb // 3) % 2
            if a.climb >= a.climb_to:
                if ci is not None and a.carrying is None and col.aphid_dew[ci] >= 1.0 \
                        and a.climb_to == col.clusters[ci]["s"]:
                    a.task = "milk"
                    a.climb_t = C.MILK_S
                else:
                    a.climb_t = col.rng.uniform(*C.CLIMB_WAIT_S)
                    if ci is None and a.carrying is None and col.dew_step > 0 \
                            and a.thirst >= C.DRINK_AT:
                        WA.sip(a, col)          # from a dew drop
        else:
            a.climb_t -= dt
            if a.climb_t <= 0:
                a.climb_to = 0.0
        return
    a.climb -= C.CLIMB_SPEED * dt
    a.frame = int(a.climb // 3) % 2
    if a.climb <= 0:
        a.climb = 0.0
        a.frame = 0
        a.perch = -1
        if a.carrying is not None:
            go_home(a, col)
        else:
            a.task = "search"
            a.perch = a.x               # still this visit: no second roll


def _grab(a, col):
    from . import bigprey as BP
    return BP.touch(a, col)


def _run_trail(a, dt, col):
    """Follow a trail up its strength, at the usual stop-start pace, until food is touched,
    the trail is lost, the ant drifts off or its time runs out."""
    world, rng = col.world, col.rng
    if a.hunger >= C.EAT_AT and _hungry_out(a, col):
        go_home(a, col)
        return
    crossing = a.over is not None
    if crossing and CX.walk(a, dt, col):
        a.timer -= dt
        if a.timer <= 0:
            go_home(a, col)
        return
    if crossing and above_ground(world, a) and col.trails.at(a.x, a.y) < C.PHER_SENSE:
        _lost(a, col)                       # no scent on the other side
        return
    if _at_mouth(a, col) and CX.begin(a, col):
        return
    if a.follow(dt, world, rng, col.trails.grid) is None:
        _lost(a, col)
        return
    if WA.drink(a, col):
        return
    a.reach = max(a.reach, float(abs(a.x - entrance_x(col.nest))))
    if col.quarry is not None and _grab(a, col):
        return
    item = FD.touching(col, a.x, a.y) if above_ground(world, a) else None
    if item is not None:
        a.load = ST.found(world.seed, item)
        a.carrying = FD.take(col, item)
        if a.carrying == "crop":
            fill_crop(a, col)
        if abs(a.x - entrance_x(col.nest)) > C.SCOUT_FAR[0]:
            col.far_loads += 1
        a.trail_t = 0.0
        col.version += 1
        if a.carrying == "prey":
            col.events.emit("prey", a.x, a.y, a)
        go_home(a, col)
        return
    if a.x in col.stem_at and above_ground(world, a) and _try_climb(a, col, True):
        return
    if a.liberty > 0 and rng.random() < dt * a.liberty / C.PHER_LEAVE_S:
        _lost(a, col)
        return
    a.timer -= dt
    if a.timer <= 0:
        go_home(a, col)


def _at_mouth(a, col):
    """Above ground in the column just outside an entrance, heading into it."""
    if not above_ground(col.world, a):
        return False
    m = CX.mouth_at(col.nest, a.x)
    return m is not None and ((a.x == m[0] - 1 and DX[a.heading] > 0)
                              or (a.x == m[1] + 1 and DX[a.heading] < 0))


def _run_prey(a, dt, col):
    """A prey carrier at the pile: stand facing it with the bit while brood.feed_open feeds
    the larvae from prey_left (share_food marks that it stands there). Done when the bit is
    eaten (the crumb goes to the store, a husk lies at the pile), the time is out, or no
    larva wants food (the rest goes to the store as a normal unload)."""
    if not a.share_food:
        if a.stand is None:
            f = col.pile_field()
            if not arrived(col.world, f.dist, a.x, a.y):
                a.seek(dt, col.world, col.rng, f.dist, a.speed)
                return
        if _to_stand(a, dt, col, col.home()):
            a.share_food = True
            col.events.emit("feed", a.x, a.y, a)
            return
        a.timer -= dt
        if a.timer <= 0 or not hungry_larvae(col):
            go_home(a, col)         # keeps carrying prey
        return
    a.frame = 0
    a.timer -= dt
    if a.prey_left < C.SHARE_MIN:
        crumb = a.prey_left
        got = ST.add_honey(col, crumb)
        col.food_in += got
        col.food_over += crumb - got
        col.finds += 1
        col.add_husk()
        a.carrying = a.load = None
        a.prey_left = 0.0
        a.share_food = False
        go_home(a, col)
    elif a.timer <= 0 or not hungry_larvae(col):
        a.share_food = False
        go_home(a, col)         # keeps carrying prey: the unload takes prey_left


def unload(a, col, room):
    """A forager's load goes into the store, and it eats when hungry."""
    load = a.prey_left if a.prey_left > 0 else C.FOOD_LOAD
    a.prey_left = 0.0
    if a.carrying == "crop":
        load, a.crop = a.crop, 0.0    # what is left after sharing on the way
        got = ST.add_honey(col, load)
    elif ST.carried(a) is not None:
        a.load["left"] = load
        got = ST.add(col, a.load, room)
        if not got:                   # no place: nestmates eat it
            got = ST.feed_near(a, col)
            col.food_used += got
    else:
        load = got = 0.0              # no food
    col.food_in += got
    col.food_over += load - got
    col.finds += 1
    if a.carrying == "prey":
        col.add_husk()
    a.carrying = a.load = None
    if a.hunger >= C.EAT_AT and can_eat(col):
        eat(a, col)


def _run_forage(a, dt, col):
    world, rng = col.world, col.rng
    if a.task == "out":
        if a.timer <= 0:
            new_trip(a, col)            # a new trip: side and time drawn on leaving
        if above_ground(world, a) and not col.nest.in_keep(a.x):
            a.task = "search"
            x0, x1 = col.nest.near_entrance(a.x)     # away from the mouth it left, never back in
            a.heading = 0 if a.side > 0 else 4
            if (x0, x1) != (col.nest.x0, col.nest.x1):   # off an extra exit's lip
                a.heading = 0 if a.x > (x0 + x1) / 2 else 4
            return
        f = out_field(col, a.side)
        a.seek(dt, world, rng, f.dist, a.speed)
    elif a.task == "search":
        if a.hunger >= C.EAT_AT and _hungry_out(a, col):
            go_home(a, col)
            return
        if a.over is not None and CX.walk(a, dt, col):
            a.timer -= dt                   # crossing an entrance: only the trip runs on
            if a.timer <= 0:
                go_home(a, col)
            return
        if not above_ground(world, a) and a.carrying is None:
            # In an entrance: across it, or out again with the same trip going on.
            if not CX.begin(a, col):
                a.task = "out"
            return
        Ant.update(a, dt, world, rng)
        off = float(abs(a.x - entrance_x(col.nest)))
        if off > a.reach:
            a.reach = off
        if a.thirst >= C.DRINK_AT and WA.drink(a, col):
            return
        if a.far > 0:
            if a.reach < a.far:
                # A scout on its way out passes food and trails by.
                a.timer -= dt
                if a.timer <= 0:
                    go_home(a, col)
                return
            a.far = 0.0
        if col.quarry is not None and _grab(a, col):
            return
        above = above_ground(world, a)      # the ant stands still from here on
        item = FD.touching(col, a.x, a.y) if above else None
        if item is not None:
            a.load = ST.found(world.seed, item)
            a.carrying = FD.take(col, item)
            if a.carrying == "crop":
                fill_crop(a, col)
            if abs(a.x - entrance_x(col.nest)) > C.SCOUT_FAR[0]:
                col.far_loads += 1
            a.trail_t = 0.0
            col.version += 1
            if a.carrying == "prey":
                col.events.emit("prey", a.x, a.y, a)
            go_home(a, col)
            return
        if col.creature is not None and above and CR.catch(a, col):
            go_home(a, col)
            return
        if above and a.x in col.stem_at and _try_climb(a, col, False):
            return
        if a.perch >= 0 and a.x not in col.stem_at:
            a.perch = -1                # left the column: the next visit rolls again
        a.trail_wait -= dt
        if above and a.role == "forage" and a.trail_wait <= 0:
            c = col.trails.at(a.x, a.y)
            if c >= C.PHER_SENSE:
                if rng.random() < TR.follow_p(c, a.hunger, a.liberty):
                    a.task = "trail"
                    a.timer = max(a.timer, C.PHER_FOLLOW_S)
                    col.trail_follows += 1
                    col.events.emit("trail", a.x, a.y, a)
                    return
                a.trail_wait = C.PHER_RECHECK_S
                col.trail_ignores += 1
        a.timer -= dt
        if a.timer <= 0:
            go_home(a, col)
    elif a.task == "trail":
        _run_trail(a, dt, col)
    elif a.task in ("climb", "milk"):
        _run_climb(a, dt, col)
    elif a.task == "prey":
        _run_prey(a, dt, col)
    else:
        if a.task == "home" and a.carrying is not None:
            room = unload_room(a, col)
            f = room_field(col, room)
            if arrived(world, f.dist, a.x, a.y):
                if a.carrying == "crop" and col.pots:
                    p = HP.fill_target(col)
                    if p is not None and HP.room_of(col, p) == room:
                        HP.visit(col, a, p)
                        return
                if a.carrying == "prey" and a.prey_left <= 0 \
                        and col.food >= ST.cap(col) * 0.25 and hungry_larvae(col):
                    # Prey home while a larva wants food and the store is safe: carry it to
                    # the pile and feed. A low store takes the bit as a normal unload.
                    a.prey_left = C.FOOD_LOAD
                    a.task = "prey"
                    a.timer = C.PREY_MAX_S
                    a.share_food = False
                    return
                unload(a, col, room)
            else:
                # Food goes to the store first, then the ant walks on to its room.
                # On the way it lays trail on the cells above ground it steps on.
                lay = a.carrying in FOOD_CARRIES
                if lay:
                    a.trail_t += dt
                    x0, y0 = a.x, a.y
                a.seek(dt, world, rng, f.dist, a.speed)
                if lay and (a.x, a.y) != (x0, y0):
                    _lay_trail(col, a, x0, y0)
                return
        if _go_rest(a, dt, col):
            done(a, col)


# Clean: fetch refuse inside, carry it out and drop it where the ant chooses (more readily
# near refuse already dropped); while sealed, to the chamber floor's shaft end.

def _start_clean(a, col):
    if refuse_inside(col) and not SE.indoors(col):
        a.task = "fetch"
    else:
        go_home(a, col)


def refuse_field(col):
    world = col.world

    def sources():
        out = []
        for it in refuse_inside(col):
            x, y = it["x"], it["y"]
            if walkable(world, x, y):
                out.append((x, y, 0))
            elif walkable(world, x, y - 1):
                out.append((x, y - 1, 0))
        return out
    return col.nav.field(("refuse", col.refuse_rev, outings(col)), sources)


def corner_field(col):
    world = col.world
    ax = col.pile_anchor()[0]

    def sources():
        cells = [c for c in col.room_floor() if world.walk[c[1] * C.GRID_W + c[0]]]
        cells.sort(key=lambda c: -abs(c[0] - ax))
        return [(x, y, 0) for x, y in cells[:4]]
    return col.nav.field(("corner",), sources)


def near_midden(col, x, y):
    surf, r = col.world.surface, C.MIDDEN_NEAR
    return any(on_midden(it, surf) and abs(it["x"] - x) <= r and abs(it["y"] - y) <= r
               for it in col.items)


def _drop_refuse(a, col):
    x, y = fall(col.world, a.x, a.y)
    c = a.carrying
    if c in ("body", "body_s"):
        col.add_refuse("body", x, y, True, dir=0 if a.hface > 0 else 4, small=c == "body_s")
    else:
        col.add_refuse(c, x, y, True)
    a.carrying = None
    go_home(a, col)


def _run_clean(a, dt, col):
    world, rng, nest = col.world, col.rng, col.nest
    if a.task == "fetch":
        if not refuse_inside(col):
            done(a, col)
            return
        f = refuse_field(col)
        if arrived(world, f.dist, a.x, a.y):
            it = next((it for it in refuse_inside(col)
                       if abs(it["x"] - a.x) <= 2 and abs(it["y"] - a.y) <= 2), None)
            if it is None:
                done(a, col)
                return
            col.items.remove(it)
            col.refuse_rev += 1
            k = it["kind"]
            a.carrying = ("body_s" if it.get("small", False) else "body") if k == "body" else k
            a.task = ("out" if nest.opened and not SE.indoors(col) and not col.rain_plug
                      else "corner")
            if a.task == "out":
                col.events.emit("refuse", a.x, a.y, a)
                if it.get("fallen", False) and above_ground(world, a):
                    a.task = "dump"     # carried a way off before it may drop it again
                    a.timer = -C.FALLEN_CARRY_S
                    a.heading = 0 if a.x >= entrance_x(nest) else 4
        else:
            a.seek(dt, world, rng, f.dist, a.speed)
    elif a.task == "out":
        if above_ground(world, a) and not nest.in_keep(a.x):
            a.task = "dump"
            a.timer = 0.0
            a.heading = 0 if a.x >= entrance_x(nest) else 4
            return
        a.seek(dt, world, rng, out_field(col, 0, forage_range(col)).dist, a.speed)
    elif a.task == "dump":
        if SE.indoors(col) or col.rain_plug:
            a.over = None                   # never across an entrance now
        elif CX.walk(a, dt, col):
            return                          # its timer stands still: nothing drops here
        if not above_ground(world, a):
            # In an entrance: dropping happens only above ground, so across it or out
            # again (or to the chamber corner while sheltering or plugged).
            if SE.indoors(col) or col.rain_plug:
                a.task = "corner"
            elif not CX.begin(a, col):
                a.task = "out"
            return
        cx = entrance_x(nest)
        if abs(a.x - cx) > forage_range(col):
            if DX[a.heading] * (a.x - cx) > 0:
                a.heading = (a.heading + 4) % 8
            a.seek(dt, world, rng, out_field(col, 0, forage_range(col)).dist, a.speed)
        else:
            Ant.update(a, dt, world, rng)
        if (above_ground(world, a) and not nest.in_keep(a.x)
                and abs(a.x - cx) <= forage_range(col)):
            a.timer += dt
            if a.timer < 0:
                return
            p = C.DUMP_NEAR_P if near_midden(col, a.x, a.y) else C.DUMP_P
            if a.timer >= C.DUMP_MAX_S or rng.random() < p * dt:
                _drop_refuse(a, col)
    elif a.task == "corner":
        f = corner_field(col)
        if arrived(world, f.dist, a.x, a.y):
            _drop_refuse(a, col)
        else:
            a.seek(dt, world, rng, f.dist, a.speed)
    elif _go_rest(a, dt, col):
        done(a, col)


START = {"idle": _start_idle, "dig": _start_dig, "nurse": _start_nurse,
         "forage": _start_forage, "clean": _start_clean}
RUN = {"idle": _run_idle, "dig": _run_dig, "nurse": _run_nurse, "forage": _run_forage,
       "clean": _run_clean}
