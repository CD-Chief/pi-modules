"""Deaths from each individual's own state, with chances (phase 3 block 6)."""
import random
import types

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import store as ST


@pytest.fixture(autouse=True)
def short_days(monkeypatch):
    monkeypatch.setattr(C, "LIFE_DAY_S", 20.0)


def larva(age_d=0.0):
    return {"stage": "larva", "age": age_d * C.LIFE_DAY_S, "fed": 0.0, "pile": 0,
            "hunger": 0.0, "neglect": 0.0}


class Bare(ST.Larder):
    """A colony with only what brood.py reads, and a store."""

    def __init__(self, food, **kw):
        self.larder()
        self.food = food
        vars(self).update(kw)


def colony(items, seed=1, phase="sealed", reserve=1.0, nurses=0, food=0.0, born=0):
    q = types.SimpleNamespace(phase=phase, reserve=reserve, x=0, y=0)
    workers = [types.SimpleNamespace(role="nurse", task="feed", crop=1.0) for _ in range(nurses)] + \
        [types.SimpleNamespace(role="forage", task="", crop=0.0) for _ in range(born)]
    return Bare(brood=items, brood_acc=0.0, queen=q, workers=workers,
                                 food=food, rng=random.Random(seed), nest=None,
                                 dead_eggs=0, dead_larvae=0, dead_pupae=0, food_back=0.0,
                                 food_used=0.0, nurse_food=0.0)


def refill(col):
    """Nurses feed from their crops; keep each crop full (the store is not modelled here)."""
    for a in col.workers:
        if a.task == "feed":
            a.crop = 1.0


def days_until_gone(col, limit_d):
    t = 0.0
    while col.brood and t < limit_d * C.LIFE_DAY_S:
        B.step(col, C.BROOD_STEP_S)
        t += C.BROOD_STEP_S
    return t / C.LIFE_DAY_S


def test_chance_uses_the_rate():
    rng = random.Random(3)
    n = sum(B.chance(rng, 1.0, 1.0) for _ in range(4000))
    assert abs(n / 4000 - (1 - 2.718281828 ** -1)) < 0.03
    assert not B.chance(rng, 0.0, 1.0) and not B.chance(None, 1.0, 1.0)


def test_new_egg_fields():
    e = B.new_egg()
    assert e["hunger"] == 0.0 and e["neglect"] == 0.0


@pytest.mark.parametrize("seed", range(1, 21))
def test_unfed_larvae_die_between_days_3_and_8(seed):
    col = colony([larva()], seed=seed, phase="digging")
    d = days_until_gone(col, 8.0)
    assert not col.brood and d >= 3.0
    assert col.dead_larvae == 1


def test_fed_larvae_never_die():
    for seed in range(1, 6):
        col = colony([larva(), larva(5.0), larva(10.0)], seed=seed)
        t = 0.0
        while t < 10 * C.LIFE_DAY_S:
            B.step(col, C.BROOD_STEP_S)
            t += 1
        assert col.dead_larvae == 0
        assert all(b["hunger"] < 0.5 for b in col.brood if b["stage"] == "larva")


def test_hungriest_first_keeps_the_oldest_alive():
    items = [larva(i * 0.1) for i in range(C.NURSE_LARVAE + 3)]
    oldest = items[-1]
    col = colony(items, phase="colony", nurses=1, food=1.0, born=1)
    for _ in range(int(12 * C.LIFE_DAY_S)):
        refill(col)
        B.step(col, C.BROOD_STEP_S)
    assert oldest in col.brood


def test_food_back_open_goes_to_food():
    col = colony([larva()], phase="colony", food=0.5, born=1)
    days_until_gone(col, 20.0)
    assert col.dead_larvae == 1
    assert col.food == pytest.approx(0.5 + C.LARVA_FOOD_BACK)
    assert col.food_back == pytest.approx(C.LARVA_FOOD_BACK)


def test_food_back_sealed_goes_to_reserve():
    col = colony([larva()], phase="sealed", reserve=C.FEED_MIN_RESERVE)
    days_until_gone(col, 20.0)
    assert col.dead_larvae == 1
    assert col.queen.reserve == pytest.approx(C.FEED_MIN_RESERVE + C.LARVA_FOOD_BACK)


def test_food_back_no_one_left():
    col = colony([larva()], phase="dead", reserve=0.5)
    days_until_gone(col, 20.0)
    assert col.dead_larvae == 1 and col.food_back == 0.0 and col.queen.reserve == 0.5


def test_food_and_reserve_stay_in_bounds():
    col = colony([larva() for _ in range(20)], phase="colony", food=C.FOOD_MAX, born=1)
    days_until_gone(col, 20.0)
    assert col.food <= C.FOOD_MAX
    col = colony([larva() for _ in range(20)], phase="digging", reserve=1.0)
    days_until_gone(col, 20.0)
    assert col.queen.reserve <= 1.0


# Care for eggs and pupae.

