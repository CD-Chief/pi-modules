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
    assert out["before"]["workers"] > 0 and {"pieces", "honey", "cap", "need"} <= set(out["after"])


def test_the_next_winter(monkeypatch):
    import pantry
    from modules.antfarm import seasons as SE
    monkeypatch.setattr(C, "SEASONS_ON", True)
    for t in (0.0, 5e5, 2e6):
        at = pantry.winter_t(t)
        assert at > t and SE.at(at + 1.0)[0] == "winter" and SE.at(at - 1.0)[0] == "autumn"
