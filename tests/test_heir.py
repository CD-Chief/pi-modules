"""An extra queen takes over (phase 15 block 4)."""
import json

import pytest

from modules.antfarm import config as C
from modules.antfarm import queens as QN
from modules.antfarm import state
from modules.antfarm import winged as WG
from modules.antfarm import workers as WK
from test_queens import arrive, make, nurses, settled


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


DAY = C.HEIR_AFTER_D * C.LIFE_DAY_S


def wait(col, seconds, dt=1.0):
    for _ in range(int(seconds / dt)):
        QN.step(col, dt)


def dead(n=2):
    col = make(workers=40)
    queens = settled(col, n)
    col.nest.opened = True
    col.queen.laid = 9
    col.kill_queen("age")
    return col, queens


def test_nothing_for_a_day_then_the_first_takes_over():
    col, (q, p) = dead()
    old = col.queen
    wait(col, DAY - 5)
    assert col.queen is old and col.heirs == 0
    total = col.laid()
    col.events.clear()
    wait(col, 10)
    assert col.queen is q and col.extra_queens == [p] and col.heirs == 1
    assert col.home() == q.room and col.queen_pile(q) == q.room
    assert col.laid() == total == 9
    assert any(e["kind"] == "heir" for e in col.events.items) is ("heir" in C.CAM_EVENTS)
    body, = [it for it in col.items if it.get("queen")]
    assert body["extra"]
    col.refuse_step(C.DECAY_D["body"] * C.LIFE_DAY_S)
    col.refuse_step(C.BROOD_STEP_S)
    assert body not in col.items


def test_she_lays_at_the_new_home_and_may_raise_winged(monkeypatch):
    col, (q, p) = dead()
    wait(col, DAY + 5)
    for a in col.workers:
        a.role = "nurse"
    col.food, col.food_in_d, col.hold, q.next_lay = 100.0, 1e3, False, 0.0
    for _ in range(6000):
        col.queen.update(0.1, col.world, col.rng, col)   # she is col.queen now
        if q.laid:
            break
    assert q.laid and col.brood[0]["pile"] == q.room
    col.t = 10 * C.LIFE_DAY_S
    monkeypatch.setattr(C, "WINGED_ON", True)
    monkeypatch.setattr(WG.SE, "at", lambda t: ("spring", 5.0, 2))
    monkeypatch.setattr(C, "WINGED_MIN_WORKERS", 0)
    monkeypatch.setattr(C, "WINGED_FOOD", 0.0)
    assert WG.may_raise(col)


def test_a_queen_still_on_her_way_waits_and_a_late_one_takes_over():
    col = make()
    col.kill_queen("age")
    wait(col, 2 * DAY)
    q, = arrive(col)
    assert q.phase == "enter" and col.queen.phase == "dead"
    for _ in range(3000):
        QN.step(col, 0.1)
        if col.heirs:
            break
    assert col.queen is q and q.phase == "colony"


def test_a_move_under_way_is_forgotten_and_a_nurse_finds_her():
    col, (q, p) = dead()
    col.nest.home_to = p.room
    a, = nurses(col)
    a.whom = q.room
    wait(col, DAY + 5)
    assert col.nest.home_to is None and a.whom == 0 and WK.queen_of(col, a.whom) is q


def test_ended_only_with_the_last_queen():
    col = make(workers=0)
    q, = arrive(col)
    col.kill_queen("age")
    assert not col.ended()
    col.extra_queens.clear()
    assert col.ended()
    col.flyers = [type("F", (), {"state": "down", "room": 1})()]
    assert not col.ended()
    col.flyers = []
    assert col.ended()


@pytest.mark.parametrize("after", [False, True])
def test_round_trip(after):
    col, _ = dead()
    wait(col, DAY + 5 if after else DAY / 2)
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    new = state.colony_from_dict(d, col.world)
    again = state.colony_to_dict(new)
    for k in ("queen", "extra_queens", "heirs", "laid_gone", "items"):
        assert again[k] == d[k]
    wait(new, DAY)
    assert new.heirs == 1 and new.summary()["heirs"] == 1 and new.stats()["heirs"] == 1
