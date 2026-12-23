import random

from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from modules.antfarm import state as ST
from modules.antfarm import world as W
from modules.antfarm.nest import Nest
from tests.test_room_grow import grow_to, planned


class Col:
    def __init__(self, w, n, seed=1):
        self.world, self.nest, self.rng = w, n, random.Random(seed)


def room_nest(seed=3, shape="gallery", clear=True):
    """An open nest with one finished room dug in clear soil (no stone near it)."""
    w, n, s = planned(seed, shape)
    if clear:
        w.cells[w.cells == W.STONE] = W.DIRT
    grow_to(w, s, random.Random(seed))
    s["done"] = True
    n.rooms.append(s)
    return w, n


def spur_for(seed=3, tries=40):
    w, n = room_nest()
    for k in range(tries):
        sp = RM.plan_spur(Col(w, n, k))
        if sp:
            return w, n, sp
    return w, n, None


def test_spur_runs_outward_two_high_with_small_steps():
    w, n, sp = spur_for()
    assert sp is not None
    cells = sp["cells"]
    cols = [cells[i][0] for i in range(0, len(cells), 2)]
    assert C.SPUR_LEN[0] <= len(cols) <= C.SPUR_LEN[1]
    d = cols[1] - cols[0]
    assert d in (1, -1) and all(b - a == d for a, b in zip(cols, cols[1:]))
    floors = [cells[i][1] for i in range(0, len(cells), 2)]
    assert all(abs(b - a) <= 1 for a, b in zip(floors, floors[1:]))
    assert all(cells[i][1] - 1 == cells[i + 1][1] for i in range(0, len(cells), 2))
    start = [s for s in RM.spur_starts(w, n) if s[3] == sp["room"] and s[2] == d]
    assert start and abs(cols[0] - start[0][0]) == 1
    assert not sp["done"]
    for x, y in cells:
        assert w.is_solid(x, y) and w.material(x, y) != W.STONE
        assert w.surface[x] + C.ROOM_TOP <= y < RM.clay_row()


def test_spur_deterministic_per_seed():
    w, n = room_nest()
    a = RM.plan_spur(Col(w, n, 5))
    b = RM.plan_spur(Col(w, n, 5))
    assert a == b


def test_none_when_stone_walls_both_ends():
    w, n = room_nest()
    for x, y, d, _ in RM.spur_starts(w, n):
        for j in (0, -1):
            w.cells[y + j, x + d] = W.STONE
    assert RM.plan_spur(Col(w, n)) is None


def test_none_when_room_is_in_the_clay_band(monkeypatch):
    w, n = room_nest()
    monkeypatch.setattr(RM, "clay_row", lambda: 1)
    assert RM.plan_spur(Col(w, n)) is None


def test_nest_with_spurs_round_trips_and_old_dict_loads_empty():
    n = Nest()
    n.spurs = [{"cells": [(5, 6), (5, 5)], "room": 0, "done": False}]
    d = ST.nest_to_dict(n)
    assert d["spurs"] == [{"cells": [[5, 6], [5, 5]], "room": 0, "done": False}]
    n2 = ST.nest_from_dict(d)
    assert n2.spurs == n.spurs and isinstance(n2.spurs[0]["cells"][0], tuple)
    del d["spurs"]
    assert ST.nest_from_dict(d).spurs == []
    assert Nest().spurs == []
