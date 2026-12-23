"""Aphid stems and clusters (phase 11 block 2)."""
import math
import random

import pytest

from modules.antfarm import aphids as AP
from modules.antfarm import config as C
from modules.antfarm import plants as PL
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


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


def make_col(seed=3):
    w = W.World(seed)
    return w, Colony(w, random.Random(seed))


def test_refill_caps_at_max():
    w, col = make_col()
    col.aphid_dew[0] = 0.0
    AP.step(col, C.APHID_DEW_S)
    assert col.aphid_dew[0] == pytest.approx(1.0)
    for _ in range(10):
        AP.step(col, C.APHID_DEW_S)
    assert col.aphid_dew[0] == C.APHID_DEW_MAX
    assert len(col.aphid_dew) == len(col.clusters)


def test_save_round_trip_and_old_save():
    w, col = make_col()
    col.aphid_dew[1] = 1.5
    col.climbs, col.milks = 4, 2
    a = state.ant_from_dict({"cls": "ant", **{k: v for k, v in state.ant_to_dict(col.queen).items()
                                              if k != "cls"}})
    a.climb, a.perch, a.climb_to = 12.5, 3, 40.0
    d = state.ant_to_dict(a)
    b = state.ant_from_dict(d)
    assert (b.climb, b.perch, b.climb_to) == (12.5, 3, 40.0)
    cd = state.colony_to_dict(col)
    c2 = state.colony_from_dict(cd, w)
    assert c2.aphid_dew == col.aphid_dew and (c2.climbs, c2.milks) == (4, 2)
    for k in ("aphid_dew", "climbs", "milks"):
        cd.pop(k)
    c3 = state.colony_from_dict(cd, w)
    assert c3.aphid_dew == [float(C.APHID_DEW_MAX)] * len(c3.clusters)
    assert c3.climbs == 0 and c3.milks == 0
    cd["aphid_dew"] = [1.0]               # another seed's clusters: replaced by full ones
    c4 = state.colony_from_dict(cd, w)
    assert c4.aphid_dew == [float(C.APHID_DEW_MAX)] * len(c4.clusters)
    old = state.ant_to_dict(col.queen)
    for k in ("climb", "perch", "climb_to"):
        old.pop(k)
    q = state.ant_from_dict(old)
    assert (q.climb, q.perch, q.climb_to) == (0.0, -1, 0.0)


def test_go_home_clears_climb():
    w, col = make_col()
    a = col.queen
    a.climb, a.perch, a.climb_to, a.task = 30.0, 2, 50.0, "climb"
    WK.go_home(a, col)
    assert (a.climb, a.perch, a.climb_to, a.task) == (0.0, -1, 0.0, "home")
