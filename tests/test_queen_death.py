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


def test_alone_resets_with_reserve(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    q = col.queen
    for a in list(col.workers):
        col.kill(a, "age")
    q.reserve = 0.5
    q.next_lay = 1e9
    for _ in range(int(C.QUEEN_ALONE_D * C.LIFE_DAY_S / 0.5) + 10):
        col.update(0.5)
    assert q.phase == "colony" and q.alone_t == 0.0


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
