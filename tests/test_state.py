import json
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


@pytest.fixture(autouse=True)
def _no_creatures(monkeypatch):
    # A creature is not saved, so a reload starts without one: these round trips have none.
    monkeypatch.setattr(C, "CREATURES_ON", False)


def roundtrip(snap):
    return json.loads(json.dumps(snap))


def clear_trails(col):
    """The trail grid is not saved (a restored colony starts without trail): a test that
    compares a run with its restored copy starts both from the same, empty, grid."""
    col.trails.grid[:] = 0.0
    col.trails.empty = True
    col.trails.box = None
    col.trails.acc = 0.0


def moments(seed):
    w = W.World(seed)
    col = Colony(w, random.Random(seed ^ 0x5A17), 3)
    q = col.queen
    got = {}
    sealed_at = None
    yield "first", w, col
    for i in range(20000):
        col.update(0.5)
        if "carry" not in got and q.phase == "digging" and q.carrying is not None:
            got["carry"] = 1
            yield "carry", w, col
        if "dig" not in got and q.phase == "digging" and col.spoil > 3:
            got["dig"] = 1
            yield "dig", w, col
        if "seal" not in got and q.phase == "sealing":
            got["seal"] = 1
            yield "seal", w, col
        if q.phase == "sealed" and sealed_at is None:
            sealed_at = i
        if sealed_at is not None and i == sealed_at + 60:
            yield "sealed", w, col
            return


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_roundtrip(seed):
    names = []
    for name, w, col in moments(seed):
        names.append(name)
        snap = roundtrip(state.snapshot(w, col, 12.5))
        w2, c2, t = state.restore(snap)
        again = state.snapshot(w2, c2, t)
        assert again == snap
        assert json.dumps(again) == json.dumps(snap)
        assert isinstance(c2.queen.normal, tuple)
        assert c2.queen.target is None or isinstance(c2.queen.target, tuple)
        if c2.nest:
            assert all(isinstance(c, tuple) for c in c2.nest.todo)
        assert col.rng.random() == c2.rng.random()
        assert bytes(w2.walk) == bytes(w.walk)
    assert names == ["first", "carry", "dig", "seal", "sealed"]


def test_from_state_refuses_bad():
    w = W.World(1)
    d = w.to_state()
    bad = dict(d, cells=d["cells"][:40])
    with pytest.raises(ValueError):
        W.World.from_state(bad)
    with pytest.raises(ValueError):
        W.World.from_state(dict(d, w=399))
    w2 = W.World.from_state(d)
    assert bytes(w2.walk) == bytes(w.walk)
    assert w2.surface == w.surface


def test_restore_wrong_format():
    with pytest.raises(ValueError):
        state.restore({"format": 2, "module": "antfarm"})


def _mid_brood(monkeypatch, seed=2):
    from modules.antfarm import config as C
    from tests.test_claustral import sealed_colony
    monkeypatch.setattr(C, "LIFE_DAY_S", 20.0)
    monkeypatch.setattr(C, "SEALED_REST_S", (0.5, 2.0))
    monkeypatch.setattr(C, "LAY_S", (0.5, 1.0))
    monkeypatch.setattr(C, "TEND_S", (0.5, 1.5))
    w, col = sealed_colony(seed)
    while col.born < 3:
        assert col.queen.phase != "dead"
        col.update(0.5)
    return w, col


def test_roundtrip_mid_brood(monkeypatch):
    w, col = _mid_brood(monkeypatch)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert c2.brood == col.brood and c2.born == col.born and c2.brood_acc == col.brood_acc
    assert c2.queen.reserve == col.queen.reserve
    assert (c2.queen.laid, c2.queen.eaten) == (col.queen.laid, col.queen.eaten)
    assert [(a.small, a.age) for a in c2.workers] == [(a.small, a.age) for a in col.workers]
    # The restored colony goes on exactly as the one that never stopped.
    for _ in range(400):
        col.update(0.5)
        c2.update(0.5)
    a, b = col.stats(), c2.stats()
    for k in ("nav_builds", "nav_ms", "trail_ms", "feed_cover", "keen_dig"):
        del a[k], b[k]
    assert a == b
    assert [(x.x, x.y) for x in col.workers] == [(x.x, x.y) for x in c2.workers]
    assert c2.brood == col.brood


