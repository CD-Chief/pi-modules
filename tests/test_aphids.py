"""Aphid stems and clusters (phase 11 block 2)."""
import math

import pytest

from modules.antfarm import aphids as AP
from modules.antfarm import config as C
from modules.antfarm import plants as PL


def test_same_seed_same_result():
    a = AP.stems(42)
    b = AP.stems(42)
    assert a == b
    assert AP.clusters(42, a) == AP.clusters(42, b)
    assert AP.stems(7) != a


def test_plants_unchanged_by_module():
    before = (PL.make(42), PL.shrubs(42))
    AP.clusters(42, AP.stems(42))
    assert (PL.make(42), PL.shrubs(42)) == before


@pytest.mark.parametrize("seed", [1, 2, 3, 42])
def test_cluster_count_and_range(seed):
    sts = AP.stems(seed)
    cl, by = AP.clusters(seed, sts)
    assert len(cl) == max(1, round(C.APHID_CLUSTERS * C.GRID_W / 1200))
    assert len({c["stem"] for c in cl}) == len(cl)
    for i, c in enumerate(cl):
        st = sts[c["stem"]]
        assert 0 < c["s"] < st["len"]
        assert by[c["stem"]] == i
        assert C.APHID_N[0] <= len(c["aphids"]) <= C.APHID_N[1]
        path = [AP.point(st, k / 2) for k in range(int(st["len"] * 2) + 1)]
        for dx, dy in c["aphids"]:
            assert min(math.hypot(dx - px, dy - py) for px, py in path) <= 6


def test_point_ends():
    for st in AP.stems(42):
        assert AP.point(st, 0) == st["pts"][0] == (0.0, 0.0)
        tip = AP.point(st, st["len"])
        assert tip == pytest.approx(st["pts"][-1])
        assert AP.point(st, st["len"] + 50) == tip
        assert st["pts"][-1][1] < 0
