"""Honeypot ants (phase 19 block 3): ants hanging from a food room's ceiling that hold the
honeydew in their bellies (no pygame here).

A honeypot has pot (the food in its belly), task "hang" and target, its place: the px column
it hangs at and the px row of the ceiling it holds on to. Look and places are sheet A of
docs/design/phase-19-block-3-sheet.py."""
import math

from . import config as C
from . import intruder as IN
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
    """(x, top) of the first place nobody but a has, or None."""
    taken = {b.target for b in col.pots if b is not a}
    return next(((x, top) for _, x, top in places(col) if (x, top) not in taken), None)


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
            unhang(col, a)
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
