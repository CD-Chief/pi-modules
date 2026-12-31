"""The extra queens lay (phase 15 block 4)."""
import json
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import flight as FL
from modules.antfarm import queens as QN
from modules.antfarm import state
from test_queens import fly, live, make, settled


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def ready(n=1, food=50.0):
    """n extra queens due to lay, food and brood room to spare."""
    col = make(workers=40)
    queens = settled(col, n)
    for a in col.workers:
        a.role = "nurse"
    col.food, col.hold, col.food_in_d = food, False, 1e3
    col.queen.next_lay = 1e9
    for q in queens:
        q.next_lay = 0.0
    return col, queens


def test_she_lays_in_her_room():
    col, (q,) = ready()
    col.events.clear()
    assert live(col, 600, until=lambda: q.laid)
    egg, = col.brood
    assert egg["pile"] == q.room and q.room != col.home()
    assert col.queen.laid == 0 and col.laid() == 1
    ev = next(e for e in col.events.items if e["kind"] == "lay")
    assert ev["ant"] is q


@pytest.mark.parametrize("why", ["hold", "brood", "food"])
def test_she_does_not_lay(why):
    col, (q,) = ready(food=0.0 if why == "food" else 50.0)
    if why == "hold":
        col.hold = True
    if why == "brood":
        for a in col.workers:
            a.role = "idle"
        col.brood = [{"stage": "egg", "age": 0.0, "pile": 0}] * 40
    n = len(col.brood)
    live(col, 300)
    assert q.laid == 0 and len(col.brood) == n


def gap(col, q):
    rng = random.Random(5)
    q.task, q.timer, q.laid = "lay", 0.05, 0
    q.next_lay = 0.0
    q._sealed(0.1, col.world, rng, col)
    return q.next_lay - q.sealed_t / C.LIFE_DAY_S


def test_three_layers_wait_three_times_as_long():
    col, (q, p) = ready(2)
    three = gap(col, q)
    assert QN.layers(col) == 3
    col.extra_queens.remove(p)
    col.extra_queens.remove(q)
    one = gap(col, q)
    assert QN.layers(col) == 1 and three == pytest.approx(3 * one)


def test_laid_stays_when_she_dies():
    col, (q,) = ready()
    q.laid, col.queen.laid = 7, 3
    q.life_d = 0.0
    live(col, 5, until=lambda: not col.extra_queens)
    assert col.laid_gone == 7 and col.laid() == 10 and col.stats()["laid"] == 10
    assert col.summary()["laid"] == 10


def test_saved_loaded_and_an_old_save():
    col, _ = ready()
    col.laid_gone = 5
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    assert state.colony_from_dict(d, col.world).laid_gone == 5
    del d["laid_gone"]
    assert state.colony_from_dict(d, col.world).laid_gone == 0


def test_a_new_queen_rests_first_and_two_joins_count_once():
    col = make()
    a, b = fly(col, 2)
    for _ in range(1200):
        FL.step(col, 0.1)
        assert len(col.extra_queens) + len(QN.coming(col)) <= 2
        if col.flight is None:
            break
    assert len(col.extra_queens) == 2 and QN.coming(col) == []
    assert all(q.next_lay == C.LAY_START_D for q in col.extra_queens)


def test_a_joined_flyer_is_not_counted_while_still_in_the_list():
    col = make()
    fly(col, 1)
    for _ in range(1200):
        FL.step(col, 0.1)
        if QN.coming(col):
            break
    f, = QN.coming(col)
    QN.join(col, f)
    assert f in col.flyers and QN.coming(col) == [] and len(col.extra_queens) == 1
