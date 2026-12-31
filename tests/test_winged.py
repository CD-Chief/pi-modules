"""Winged brood (phase 15 block 2)."""
import json
import random
import types

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import seasons as SE
from modules.antfarm import state
from modules.antfarm import winged as WG
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest

DAY = C.LIFE_DAY_S
SPRING3 = 2 * sum(n for _, n in C.SEASON_DAYS) * DAY + 30 * DAY


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def spring_t(day=30, year=3):
    """col.t of a spring day of a colony year."""
    length = sum(n for _, n in C.SEASON_DAYS)
    t = ((year - 1) * length + day) * DAY
    while SE.at(t)[0] != "spring":
        t += DAY
    return t


def make(workers=60, seed=42, larvae=0):
    w = W.World(seed)
    col = Colony(w, random.Random(seed), test_workers=workers)
    x = C.GRID_W // 2
    col.nest = plan_nest(w, (x, int(w.surface[x]) - 1), random.Random(seed))
    col.nest.opened = True
    for c in col.nest.shaft + col.nest.chamber + col.nest.plug:
        w.dig(*c)
    col.queen.phase = "colony"
    col.queen.x, col.queen.y = col.nest.floor[0]
    for a in col.workers:
        a.role = "idle"
        a.x, a.y = col.nest.floor[0]
    col.t = spring_t()
    col.food = 3.0
    col.brood = [larva(i * 100.0) for i in range(larvae)]
    return col


def larva(age=0.0, **kw):
    b = {"stage": "larva", "age": age, "fed": 0.0, "pile": 0, "hunger": 0.0, "neglect": 0.0}
    b.update(kw)
    return b


def test_a_larva_is_chosen():
    col = make(larvae=3)
    assert WG.may_raise(col) and WG.choose(col)
    assert [b.get("caste") for b in col.brood] == ["queen", None, None]   # the youngest
    assert col.winged_set == 1 and col.brood_rev == 1


@pytest.mark.parametrize("spoil", [
    lambda c: setattr(c, "t", c.t + 120 * DAY),              # not spring
    lambda c: c.workers.__delitem__(slice(49, None)),
    lambda c: setattr(c, "food", 1.4),
    lambda c: setattr(c.queen, "phase", "sealed"),
    lambda c: setattr(c.nest, "opened", False),
    lambda c: c.brood.append(larva(10 * DAY, hunger=C.LARVA_DANGER)),
])
def test_one_condition_stops_it(spoil):
    col = make(larvae=1)
    spoil(col)
    assert not WG.may_raise(col) and not WG.choose(col)
    assert "caste" not in col.brood[0]


def test_off_and_no_young_larva(monkeypatch):
    col = make()
    col.brood = [larva(7 * DAY), {"stage": "egg", "age": 0.0}]
    assert not WG.choose(col)
    monkeypatch.setattr(C, "WINGED_ON", False)
    col.brood = [larva()]
    assert not WG.choose(col)


def test_every_two_days_a_third_queens_up_to_the_quota_and_again_next_year():
    col = make(workers=60, larvae=30)
    assert WG.quota(col) == 13
    assert WG.choose(col)
    col.t += DAY
    assert not WG.choose(col)
    col.t += DAY
    while WG.choose(col):
        col.t += C.WINGED_GAP_D * DAY
    castes = [b["caste"] for b in col.brood if "caste" in b]
    assert len(castes) == 13 and castes.count("queen") == 5
    col.t = spring_t(year=4)
    assert WG.choose(col) and col.winged_set == 1


def test_choosing_draws_nothing():
    col = make(larvae=4)
    before = col.rng.getstate()
    WG.choose(col)
    assert col.rng.getstate() == before


def fed(age_days, caste=None):
    """Food a larva takes over age_days with enough offered."""
    b = larva(0.0)
    if caste:
        b["caste"] = caste
    step = C.BROOD_STEP_S / DAY
    return sum(B.feed_one(b, step) for _ in range(int(age_days / step)))


def test_a_queens_larva_eats_three_times_and_pupates_late():
    assert fed(8, "queen") == pytest.approx(3 * fed(8))
    assert fed(8, "male") == pytest.approx(fed(8))
    b = larva(0.0, caste="queen", fed=1.0)
    queen = types.SimpleNamespace(reserve=1.0)
    steps = int(C.WINGED_LARVA_D["queen"] * DAY / C.BROOD_STEP_S)
    brood = [b]
    for _ in range(steps - 1):
        b["hunger"] = 0.0
        B._sub(brood, queen, C.BROOD_STEP_S, False)
    assert b["stage"] == "larva"
    B._sub(brood, queen, C.BROOD_STEP_S, False)
    assert b["stage"] == "pupa"


def test_a_late_choice_is_out_before_the_flight_may_start():
    # the youngest age a larva can be chosen at, on the last day of spring
    age = C.LARVA_SIZE_D[0]
    spring = dict(C.SEASON_DAYS)["spring"]
    for caste, d in C.WINGED_LARVA_D.items():
        assert spring + (d - age) + C.PUPA_D < spring + C.FLIGHT_FROM_D, caste


def test_the_new_size_is_a_change_once():
    b = larva(C.LARVA_SIZE_D[1] * DAY - C.BROOD_STEP_S, caste="queen")
    queen = types.SimpleNamespace(reserve=1.0)
    assert B._sub([b], queen, C.BROOD_STEP_S, False)[1]
    assert B.larva_size(b) == 3
    assert not B._sub([b], queen, C.BROOD_STEP_S, False)[1]
    assert B.sprite_size(b) == (11, 6)
    assert B.sprite_size({"stage": "pupa", "caste": "queen", "shape": 2}) == (14, 6)