def test_phase2_save_loads(monkeypatch):
    from modules.antfarm import config as C
    monkeypatch.setattr(C, "LIFE_DAY_S", 20.0)
    from tests.test_claustral import sealed_colony
    w, col = sealed_colony(3)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for k in ("brood", "born", "brood_acc"):
        del c[k]
    for a in [c["queen"]] + c["workers"]:
        for k in PHASE3_KEYS:
            a.pop(k, None)
    w2, c2, _ = state.restore(snap)
    assert c2.brood == [] and c2.born == 0 and c2.queen.reserve == 1.0
    assert c2.queen.sealed_t == 0.0
    while c2.queen.laid == 0:
        c2.update(0.5)
    assert len(c2.brood) == 1


PHASE3_KEYS = ("age", "small", "reserve", "laid", "eaten", "next_lay", "sealed_t")
BLOCK2_ANT_KEYS = ("role", "role_t")      # task, timer, target, carrying were queen-only


def _opened(monkeypatch, seed=1):
    from test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(seed)
    while not any(a.carrying for a in col.workers):
        col.update(0.5)
    return w, col


def test_roundtrip_after_opening(monkeypatch):
    w, col = _opened(monkeypatch)
    col.food = 0.37
    # the trail grid and its step clock are not saved: start both runs from empty
    col.trails.grid[:] = 0.0
    col.trails.acc, col.trails.empty = 0.0, True
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert state.snapshot(w2, c2, 1.0) == snap
    assert c2.nest.opened and c2.queen.phase == "colony"
    assert (c2.food, c2.finds) == (col.food, col.finds)
    assert (c2.foods, c2.food_next, c2.food_spawned, c2.food_expired) == (
        col.foods, col.food_next, col.food_spawned, col.food_expired)
    assert "supply" not in snap["colony"]
    key = [(a.role, a.role_t, a.task, a.timer, a.target, a.carrying) for a in col.workers]
    assert [(a.role, a.role_t, a.task, a.timer, a.target, a.carrying)
            for a in c2.workers] == key
    for _ in range(600):
        col.update(0.5)
        c2.update(0.5)
    a, b = col.stats(), c2.stats()
    for k in ("nav_builds", "nav_ms", "trail_ms", "feed_cover", "keen_dig"):
        del a[k], b[k]          # keen_dig: its counters are not saved
    # The trend's last-step marks (_trend_in, _trend_use) are not saved, so the first step
    # after a load misses one step of change: the smoothed rates may differ in the last digit.
    for k in ("food_in_d", "food_use_d"):
        assert a.pop(k) == pytest.approx(b.pop(k), abs=0.002)
    assert a == b
    assert [(x.x, x.y, x.role) for x in col.workers] == [(x.x, x.y, x.role) for x in c2.workers]


def test_block1_save_loads(monkeypatch):
    w, col = _mid_brood(monkeypatch)
    col.workers.append(col.workers[0].__class__("worker", 50, w.surface[50] - 1, 0,
                                                6.0, col.rng, w))
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for k in ("food", "finds", "foods", "food_next", "food_spawned", "food_expired"):
        del c[k]
    del c["nest"]["opened"]
    for a in c["workers"]:
        for k in ("task", "timer", "target", "carrying") + BLOCK2_ANT_KEYS:
            del a[k]
    for k in BLOCK2_ANT_KEYS:
        del c["queen"][k]
    for b in c["brood"]:
        b.pop("small", None)
    w2, c2, _ = state.restore(snap)
    assert [a.role for a in c2.workers] == ["idle"] * col.born + ["test"]
    assert c2.nest.opened is False and c2.food == 0 and c2.finds == 0
    for _ in range(200):
        c2.update(0.5)


