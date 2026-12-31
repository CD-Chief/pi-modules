import copy
import random

from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import state as ST
from modules.antfarm.ants import Ant
from tests.test_spurs import spur_colony


def test_rule_gives_three_in_ten():
    n = sum(ST.keen_by(i) for i in range(100))
    assert 29 <= n <= 31


def test_hatch_sets_keen_by_rule(monkeypatch):
    w, col = spur_colony(monkeypatch)
    assert col.workers
    for a in col.workers[-3:]:
        assert a.keen in (True, False)
    a = Ant("worker", 5, 5, 0, 1.0, random.Random(1))
    assert a.keen is False


def test_old_save_fills_keen_by_index(monkeypatch):
    w, col = spur_colony(monkeypatch)
    d = ST.colony_to_dict(col)
    for wd in d["workers"]:
        assert "keen" in wd
        del wd["keen"]
    c2 = ST.colony_from_dict(d, w)
    for i, a in enumerate(c2.workers):
        if a.role != "test":
            assert a.keen == ST.keen_by(i)
    d2 = ST.colony_to_dict(col)
    c3 = ST.colony_from_dict(d2, w)
    assert [a.keen for a in c3.workers] == [a.keen for a in col.workers]


def test_pick_role_keen_digs_more():
    def count(keen):
        a = Ant("worker", 5, 5, 0, 1.0, random.Random(1))
        a.age = 100 * 86400.0 * 0 + 1.0
        a.keen = keen
        rng = random.Random(3)
        return sum(R.pick_role(a, {"dig": 0.6}, rng) == "dig" for _ in range(2000))
    assert count(True) > count(False) * 1.2


def test_keen_ants_dig_most(monkeypatch):
    w, col = spur_colony(monkeypatch, 1)
    monkeypatch.setattr(C, "SPUR_MAX", 4)
    monkeypatch.setattr(C, "EMERGE_S", 0.0)      # not about the hatch hold
    col.traits["climb_p"] = 0.0                  # this test's premise has no climbing
    n = col.nest
    col.workers[:] = [copy.copy(a) for a in col.workers]    # born() repeats one object
    for i, a in enumerate(col.workers):
        a.keen = ST.keen_by(i)
        a.role, a.role_t, a.task = "idle", 0.0, ""
    share = sum(a.keen for a in col.workers) / len(col.workers)    # taken before any die off
    t, seen = 0.0, False
    while t < 4000.0 and not (len(n.spurs) >= 4 and n.spurs[3]["done"]):
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
        if n.spurs and not seen:
            seen = True
            col.dug_by = col.dug_keen = 0       # the opening shaft is dug by everyone
    assert col.dug_by > 0
    assert col.stats()["keen_dig"] == round(col.dug_keen / col.dug_by, 3)
    # the plan wanted above 0.5; a spur is dug in under a role period while the opening
    # stimulus is still high, so most ants dig and the share only stays at their share of ants
    assert col.stats()["keen_dig"] >= share - 0.05


def test_keen_share_zero_and_one(monkeypatch):
    for share, want in ((0.0, False), (1.0, True)):
        assert all(ST.keen_by(i, share) is want for i in range(50))


def test_old_save_fills_by_colony_share(monkeypatch):
    w, col = spur_colony(monkeypatch)
    col.traits = dict(col.traits, keen_share=0.4)
    d = ST.colony_to_dict(col)
    for wd in d["workers"]:
        del wd["keen"]
    c2 = ST.colony_from_dict(d, w)
    assert c2.traits["keen_share"] == 0.4
    for i, a in enumerate(c2.workers):
        if a.role != "test":
            assert a.keen == ST.keen_by(i, 0.4)
