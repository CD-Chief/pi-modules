"""The spoil mound wears down (phase 3 block 7)."""
import random

from modules.antfarm import config as C
from modules.antfarm import state as S
from modules.antfarm import world as W

from test_spoil import make, run


def mound(seed=1, x=350, n=30):
    w, col = make(seed)
    old = list(w.surface)
    for _ in range(n):
        col.spawn_grain(x, w.surface[x] - 8, 0)
        run(col)
    assert col.spoil == n and not col.grains
    return w, col, old


def spoil_cells(w, col):
    g = col.nest.ground
    return sorted((x, y) for x in range(C.GRID_W) for y in range(g[x])
                  if w.material(x, y) == W.SPOIL)


def test_highest_column_first_and_surface_follows():
    w, col, old = mound()
    before = set(spoil_cells(w, col))
    cols = {x for x, _ in before}
    top = min(w.surface[x] for x in cols)
    highest = [x for x in cols if w.surface[x] == top]
    assert col.wear_step(C.SPOIL_WEAR_S)
    gone = before - set(spoil_cells(w, col))
    assert len(gone) == 1
    (x, y), = gone
    assert x in highest and y == top
    assert w.material(x, y) == W.AIR
    assert w.surface[x] == y + 1 and w.is_solid(x, y + 1)
    assert col.worn == 1


def test_only_spoil_above_ground_and_keep_untouched():
    w, col, old = mound(n=20)
    n = col.nest
    keep = [(x, y) for x in range(n.keep[0], n.keep[1] + 1) for y in range(C.GRID_H)]
    keep_before = [w.material(x, y) for x, y in keep]
    ground = [w.material(x, y) for x in range(C.GRID_W)
              for y in range(n.ground[x], min(C.GRID_H, n.ground[x] + 4))]
    for _ in range(60):
        col.wear_step(C.SPOIL_WEAR_S)
    assert spoil_cells(w, col) == [] and col.worn == 20
    assert w.surface == old
    assert [w.material(x, y) for x, y in keep] == keep_before
    assert [w.material(x, y) for x in range(C.GRID_W)
            for y in range(n.ground[x], min(C.GRID_H, n.ground[x] + 4))] == ground


def test_columns_with_an_ant_or_item_are_left():
    w, col, old = mound(n=10)
    cols = {x for x, _ in spoil_cells(w, col)}
    xs = sorted(cols)
    col.queen.x = xs[0]
    col.items.append({"kind": "case", "x": xs[-1], "y": 0})
    busy = {xs[0], xs[-1]}
    for _ in range(40):
        col.wear_step(C.SPOIL_WEAR_S)
    left = {x for x, _ in spoil_cells(w, col)}
    assert left == busy & cols


def test_nothing_wears_while_grains_fall():
    w, col, old = mound(n=10)
    col.spawn_grain(300, w.surface[300] - 8, 0)
    before = spoil_cells(w, col)
    assert not col.wear_step(C.SPOIL_WEAR_S)
    assert col.worn == 0
    assert set(before) <= set(spoil_cells(w, col))


def test_one_grain_per_step_and_timer():
    w, col, old = mound(n=10)
    assert not col.wear_step(C.SPOIL_WEAR_S / 2)
    assert col.wear_step(C.SPOIL_WEAR_S / 2)
    assert col.wear_step(5 * C.SPOIL_WEAR_S)
    assert col.worn == 2


def test_mound_gone_after_n_wear_times():
    w, col, old = mound(n=25)
    t = 0.0
    while t < 25 * C.SPOIL_WEAR_S:
        col.wear_step(1.0)
        t += 1.0
    assert spoil_cells(w, col) == [] and col.worn == 25


def test_same_seed_same_grains():
    def order(seed):
        w, col, _ = mound(seed=seed)
        col.rng = random.Random(9)
        out = []
        while True:
            before = set(spoil_cells(w, col))
            if not col.wear_step(C.SPOIL_WEAR_S):
                return out
            out.append(before - set(spoil_cells(w, col)))
    assert order(1) == order(1)


def test_no_wear_before_the_nest():
    w, col = make()
    col.nest = None
    assert not col.wear_step(10 * C.SPOIL_WEAR_S) and col.wear_acc == 0.0


def test_save_keeps_worn_and_timer():
    w, col, _ = mound(n=5)
    col.wear_step(C.SPOIL_WEAR_S + 30.0)
    d = S.colony_to_dict(col)
    c2 = S.colony_from_dict(d, w)
    assert c2.worn == 1 and c2.wear_acc == 30.0
    del d["worn"], d["wear_acc"]
    c3 = S.colony_from_dict(d, w)
    assert c3.worn == 0 and c3.wear_acc == 0.0
