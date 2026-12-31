"""Ants arriving at a room settle across its floor instead of resting at the doorway."""
from collections import Counter

from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import workers as WK

from test_brood_rooms import add_room, pupa, run
from test_opening import fast, opened_colony


def rest_stack(col):
    c = Counter((a.x, a.y) for a in col.workers if a.task == "rest")
    return max(c.values()) if c else 0


def test_ten_ants_spread_over_room(monkeypatch):
    fast(monkeypatch)
    for seed in range(1, 10):
        try:
            w, col = opened_colony(seed)
        except AssertionError:
            continue
        i = add_room(w, col, seed)
        if len(WK.room_floor(col, i)) >= 18:
            break
    else:
        raise AssertionError("no room with 18 floor cells")
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "idle")
    monkeypatch.setattr(WK, "pick_room", lambda a, col: setattr(a, "room", i))
    col.queen.next_lay = 1e9
    monkeypatch.setattr(C, "IDLE_S", (1e6, 1e6))     # once resting, stay
    col.hatch([pupa() for _ in range(max(0, 10 - len(col.workers)))])
    del col.workers[10:]
    ants = col.workers
    for a in ants:
        a.role, a.task, a.life_d, a.role_t = "idle", "", 1e9, 1e9
    run(col, 600)
    assert all(a.task == "rest" for a in ants)
    assert rest_stack(col) <= 2
    assert col.stats()["rest_stack"] <= 2


def test_blocked_target_rests_in_time(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    a = col.workers[0]
    a.task, a.room, a.timer = "settle", 0, C.SETTLE_MAX_S
    a.target = [a.x + 500, a.y]                      # unreachable
    t = 0.0
    while a.task == "settle" and t <= C.SETTLE_MAX_S + 1:
        WK._go_rest(a, 0.5, col)
        t += 0.5
    assert a.task == "rest"
    assert t <= C.SETTLE_MAX_S + 0.5


def big_hall(monkeypatch, shape_cells=60):
    """A colony with one finished room of at least shape_cells rest cells."""
    fast(monkeypatch)
    for seed in range(1, 20):
        try:
            w, col = opened_colony(seed)
        except AssertionError:
            continue
        i = add_room(w, col, seed)
        if len(WK.rest_cells(col, i)) >= shape_cells:
            return w, col, i
    raise AssertionError("no room that large")


def test_some_rest_on_the_back_wall(monkeypatch):
    w, col, i = big_hall(monkeypatch)
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "idle")
    monkeypatch.setattr(WK, "pick_room", lambda a, col: setattr(a, "room", i))
    col.queen.next_lay = 1e9
    monkeypatch.setattr(C, "IDLE_S", (1e6, 1e6))
    col.hatch([pupa() for _ in range(max(0, 14 - len(col.workers)))])
    for a in col.workers:
        a.role, a.task, a.life_d, a.role_t = "idle", "", 1e9, 1e9
    run(col, 600)
    assert any(a.normal == (0, 0) for a in col.workers if a.task == "rest")


def test_larger_room_gets_more_ants(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    cells = {0: [(0, 0)] * 80, 1: [(0, 0)] * 20}
    monkeypatch.setattr(WK, "rest_cells", lambda c, i: cells[i])
    monkeypatch.setattr(col, "finished", lambda: [1])
    monkeypatch.setattr(col, "pantry", lambda: 0)
    monkeypatch.setattr(col, "home", lambda: -1)
    a = col.workers[0]
    col.workers[:] = [a]
    got = Counter()
    for _ in range(1000):
        WK.pick_room(a, col)
        got[a.room] += 1
    assert got[0] > 3 * got[1]
