"""Colony._mound_top against a cell by cell scan of the column."""
import random
from types import SimpleNamespace

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


def scan(w, x, ground):
    for y in range(ground):
        m = w.material(x, y)
        if m != W.AIR:
            return y if m == W.SPOIL else None
    return None


def test_same_as_a_scan():
    w = W.World(5)
    nest = SimpleNamespace(ground=list(w.surface))
    rng = random.Random(5)
    for x in range(C.GRID_W):
        top = w.surface[x]
        for k in range(rng.randrange(5)):            # spoil on the ground
            w.set_cell(x, top - 1 - k, W.SPOIL)
        if rng.random() < 0.1:                       # a floating stone over it
            w.set_cell(x, top - 9, W.STONE)
        if rng.random() < 0.1:                       # ground dug lower than before
            nest.ground[x] += 3
    nest.ground[7] = 0
    col = SimpleNamespace(world=w)
    got = [Colony._mound_top(col, x, nest) for x in range(C.GRID_W)]
    assert got == [scan(w, x, nest.ground[x]) for x in range(C.GRID_W)]
    assert None in got and any(got)
