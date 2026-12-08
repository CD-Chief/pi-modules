import random

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.roles import refuse_inside

from test_opening import UPKEEP_D, fast, opened_colony


def test_queen_dies_at_her_life(monkeypatch):
    fast(monkeypatch)
    w = W.World(5)
    col = Colony(w, random.Random(5 ^ 0x5A17))
    q = col.queen
    assert C.QUEEN_LIFE_D[0] <= q.life_d <= C.QUEEN_LIFE_D[1]
    q.life_d = 10.0
    while q.phase != "dead":
        col.update(0.5)
        if q.phase != "dead":
            assert q.age < 10.0 * C.LIFE_DAY_S
    assert q.cause == "age"
    assert abs(q.age - 10.0 * C.LIFE_DAY_S) <= 0.5
    bodies = [it for it in col.items if it.get("queen")]
    assert len(bodies) == 1 and bodies[0]["kind"] == "body"


def test_upkeep_takes_from_the_reserve(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    q = col.queen
    q.next_lay = 1e9
    col.food = 0.0
    col.workers = []
    col.brood = []
    q.reserve = 0.8
    days = 5.0
    for _ in range(int(days * C.LIFE_DAY_S / 0.5)):
        col.update(0.5)
    base_days = days * C.LIFE_DAY_S / C.LIFE_DAY_BASE   # upkeep counts base days
    assert abs(q.reserve - (0.8 - C.QUEEN_UPKEEP_D * base_days)) < 1e-6


@pytest.mark.parametrize("seed", range(1, 21))
def test_empty_reserve_starves(monkeypatch, seed):
    fast(monkeypatch)
    w = W.World(1)
    col = Colony(w, random.Random(seed))
    q = col.queen
    q.phase, q.reserve, q.life_d = "digging", 0.0, 1e6
    t = 0.0
    while q.phase != "dead":
        col.queen_check(0.5)
        t += 0.5
        assert t <= 60 * C.LIFE_DAY_S
    assert q.cause == "starved"
    assert any(it.get("queen") for it in col.items)


def test_fed_queen_never_starves(monkeypatch):
    fast(monkeypatch)
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    w, col = opened_colony(2)
    # The real upkeep per 20 s day (upkeep counts base days).
    monkeypatch.setattr(C, "QUEEN_UPKEEP_D", UPKEEP_D * C.LIFE_DAY_BASE / C.LIFE_DAY_S)
    q = col.queen
    q.life_d = 1e6
    q.next_lay = 1e9                # no growth, so the run stays short
    for a in col.workers:
        a.life_d = 1e6
    for _ in range(int(200 * C.LIFE_DAY_S / 0.5)):
        col.food = C.FOOD_MAX
        for a in col.workers:
            a.hunger = 0.0
        col.update(0.5)
        assert q.phase != "dead"
    assert q.reserve > C.QUEEN_LOW


def test_workers_all_die_colony_ends(monkeypatch):
    """Workers all die, the queen's reserve left as it is: the colony ends by itself."""
    fast(monkeypatch)
    w, col = opened_colony(1)
    # The real upkeep per 20 s day (upkeep counts base days).
    monkeypatch.setattr(C, "QUEEN_UPKEEP_D", UPKEEP_D * C.LIFE_DAY_BASE / C.LIFE_DAY_S)
    q = col.queen
    for a in list(col.workers):
        col.kill(a, "age")
    limit = 200 * C.LIFE_DAY_S
    t = 0.0
    while not col.ended():
        col.update(0.5)
        t += 0.5
        assert t <= limit
    assert q.cause in ("starved", "age")


def test_after_death(monkeypatch):
    fast(monkeypatch)
    monkeypatch.setattr(C, "OPEN_AGE_D", 1.0)
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    w, col = opened_colony(2)
    q = col.queen
    col.brood = [B.new_egg(False) for _ in range(3)]
    col.kill_queen("age")
    # The body is never fetched.
    assert not any(it.get("queen") for it in refuse_inside(col))
    laid, born = q.laid, col.born
    for a in col.workers:          # keep nurses on hand (three larvae barely call them)
        a.role, a.role_t, a.task = "nurse", 1e9, ""
    for _ in range(int(70 * C.LIFE_DAY_S / 0.5)):
        col.food = max(col.food, 0.3)
        for a in col.workers:
            a.hunger = 0.0
        col.update(0.5)
        assert q.laid == laid
    assert col.born >= born + 3
    assert sum(1 for it in col.items if it.get("queen")) == 1


def test_ended(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.kill_queen("age")
    assert not col.ended()           # workers left
    workers = list(col.workers)
    for a in workers:
        col.kill(a, "age")
    col.brood = [B.new_egg()]
    assert not col.ended()           # an egg is alive until it rots
    col.brood[0]["stage"] = "pupa"
    assert not col.ended()           # a pupa still ecloses
    col.brood = []
    a = workers[0]
    a.held = {"stage": "pupa", "age": 0.0, "fed": 0.0, "pile": 0, "small": False}
    col.workers.append(a)
    assert not col.ended()           # a pupa on its way
    a.held = None
    col.workers.remove(a)
    assert col.ended()


def test_summary_matches_counters(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(3)
    q = col.queen
    peak = len(col.workers)
    for _ in range(2000):
        col.update(0.5)
        peak = max(peak, len(col.workers))
    col.kill_queen("age")
    s = col.summary()
    assert s["colony"] == 1 and s["seed"] == w.seed and s["queen_cause"] == "age"
    assert s["born"] == col.born and s["laid"] == q.laid and s["finds"] == col.finds
    assert s["deaths_age"] == col.deaths_age and s["deaths_hunger"] == col.deaths_hunger
    assert s["rooms"] == len(col.finished()) and s["peak"] == col.peak == peak
    assert s["start_t"] == 0.0 and abs(s["end_t"] - col.t) < 1e-6
    assert s["queen_life_y"] == round(q.age / C.LIFE_DAY_S / 365, 2)
    assert s["screen_days"] == round(col.t / 86400, 1)