BLOCK3_ANT_KEYS = ("hunger", "life_d")


def _with_refuse(monkeypatch):
    w, col = _opened(monkeypatch)
    for a in col.workers:
        a.hunger = 0.25
    x, y = col.nest.floor[0]
    col.add_refuse("case", x, y, False)
    mx = col.nest.keep[1] + 8
    col.add_refuse("body", mx, w.surface[mx] - 1, True, dir=4, small=True)["t"] = 50.0
    cl = col.workers[0]
    cl.role, cl.task, cl.carrying, cl.role_t = "clean", "out", "body", 1e9
    col.deaths_age, col.deaths_hunger = 2, 1
    return w, col


def test_roundtrip_hunger_and_midden(monkeypatch):
    w, col = _with_refuse(monkeypatch)
    # the trail grid and its step clock are not saved: start both runs from empty
    col.trails.grid[:] = 0.0
    col.trails.acc, col.trails.empty = 0.0, True
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert state.snapshot(w2, c2, 1.0) == snap
    assert c2.items == col.items and c2.refuse_rev == 0
    assert [(a.hunger, a.life_d, a.carrying) for a in c2.workers] == \
        [(a.hunger, a.life_d, a.carrying) for a in col.workers]
    s, s0 = c2.stats(), col.stats()
    assert (s["deaths_age"], s["deaths_hunger"]) == (2, 1)
    assert s["midden"] == s0["midden"] >= 1 and s["refuse_in"] == s0["refuse_in"] >= 1
    assert s["cleaners"] >= 1 and s["hunger"] > 0
    for _ in range(600):
        col.update(0.5)
        c2.update(0.5)
    a, b = col.stats(), c2.stats()
    for k in ("nav_builds", "nav_ms", "trail_ms", "feed_cover", "keen_dig"):
        del a[k], b[k]
    assert a == b
    assert c2.items == col.items


def test_block2_save_loads(monkeypatch):
    from modules.antfarm import config as C
    w, col = _with_refuse(monkeypatch)
    col.items = [it for it in col.items if it["kind"] == "wings"]
    col.items.append({"kind": "wings", "x": 5, "y": 5})
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for k in ("deaths_age", "deaths_hunger", "refuse_acc"):
        del c[k]
    for a in c["workers"] + [c["queen"]]:
        for k in BLOCK3_ANT_KEYS:
            a.pop(k, None)
        if a.get("carrying") == "body":
            a["carrying"] = None
    w2, c2, _ = state.restore(snap)
    mid = sum(C.WORKER_LIFE_D) / 2
    for a in c2.workers:
        assert a.hunger == 0.0
        assert a.life_d == (0.0 if a.role == "test" else mid * (0.5 if a.small else 1.0))
    assert c2.deaths_age == 0 and c2.deaths_hunger == 0
    for _ in range(200):
        c2.update(0.5)


# Phase 3 block 4: rooms, work, carried pupae.

BLOCK4_ANT_KEYS = ("held", "room")


def _mid_dig(monkeypatch):
    from modules.antfarm import rooms as RM
    from modules.antfarm import workers as WK
    from tests.test_brood_rooms import add_room
    from tests.test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(2)
    i = add_room(w, col, 2)
    n = col.nest
    site = RM.plan_room(w, n, random.Random(9))
    assert site is not None
    n.rooms.append(site)
    n.work = RM.work_cells(w, site)
    p = {"stage": "pupa", "age": 1e6, "fed": 0.0, "pile": 0, "small": False,
         "hunger": 0.0, "neglect": 0.0}
    col.brood += [p, {"stage": "pupa", "age": 2.0, "fed": 0.0, "pile": i, "small": False,
                      "hunger": 0.0, "neglect": 0.0}]
    a = col.workers[0]
    a.role = "nurse"
    assert WK._take_pupa(a, col)
    assert a.held is p
    col.pupae_moved, col.room_fails, col.room_acc = 2, 1, 7.5
    return w, col


