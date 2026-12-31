import json
import os
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import state
from modules.antfarm import traits as TR
from modules.antfarm.colony import Colony
from modules.antfarm.world import World

ROOT = os.path.join(os.path.dirname(__file__), "..")
SAVE = os.path.join(ROOT, "tests", "data", "save-400x240.json.gz")


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setattr(C, "TRAITS_ON", True)


def test_base_is_today():
    b = TR.base()
    assert b == {"exit_at": [40, 55], "climb_p": 0.04, "follow_climb": 1.0, "pantry_base": 7,
                 "pantry_hw": 12, "gallery_depth": 45, "grow_exp": 4.0,
                 "lay_pace": 1.0, "scout_p": C.SCOUT_P, "trip_len": 1.0, "keen_share": C.KEEN_SHARE}


def test_roll_deterministic_and_in_range():
    assert TR.roll(5) == TR.roll(5)
    rolls = [TR.roll(s) for s in range(50)]
    assert {len(t["exit_at"]) for t in rolls} == {0, 1, 2, 3}
    assert len({round(t["climb_p"], 6) for t in rolls}) >= 10
    for t in rolls:
        assert t["exit_at"] == sorted(t["exit_at"])
        assert all(isinstance(v, int) for v in t["exit_at"])
        assert C.TRAIT_CLIMB_P[0] <= t["climb_p"] <= C.TRAIT_CLIMB_P[1]
        assert C.TRAIT_FOLLOW_CLIMB[0] <= t["follow_climb"] <= C.TRAIT_FOLLOW_CLIMB[1]
        assert C.TRAIT_PANTRY_BASE[0] <= t["pantry_base"] <= C.TRAIT_PANTRY_BASE[1]
        assert C.TRAIT_PANTRY_HW[0] <= t["pantry_hw"] <= C.TRAIT_PANTRY_HW[1]
        assert C.TRAIT_GALLERY_DEPTH[0] <= t["gallery_depth"] <= C.TRAIT_GALLERY_DEPTH[1]
        assert C.TRAIT_GROW_EXP[0] <= t["grow_exp"] <= C.TRAIT_GROW_EXP[1]
        for k, rng in (("lay_pace", C.TRAIT_LAY_PACE), ("scout_p", C.TRAIT_SCOUT_P),
                       ("trip_len", C.TRAIT_TRIP_LEN), ("keen_share", C.TRAIT_KEEN_SHARE)):
            assert rng[0] <= t[k] <= rng[1]
    for k in ("lay_pace", "scout_p", "trip_len", "keen_share"):
        assert len({round(t[k], 6) for t in rolls}) >= 10


def test_block6_values_unchanged_by_block7():
    for s in (3, 21):
        r = random.Random(s ^ 0x7A175)
        n = r.choices(range(len(C.TRAIT_EXIT_WEIGHTS)), weights=C.TRAIT_EXIT_WEIGHTS)[0]
        at = []
        for k in range(n):
            at.append(r.randint(*C.TRAIT_EXIT_FIRST) if k == 0 else at[-1] + r.randint(*C.TRAIT_EXIT_STEP))
        old = {"exit_at": at, "climb_p": r.uniform(*C.TRAIT_CLIMB_P),
               "follow_climb": r.uniform(*C.TRAIT_FOLLOW_CLIMB),
               "pantry_base": r.randint(*C.TRAIT_PANTRY_BASE), "pantry_hw": r.randint(*C.TRAIT_PANTRY_HW),
               "gallery_depth": r.randint(*C.TRAIT_GALLERY_DEPTH),
               "grow_exp": r.uniform(*C.TRAIT_GROW_EXP)}
        t = TR.roll(s)
        assert {k: t[k] for k in old} == old
        assert r.uniform(*C.TRAIT_LAY_PACE) == t["lay_pace"]


def test_block6_save_gets_the_four_from_the_roll():
    w = World(11)
    c = Colony(w, random.Random(2))
    d = state.colony_to_dict(c)
    d["traits"] = {k: v for k, v in TR.roll(11).items()
                   if k not in ("lay_pace", "scout_p", "trip_len", "keen_share")}
    c2 = state.colony_from_dict(json.loads(json.dumps(d)), w)
    for k in ("lay_pace", "scout_p", "trip_len", "keen_share"):
        assert c2.traits[k] == TR.roll(11)[k]


def _lay_gap(phase, pace):
    from modules.antfarm import brood as B
    w = World(1)
    col = Colony(w, random.Random(1))
    col.traits = dict(TR.base(), lay_pace=pace)
    q = col.queen
    q.phase = phase
    q.task, q.timer = "lay", 0.0
    q.reserve = 1.0
    q.x, q.y = col.queen.x, col.queen.y
    before = B.day(q)
    q.update(0.1, w, random.Random(5), col)
    return q.next_lay - before


def test_lay_pace_scales_open_interval_only():
    gap = _lay_gap("colony", 2.0)
    assert 1.0 <= gap <= 2.0 + 0.01
    sealed = _lay_gap("sealed", 2.0)
    assert sealed <= C.LAY_EVERY_D[1] + 0.01


def test_roll_leaves_global_random_alone():
    random.seed(1)
    a = random.random()
    random.seed(1)
    TR.roll(3)
    assert random.random() == a


def test_fill_saved_wins_and_missing_rolls():
    t = TR.fill({"climb_p": 0.5}, 7)
    assert t["climb_p"] == 0.5
    assert t["grow_exp"] == TR.roll(7)["grow_exp"]


def test_bare_colony_gets_base():
    c = Colony(World(1), random.Random(1))
    assert c.traits == TR.base()


def test_round_trip_and_old_save_rolls_once():
    w = World(11)
    c = Colony(w, random.Random(2))
    c.traits = TR.roll(11)
    d = state.colony_to_dict(c)
    assert d["traits"] == c.traits
    c2 = state.colony_from_dict(json.loads(json.dumps(d)), w)
    assert c2.traits == c.traits
    del d["traits"]
    c3 = state.colony_from_dict(json.loads(json.dumps(d)), w)
    assert c3.traits == TR.roll(11)
    d3 = state.colony_to_dict(c3)
    c4 = state.colony_from_dict(json.loads(json.dumps(d3)), w)
    assert c4.traits == c3.traits


def test_saved_dict_missing_key_gets_rolled_one():
    w = World(11)
    c = Colony(w, random.Random(2))
    d = state.colony_to_dict(c)
    d["traits"] = {"climb_p": 0.03}
    c2 = state.colony_from_dict(json.loads(json.dumps(d)), w)
    assert c2.traits["climb_p"] == 0.03
    assert c2.traits["grow_exp"] == TR.roll(11)["grow_exp"]


def test_tool_prints_line(capsys):
    import sys
    sys.path.insert(0, ROOT)
    from tools import traits as tool
    tool.main([SAVE])
    out = capsys.readouterr().out
    assert "climb_p=" in out
