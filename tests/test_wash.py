"""Rain washes the spoil mound down (phase 7 block 3)."""
import random

from modules.antfarm import config as C
from modules.antfarm import state as S
from modules.antfarm import world as W

from test_spoil import make, run


def mound(seed=1, x=350, n=30, rain=1.0):
    w, col = make(seed)
    old = list(w.surface)
    for _ in range(n):
        col.spawn_grain(x, w.surface[x] - 8, 0)
        run(col)
    assert col.spoil == n and not col.grains
    col.wx["rain"] = rain
    return w, col, old


def spoil_cells(w, col):
    g = col.nest.ground
    return sorted((x, y) for x in range(C.GRID_W) for y in range(g[x])
                  if w.material(x, y) == W.SPOIL)


def moved(col):
    return col.washed + col.slid


def test_dry_moves_nothing():
    w, col, _ = mound(rain=0.0)
    before = spoil_cells(w, col)
    for _ in range(100):
        assert not col.wash_step(C.WASH_S)
    assert spoil_cells(w, col) == before and moved(col) == 0 and col.wash_acc == 0.0


def test_rate_follows_rain():
    w, col, _ = mound(rain=1.0)
    assert col.wash_step(C.WASH_S) and moved(col) == 1
    w, col, _ = mound(rain=0.5)
    assert not col.wash_step(C.WASH_S)
    assert col.wash_step(C.WASH_S) and moved(col) == 1
    w, col, _ = mound(rain=0.1)
    for _ in range(50):
        assert not col.wash_step(C.WASH_S)
    assert moved(col) == 0


def test_one_grain_per_step():
    w, col, _ = mound()
    assert col.wash_step(5 * C.WASH_S)
    assert moved(col) == 1 and col.wash_acc < C.WASH_S


def test_tall_pile_slides_flat_layer_washes():
    w, col = make()
    col.wx["rain"] = 1.0
    x = 350
    g = col.nest.ground[x]
    for y in range(g - 5, g):
        w.set_cell(x, y, W.SPOIL)
    w.surface[x] = g - 5
    n0 = len(spoil_cells(w, col))
    assert col.wash_step(C.WASH_S)
    assert col.slid == 1 and col.washed == 0
    assert len(spoil_cells(w, col)) == n0
    w2, c2 = make()
    c2.wx["rain"] = 1.0
    g2 = c2.nest.ground
    for xx in range(340, 345):
        if g2[xx] == w2.surface[xx]:
            w2.set_cell(xx, g2[xx] - 1, W.SPOIL)
            w2.surface[xx] = g2[xx] - 1
    flat = [xx for xx in range(340, 345) if w2.material(xx, g2[xx] - 1) == W.SPOIL]
    if all(abs(g2[a] - g2[b]) <= 1 for a in flat for b in flat):
        n1 = len(spoil_cells(w2, c2))
        assert c2.wash_step(C.WASH_S)
        assert c2.washed == 1 and len(spoil_cells(w2, c2)) == n1 - 1


def test_long_rain_clears_mound_keep_and_ground_untouched():
    w, col, old = mound(n=20)
    n = col.nest
    keep = [(x, y) for x in range(n.keep[0], n.keep[1] + 1) for y in range(C.GRID_H)]
    keep_before = [w.material(x, y) for x, y in keep]
    ground = [w.material(x, y) for x in range(C.GRID_W)
              for y in range(n.ground[x], min(C.GRID_H, n.ground[x] + 4))]
    for _ in range(2000):
        col.wash_step(C.WASH_S)
    assert spoil_cells(w, col) == []
    assert col.washed == 20
    assert w.surface == old
    assert [w.material(x, y) for x, y in keep] == keep_before
    assert [w.material(x, y) for x in range(C.GRID_W)
            for y in range(n.ground[x], min(C.GRID_H, n.ground[x] + 4))] == ground


def test_columns_with_an_ant_item_or_food_are_left():
    w, col, old = mound(n=10)
    xs = sorted({x for x, _ in spoil_cells(w, col)})
    col.queen.x = xs[0]
    col.items.append({"kind": "case", "x": xs[-1], "y": 0})
    mid = [x for x in xs if x not in (xs[0], xs[-1])]
    if mid:
        col.foods.append({"kind": "seed", "x": mid[0], "y": 0, "left": 1, "t": 0})
    busy = {xs[0], xs[-1]} | set(mid[:1])
    before = {c for c in spoil_cells(w, col) if c[0] in busy}
    for _ in range(200):
        col.wash_step(C.WASH_S)
    after = spoil_cells(w, col)
    assert before <= set(after)
    assert {x for x, _ in after} <= busy


def test_nothing_moves_while_a_grain_falls():
    w, col, _ = mound(n=10)
    col.spawn_grain(300, w.surface[300] - 8, 0)
    before = spoil_cells(w, col)
    assert not col.wash_step(C.WASH_S)
    assert moved(col) == 0 and spoil_cells(w, col) == before


def test_same_seed_same_order():
    def order(seed):
        w, col, _ = mound(seed=seed)
        col.rng = random.Random(9)
        out = []
        for _ in range(100):
            if not col.wash_step(C.WASH_S):
                break
            out.append(tuple(spoil_cells(w, col)))
        return out
    assert order(1) == order(1)


def test_no_nest_no_change():
    w, col = make()
    col.nest = None
    col.wx["rain"] = 1.0
    assert not col.wash_step(10 * C.WASH_S) and col.wash_acc == 0.0


def test_save_round_trip_and_old_keys():
    w, col, _ = mound(n=5)
    col.wash_step(C.WASH_S + 3.0)
    col.washed, col.slid = 4, 7
    d = S.colony_to_dict(col)
    assert "worn" not in d and "wear_acc" not in d
    c2 = S.colony_from_dict(d, w)
    assert (c2.washed, c2.slid, c2.wash_acc) == (4, 7, 3.0)
    for k in ("washed", "slid", "wash_acc"):
        del d[k]
    d["worn"], d["wear_acc"] = 3, 10.0
    c3 = S.colony_from_dict(d, w)
    assert (c3.washed, c3.slid, c3.wash_acc) == (0, 0, 0.0)
    assert not hasattr(c3, "worn")