def test_roundtrip_mid_dig(monkeypatch):
    w, col = _mid_dig(monkeypatch)
    clear_trails(col)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert state.snapshot(w2, c2, 1.0) == snap
    assert c2.nest.rooms == col.nest.rooms and c2.nest.work == col.nest.work
    assert isinstance(c2.nest.work[0], tuple) and isinstance(c2.nest.rooms[0]["cells"][0], tuple)
    assert c2.workers[0].held == col.workers[0].held and c2.workers[0].target == col.workers[0].target
    assert {b["pile"] for b in c2.brood} == {b["pile"] for b in col.brood} and len({b["pile"] for b in c2.brood}) > 1
    assert (c2.pupae_moved, c2.room_fails, c2.room_acc) == (2, 1, 7.5)
    for _ in range(600):
        col.update(0.5)
        c2.update(0.5)
    a, b = col.stats(), c2.stats()
    for k in ("nav_builds", "nav_ms", "trail_ms", "feed_cover", "keen_dig"):
        del a[k], b[k]
    assert a == b
    assert a["room_work"] <= len(snap["colony"]["nest"]["work"])


def test_block3_save_loads(monkeypatch):
    w, col = _mid_dig(monkeypatch)
    col.workers[0].held = None
    col.workers[0].carrying = None
    col.workers[0].task = ""
    for b in col.brood:
        b["pile"] = 0
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for k in ("room_fails", "pupae_moved", "room_acc"):
        del c[k]
    del c["nest"]["rooms"], c["nest"]["work"]
    for a in c["workers"] + [c["queen"]]:
        for k in BLOCK4_ANT_KEYS:
            a.pop(k, None)
    w2, c2, _ = state.restore(snap)
    assert c2.nest.rooms == [] and c2.nest.work == []
    assert all(a.held is None and a.room == 0 for a in c2.workers)
    assert c2.room_fails == 0 and c2.pupae_moved == 0
    for _ in range(200):
        c2.update(0.5)


def test_roundtrip_queen_dead(monkeypatch):
    w, col = _mid_brood(monkeypatch)
    col.kill_queen("age")
    for _ in range(200):
        col.update(0.5)
    clear_trails(col)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert state.snapshot(w2, c2, 1.0) == snap
    q = c2.queen
    assert q.phase == "dead" and q.cause == "age" and q.life_d == col.queen.life_d
    assert (c2.number, c2.peak, c2.start_t, c2.t) == (col.number, col.peak, col.start_t, col.t)
    for _ in range(400):
        col.update(0.5)
        c2.update(0.5)
    a, b = col.stats(), c2.stats()
    for k in ("nav_builds", "nav_ms", "trail_ms", "feed_cover", "keen_dig"):
        del a[k], b[k]
    assert a == b and c2.ended() == col.ended()


def test_block4_save_gives_queen_a_life(monkeypatch):
    from modules.antfarm import config as C
    w, col = _mid_brood(monkeypatch)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for k in ("number", "peak", "start_t", "t"):
        del c[k]
    c["queen"]["life_d"] = 0.0          # what an Ant was given before queen lifespans
    c["queen"]["age"] = 0.0
    for k in ("alone_t", "cause"):
        del c["queen"][k]
    del snap["end_left"], snap["summary"]
    w2, c2, _ = state.restore(snap)
    q = c2.queen
    assert q.life_d == sum(C.QUEEN_LIFE_D) / 2 and q.age == q.sealed_t > 0
    assert (q.alone_t, q.cause) == (0.0, "")
    assert c2.number == 1 and c2.peak == len(c2.workers) and c2.t == 0.0
    assert state.end_of(snap) == (0.0, None)
    c2.update(0.5)


# Phase 3 block 6: larval hunger, neglect, brood death counters.