def test_winged_brood_leaves_room_to_lay():
    brood = [larva() for _ in range(40)]
    assert not B.brood_ok(brood, 10, 60)
    for b in brood[:15]:
        b["caste"] = "male"
    assert B.brood_ok(brood, 10, 60)
    assert not B.brood_ok(brood, 10, C.COLONY_MAX - 40)


def test_round_trip_and_old_save():
    col = make(larvae=2)
    WG.choose(col)
    col.winged_out, col.winged_lost = 4, 1
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    got = state.colony_from_dict(d, col.world)
    assert got.brood[0]["caste"] == "queen"
    for k in ("winged_year", "winged_set", "winged_t", "winged_out", "winged_lost"):
        assert getattr(got, k) == getattr(col, k)
    for k in ("winged_year", "winged_set", "winged_t", "winged_out", "winged_lost"):
        del d[k]
    old = state.colony_from_dict(d, col.world)
    assert old.winged_set == old.winged_year == old.winged_out == 0 and old.winged == []


def add_room(col, shape=None):
    """A finished room: a short hand-dug floor beside the founding chamber."""
    n = col.nest
    y = max(c[1] for c in n.floor) + 6 + 6 * len(n.rooms)
    x = n.floor[0][0]
    floor = [(x + i, y) for i in range(6)]
    for c in floor:
        col.world.dig(*c)
    r = {"cells": floor, "floor": floor, "done": True, "side": 1}
    if shape:
        r["shape"] = shape
    n.rooms.append(r)
    return len(n.rooms)


def come_out(col, *castes):
    col.hatch([{"stage": "pupa", "age": 0.0, "caste": c, "pile": 0} for c in castes])
    return col.winged


def step(col, seconds, dt=0.5):
    for _ in range(int(seconds / dt)):
        WG.step(col, dt)


def test_a_winged_pupa_gives_a_waiting_ant():
    col = make(workers=5)
    before = len(col.workers), col.born
    a, = come_out(col, "queen")
    assert (len(col.workers), col.born) == before
    assert a.kind == "gyne" and a.raised and a.state == "wait" and a.role == "winged"
    assert col.winged_out == 1 and col.items[-1]["kind"] == "case"


def test_they_spread_and_leave_out_home_and_pantry():
    col = make(workers=5)
    one, two = add_room(col), add_room(col)
    pan = add_room(col, "pantry")
    assert col.pantry() == pan and col.home() == 0
    come_out(col, *["male"] * 6)
    rooms = [a.room for a in col.winged]
    assert rooms.count(one) == rooms.count(two) == 3


def test_a_nestmate_feeds_one():
    from modules.antfarm import share as SR
    col = make(workers=1)
    a, = come_out(col, "male")
    d = col.workers[0]
    d.x, d.y, d.crop, d.hunger, d.role = a.x, a.y, 1.0, 0.0, "idle"
    a.hunger = 0.8
    used = col.food_used
    assert SR.step(col, C.SHARE_CHECK_S)
    assert a.hunger < 0.8 and a.crop == 0 and a.share_t > 0
    assert col.food_used - used == pytest.approx(0.8 * C.MEAL_FOOD - a.hunger * C.MEAL_FOOD)


@pytest.mark.parametrize("store,eats", [(1.0, True), (C.FOOD_SPARE, False)])
def test_one_eats_from_the_store(store, eats):
    col = make(workers=5)
    a, = come_out(col, "male")
    a.hunger, col.food = C.EAT_AT + 0.1, store
    used = col.food_used
    WG.step(col, 0.5)
    assert (a.hunger < C.EAT_AT) == eats
    assert store - col.food == pytest.approx(col.food_used - used)
    assert (col.food < store) == eats


def test_in_autumn_they_starve_and_leave_bodies():
    col = make(workers=5)
    come_out(col, "queen", "male")
    col.t += 100 * DAY
    while SE.at(col.t)[0] != "autumn":
        col.t += DAY
    assert not WG.fed(col)
    step(col, C.STARVE_D * C.LIFE_DAY_BASE + 300, 100.0)
    assert col.winged == [] and col.winged_lost == 2
    assert sum(1 for it in col.items if it["kind"] == "body") == 2


def test_a_saved_colony_stays_the_same():
    col = make(workers=60)
    add_room(col)
    come_out(col, "queen", "male", "male")
    for _ in range(100):
        col.update(0.1)
    d = json.loads(json.dumps(state.snapshot(col.world, col, 0.0)))
    _, got, _ = state.restore(d)
    assert [a.sex for a in got.winged] == ["queen", "male", "male"]
    for _ in range(600):
        col.update(0.1)
        got.update(0.1)
    key = lambda c: [(a.x, a.y, a.task, a.room, a.hunger) for a in c.winged + c.workers]
    assert key(got) == key(col)


def test_only_waiting_ants_is_not_the_end():
    col = make(workers=0)
    come_out(col, "male")
    col.queen.phase = "dead"
    assert not col.ended()
    step(col, C.STARVE_D * C.LIFE_DAY_BASE + 300, 100.0)
    assert col.ended()


def test_the_demo():
    col = make(workers=5, larvae=8)
    WG.demo(col)
    assert [b.get("caste") for b in col.brood][::2] == ["queen", "male", "male", "queen"]
    assert [b.get("caste") for b in col.brood][1::2] == [None] * 4
    assert sorted(a.sex for a in col.winged) == ["male"] * 5 + ["queen"] * 3
    s = col.stats()
    assert s["winged"] == 8 and s["winged_brood"] == 4 and s["winged_out"] == 8
