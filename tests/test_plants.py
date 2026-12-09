import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import plants  # noqa: E402
from modules.antfarm import world as W  # noqa: E402


def test_same_seed_same_plants_other_seed_differs():
    assert plants.make(42) == plants.make(42)
    assert plants.make(42) != plants.make(43)


def test_counts_per_400_columns():
    ps = plants.make(42)
    k = C.GRID_W / 400
    for kind_set, per in ((("clump",), C.PLANT_CLUMPS_PER_400),
                          (("tuft",), C.PLANT_TUFTS_PER_400),
                          (("clover", "rosette"), C.PLANT_LOW_PER_400)):
        n = sum(1 for p in ps if p["kind"] in kind_set)
        assert per * k * 0.7 <= n <= per * k * 1.3


def test_no_root_near_the_sides():
    for seed in (1, 2, 42):
        for p in plants.make(seed):
            x0, x1 = p["roots"]
            assert x0 >= C.PLANT_EDGE and x1 < C.GRID_W - C.PLANT_EDGE
            assert x0 <= p["x"] <= x1 + 1 or p["kind"] in ("clump", "tuft")


def test_blade_sizes_in_ranges():
    for p in plants.make(42):
        if p["kind"] == "clump":
            assert C.PLANT_CLUMP_BLADES[0] <= len(p["blades"]) <= C.PLANT_CLUMP_BLADES[1]
            for b in p["blades"]:
                assert 2 * C.PLANT_BLADE_W[0] <= b["w"] <= 2 * C.PLANT_BLADE_W[1]
                assert 2 * C.PLANT_BLADE_H[0] <= b["h"] <= 2 * C.PLANT_BLADE_H[1]
                assert 0 <= b["shade"] <= 3
            hs = [b["h"] for b in p["blades"]]
            assert hs == sorted(hs, reverse=True)
        elif p["kind"] == "tuft":
            for b in p["blades"]:
                assert 2 * C.PLANT_TUFT_H[0] <= b["h"] <= 2 * C.PLANT_TUFT_H[1]


def test_blade_outline_shape():
    b = {"dx": 0, "w": 12, "h": 200, "lean": 30, "shade": 1}
    poly, mid = plants.blade_outline(b, 100, 500)
    assert len(poly) == 17 and len(mid) == 8
    assert poly[0] == (94, 500) and poly[-1] == (106, 500)      # base corners, symmetric
    assert poly[0][0] + poly[-1][0] == 200
    tip = (130, 300)
    assert min(poly, key=lambda q: q[1]) == tip and tip in poly
    assert mid[0] == (100, 500)
    assert all(q[1] <= 500 for q in poly)


def _world_with_plant():
    w = W.World(42)
    p = next(p for p in plants.make(42) if p["kind"] == "clump")
    return w, p


def test_shown_follows_the_top_cell():
    w, p = _world_with_plant()
    assert plants.shown(w, p)
    x = p["roots"][0]
    top = int(w.surface[x])
    old = int(w.cells[top, x])
    w.set_cell(x, top - 1, W.SPOIL)
    w.surface[x] = top - 1
    assert not plants.shown(w, p)
    w.set_cell(x, top - 1, W.AIR)
    w.surface[x] = top
    assert plants.shown(w, p) and old == W.GRASS
    w.set_cell(x, top, W.TUNNEL)
    assert not plants.shown(w, p)
