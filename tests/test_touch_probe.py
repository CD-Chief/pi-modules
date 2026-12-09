import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import touch_probe as tp  # noqa: E402


def ev(t, kind, fid=None, touch=None):
    return {"t": t, "type": kind, "finger_id": fid, "x": 0.5, "y": 0.5,
            "num_fingers": None, "touch": touch}


TWO = [ev(0, "FINGERDOWN", 1), ev(0.1, "FINGERDOWN", 2), ev(0.2, "FINGERMOTION", 1),
       ev(0.3, "FINGERUP", 1), ev(0.4, "FINGERUP", 2), ev(0.5, "FINGERDOWN", 3),
       ev(0.6, "FINGERUP", 3), ev(0.6, "MOUSEBUTTONDOWN", touch=True)]


def test_two_fingers_pinch_yes():
    s = tp.summarize(TWO)
    assert s["max_fingers"] == 2 and s["pinch"] == "yes"
    assert s["finger_events"] == 7 and s["mouse_events"] == 1 and s["mouse_touch"] == 1


def test_mouse_only_pinch_no():
    s = tp.summarize([ev(0, "MOUSEBUTTONDOWN"), ev(0.1, "MOUSEMOTION"), ev(0.2, "MOUSEBUTTONUP")])
    assert s["pinch"] == "no" and s["max_fingers"] == 0 and s["mouse_touch"] == 0


def test_main_writes_lines(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    out = tmp_path / "p.jsonl"
    s = tp.main(["--seconds", "0", "--out", str(out)], events=TWO)
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(lines) == len(TWO) and lines[1]["finger_id"] == 2
    assert s["pinch"] == "yes"