def item(stage, age_d=0.0):
    return {"stage": stage, "age": age_d * C.LIFE_DAY_S, "fed": 0.0, "pile": 0,
            "hunger": 0.0, "neglect": 0.0}


@pytest.mark.parametrize("seed", range(1, 21))
def test_untended_eggs_and_pupae_rot(seed):
    col = colony([item("egg"), item("pupa")], seed=seed, phase="dead")
    t = 0.0
    while col.brood and t < 14 * C.LIFE_DAY_S:
        B.step(col, C.BROOD_STEP_S)
        t += C.BROOD_STEP_S
        if t < 1.0 * C.LIFE_DAY_S:
            assert len(col.brood) == 2
    assert not col.brood
    assert col.dead_eggs == 1 and col.dead_pupae == 1


@pytest.mark.parametrize("phase,born", [("sealed", 0), ("colony", 0), ("dead", 1)])
def test_tended_eggs_and_pupae_never_rot(phase, born):
    for seed in range(1, 6):
        col = colony([item("egg"), item("pupa")], seed=seed, phase=phase, born=born)
        for _ in range(int(10 * C.LIFE_DAY_S)):
            B.step(col, C.BROOD_STEP_S)
        assert col.dead_eggs == 0 and col.dead_pupae == 0
        assert all(b["neglect"] == 0.0 for b in col.brood)


def test_due_pupa_waits_for_a_carer(monkeypatch):
    monkeypatch.setattr(C, "BROOD_ROT_D", 0.0)
    col = colony([item("pupa", C.PUPA_D + 1)], phase="dead")
    out, _ = B.step(col, 5.0)
    assert not out and len(col.brood) == 1
    col.workers.append(types.SimpleNamespace(role="forage"))
    out, _ = B.step(col, 1.0)
    assert len(out) == 1 and not col.brood


def test_dead_pupa_leaves_a_case_cleaners_fetch(monkeypatch):
    from modules.antfarm.roles import refuse_inside
    from test_midden import cleaners
    w, col = cleaners(monkeypatch, 1)
    workers, q = col.workers, col.queen
    phase = q.phase
    col.workers, q.phase = [], "dead"
    col.brood = [item("pupa")]
    col.brood[0]["neglect"] = 1.0
    monkeypatch.setattr(C, "BROOD_ROT_D", 1e6)
    B.step(col, C.BROOD_STEP_S)
    assert not col.brood and col.dead_pupae == 1
    cases = [it for it in col.items if it["kind"] == "case"]
    assert len(cases) == 1 and not cases[0]["dumped"]
    stand = {(x, y) for x, y, _ in col.pile_stand()}
    assert (cases[0]["x"], cases[0]["y"]) in stand
    monkeypatch.setattr(C, "BROOD_ROT_D", 0.5)
    col.workers, q.phase = workers, phase
    for _ in range(20000):
        col.update(0.5)
        for a in col.workers:
            a.hunger = 0.0
        if not refuse_inside(col):
            break
    assert not refuse_inside(col)
    assert not any(it is cases[0] for it in col.items)     # picked up and carried out


# Feeding order (phase 3 block 7): danger first, then oldest.

def test_danger_is_fed_before_an_older_larva():
    old = larva(10.0)
    young = larva(1.0)
    young["hunger"] = C.LARVA_DANGER
    old["hunger"] = C.LARVA_DANGER - 0.1
    assert B.feed_order([old, young]) == [young, old]


def test_outside_danger_oldest_first():
    a, b = larva(1.0), larva(5.0)
    a["hunger"] = 0.4
    b["hunger"] = 0.1
    assert B.feed_order([a, b]) == [b, a]



def _raise(n_larvae, seed, days=40):
    """n fresh larvae, 1 nurse, food kept at 1. Returns (pupated, starved)."""
    col = colony([larva() for _ in range(n_larvae)], seed=seed, phase="colony",
                 nurses=1, food=1.0, born=1)
    came_out = 0
    for _ in range(int(days * C.LIFE_DAY_S / C.BROOD_STEP_S)):
        col.food = 1.0
        refill(col)
        out, _ = B.step(col, C.BROOD_STEP_S)
        came_out += len(out)
    pupae = sum(1 for b in col.brood if b["stage"] == "pupa")
    return came_out + pupae, col.dead_larvae


@pytest.mark.parametrize("seed", range(1, 6))
def test_one_nurse_raises_a_brood_at_the_colony_limit(seed):
    """At the colony's own limit (BROOD_PER_NURSE per nurse) every larva grows up."""
    pupated, starved = _raise(C.BROOD_PER_NURSE, seed)
    assert (pupated, starved) == (C.BROOD_PER_NURSE, 0)


@pytest.mark.parametrize("seed", range(1, 6))
def test_one_nurse_with_30_larvae_still_raises_some(seed):
    """Far past the limit, danger-first then oldest still brings larvae through
    (block 6's hungriest-first brought none)."""
    pupated, _ = _raise(30, seed)
    assert pupated >= 1
