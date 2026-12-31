"""Brood split between the queens' rooms (phase 15 block 4)."""
import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import queens as QN
from modules.antfarm import workers as WK
from test_queens import make, nurses, settled


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def item(stage, pile, age=0.0):
    return {"stage": stage, "age": age, "fed": 1.0, "pile": pile, "small": False,
            "hunger": 0.0, "neglect": 0.0}


def two():
    col = make()
    q, p = settled(col, 2)
    a, = nurses(col)
    col.warm = False
    return col, q, p, a


def test_piles():
    col, q, p, _ = two()
    assert QN.piles(col) == [0, q.room, p.room]
    p.phase = "enter"
    assert QN.piles(col) == [0, q.room]


def test_an_egg_in_her_room_stays_an_abandoned_one_goes_to_the_emptiest():
    col, q, p, a = two()
    col.brood = [item("egg", q.room)]
    assert not WK._take_brood(a, col)
    other = next(i for i in col.finished() if i not in QN.piles(col))
    col.brood = [item("egg", other, 5.0), item("egg", 0), item("egg", p.room)]
    assert WK._take_brood(a, col)
    assert a.target == (q.room, -1)


def test_a_larva_comes_down_from_the_warm_room(monkeypatch):
    col, q, p, a = two()
    wr = next(i for i in col.finished() if i not in QN.piles(col))
    monkeypatch.setattr(type(col), "warm_room", lambda self: wr)
    col.brood = [item("larva", wr), item("larva", 0)]
    assert WK._take_brood(a, col)
    assert a.target == (q.room, -1)


def test_pupae_leave_her_room_and_not_for_another_queens_room():
    col, q, p, a = two()
    col.brood = [item("pupa", q.room)]
    free = col.pupa_target()
    assert free not in QN.piles(col)
    assert WK._take_pupa(a, col) and a.target == (free, -1)
    col, q, p, a = two()
    col.nest.rooms = col.nest.rooms[:max(q.room, p.room)]
    for i, r in enumerate(col.nest.rooms):
        r["done"] = i + 1 in (q.room, p.room)
    col.brood = [item("pupa", q.room), item("pupa", p.room)]
    assert col.pupa_target() in (q.room, p.room) and not WK._take_pupa(a, col)
    col.brood.append(item("pupa", 0))
    assert WK._take_pupa(a, col) and a.held["pile"] == 0


def test_nurses_go_to_different_piles():
    col, q, p, a = two()
    seen = []
    for share in (0.0, 0.5, 0.99, 1.0):
        a.liberty = share * C.PHER_LIBERTY_MAX
        a.crop = 0.0
        seen.append(WK.feed_pile(a, col))
    assert seen == [0, q.room, p.room, p.room]
    col.brood = [item("larva", q.room)]
    col.brood[0]["fed"] = 0.0
    a.crop, a.liberty = 1.0, 0.0
    assert WK.feed_pile(a, col) == B.pile_of(col.brood[0], col.nest)


def test_without_extra_queens_as_before():
    col = make()
    a, = nurses(col)
    assert QN.piles(col) == [col.home()] and WK.feed_pile(a, col) == col.home()
    col.brood = [item("egg", 2), item("pupa", 0)]
    col.warm = False
    assert WK._take_brood(a, col) and a.target == (col.home(), -1)
    target = col.pupa_target()
    assert target != col.home() and WK._take_pupa(a, col) and a.target == (target, -1)
