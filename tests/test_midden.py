import pytest

from modules.antfarm import config as C
from modules.antfarm import workers as WK
from modules.antfarm.roles import on_midden, refuse_inside
from modules.antfarm.workers import entrance_x

from test_opening import fast, opened_colony


def cleaners(monkeypatch, seed):
    fast(monkeypatch)
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    w, col = opened_colony(seed)
    col.items = [it for it in col.items if it["kind"] == "wings"]
    col.food = C.FOOD_MAX
    for a in col.workers:
        a.role, a.role_t, a.task, a.carrying, a.life_d, a.hunger = "clean", 1e9, "", None, 1e6, 0.0
    return w, col


def place(col, n):
    floor = col.nest.floor
    for i in range(n):
        x, y = floor[(i * 3) % len(floor)]
        col.add_refuse(("body", "case", "husk")[i % 3], x, y, False,
                       **({"dir": 0, "small": True} if i % 3 == 0 else {}))


def run_drops(w, col, want, limit=20000):
    drops = []
    held = list(col.items)              # keeps ids unique while the run lasts
    seen = {id(it) for it in held}
    for _ in range(limit):
        col.update(0.5)
        for a in col.workers:
            a.hunger = 0.0
        for it in col.items:
            if id(it) not in seen:
                seen.add(id(it))
                held.append(it)
                if it.get("dumped"):
                    drops.append(it)
        if len(drops) >= want and not refuse_inside(col):
            break
        if len(refuse_inside(col)) < 2 and len(drops) < want:
            place(col, 6)
    return drops


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_refuse_goes_out_and_clusters(monkeypatch, seed):
    w, col = cleaners(monkeypatch, seed)
    place(col, 12)
    drops = run_drops(w, col, 40)
    assert len(drops) >= 40
    n, cx = col.nest, entrance_x(col.nest)
    for it in drops:
        assert it["y"] < w.surface[it["x"]]
        assert not n.keep[0] <= it["x"] <= n.keep[1]
        assert abs(it["x"] - cx) <= WK.forage_range(col) + 3
    d = drops[:40]
    r = C.MIDDEN_NEAR
    near = sum(1 for it in d if any(o is not it and abs(o["x"] - it["x"]) <= r
                                    and abs(o["y"] - it["y"]) <= r for o in d))
    assert near >= 0.7 * len(d)
    assert all(on_midden(it, w.surface) for it in d if it in col.items)


def test_sealed_refuse_waits_at_corner(monkeypatch):
    w, col = cleaners(monkeypatch, 1)
    col.nest.opened = False
    place(col, 6)
    for _ in range(4000):
        col.update(0.5)
        for a in col.workers:
            a.hunger = 0.0
        if not refuse_inside(col) and all(a.carrying is None for a in col.workers):
            break
    assert not refuse_inside(col)
    ax = col.pile_anchor()[0]
    cells = sorted((c for c in col.nest.floor if w.walk[c[1] * C.GRID_W + c[0]]),
                   key=lambda c: -abs(c[0] - ax))[:4]
    xs = {c[0] for c in cells}
    refuse = [it for it in col.items if it["kind"] in C.REFUSE]
    assert len(refuse) == 6
    assert all(it["dumped"] and min(abs(it["x"] - x) for x in xs) <= 2 for it in refuse)
    col.nest.opened = True
    assert len(refuse_inside(col)) == 6


def test_cleaners_leave_fetch_when_refuse_gone(monkeypatch):
    w, col = cleaners(monkeypatch, 1)
    place(col, 1)
    for _ in range(3000):
        col.update(0.5)
        for a in col.workers:
            a.hunger = 0.0
        if not refuse_inside(col) and not any(a.carrying for a in col.workers):
            break
    assert not refuse_inside(col)
    for _ in range(4):
        col.update(0.5)
    assert not any(a.role == "clean" and a.task == "fetch" for a in col.workers)
