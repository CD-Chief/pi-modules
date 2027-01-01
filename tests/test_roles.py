import random
import types

import pytest

from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import world as W
from modules.antfarm.nest import Nest

DAY = C.LIFE_DAY_S


def ant(days=0.0, role="idle"):
    return types.SimpleNamespace(age=days * DAY, role=role, keen=False)


def colony(phase="sealed", workers=(), brood=(), opened=False, food=0.0, solid=1.0, items=()):
    w = W.World(1)
    n = Nest()
    n.plug = [(10, 100 + i) for i in range(4)]
    for i, c in enumerate(n.plug):
        w.set_cell(c[0], c[1], W.SPOIL if i < solid * 4 else W.TUNNEL)
    n.opened = opened
    return types.SimpleNamespace(world=w, nest=n, queen=types.SimpleNamespace(phase=phase),
                                 workers=list(workers), brood=list(brood), food=food,
                                 items=list(items))


def larva(fed=0.0):
    return {"stage": "larva", "age": 0.0, "fed": fed, "pile": 0}


def test_dig_needs_an_old_enough_worker():
    assert R.decide(colony(workers=[ant(0.5)]))["dig"] == 0
    assert R.decide(colony(workers=[ant(C.OPEN_AGE_D)]))["dig"] == 1.0
    assert R.decide(colony(workers=[ant(2), ant(5, "test")]))["dig"] == 1.0
    assert R.decide(colony(workers=[ant(5, "test")]))["dig"] == 0


def test_dig_follows_the_plug():
    assert R.decide(colony(workers=[ant(2)], solid=0.5))["dig"] == 0.5
    assert R.decide(colony(workers=[ant(2)], solid=0.0, opened=True))["dig"] == 0
    assert R.decide(colony(phase="digging", workers=[ant(2)]))["dig"] == 0


def test_nurse_stimulus():
    assert R.decide(colony())["nurse"] == 0
    assert R.decide(colony(brood=[larva(1.0)]))["nurse"] == 0
    n = C.NURSE_LARVAE
    assert R.decide(colony(brood=[larva()] * (n // 2)))["nurse"] == 0.5
    assert R.decide(colony(brood=[larva()] * (2 * n + 1)))["nurse"] == 1.0
    c = colony(brood=[larva()] * (2 * n), workers=[ant(1, "nurse"), ant(1, "nurse")])
    assert R.decide(c)["nurse"] == 1.0
    c = colony(brood=[larva()] * n, workers=[ant(1, "nurse"), ant(1, "nurse")])
    assert R.decide(c)["nurse"] == 0.5


def test_grown_larva_with_hunger_draws_nurses():
    g = larva(1.0)
    g["hunger"] = 0.3
    assert R.decide(colony(brood=[g]))["nurse"] > 0
    g2 = larva(1.0)
    g2["hunger"] = 0.0
    assert R.decide(colony(brood=[g2]))["nurse"] == 0


def test_forage_stimulus():
    assert R.decide(colony(food=0.0))["forage"] == 0
    assert R.decide(colony(opened=True, food=0.0))["forage"] == 1.0
    assert R.decide(colony(opened=True, food=C.HONEY_MAX))["forage"] == C.FORAGE_BASE
    assert R.decide(colony(opened=True, food=C.HONEY_MAX / 4))["forage"] == pytest.approx(0.75)


def test_forage_base_and_shelter():
    full = colony(opened=True, food=C.HONEY_MAX)
    assert R.decide(full)["forage"] == C.FORAGE_BASE
    low = colony(opened=True, food=C.HONEY_MAX * 0.1)
    assert R.decide(low)["forage"] == pytest.approx(0.9)
    full.shelter = True
    low.shelter = True
    assert R.decide(full)["forage"] == 0
    assert R.decide(low)["forage"] == 0


def test_engage():
    assert R.engage(0, 0) == 0
    assert R.engage(0, 0.2) == 0
    assert R.engage(0.2, 0.2) == pytest.approx(0.5)
    assert R.engage(1, 0.6) == pytest.approx(1 / 1.36)


def test_prefs_by_age():
    assert R.prefs(0)[0] == "nurse"
    assert R.prefs(C.NURSE_AGE_D)[0] == "dig"
    assert R.prefs(C.DIG_AGE_D + 1)[0] == "forage"


def draws(days, stim, n=2000, seed=7):
    rng = random.Random(seed)
    a = ant(days)
    out = {}
    for _ in range(n):
        r = R.pick_role(a, stim, rng)
        out[r] = out.get(r, 0) + 1
    return out


def test_young_nurse_more_than_old():
    stim = {"nurse": 0.5, "dig": 0.5, "forage": 0.5}
    assert draws(1, stim).get("nurse", 0) > 2 * draws(60, stim).get("nurse", 0)


def test_old_forage_most():
    got = draws(60, {"nurse": 1, "dig": 1, "forage": 1})
    assert max(got, key=got.get) == "forage"


def test_no_stimulus_is_idle():
    assert draws(1, {"nurse": 0, "dig": 0, "forage": 0}) == {"idle": 2000}
    assert draws(60, {"nurse": 0, "dig": 0, "forage": 0}) == {"idle": 2000}


def test_clean_stimulus():
    deep = 200
    for n, want in ((0, 0.0), (2, 0.5), (4, 1.0), (6, 1.0)):
        items = [{"kind": "body", "x": 50, "y": deep, "t": 0.0, "dumped": False}] * n
        assert R.decide(colony(items=items))["clean"] == want


def test_clean_goes_to_middle_aged():
    stim = {"nurse": 0.0, "dig": 0.0, "forage": 0.0, "clean": 1.0}
    rng = random.Random(4)
    mid = ant(days=(C.NURSE_AGE_D + C.DIG_AGE_D) / 2)
    young = ant(days=0.0)
    m = sum(R.pick_role(mid, stim, rng) == "clean" for _ in range(2000))
    y = sum(R.pick_role(young, stim, rng) == "clean" for _ in range(2000))
    assert m > 1300 and m > y
    assert R.prefs(C.NURSE_AGE_D)[1] == "clean"
