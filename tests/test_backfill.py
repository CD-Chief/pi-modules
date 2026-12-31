import pytest

from modules.antfarm import config as C
from modules.antfarm import state as ST
from modules.antfarm import world as W
from tests.test_spurs import spur_colony


def done_spur(monkeypatch, seed=1):
    """A colony with one finished spur (cells open) and nothing else going on."""
    w, col = spur_colony(monkeypatch, seed)
    n = col.nest
    col.room_acc = C.ROOM_CHECK_S
    for _ in range(20):
        col.room_check(C.ROOM_CHECK_S)
        if n.spurs:
            break
    assert n.spurs
    sp = n.spurs[0]
    for c in sp["cells"]:
        w.set_cell(c[0], c[1], W.TUNNEL)
    sp["done"] = True
    n.work = []
    return w, col, sp


def check(col):
    col.room_acc = C.ROOM_CHECK_S
    col.room_check(C.ROOM_CHECK_S)


def test_used_follows_an_ant_on_a_spur_cell(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    col.t = 1000.0
    a = col.workers[0]
    a.x, a.y = sp["cells"][3]
    check(col)
    assert sp["used"] == 1000.0
    col.t = 1500.0
    a.x, a.y = 0, 0
    check(col)
    assert sp["used"] == 1000.0


def test_none_used_is_set_at_first_check(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    sp.pop("used", None)
    col.t = 777.0
    check(col)
    assert sp["used"] == 777.0 and not sp.get("fill")


def test_no_draw_while_young(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    monkeypatch.setattr(C, "BACKFILL_P", 1.0)
    for a in col.workers:
        a.x, a.y = 0, 0
    sp["used"] = col.t = 5000.0
    calls = []
    orig = col.rng.random
    monkeypatch.setattr(col.rng, "random", lambda: calls.append(1) or orig())
    col.t += C.BACKFILL_IDLE_S - 10
    col.fill_check()
    assert not calls and not sp.get("fill")


def test_oldest_idle_fills_one_at_a_time(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    monkeypatch.setattr(C, "BACKFILL_P", 1.0)
    for a in col.workers:
        a.x, a.y = 0, 0
    sp2 = dict(sp, cells=[(3, 3)], used=10.0, fill=False)
    col.nest.spurs.append(sp2)
    sp["used"] = 50.0
    col.items = []
    col.t = 50.0 + C.BACKFILL_IDLE_S + 100
    col.fill_check()
    assert sp2["fill"] and not sp.get("fill")
    col.fill_check()
    assert not sp.get("fill")


def test_nothing_during_shelter(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    monkeypatch.setattr(C, "BACKFILL_P", 1.0)
    for a in col.workers:
        a.x, a.y = 0, 0
    sp["used"] = 0.0
    col.t = C.BACKFILL_IDLE_S + 10
    col.shelter = True
    col.fill_check()
    assert not sp.get("fill")
    col.shelter = False
    col.fill_check()
    assert sp["fill"]


def test_round_trip(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    sp["used"], sp["fill"] = 12.5, True
    col.backfills, col.fill_wait = 2, 7.5
    snap = ST.snapshot(w, col, 1.0)
    w2, c2, _ = ST.restore(snap)
    assert c2.nest.spurs[0]["used"] == 12.5 and c2.nest.spurs[0]["fill"] is True
    assert c2.backfills == 2 and c2.fill_wait == 7.5
    d = ST.nest_to_dict(col.nest)
    for s in d["spurs"]:
        s.pop("used"), s.pop("fill")
    n3 = ST.nest_from_dict(d)
    assert n3.spurs[0].get("used") is None and not n3.spurs[0].get("fill")


def test_fill_wait_counts_down(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    col.fill_wait = 1.0
    col.update(0.5)
    assert col.fill_wait == pytest.approx(0.5)
    col.update(5.0)
    assert col.fill_wait == 0.0


# Step 2: the next cell and its shade

def open_all(w, sp):
    for c in sp["cells"]:
        w.set_cell(c[0], c[1], W.TUNNEL)


def start_fill(w, col, sp):
    open_all(w, sp)
    sp["fill"] = True
    col.fill_wait = 0.0
    col.shelter = col.rain_plug = False
    for a in [col.queen] + col.workers:
        a.x, a.y = 1, 1
    col.items = []


def test_target_is_tip_first_upper_before_floor(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    start_fill(w, col, sp)
    cells = [tuple(c) for c in sp["cells"]]
    order = []
    while True:
        t = col.fill_target()
        if t is None:
            break
        order.append(t)
        w.set_cell(t[0], t[1], W.SPOIL, 1)
    assert order == cells[::-1]
    assert order[0][1] < order[1][1] or order[0][0] != order[1][0]   # upper before floor
    assert order[0] == cells[-1]


def test_ant_on_or_past_target(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    start_fill(w, col, sp)
    cells = [tuple(c) for c in sp["cells"]]
    a = col.workers[0]
    a.x, a.y = cells[-1]
    assert col.fill_target() is None
    a.x, a.y = cells[-3]
    assert col.fill_target() == cells[-1]      # tip-ward of the ant: safe
    a.x, a.y = cells[0]
    assert col.fill_target() == cells[-1]
    a.x, a.y = 1, 1
    assert col.fill_target() == cells[-1]


def test_item_skips_cell(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    start_fill(w, col, sp)
    cells = [tuple(c) for c in sp["cells"]]
    col.items = [{"kind": "crumb", "x": cells[-1][0], "y": cells[-1][1]}]
    assert col.fill_target() == cells[-2]


def test_protected_cell_never_returned(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    start_fill(w, col, sp)
    cells = [tuple(c) for c in sp["cells"]]
    col.nest.rooms[0]["cells"] = list(col.nest.rooms[0]["cells"]) + [cells[-1], cells[-2]]
    assert col.fill_target() == cells[-3]


def test_solid_spur_is_removed(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    start_fill(w, col, sp)
    for c in sp["cells"]:
        w.set_cell(c[0], c[1], W.SPOIL, 1)
    assert col.fill_target() is None
    assert sp not in col.nest.spurs and col.backfills == 1


def test_fill_wait_blocks(monkeypatch):
    w, col, sp = done_spur(monkeypatch)
    start_fill(w, col, sp)
    col.fill_wait = 5.0
    assert col.fill_target() is None and sp in col.nest.spurs


def test_fill_shade():
    w = W.World(3)
    x = 100
    y = w.surface[x] + 12
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            w.set_cell(x + dx, y + dy, W.TOPSOIL)
    assert w.fill_shade(x, y) == 0
    for dx in (-1, 0, 1):
        w.set_cell(x + dx, y + 1, W.DIRT)
        w.set_cell(x + dx, y, W.DIRT)
    assert w.fill_shade(x, y) == 1
    for dx in (-1, 0, 1):
        w.set_cell(x + dx, y + 1, W.CLAY)
        w.set_cell(x + dx, y - 1, W.CLAY)
    assert w.fill_shade(x, y) == 2
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            w.set_cell(x + dx, y + dy, W.TUNNEL)
    assert w.fill_shade(x, y) == 1


# Step 3: diggers pack the spur

def reach_set(w, col):
    n = col.nest
    from collections import deque
    sx, sy = n.x0, w.surface[n.x0] - 1
    seen, q = {(sx, sy)}, deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (x + dx, y + dy)
            if c not in seen and w.in_bounds(*c) and w.is_open(*c):
                seen.add(c)
                q.append(c)
    return seen


def pack_run(monkeypatch, p, seconds=3000.0):
    from modules.antfarm import roles as R
    w, col, sp = done_spur(monkeypatch)
    col.nest.work = []
    monkeypatch.setattr(col, "spur_due", lambda: False)
    monkeypatch.setattr(C, "BACKFILL_P", p)
    monkeypatch.setattr(C, "BACKFILL_GAP_S", 1.0)
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    sp["used"] = -C.BACKFILL_IDLE_S
    col.t = 0.0
    before = reach_set(w, col)
    cells = {tuple(c) for c in sp["cells"]}
    t = 0.0
    while t < seconds and sp in col.nest.spurs:
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
    return w, col, sp, cells, before


def test_diggers_fill_the_spur(monkeypatch):
    w, col, sp, cells, before = pack_run(monkeypatch, 1.0)
    assert sp not in col.nest.spurs and col.backfills == 1
    assert all(w.material(*c) == W.SPOIL for c in cells)
    after = reach_set(w, col)
    assert before - cells <= after
    for a in [col.queen] + col.workers:
        assert not w.is_solid(a.x, a.y)
    for it in col.items:
        assert not w.is_solid(it["x"], it["y"])


def test_no_fill_with_zero_chance(monkeypatch):
    w, col, sp, cells, before = pack_run(monkeypatch, 0.0, 1500.0)
    assert sp in col.nest.spurs and not sp.get("fill")
    assert all(w.is_open(*c) for c in cells)


def test_filled_cells_take_the_layer_shade(monkeypatch):
    w, col, sp, cells, before = pack_run(monkeypatch, 1.0)
    for x, y in cells:
        assert int(w.shade[y, x]) in (0, 1, 2)


def test_later_spur_may_dig_filled_cells(monkeypatch):
    w, col, sp, cells, before = pack_run(monkeypatch, 1.0)
    from modules.antfarm.nest import diggable
    assert all(diggable(w, *c) for c in cells)


def test_old_climb_spur_is_packed_like_any_other(monkeypatch):
    from modules.antfarm import roles as R
    w, col, sp = done_spur(monkeypatch)
    n = col.nest
    n.spurs.remove(sp)
    room = {tuple(c) for c in n.rooms[0]["cells"]}
    top = min(y for _, y in room)
    x0 = min(x for x, y in room if y == top)
    cells = [(x, y) for y in range(top - 1, top - 9, -1) for x in range(x0, x0 + C.TUNNEL_W)]
    for c in cells:
        w.dig(*c)
    climb = {"cells": cells, "room": 1, "done": True, "climb": True, "why": "room",
             "used": -C.BACKFILL_IDLE_S}
    n.spurs.append(climb)
    n.work = []
    monkeypatch.setattr(col, "spur_due", lambda: False)
    monkeypatch.setattr(col, "exit_due", lambda: False)
    monkeypatch.setattr(C, "BACKFILL_P", 1.0)
    monkeypatch.setattr(C, "BACKFILL_GAP_S", 1.0)
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    keep_open = set(room)
    for r in n.rooms[1:]:
        keep_open.update(tuple(c) for c in r["cells"])
    for o in n.exits + [s for s in n.spurs if s is not climb]:
        keep_open.update(tuple(c) for c in o["cells"])
    keep_open = {c for c in keep_open if w.is_open(*c)}
    col.t = 0.0
    first = None
    t = 0.0
    while t < 6000.0 and climb in n.spurs:
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
        if first is None:
            first = next((c for c in cells if not w.is_open(*c)), None)
    assert climb not in n.spurs and col.backfills == 1
    assert first[1] == top - 8                      # from the top down
    assert all(w.material(*c) == W.SPOIL for c in cells if c not in keep_open)
    assert all(w.is_open(*c) for c in keep_open)
    for a in [col.queen] + col.workers:
        assert not w.is_solid(a.x, a.y)
