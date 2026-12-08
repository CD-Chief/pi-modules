import math
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import trails as T
from modules.antfarm.trails import Trails


class FakeWorld:
    def __init__(self, surface=60):
        self.surface = [surface] * C.GRID_W
        self.walk = bytearray([1]) * (C.GRID_W * C.GRID_H)


def steps(tr, n):
    for _ in range(n):
        tr.step(C.PHER_STEP_S)


def test_lay_caps():
    tr = Trails(FakeWorld())
    assert tr.empty
    tr.lay(10, 10, 0)
    assert tr.empty
    for _ in range(10):
        tr.lay(10, 10, 1.0)
    assert tr.at(10, 10) == pytest.approx(C.PHER_MAX)
    assert not tr.empty
    assert tr.at(-1, 5) == 0.0 and tr.at(C.GRID_W, 5) == 0.0


def test_decay_half_life(monkeypatch):
    monkeypatch.setattr(C, "PHER_SPREAD", 0.0)
    tr = Trails(FakeWorld())
    tr.lay(50, 20, 2.0)
    steps(tr, int(C.PHER_HALF_S / C.PHER_STEP_S))
    assert tr.at(50, 20) == pytest.approx(1.0, rel=0.05)


def test_spread_four_neighbours_no_wrap():
    w = FakeWorld()
    w.walk[20 * C.GRID_W + 52] = 0          # a solid cell two to the right
    tr = Trails(w)
    tr.lay(51, 20, 4.0)
    tr.lay(0, 10, 4.0)
    steps(tr, 1)
    for x, y in ((50, 20), (51, 19), (51, 21)):
        assert tr.at(x, y) > 0
    assert tr.at(52, 20) == 0               # solid
    for x, y in ((50, 19), (52, 21), (50, 21), (52, 19)):
        assert tr.at(x, y) == 0             # diagonals
    assert tr.at(C.GRID_W - 1, 10) == 0     # no wrap
    assert tr.at(1, 10) > 0


def test_floor_zeroes():
    tr = Trails(FakeWorld())
    tr.lay(30, 30, C.PHER_FLOOR * 1.05)
    steps(tr, 1)
    assert tr.at(30, 30) == 0 and tr.empty


def test_empty_skips():
    tr = Trails(FakeWorld())
    steps(tr, 50)
    assert tr.ms == 0.0 and tr.steps == 0


def test_fade_rule():
    tr = Trails(FakeWorld())
    tr.lay(100, 30, C.PHER_MAX)
    steps(tr, math.ceil(Trails.fade_s() / C.PHER_STEP_S))
    assert tr.stats()["trail_cells"] == 0
    steps(tr, 200)
    assert tr.empty


def test_rows_below_band_untouched():
    w = FakeWorld(surface=40)
    tr = Trails(w)
    tr.grid[100, 100] = 1.0                 # never laid there in the game; must not change
    tr.lay(100, 30, 1.0)
    steps(tr, 5)
    assert tr.grid[100, 100] == 1.0


def test_line():
    assert T.line(0, 0, 3, 0) == [(0, 0), (1, 0), (2, 0), (3, 0)]
    assert T.line(2, 2, 2, 2) == [(2, 2)]
    c = T.line(0, 0, 1, 1)
    assert c[0] == (0, 0) and c[-1] == (1, 1)


def test_follow_p():
    r = random.Random(0)
    for _ in range(50):
        c, h, lib = r.uniform(0.05, 4), r.uniform(0, 1), r.uniform(0, 0.9)
        p = T.follow_p(c, h, lib)
        assert T.follow_p(c * 1.5, h, lib) > p
        assert T.follow_p(c, min(1, h + 0.1), lib) >= p
        assert T.follow_p(c, h, lib + 0.05) < p
    assert T.follow_p(2.0, 0.5, 1.0) == 0
