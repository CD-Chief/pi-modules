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
                 "pantry_hw": 12, "gallery_depth": 45, "grow_exp": 4.0}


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
