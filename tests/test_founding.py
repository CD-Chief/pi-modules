import random

import pytest

from modules.antfarm import world as W
from modules.antfarm.colony import Colony

ORDER = ["flying", "landed", "shedding", "searching", "chosen", "digging", "sealing", "sealed"]


@pytest.mark.parametrize("seed", range(1, 7))
def test_founding(seed):
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    q = col.queen
    seen = [q.phase]
    rested = False
    reached_drop = False
    for _ in range(9600):
        col.update(0.5)
        if q.phase != seen[-1]:
            seen.append(q.phase)
        assert not w.is_solid(q.x, q.y)
        if q.phase == "digging" and q.task == "drop" and q.x == q.dx:
            reached_drop = True
        if q.phase == "sealed" and q.task == "rest":
            rested = True
            break
    assert seen == ORDER and rested and reached_drop
    for _ in range(40):
        col.update(0.5)
    n = col.nest
    assert q.carrying is None and not col.grains
    assert col.spoil + len(n.plug) == n.dug
    for c in n.shaft + n.chamber:
        mat = w.material(*c)
        if mat == W.STONE:
            continue
        if c in n.plug:
            assert mat == W.SPOIL
        else:
            assert w.is_open(*c)
    for x in range(n.keep[0], n.keep[1] + 1):
        for y in range(n.ground[x]):
            assert w.material(x, y) != W.SPOIL