def test_roundtrip_hungry_and_neglected_brood(monkeypatch):
    w, col = _mid_brood(monkeypatch)
    col.brood = [dict(b) for b in col.brood] + [
        {"stage": "larva", "age": 3.0, "fed": 0.2, "pile": 0, "small": True,
         "hunger": 0.8, "neglect": 0.0},
        {"stage": "pupa", "age": 5.0, "fed": 0.0, "pile": 0, "small": True,
         "hunger": 0.0, "neglect": 0.6}]
    col.dead_eggs, col.dead_larvae, col.dead_pupae, col.food_back = 2, 3, 1, 0.012
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert state.snapshot(w2, c2, 1.0) == snap
    assert c2.brood[-2]["hunger"] == 0.8 and c2.brood[-1]["neglect"] == 0.6
    assert (c2.dead_eggs, c2.dead_larvae, c2.dead_pupae, c2.food_back) == (2, 3, 1, 0.012)
    for _ in range(400):
        col.update(0.5)
        c2.update(0.5)
    a, b = col.stats(), c2.stats()
    for k in ("nav_builds", "nav_ms", "trail_ms", "feed_cover", "keen_dig"):
        del a[k], b[k]
    assert a == b


def test_block5_save_loads(monkeypatch):
    w, col = _mid_brood(monkeypatch)
    col.queen.alone_t = 12.0
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for k in ("dead_eggs", "dead_larvae", "dead_pupae", "food_back"):
        del c[k]
    for b in c["brood"]:
        b.pop("hunger", None)
        b.pop("neglect", None)
    w2, c2, _ = state.restore(snap)
    assert all(b["hunger"] == 0.0 and b["neglect"] == 0.0 for b in c2.brood)
    assert (c2.dead_eggs, c2.dead_larvae, c2.dead_pupae, c2.food_back) == (0, 0, 0, 0.0)
    assert c2.queen.alone_t == 12.0
    for _ in range(200):
        c2.update(0.5)
    assert "larva_hunger" in c2.stats()


def test_fix3_save_loads(monkeypatch):
    """A save from before phase 8 fix 5 (no reach, no side) loads: born workers get a
    side, searchers the colony range, and the colony runs."""
    from modules.antfarm import workers as WK
    w, col = _opened(monkeypatch)
    col.workers[0].task = "search"
    snap = roundtrip(state.snapshot(w, col, 1.0))
    c = snap["colony"]
    for a in c["workers"]:
        del a["reach"], a["side"]
    del c["queen"]["reach"]
    w2, c2, _ = state.restore(snap)
    born = [a for a in c2.workers if a.role != "test"]
    assert born and all(a.side in (1, -1) for a in born)
    assert c2.workers[0].reach == WK.forage_range(c2)
    for _ in range(200):
        c2.update(0.5)


def test_phase8_save_loads(monkeypatch):
    """A save from before phase 9 (no crops, no shares) loads: a honeydew carrier gets a
    full crop, the colony counters start at 0, and the colony runs."""
    w, col = _opened(monkeypatch)
    col.workers[0].carrying = "crop"
    col.workers[0].crop = 0.01
    col.shares, col.share_food, col.asks = 3, 0.02, 4
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c3, _ = state.restore(json.loads(json.dumps(snap)))
    assert (c3.shares, c3.share_food, c3.asks) == (3, 0.02, 4)
    assert c3.workers[0].crop == 0.01
    c = snap["colony"]
    for a in c["workers"] + [c["queen"]]:
        for k in ("crop", "share_t", "share_food", "asks"):
            del a[k]
    for k in ("share_acc", "shares", "share_food", "share_others", "asks"):
        del c[k]
    w2, c2, _ = state.restore(snap)
    from modules.antfarm import config as C
    assert c2.workers[0].crop == C.FOOD_LOAD
    assert all(a.share_t == 0.0 and not a.share_food for a in c2.workers)
    assert (c2.shares, c2.share_food, c2.share_others, c2.asks) == (0, 0.0, 0.0, 0)
    for _ in range(200):
        c2.update(0.5)
    assert "shares" in c2.stats()


