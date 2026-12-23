from modules.antfarm import brood as B
from modules.antfarm import workers as WK

from test_brood_rooms import pupa, nursing


def test_home_default_and_egg(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    assert col.home() == 0
    assert B.new_egg(True, col.home())["pile"] == 0
    col.nest.home = idx[0]
    assert col.home() == idx[0]
    assert B.new_egg(True, col.home())["pile"] == idx[0]


def test_home_unfinished_falls_back(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    col.nest.home = idx[0]
    col.nest.rooms[idx[0] - 1]["done"] = False
    assert col.home() == 0
    col.nest.home = 9
    assert col.home() == 0


def test_pupa_target_skips_home(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    assert col.pupa_target() == idx[0]
    col.nest.home = idx[0]
    assert col.pupa_target() is None


def test_take_pupa_from_home(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3, rooms=2)
    col.nest.home = idx[0]
    col.brood.append(pupa(5.0, pile=idx[0]))
    col.brood.append(pupa(9.0, pile=0))
    a = col.workers[0]
    assert WK._take_pupa(a, col)
    assert a.held["age"] == 5.0
    assert a.target[0] == idx[1]


def test_pile_field_default_is_home(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    col.nest.home = idx[0]
    assert col.pile_anchor() == col.pile_anchor(idx[0])
    assert col.pile_stand() == col.pile_stand(idx[0])
    assert col.room_floor() == col.nest.rooms[idx[0] - 1]["floor"]
