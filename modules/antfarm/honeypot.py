"""Honeypot ants (phase 19 block 3): ants hanging from a food room's ceiling that hold the
honeydew in their bellies (no pygame here).

A honeypot has pot (the food in its belly), task "hang" and target, its place: the px column
it hangs at and the px row of the ceiling it holds on to. Look and places are sheet A of
docs/design/phase-19-block-3-sheet.py."""
from . import config as C
from . import store as ST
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