def test_fix2_save_loads_and_nurse_tasks_resume(monkeypatch):
    """A save from phase 9 fix 2 (no nurse stats) loads with 0; a nurse saved in task
    fill, feed or queen resumes."""
    w, col = _opened(monkeypatch)
    col.nurse_feeds, col.queen_feeds, col.nurse_food = 5, 2, 0.1
    col.workers[0].role, col.workers[0].task, col.workers[0].crop = "nurse", "feed", 0.01
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c3, _ = state.restore(json.loads(json.dumps(snap)))
    assert (c3.nurse_feeds, c3.queen_feeds, c3.nurse_food) == (5, 2, 0.1)
    assert c3.workers[0].task == "feed" and c3.workers[0].crop == 0.01
    c = snap["colony"]
    for k in ("nurse_feeds", "queen_feeds", "nurse_food"):
        del c[k]
    w2, c2, _ = state.restore(snap)
    assert (c2.nurse_feeds, c2.queen_feeds, c2.nurse_food) == (0, 0, 0.0)
    for t in ("fill", "feed", "queen"):
        c2.workers[0].task = t
        for _ in range(60):
            c2.update(0.5)
    assert "nurse_feeds" in c2.stats()


def test_fix1_save_loads(monkeypatch):
    """A save from phase 9 fix 1 (no far, no far_loads) loads with far 0 and runs."""
    w, col = _opened(monkeypatch)
    col.far_loads = 3
    col.workers[0].far = 412.0
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w3, c3, _ = state.restore(json.loads(json.dumps(snap)))
    assert c3.far_loads == 3 and c3.workers[0].far == 412.0
    c = snap["colony"]
    for a in c["workers"] + [c["queen"]]:
        del a["far"]
    del c["far_loads"]
    w2, c2, _ = state.restore(snap)
    assert all(a.far == 0.0 for a in c2.workers)
    assert c2.far_loads == 0
    for _ in range(200):
        c2.update(0.5)


def test_grown_room_in_progress_roundtrips_and_keeps_growing(monkeypatch):
    from modules.antfarm import rooms as RM
    from tests.test_rooms import grown_colony
    w, col, site = grown_colony(monkeypatch, 1, small=False)
    for c in list(site["cells"]):
        w.dig(*c)
    col.nest.work = []
    for _ in range(40):
        fs = RM.grow_faces(w, site, col.grow_cache, col.rng, 1)
        w.dig(*fs[0])
        RM.grow_dug(site, fs[0], col.grow_cache)
    clear_trails(col)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    r2 = c2.nest.rooms[-1]
    assert r2 == site and isinstance(r2["seed"], tuple) and not r2["done"]
    n0 = len(r2["cells"])
    fs = RM.faces(w2, c2.nest, 3, c2.grow_cache, c2.rng)
    assert fs
    w2.dig(*fs[0])
    RM.grow_note(c2.nest, c2.grow_cache, *fs[0])
    assert len(r2["cells"]) == n0 + 1


def test_old_room_without_grow_keys_loads():
    from modules.antfarm import rooms as RM
    r = {"kind": "chain", "cells": [(5, 6)], "floor": [(5, 6)], "side": 1, "near": 5,
         "far": 5, "floor_y": 6, "path": 9, "done": True, "tunnel": 0}
    back = state._room_from_dict(state._room_to_dict(r))
    assert back == r and "seed" not in back
    assert RM.growing_chamber(None, type("N", (), {"rooms": [back]})()) == []


def test_pantry_roundtrips_finished_and_growing(monkeypatch):
    from test_pantry import colony, finish_pantry
    w, col = colony(monkeypatch)
    i = finish_pantry(w, col)
    assert col.stats()["pantry"] == i and col.stats()["pantry_cells"] > 0
    clear_trails(col)
    w2, c2, _ = state.restore(roundtrip(state.snapshot(w, col, 1.0)))
    assert c2.pantry() == i and c2.nest.rooms[i - 1]["shape"] == "pantry"
    assert c2.stats()["pantry_cells"] == col.stats()["pantry_cells"]
    c2.nest.rooms[i - 1]["done"] = False          # a pantry being grown reloads unfinished
    assert c2.pantry() == 0 and not c2.pantry_due()
