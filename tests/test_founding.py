import json
import random

import pytest

from modules.antfarm import state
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
    check_end_state(w, col)


def check_end_state(w, col):
    q = col.queen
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


def test_founding_resumed():
    w = W.World(3)
    col = Colony(w, random.Random(3))
    q = col.queen
    t = 0
    while q.phase != "digging":
        col.update(0.5)
        t += 1
    for _ in range(200):
        col.update(0.5)
        t += 1
    w, col, _ = state.restore(json.loads(json.dumps(state.snapshot(w, col, t * 0.5))))
    q = col.queen
    assert q.phase == "digging"
    rested = False
    while t < 9600:
        col.update(0.5)
        t += 1
        assert not w.is_solid(q.x, q.y)
        if q.phase == "sealed" and q.task == "rest":
            rested = True
            break
    assert rested
    check_end_state(w, col)
