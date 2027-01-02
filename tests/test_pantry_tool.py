"""tools/pantry.py and the store's stats (phase 19 block 2)."""
import json
import os
import sys

from modules.antfarm import config as C
from modules.antfarm import state

from test_opening import fast, opened_colony

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))


def test_stats(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 1.0
    s = col.stats()
    assert s["pieces"] == 0 and s["honey"] == s["food"] == 1.0
    assert s["food_rooms"] == 0 and s["store_cap"] > C.HONEY_MAX


def test_it_reads_a_save_and_leaves_it_alone(monkeypatch, tmp_path):
    import pantry
    monkeypatch.setattr(C, "SEASONS_ON", True)
    fast(monkeypatch)
    w, col = opened_colony(1)
    path = tmp_path / "save.json"
    path.write_text(json.dumps(state.snapshot(w, col, 0.0)))
    was = path.read_bytes()
    out = pantry.run(str(path), 60.0, say=lambda *a: None)
    assert path.read_bytes() == was
    assert out["before"]["workers"] > 0 and {"pieces", "honey", "cap", "need", "drops", "pots", "pot_honey", "pot_fills",
                                               "pot_drinks"} <= set(out["after"])


def test_it_counts_by_kind(monkeypatch):
    import pantry
    from modules.antfarm import store as ST
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 0.0
    real = (ST.add, ST.found, ST._bite)
    with pantry.tally(col) as kinds:
        load = ST.found(1, {"kind": "seed", "x": 1, "y": 1, "left": 1, "t": 0.0})
        assert ST.add(col, load)
        ST.eat(col, C.FOOD_LOAD)
        a = col.workers[0]
        a.load = dict(load, kind="grub")
        col.kill(a, "age")
    assert kinds["carried"] == kinds["put_down"] == kinds["eaten"] == {"seed": 1}
    assert kinds["lost"] == {"grub": 1} and kinds["fed"] == {}
    assert (ST.add, ST.found, ST._bite) == real and "kill" not in vars(col)


def test_the_next_winter(monkeypatch):
    import pantry
    from modules.antfarm import seasons as SE
    monkeypatch.setattr(C, "SEASONS_ON", True)
    for t in (0.0, 5e5, 2e6):
        at = pantry.winter_t(t)
        assert at > t and SE.at(at + 1.0)[0] == "winter" and SE.at(at - 1.0)[0] == "autumn"
