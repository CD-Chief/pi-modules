import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.ants import Ant
from modules.antfarm.colony import Colony

from test_opening import fast, opened_colony


def born(col, x, y, small=False, life=100.0):
    a = Ant("worker", x, y, 0, C.WORKER_SPEED, col.rng, col.world)
    a.role, a.role_t, a.small, a.life_d = "idle", 1e9, small, life
    col.workers.append(a)
    return a


def chamber_ceiling(w, col):
    """An open chamber cell with solid above and at least one open cell below."""
    for x, y in col.nest.chamber:
        if w.is_solid(x, y - 1) and w.is_open(x, y) and w.is_open(x, y + 1):
            return x, y
    raise AssertionError("no ceiling cell")


def test_old_worker_dies_and_body_falls(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    x, y = chamber_ceiling(w, col)
    a = born(col, x, y, life=1.0)
    a.age = 1.0 * C.LIFE_DAY_S
    n = col.deaths_age
    assert col.deaths()
    assert a not in col.workers
    assert col.deaths_age == n + 1
    body = col.items[-1]
    assert body["kind"] == "body" and body["x"] == x and body["y"] > y
    assert w.is_solid(x, body["y"] + 1) and w.is_open(x, body["y"])
    assert body["dumped"] is False and body["t"] == 0.0


def test_nanitic_life_is_half(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(2)
    big = small = 0
    lives_big, lives_small = [], []
    for _ in range(200):
        col.hatch([{"small": True}, {"small": False}])
    for a in col.workers:
        if a.role == "test":
            continue
        (lives_small if a.small else lives_big).append(a.life_d)
    big, small = len(lives_big), len(lives_small)
    assert big and small
    lo, hi = C.WORKER_LIFE_D
    assert all(lo <= v <= hi for v in lives_big)
    assert all(lo / 2 <= v <= hi / 2 for v in lives_small)


def test_test_workers_never_die(monkeypatch):
    fast(monkeypatch)
    w = W.World(3)
    col = Colony(w, random.Random(3), test_workers=5)
    for a in col.workers:
        a.age = 1e9
        a.hunger = 1.0
    assert not col.deaths()
    assert len(col.workers) == 5


def test_carried_spoil_becomes_grain(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    x = col.nest.keep[1] + 20
    a = born(col, x, w.surface[x] - 1, life=0.0)
    a.carrying = 1
    g = len(col.grains)
    col.deaths()
    assert len(col.grains) == g + 1
    assert col.grains[-1][2] == 1


def test_counts_by_cause(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    x, y = chamber_ceiling(w, col)
    da, dh = col.deaths_age, col.deaths_hunger
    born(col, x, y, life=0.0)
    h = born(col, x, y)
    h.hunger = 1.0
    born(col, x, y)
    col.deaths()
    assert col.deaths_age == da + 1 and col.deaths_hunger == dh + 1


def test_none_die_below_worker_hungry(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    x, y = chamber_ceiling(w, col)
    ants = [born(col, x, y) for _ in range(10)]
    for a in ants:
        a.hunger = C.WORKER_HUNGRY
    for _ in range(int(50 * C.LIFE_DAY_S)):
        assert not col.deaths(1.0)


@pytest.mark.parametrize("seed", range(1, 6))
def test_starving_workers_die_by_chance(monkeypatch, seed):
    """Hunger rising from 0 to 1 over STARVE_D days: none die before WORKER_HUNGRY, every
    one by hunger 1, and not all at once."""
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.rng = random.Random(seed)
    x, y = chamber_ceiling(w, col)
    for a in list(col.workers):
        a.life_d = 1e6
    ants = [born(col, x, y, life=1e6) for _ in range(10)]
    step = 1.0
    rise = step / (C.STARVE_D * C.LIFE_DAY_S)
    died = {}
    h = 0.0
    while len(died) < len(ants):
        h = min(1.0, h + rise)
        for a in ants:
            if a in col.workers:
                a.hunger = h
        col.deaths(step)
        for a in ants:
            if a not in col.workers and id(a) not in died:
                died[id(a)] = h
    assert all(C.WORKER_HUNGRY < v <= 1.0 for v in died.values())
    assert len(set(died.values())) > 1
    assert col.deaths_hunger >= len(ants)
