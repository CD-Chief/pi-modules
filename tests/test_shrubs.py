import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import plants  # noqa: E402

SEEDS = (1, 2, 3, 42)


def test_plants_make_unchanged_by_shrubs():
    ps = plants.make(42)
    assert (len(ps), ps[0]["x"], ps[-1]["x"]) == (108, 32, 1056)


def test_same_seed_same_list_other_seed_differs():
    assert plants.shrubs(42) == plants.shrubs(42)
    assert plants.shrubs(42) != plants.shrubs(43)


@pytest.mark.parametrize("seed", SEEDS)
def test_count_gap_sides_forms(seed):
    ss = plants.shrubs(seed)
    assert len(ss) == max(1, round(C.GRID_W * C.SHRUBS_PER_400 / 400)) == 4
    assert {s["form"] for s in ss} == {"bush", "sapling", "twigs"}
    xs = sorted(s["x"] for s in ss)
    for a, b in zip(xs, xs[1:]):
        assert b - a >= C.SHRUB_GAP
    assert xs[0] >= C.PLANT_EDGE + 40 and xs[-1] < C.GRID_W - C.PLANT_EDGE - 40


@pytest.mark.parametrize("seed", SEEDS)
def test_sizes_and_points_inside(seed):
    rng = {"bush": C.SHRUB_BUSH_H, "sapling": C.SHRUB_SAPLING_H, "twigs": C.SHRUB_TWIGS_H}
    for s in plants.shrubs(seed):
        lo, hi = rng[s["form"]]
        assert lo <= s["h"] <= hi
        for dx, dy, r, shade in s["leaves"]:
            assert abs(dx) + r <= s["reach"] and -dy + r <= s["h"] and 0 <= shade <= 2
        for st in s["stems"]:
            for dx, dy in st["pts"]:
                assert abs(dx) <= s["reach"] and -s["h"] <= dy <= 0
        assert C.SHRUB_ROOTS[0] <= sum(1 for ln in s["root_lines"] if ln["pts"][0] == (0, 0)) \
            <= C.SHRUB_ROOTS[1]
        x0, y0, x1, y1 = s["root_box"]
        for ln in s["root_lines"]:
            assert len(ln["w"]) == len(ln["pts"]) - 1
            for dx, dy in ln["pts"]:
                assert x0 <= dx <= x1 and 0 <= dy <= y1
        assert C.SHRUB_ROOT_DEPTH[0] <= y1 - 2 <= C.SHRUB_ROOT_DEPTH[1]
