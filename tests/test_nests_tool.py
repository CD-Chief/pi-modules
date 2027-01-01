import json
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import nests                                    # noqa: E402
from modules.antfarm import config as C         # noqa: E402
from modules.antfarm import world as W          # noqa: E402


def carve(w, cells):
    for x, y in cells:
        w.set_cell(x, y, W.TUNNEL)


def room(cells, shape="hall", seed=None, tunnel=0):
    sx, sy = seed
    return {"cells": list(cells), "done": True, "shape": shape, "seed": (sx, sy),
            "tunnel": tunnel}


@pytest.fixture
def world():
    return W.World(3)


def box(x0, y0, w, h):
    return [(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w)]


def test_fill_rectangle_and_lobed(world):
    y = world.surface[100] + 30
    rect = box(100, y, 10, 5)
    carve(world, rect)
    lobed = [c for c in box(200, y, 10, 5) if (c[0] - 200) % 3 != 1 or c[1] == y]
    carve(world, lobed)
    f1 = nests.room_fill(world, room(rect, seed=(105, y + 2)))
    f2 = nests.room_fill(world, room(lobed, seed=(205, y + 2)))
    assert f1[0] == 1.0 and f1[1] == 5
    assert f2[0] < 0.9


def rows_for(counts):
    return [{"m_workers": n, "m_dug": n * 10, "m_room_cells": n * 5, "m_queen_age_d": n}
            for n in counts]


def test_metrics_steps_and_open_cells(world):
    y = world.surface[300] + 20
    r = room(box(300, y, 8, 4), seed=(304, y + 2))
    carve(world, r["cells"])
    nest = SimpleNamespace(x0=299, x1=301, rooms=[r], exits=[])
    m = nests.metrics(world, nest, rows_for(range(0, 61, 5)))
    assert m["workers"] == 60 and m["rooms"] == 1 and m["shapes"] == ["hall"]
    assert m["steps"]["20"] == {"dug": 200, "room_cells": 100}
    assert m["steps"]["60"]["dug"] == 600
    cells = nests.open_cells(world, nest)
    assert len(cells) == 32
    assert cells[0][0] == 300 - 300      # shifted to the entrance column


def test_map_written_with_world_size(world, tmp_path):
    pg = pytest.importorskip("pygame")
    y = world.surface[300] + 20
    r = room(box(300, y, 8, 4), seed=(304, y + 2))
    carve(world, r["cells"])
    nest = SimpleNamespace(x0=299, x1=301, rooms=[r], exits=[])
    p = tmp_path / "m" / "nest.png"
    nests.draw_map(world, nest, str(p))
    assert pg.image.load(str(p)).get_size() == (C.GRID_W, C.GRID_H)


def good(seed, shift=0, shapes=("hall", "gallery"), fills=(0.7, 0.8), heights=(5, 7)):
    return {"seed": seed, "workers": 60, "rooms": len(shapes), "shapes": list(shapes),
            "fill": list(fills), "heights": list(heights),
            "cells": [[x + shift, 5] for x in range(100)],
            "steps": {"20": {"dug": 100, "room_cells": 100},
                      "40": {"dug": 200, "room_cells": 150},
                      "60": {"dug": 300, "room_cells": 200}}}


def names(worlds):
    return {n: ok for n, ok, _d in nests.checks(worlds)}


def test_all_pass():
    assert all(names([good(1), good(2, 500, ("hall",)), good(3, 900, ("gallery", "hall"))]).values())


def test_identical_worlds_fail_different():
    r = names([good(1), good(2)])
    assert not r["different"] and r["workers"] and r["grows"]


def test_rectangle_fails_irregular():
    a = good(1, fills=(1.0,), heights=(5,))
    assert not names([a, good(2, 500, ("hall",))])["irregular"]


def test_flat_dug_fails_grows():
    a = good(1)
    a["steps"]["40"]["dug"] = 100
    assert not names([a, good(2, 500, ("hall",))])["grows"]


def test_room_cells_must_grow():
    a = good(1)
    a["steps"]["60"]["room_cells"] = 120
    assert not names([a, good(2, 500, ("hall",))])["grows"]


def test_59_workers_fail(tmp_path):
    a = good(1)
    a["workers"] = 59
    assert not names([a, good(2, 500, ("hall",))])["workers"]


def test_judge_exit_codes(tmp_path):
    dirs = []
    for i, m in enumerate([good(1), good(2, 500, ("hall",))]):
        d = tmp_path / str(i)
        d.mkdir()
        (d / "nest.json").write_text(json.dumps(m))
        dirs.append(str(d))
    assert nests.judge(dirs) == 0
    assert nests.main(["x", "judge", dirs[0]]) == 2


def test_same_signature_but_low_overlap_passes():
    # same shapes and heights, jaccard 0 (under JACCARD_LOW): different worlds
    assert names([good(1), good(2, 500), good(3, 900)])["different"]


def test_overlap_between_low_and_max_needs_a_new_signature():
    a, b = good(1), good(2, 40)          # jaccard 60/140 = 0.43: same signature fails
    assert not names([a, b])["different"]
    b = good(2, 40, heights=(6, 7))
    assert names([a, b])["different"]


def test_camera_is_one_line_in_frame_pixels(monkeypatch, capsys, world):
    import main
    nest = SimpleNamespace(x0=299, x1=301)
    monkeypatch.setattr(nests, "load", lambda d: (world, nest, []))
    assert nests.main(["nests.py", "camera", "x"]) == 0
    out = capsys.readouterr().out
    assert len(out.strip().splitlines()) == 1
    z, x, y = (int(v) for v in out.strip().split(","))
    assert z == 1 and x == 300 * C.SCALE + C.SCALE // 2
    assert main.parse_args(["--camera", out.strip()]).camera


def test_exit_metrics(world):
    slant = [(300 + r // 3 + i, 80 - r) for r in range(20) for i in range(C.TUNNEL_W)]
    nest = SimpleNamespace(x0=299, x1=301, rooms=[], exits=[{"cells": slant}],
                           spurs=[{"cells": slant[:8], "done": True, "climb": True, "why": "stone"}])
    rows = [{"m_mouth_n": 40}] * 5 + [{"m_mouth_n": 3}] * 60 + [{}] * 40
    m = nests.metrics(world, nest, rows)
    assert m["climb_ends"] == 1 and m["why"] == ["stone"] and m["straight"] == 1
    assert m["mouth_n"] == 3
    assert "why stone" in nests.line(m)


def test_straight_or_crowded_mouth_fails_exits():
    other = good(2, 500, ("hall",))
    assert names([good(1), other])["exits"]           # older json without the keys
    assert not names([dict(good(1), straight=1), other])["exits"]
    assert not names([dict(good(1), mouth_n=6), other])["exits"]


def test_a_save_without_a_nest_is_measured(tmp_path):
    """A run may end just after a new queen landed."""
    import random
    from modules.antfarm import state
    from modules.antfarm.colony import Colony
    w = W.World(3)
    col = Colony(w, random.Random(3))
    assert col.nest is None
    base = tmp_path / "antfarm"
    base.mkdir()
    (base / "save.json").write_text(json.dumps(state.snapshot(w, col, 0.0)))
    (base / "stats.jsonl").write_text(json.dumps({"m_workers": 0}) + "\n")
    m = nests.measure(str(tmp_path), str(tmp_path / "out"))
    assert m["rooms"] == 0 and m["cells"] is not None
