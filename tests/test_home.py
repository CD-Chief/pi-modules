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


from modules.antfarm import config as C


def deep_hall(col, i, rows=20):
    r = col.nest.rooms[i - 1]
    r["shape"] = "hall"
    r["far_y"] = max(y for _, y in col.nest.floor) + rows
    return r


def run(col, secs, dt=0.5):
    t = 0.0
    while t < secs:
        col.update(dt)
        t += dt


def test_home_check_sets_home_to(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    monkeypatch.setattr(C, "HOME_MOVE_N", 1)
    deep_hall(col, idx[0])
    col.home_acc = C.ROOM_CHECK_S
    col.home_check(0.1)
    assert col.nest.home_to == idx[0]


def test_home_check_needs_depth_and_workers(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    monkeypatch.setattr(C, "HOME_MOVE_N", 1)
    deep_hall(col, idx[0], rows=C.HOME_DEEPER - 5)
    col.home_acc = C.ROOM_CHECK_S
    col.home_check(0.1)
    assert col.nest.home_to is None
    deep_hall(col, idx[0])
    monkeypatch.setattr(C, "HOME_MOVE_N", 10 ** 6)
    col.home_acc = C.ROOM_CHECK_S
    col.home_check(0.1)
    assert col.nest.home_to is None
    monkeypatch.setattr(C, "HOME_MOVE_N", 1)
    col.nest.rooms[idx[0] - 1]["shape"] = "gallery"
    col.home_acc = C.ROOM_CHECK_S
    col.home_check(0.1)
    assert col.nest.home_to is None


def test_queen_moves_and_brood_follows(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    monkeypatch.setattr(C, "HOME_MOVE_N", 1)
    deep_hall(col, idx[0])
    col.queen.next_lay = 1e9
    for k in range(3):
        col.brood.append({"stage": "egg", "age": float(k), "fed": 0.0, "pile": 0,
                          "small": False, "hunger": 0.0, "neglect": 0.0})
    col.brood.append({"stage": "larva", "age": 4.0, "fed": 1.0, "pile": 0, "small": False,
                      "hunger": 0.0, "neglect": 0.0})
    col.home_acc = C.ROOM_CHECK_S
    run(col, 400)
    assert col.nest.home == idx[0] and col.nest.home_to is None
    assert col.home_moves == 1
    assert all(B.pile_of(b, col.nest) == idx[0] for b in col.brood
               if b["stage"] in ("egg", "larva"))
    assert col.brood_carried >= 1
    assert B.new_egg(False, col.home())["pile"] == idx[0]


def test_unreachable_move_times_out(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    monkeypatch.setattr(C, "HOME_MOVE_N", 1)
    monkeypatch.setattr(C, "HOME_MOVE_MAX_S", 0.2)
    deep_hall(col, idx[0])
    col.queen.next_lay = 1e9
    col.nest.home_to = idx[0]
    run(col, 20)
    assert col.nest.home_to is None and col.nest.home == 0
    assert col.home_wait > 0
