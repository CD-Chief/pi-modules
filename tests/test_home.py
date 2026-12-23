from modules.antfarm import brood as B
from modules.antfarm import workers as WK

from test_brood_rooms import pupa, nursing


def halls(col):
    """Make every room a hall so none counts as the warm room."""
    for r in col.nest.rooms:
        r["shape"] = "hall"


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
    halls(col)
    assert col.pupa_target() == idx[0]
    col.nest.home = idx[0]
    assert col.pupa_target() is None


def test_take_pupa_from_home(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3, rooms=2)
    halls(col)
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


def mkbrood(stage, age, pile=0):
    return {"stage": stage, "age": age, "fed": 1.0, "pile": pile, "small": False,
            "hunger": 0.0, "neglect": 0.0}


def gallery(monkeypatch, col, i):
    monkeypatch.setattr(C, "WARM_ROWS", 10 ** 6)
    r = col.nest.rooms[i - 1]
    r["shape"] = "gallery"
    r.setdefault("seed", (r["cells"][0][0], r["cells"][0][1]))


def on(col, i):
    return [b for b in col.brood if B.pile_of(b, col.nest) == i]


def test_warm_room_rules(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    halls(col)
    assert col.warm_room() is None
    gallery(monkeypatch, col, idx[0])
    assert col.warm_room() == idx[0]
    col.nest.home = idx[0]
    assert col.warm_room() is None
    col.nest.home = 0
    monkeypatch.setattr(C, "WARM_ROWS", -10 ** 6)
    assert col.warm_room() is None
    del col.nest.rooms[idx[0] - 1]["shape"]
    monkeypatch.setattr(C, "WARM_ROWS", 10 ** 6)
    assert col.warm_room() is None


def test_warm_brings_brood_up_and_down(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3, rooms=2)
    monkeypatch.setattr(C, "WARM_CAP", 4)
    col.nest.rooms[idx[1] - 1]["shape"] = "hall"
    monkeypatch.setattr(C, "LIFE_DAY_S", 1e7)       # the brood does not develop
    gallery(monkeypatch, col, idx[0])
    wr = idx[0]
    for k in range(4):
        col.brood.append(mkbrood("pupa", 1.0 + k))
        col.brood.append(mkbrood("larva", 1.0 + k))
    col.brood.append(mkbrood("egg", 1.0))
    col.warm = True
    for _ in range(40):
        run(col, 20)
        assert len(on(col, wr)) <= 4
    up = on(col, wr)
    assert len(up) == 4 and col.stats()["brood_up"] == 4
    assert all(b["stage"] != "egg" for b in up)
    col.warm = False
    run(col, 600)
    assert on(col, wr) == []
    assert any(b["stage"] == "egg" for b in on(col, 0))


def test_no_warm_room_no_moves(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    halls(col)
    monkeypatch.setattr(C, "LIFE_DAY_S", 1e7)
    col.brood.append(mkbrood("larva", 2.0))
    col.warm = True
    run(col, 100)
    assert col.brood_carried == 0


def test_nurse_feeds_at_larva_pile(monkeypatch):
    w, col, idx = nursing(monkeypatch, 3)
    b = mkbrood("larva", 2.0, idx[0])
    b["fed"] = 0.2
    col.brood = [b]                 # the fixture's own larvae would come first in the order
    a = col.workers[0]
    a.crop = C.NURSE_CROP
    assert WK.feed_pile(a, col) == idx[0]
    a.crop = 0.0
    assert WK.feed_pile(a, col) == 0


def test_mid_move_roundtrips_and_finishes(monkeypatch):
    import json
    from modules.antfarm import state
    w, col, idx = nursing(monkeypatch, 3)
    monkeypatch.setattr(C, "LIFE_DAY_S", 1e7)
    col.queen.next_lay = 1e9
    deep_hall(col, idx[0])
    col.nest.home_to = idx[0]
    col.warm = True
    col.home_moves, col.brood_carried = 2, 5
    lv = mkbrood("larva", 3.0)
    lv["up"] = True
    a = col.workers[0]
    a.held, a.carrying, a.target, a.task = lv, "brood", (idx[0], -1), "move"
    snap = json.loads(json.dumps(state.snapshot(w, col, 1.0)))
    w2, c2, _ = state.restore(snap)
    assert c2.nest.home_to == idx[0] and c2.nest.home == 0
    assert c2.warm and (c2.home_moves, c2.brood_carried) == (2, 5)
    assert c2.workers[0].held == lv and c2.workers[0].carrying == "brood"
    assert state.snapshot(w2, c2, 1.0) == snap
    run(c2, 400)
    assert c2.nest.home == idx[0] and c2.nest.home_to is None
    assert any(b["stage"] == "larva" and B.pile_of(b, c2.nest) == idx[0] for b in c2.brood)


def test_old_save_without_home_keys(monkeypatch):
    import json
    from modules.antfarm import state
    w, col, idx = nursing(monkeypatch, 3)
    snap = json.loads(json.dumps(state.snapshot(w, col, 1.0)))
    c = snap["colony"]
    for k in ("warm", "home_moves", "brood_carried"):
        del c[k]
    del c["nest"]["home"], c["nest"]["home_to"]
    w2, c2, _ = state.restore(snap)
    assert c2.nest.home == 0 and c2.nest.home_to is None
    assert not c2.warm and c2.home_moves == 0 and c2.brood_carried == 0
    run(c2, 5)
