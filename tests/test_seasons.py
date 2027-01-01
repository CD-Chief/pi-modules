"""The season clock and how the colony lives through winter (phase 14 block 1)."""
import random
import types

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import seasons as SE
from modules.antfarm import state as ST
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.colony import Colony

from test_shelter import colony, run

# day of the year each season starts on, counted from spring
SPRING, SUMMER, AUTUMN, WINTER = 0, 82, 230, 316


@pytest.fixture(autouse=True)
def seasons_on(seasons_off, monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def t_of(doy):
    """Colony sim s at which day doy of the year is first reached."""
    return (doy - C.SEASON_START_D) % 365 * C.LIFE_DAY_S


def set_day(col, doy):
    col.t = t_of(doy)


# The clock

def test_lengths_add_up_to_a_year():
    assert sum(n for _, n in C.SEASON_DAYS) == 365


def test_start_is_the_first_day_of_summer():
    assert SE.at(0.0) == ("summer", 0.0, 1)


@pytest.mark.parametrize("before,after", [("spring", "summer"), ("summer", "autumn"),
                                          ("autumn", "winter"), ("winter", "spring")])
def test_boundaries(before, after):
    start = {"summer": SUMMER, "autumn": AUTUMN, "winter": WINTER, "spring": SPRING}[after]
    t = t_of(start) or 365 * C.LIFE_DAY_S
    assert SE.at(t - 1.0)[0] == before
    assert SE.at(t + 1.0)[0] == after


def test_year_turns_at_day_283():
    assert SE.at(282.9 * C.LIFE_DAY_S)[::2] == ("winter", 1)
    assert SE.at(283.1 * C.LIFE_DAY_S)[::2] == ("spring", 2)


def test_off_is_always_summer(monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", False)
    assert SE.at(t_of(WINTER) + 1.0) == ("summer", 0.0, 1)
    assert not SE.holding(t_of(WINTER) + 1.0)


def test_holding_starts_30_days_before_winter():
    assert not SE.holding(t_of(WINTER - 30) - 1.0)
    assert SE.holding(t_of(WINTER - 30) + 1.0)
    assert SE.holding(t_of(WINTER) + 1.0)
    assert not SE.holding(t_of(SPRING) + 1.0)


def test_a_sealed_nest_is_not_put_into_winter():
    col = Colony(W.World(3), random.Random(3))
    set_day(col, WINTER + 1)
    col.update(0.5)
    assert col.season == "winter" and not col.winter and not col.hold and col.pace == 1.0


def test_season_survives_a_save(monkeypatch):
    w, col = colony(monkeypatch)
    set_day(col, WINTER + 1)
    col.update(0.5)
    again = ST.colony_from_dict(ST.colony_to_dict(col), W.World.from_state(w.to_state()))
    again.update(0.5)
    assert (again.season, again.winter, again.hold, again.pace) == ("winter", True, True, 0.1)
    s = again.stats()
    assert s["season"] == "winter" and s["year"] == 1 and 1.0 <= s["season_d"] < 2.0


# Brood and queen

def larva(**kw):
    b = B.new_egg(False)
    b.update(stage="larva", age=C.LARVA_D * C.LIFE_DAY_S + 1.0, fed=1.0)
    b.update(kw)
    return b


def ready_to_lay(col):
    q = col.queen
    col.brood[:] = []
    col.food = C.FOOD_MAX
    col.food_in_d = 100.0
    q.reserve, q.next_lay, q.task, q.timer = 1.0, 0.0, "rest", 0.0
    q.phase = "colony"
    col.nest.home_to = None


def test_no_laying_while_holding_but_in_spring(monkeypatch):
    for doy, lays in ((WINTER - 20, False), (WINTER + 2, False), (SPRING + 2, True)):
        w, col = colony(monkeypatch)
        ready_to_lay(col)
        set_day(col, doy)
        col.update(0.5)
        assert (col.queen.task == "lay") is lays, doy
        assert col.stats()["laying_ok"] == int(lays)


@pytest.mark.parametrize("doy,stage", [(WINTER - 20, "larva"), (WINTER + 2, "larva"),
                                       (SPRING + 2, "pupa")])
def test_a_grown_larva_waits_for_spring(monkeypatch, doy, stage):
    w, col = colony(monkeypatch)
    col.brood[:] = [larva()]
    col.queen.next_lay = 1e9
    set_day(col, doy)
    run(col, 3.0)
    assert [b["stage"] for b in col.brood] == [stage]


def test_late_autumn_eggs_and_pupae_go_on(monkeypatch):
    w, col = colony(monkeypatch)
    egg, pupa = B.new_egg(False), B.new_egg(False)
    egg["age"] = C.EGG_D * C.LIFE_DAY_S
    pupa.update(stage="pupa", age=C.PUPA_D * C.LIFE_DAY_S)
    col.brood[:] = [egg, pupa]
    col.queen.next_lay = 1e9
    born = col.born
    set_day(col, WINTER - 20)
    run(col, 3.0)
    assert egg["stage"] == "larva" and col.born == born + 1


def test_the_cold_slows_workers_not_the_queens_age(monkeypatch):
    w, col = colony(monkeypatch)
    monkeypatch.setattr(C, "STARVE_D", 8.0)
    a = next(a for a in col.workers if a.role != "test")
    gains = {}
    for name, doy in (("summer", SUMMER + 5), ("winter", WINTER + 5)):
        set_day(col, doy)
        a.hunger, a.role_t = 0.0, 1e9
        a.share_t = 1e9                 # stands still, so it does not eat
        age, q_age = a.age, col.queen.age
        run(col, C.LIFE_DAY_S)
        gains[name] = (a.hunger, a.age - age, col.queen.age - q_age)
    s, w_ = gains["summer"], gains["winter"]
    assert w_[0] == pytest.approx(s[0] * 0.1)
    assert w_[1] == pytest.approx(s[1] * 0.1)
    assert w_[2] == pytest.approx(s[2])


def test_in_winter_only_a_larva_in_danger_calls(monkeypatch):
    mild = larva(hunger=0.1, fed=0.5)
    bad = larva(hunger=C.LARVA_DANGER)
    assert B.wants_now(mild, False) and not B.wants_now(mild, True)
    assert B.wants_now(bad, True)
    w, col = colony(monkeypatch)
    col.queen.reserve = 1.0
    col.brood[:] = [mild]
    col.winter = True
    assert R.decide(col)["nurse"] == 0.0 and not WK.hungry_larvae(col)
    col.brood[:] = [bad]
    assert R.decide(col)["nurse"] > 0.0 and WK.hungry_larvae(col)


# Nobody outside

def outside(col):
    surf = col.world.surface
    return [a for a in col.workers if a.y < surf[a.x]]


def test_foragers_come_in_and_stay_in_until_spring(monkeypatch):
    w, col = colony(monkeypatch)
    set_day(col, SUMMER + 5)
    col.food = 0.0
    for a in col.workers:
        a.role, a.task, a.role_t = "forage", "", 1e9
    run(col, 60.0)
    assert outside(col)
    set_day(col, WINTER + 1)
    col.food = C.FOOD_MAX
    monkeypatch.setattr(C, "LIFE_DAY_S", 864.0)   # a winter long enough to watch
    set_day(col, WINTER + 1)
    run(col, 600.0)
    assert not outside(col)
    seen = []
    run(col, 600.0, lambda c: seen.extend(outside(c)))
    assert not seen
    set_day(col, SPRING + 2)
    for a in col.workers:
        a.role, a.task, a.role_t = "forage", "", 1e9
    run(col, 60.0)
    assert outside(col)


def test_a_food_carrier_still_unloads(monkeypatch):
    w, col = colony(monkeypatch)
    set_day(col, WINTER + 1)
    a = col.workers[0]
    a.role, a.task, a.carrying, a.role_t = "forage", "home", "seed", 1e9
    WK.pick_room(a, col)
    col.food = 0.0
    finds = col.finds
    run(col, 200.0)
    assert a.carrying is None and col.finds >= finds + 1


def test_a_hungry_worker_eats_in(monkeypatch):
    w, col = colony(monkeypatch)
    set_day(col, WINTER + 1)
    col.update(0.5)
    a = col.workers[0]
    a.role, a.task, a.role_t, a.hunger = "forage", "", 0.0, 0.9
    a.carrying = None      # the shared colony may hold a load; a loaded ant keeps its role
    col.pick_role(a)
    assert a.role != "forage"
    seen = []
    run(col, 100.0, lambda c: seen.extend(outside(c)))
    assert a.hunger < 0.5 and a not in seen and col.food < C.FOOD_MAX


def test_no_spawns_no_creatures_no_forage_in_winter(monkeypatch):
    w, col = colony(monkeypatch)
    set_day(col, WINTER + 1)
    col.update(0.5)
    col.foods, col.food_next, col.creature, col.creature_wait = [], 0.0, None, 0.0
    spawned = col.food_spawned
    run(col, 20.0)
    assert col.food_spawned == spawned and col.creature is None
    stim = R.decide(col)
    assert stim["forage"] == stim["dig"] == stim["clean"] == 0.0


def test_winter_rooms_are_the_deep_ones(monkeypatch):
    floors = {0: 100, 1: 130, 2: 160, 3: 200}
    nest = types.SimpleNamespace(floor=[(0, floors[0])],
                                 rooms=[{"floor": [(0, floors[i])]} for i in (1, 2, 3)])
    col = types.SimpleNamespace(nest=nest, winter=True, rng=random.Random(1),
                                pantries=lambda: [3], finished=lambda: [1, 2, 3],
                                workers=[], home=lambda: 0)
    monkeypatch.setattr(WK, "rest_cells", lambda c, i: [(0, floors[i])])
    a = types.SimpleNamespace()
    got = set()
    for _ in range(100):
        WK.pick_room(a, col)
        got.add(a.room)
    assert got == {1, 2}
