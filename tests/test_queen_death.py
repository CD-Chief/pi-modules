import random

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.roles import refuse_inside

from test_opening import fast, opened_colony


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


def test_alone_rule(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    q = col.queen
    for a in list(col.workers):
        col.kill(a, "age")
    col.brood = []
    q.reserve = C.FEED_MIN_RESERVE
    q.next_lay = 1e9
    limit = C.QUEEN_ALONE_D * C.LIFE_DAY_S
    t = 0.0
    while q.phase != "dead":
        col.update(0.5)
        t += 0.5
        assert t <= limit + 1.0
    assert q.cause == "alone" and t >= limit - 0.5


def test_workers_all_die_colony_ends(monkeypatch):
    """Workers all die, the queen's reserve left as it is: the colony still ends."""
    fast(monkeypatch)
    w, col = opened_colony(1)
    q = col.queen
    q.reserve = 0.9
    for a in list(col.workers):
        col.kill(a, "age")
    stages = C.EGG_D + C.LARVA_D + C.PUPA_D
    limit = (C.QUEEN_ALONE_D + stages + 1.0) * C.LIFE_DAY_S
    t = 0.0
    while not col.ended():
        col.update(0.5)
        t += 0.5
        assert t <= limit
    assert q.cause == "alone"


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
    assert col.ended()               # an egg nobody can raise does not count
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
