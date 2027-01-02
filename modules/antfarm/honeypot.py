"""Honeypot ants (phase 19 block 3): ants hanging from a food room's ceiling that hold the
honeydew in their bellies (no pygame here).

A honeypot has pot (the food in its belly), task "hang" and target, its place: the px column
it hangs at and the px row of the ceiling it holds on to. Look and places are sheet A of
docs/design/phase-19-block-3-sheet.py."""
import math

from . import config as C
from . import intruder as IN
from . import share as SR
from . import store as ST
from . import workers as WK
from . import world as W

BODY = 9                # px of the ant above its belly
GRIP = 5                # px columns the ant holds on to
GAP = 2                 # px between bellies


def _room_places(world, pile, r):
    """[(px column, px row of the ceiling)] in one room, from the middle outward: an even
    ceiling over the grip with no stone above, and every belly column under the same roof and
    off the floor."""
    out = []
    mid = (pile.lo + pile.hi) // 2
    for x in sorted(range(pile.lo, pile.hi + 1), key=lambda x: (abs(x - mid), x)):
        cols = range(x - GRIP // 2, x + GRIP // 2 + 1)
        grip = [pile.roof.get(c) for c in cols]
        if None in grip or max(grip) - min(grip) > 2:
            continue
        if any(world.material(c // 2, pile.roof[c] // 2 - 1) == W.STONE for c in cols):
            continue
        top = max(grip)
        if any(c not in pile.roof or pile.roof[c] > top + BODY
               or pile.floor[c] < top + BODY + 2 * r + 2 for c in range(x - r, x + r + 1)):
            continue
        if all(abs(x - o) >= 2 * r + 1 + GAP for o, _ in out):
            out.append((x, top))
    return out


def places(col):
    """[(room, x, top)] over the food rooms, kept until the world or the rooms change."""
    key = (col.world.version, tuple(col.pantries()))
    if col._places is None or col._places[0] != key:
        col._places = (key, [(i, x, top) for i in key[1]
                             for x, top in _room_places(col.world, ST._pile(col, i)[0], C.POT_R)])
    return col._places[1]


def holders(col):
    """The honeypots."""
    return col.pots


def cell(place):
    """The cell an ant stands on when it hangs at a place."""
    return place[0] // 2, place[1] // 2


def hung(a):
    """a hangs at its place."""
    return a.pot is not None and a.task == "hang" and a.target is not None \
        and (a.x, a.y) == cell(a.target)


def room_of(col, a):
    """The food room of the honeypot's place, None when the place is gone."""
    return next((room for room, x, top in places(col) if (x, top) == a.target), None)


def free_place(col, a=None):
    """(x, top) of the first place nobody but a has, one that an ant failed to reach only
    when there is no other; None when all are taken."""
    taken = {b.target for b in col.pots if b is not a}
    free = [(x, top) for _, x, top in places(col) if (x, top) not in taken]
    return next((p for p in free if p not in col.pot_bad), free[0] if free else None)


def radius(food):
    """px radius of a belly: 3 empty, POT_R full, by the square root of how full."""
    return round(3 + (C.POT_R - 3) * math.sqrt(min(1.0, max(0.0, food) / C.POT_MAX)))


def _born(col):
    return sum(1 for a in col.workers if a.role != "test")


def want(col):
    """The honeypots there should be."""
    if col.nest is None or not col.nest.opened:
        return 0
    return min(C.POT_MOST, _born(col) // C.POT_PER, len(places(col)))


def room_due(col):
    """A tall food room is wanted for the honeypots: enough ants, a belly's worth of drops,
    every food room done and none of them as big as one (so at most one is dug for this)."""
    rooms = [r for r in col.nest.rooms if r.get("shape") == "pantry"]
    return bool(rooms) and col.pot_wait <= 0 and col.loose >= C.POT_MAX \
        and _born(col) >= C.POT_FROM \
        and all(r["done"] and r.get("target", 0) < C.POT_ROOM for r in rooms)


def hang(col, a, place):
    """a becomes a honeypot and goes to its place."""
    a.role, a.task, a.target = "idle", "hang", place
    a.timer = C.POT_WALK_S
    a.stand = a.over = None
    a.pot = 0.0
    col.pots.append(a)
    col._food = None


def unhang(col, a):
    """a is an ordinary ant again; the honeydew in its belly hangs as drops."""
    col.loose += a.pot
    a.pot, a.task, a.target, a.timer = None, "", None, 0.0
    col.pots.remove(a)
    col.pot_r.pop(a, None)
    col._food = None


def step(col, dt):
    """Every POT_CHECK_S, when fewer hang than wanted, the youngest free ant starts."""
    col.pot_acc += dt
    if col.pot_acc < C.POT_CHECK_S or col.nest is None:
        return
    col.pot_acc = 0.0
    col.pot_want = want(col)
    if len(col.pots) >= col.pot_want:
        return
    surf = col.world.surface
    free = [a for a in col.workers
            if IN._may_carry(a) and not a.small and a.crop <= 1e-9 and a.hunger < C.EAT_AT
            and a.task != "drink" and a.y >= surf[a.x]]
    place = free_place(col)
    if free and place is not None:
        hang(col, min(free, key=lambda a: a.age), place)


def run(a, dt, col):
    """One honeypot's update: eat, keep its place, hang there and take up the drops."""
    if a.hunger >= C.EAT_AT and col.food > 0:
        got = ST.eat(col, C.MEAL_FOOD * a.hunger, pot=a)
        col.food_used += got
        a.hunger = max(0.0, a.hunger - got / C.MEAL_FOOD)
    room = room_of(col, a)
    if room is None:
        place = free_place(col, a)
        if place is None:
            unhang(col, a)
            return
        a.target, a.timer = place, C.POT_WALK_S
        room = room_of(col, a)
    if col.pot_want is None:
        col.pot_want = want(col)
    if a.pot <= 1e-9 and (len(col.pots) > col.pot_want
                          or (a.hunger >= C.EAT_AT and col.food <= 0)):
        unhang(col, a)
        return
    x, y = cell(a.target)
    if (a.x, a.y) != (x, y):
        a.timer -= dt
        if a.timer <= 0:
            col.pot_bad.add(a.target)         # the next one tries elsewhere
            unhang(col, a)
            return
        elif (a.x, a.y) in WK.rest_cells(col, room):
            a.walk_to(dt, col.world, col.rng, x, y, a.speed)
        else:
            a.seek(dt, col.world, col.rng, WK.room_field(col, room).dist, a.speed)
    else:
        a.frame = a.pause = 0
        a.dir = a.heading = 6                 # head up
        got = min(C.POT_SIP * dt, C.POT_MAX - a.pot, col.loose)
        if got > 0:
            col.loose -= got
            a.pot += got
            col._food = None
    if col.pot_r.get(a) != radius(a.pot):
        col.pot_r[a] = radius(a.pot)
        col.version += 1


# Visitors: task "drink", target the honeypot's cell. With "crop" carried the visitor fills
# it, a fed nurse takes a crop from it, anyone else eats a meal.

def _open(col):
    """The honeypots a visitor can go to: hanging at a place that is still there."""
    return [p for p in col.pots if hung(p) and room_of(col, p) is not None]


def fill_target(col):
    """The fullest honeypot with space, None when there is none or the store is full."""
    if col.honey >= C.HONEY_MAX - 1e-9:
        return None
    return max((p for p in _open(col) if p.pot < C.POT_MAX - 1e-9),
               key=lambda p: p.pot, default=None)


def drink_target(col, least):
    """The fullest honeypot when it holds at least that much, else None."""
    best = max(_open(col), key=lambda p: p.pot, default=None)
    return best if best is not None and best.pot >= max(least, 1e-9) else None


def visit(col, a, p):
    """a is off to honeypot p."""
    a.task, a.target = "drink", (p.x, p.y)
    a.timer = C.POT_WAIT_S
    a.stand = None


def pour(col, first, amount):
    """Honeydew into first, what does not fit into the next ones, then the drops; HONEY_MAX
    in all. Returns what went in."""
    got = max(0.0, min(amount, C.HONEY_MAX - col.honey))
    left = got
    others = sorted((p for p in col.pots if p is not first and hung(p)), key=lambda p: -p.pot)
    for p in [first] + others:
        g = max(0.0, min(left, C.POT_MAX - p.pot))
        p.pot += g
        left -= g
    col.loose += left
    col._food = None
    return got


def _mouths(col, p):
    """The walkable cells beside the head of honeypot p."""
    dx, dy = C.POT_MOUTH
    walk = col.world.walk
    return [(x, p.y + dy) for x in (p.x - dx, p.x + dx)
            if 0 <= x < C.GRID_W and walk[(p.y + dy) * C.GRID_W + x]]


def _nurse_wants(col, a):
    if a.crop >= C.SHARE_MIN:
        return False
    return WK.hungry_larvae(col) or (WK.queen_hungry(col) and col.food > C.FOOD_SPARE)


def run_drink(a, dt, col):
    """To the honeypot's room, then beside its head, and the food passes. After POT_WAIT_S
    in the room, or without the honeypot, the visitor does what it would do without one."""
    fills = a.carrying == "crop"
    takes = not fills and a.role == "nurse" and a.hunger < C.EAT_AT
    if not fills and not (_nurse_wants(col, a) if takes else a.hunger >= C.EAT_AT):
        a.task, a.target = "", None           # fed on the way, or nobody to take it to
        return
    p = next((p for p in _open(col)              # an empty one is gone for who takes
              if (p.x, p.y) == a.target and (fills or p.pot > 1e-9)), None)
    if p is None:
        a.task, a.target = ("home" if fills else "fill" if takes else ""), None
        if fills:
            WK.pick_room(a, col)
        return
    room = room_of(col, p)
    cells = _mouths(col, p)
    at = (a.x, a.y)
    if at not in cells and at not in WK.rest_cells(col, room):
        a.seek(dt, col.world, col.rng, WK.room_field(col, room).dist, a.speed)
        return
    a.timer -= dt
    if a.timer <= 0:
        if fills:
            WK.unload(a, col, room)
            WK.go_home(a, col)
        elif takes:
            WK.take_crop(a, col)
        else:
            WK.eat(a, col)
            a.task = ""
        return
    if at not in cells:
        if cells:
            taken = {(b.x, b.y) for b in col.workers if b is not a and b.task == "drink"}
            x, y = min(cells, key=lambda c: (c in taken, abs(c[0] - a.x), c))
            a.walk_to(dt, col.world, col.rng, x, y, a.speed)
        return
    a.frame = 0
    if p.share_t > 0:
        return
    if fills:
        load, a.crop = a.crop, 0.0
        got = pour(col, p, load)
        col.food_in += got
        col.food_over += load - got
        col.finds += 1
        col.pot_fills += 1
        a.carrying = a.load = None
        if a.hunger >= C.EAT_AT and WK.can_eat(col):
            WK.eat(a, col)
        WK.go_home(a, col)
    elif takes:
        take = min(C.NURSE_CROP - a.crop,
                   col.food - (0.0 if WK.hungry_larvae(col) else C.FOOD_SPARE))
        a.task, a.target = "pile", None
        if take < C.SHARE_MIN:
            return
        a.crop += ST.eat(col, take, pot=p)
        col.pot_drinks += 1
    else:
        WK.eat_crop(a, col)
        got = ST.eat(col, C.MEAL_FOOD * a.hunger, pot=p)
        col.food_used += got
        a.hunger = max(0.0, a.hunger - got / C.MEAL_FOOD)
        col.pot_drinks += 1
        a.task, a.target = "", None
    a.normal = (0, 0)                         # on the back wall, facing the head
    SR._hold(a, p, C.SHARE_S, True)
