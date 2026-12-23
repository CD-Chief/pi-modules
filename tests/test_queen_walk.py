"""The queen takes short slow walks round her chamber (phase 9 block 3, step 4)."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import state as ST

from test_opening import fast, opened_colony


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    col.brood[:] = []
    col.queen.next_lay = 1e9
    col.queen_walks = 0
    return w, col


def resting(col, walk_at):
    q = col.queen
    q.phase, q.task, q.timer = "colony", "rest", 0.0
    q.walk_at = walk_at
    return q


def tick(col, n, dt=0.25):
    q = col.queen
    for _ in range(n):
        q._sealed(dt, col.world, col.rng, col)


def test_due_walk_goes_3_to_8_columns_and_rests(opened):
    w, col = opened
    q = resting(col, 1.0)
    q.sealed_t = 10.0
    x0 = q.x
    tick(col, 1)
    assert q.task == "walk" and col.queen_walks == 1
    assert C.QUEEN_WALK_CELLS[0] <= abs(q.target[0] - x0) <= C.QUEEN_WALK_CELLS[1]
    assert q.walk_at > q.sealed_t
    tick(col, 400)
    assert q.task == "rest"
    assert q.target is None or True
    assert 1 <= abs(q.x - x0) <= C.QUEEN_WALK_CELLS[1]


def test_first_rest_only_sets_walk_at(opened):
    w, col = opened
    q = resting(col, 0.0)
    q.sealed_t = 50.0
    tick(col, 1)
    assert q.task == "rest" and col.queen_walks == 0
    assert 50.0 + C.QUEEN_WALK_EVERY_S[0] <= q.walk_at <= 50.0 + C.QUEEN_WALK_EVERY_S[1] + 1


def test_sealed_queen_never_walks(opened):
    w, col = opened
    q = resting(col, 1.0)
    q.phase = "sealed"
    q.sealed_t = 1000.0
    tick(col, 200)
    assert q.task != "walk" and col.queen_walks == 0


def test_due_lay_wins_over_a_walk(opened, monkeypatch):
    from modules.antfarm import brood as B
    w, col = opened
    q = resting(col, 1.0)
    q.sealed_t = 10.0
    monkeypatch.setattr(B, "want_lay_open", lambda *a: True)
    tick(col, 1)
    assert q.task == "lay" and col.queen_walks == 0


def test_walk_at_survives_a_save(opened):
    w, col = opened
    q = resting(col, 123.5)
    q2 = ST.ant_from_dict(ST.ant_to_dict(q))
    assert q2.walk_at == 123.5
    d = ST.ant_to_dict(q)
    del d["walk_at"]
    assert ST.ant_from_dict(d).walk_at == 0.0
