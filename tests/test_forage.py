import pytest

from modules.antfarm import config as C
from modules.antfarm import workers as WK

from test_opening import fast, opened_colony


def foragers(monkeypatch, seed=1, every=20.0):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    # Long runs at 20 s days: no deaths of age, or the finds stop.
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    monkeypatch.setattr(C, "FOOD_EVERY_S", every)
    col.food = 0.0
    col.finds = 0
    col.food_next = 0.0
    for a in col.workers:
        a.role, a.role_t, a.task, a.carrying = "forage", 1e9, "", None
        a.life_d = 1e6
    return w, col


def run(w, col, seconds, log, kinds=None):
    """Run; each new food carry must start next to an item that lost a load this update."""
    cx = (col.nest.x0 + col.nest.x1) // 2
    held = {id(a): a.carrying for a in col.workers}
    for _ in range(int(seconds / 0.5)):
        before = {id(it): (dict(it), it) for it in col.foods}
        col.update(0.5)
        assert 0 <= col.food <= C.FOOD_MAX
        for a in col.workers:
            assert abs(a.x - cx) <= WK.forage_range(col) + 6
            # Food finds only: new workers may clean and carry refuse inside.
            if a.carrying in ("crop", "prey", "seed") and held.get(id(a)) is None:
                assert a.y < w.surface[a.x]
                hit = [old for old, it in before.values()
                       if abs(old["x"] - a.x) <= C.FOOD_TOUCH
                       and abs(old["y"] - a.y) <= C.FOOD_TOUCH
                       and (it not in col.foods or it["left"] < old["left"])]
                assert hit
                assert any(C.FOOD_KINDS[o["kind"]][2] == a.carrying for o in hit)
                if kinds is not None:
                    kinds.append((hit[0]["kind"], a.carrying))
                log.append(a.carrying)
            held[id(a)] = a.carrying
        assert all(it["left"] > 0 for it in col.foods)


def test_foragers_bring_food(monkeypatch):
    w, col = foragers(monkeypatch)
    log = []
    run(w, col, 600, log)
    # Food rises (new workers may nurse and spend some of it; starved larvae give some back).
    assert col.finds > 0 and 0 < col.food <= col.finds * C.FOOD_LOAD + col.food_back + 1e-9
    assert len(log) >= col.finds


def test_no_items_no_finds(monkeypatch):
    w, col = foragers(monkeypatch, every=1e12)
    col.foods = []
    col.food_next = 1e12
    log = []
    run(w, col, 10 * C.LIFE_DAY_S, log)
    assert log == [] and col.finds == 0


def test_items_capped(monkeypatch):
    w, col = foragers(monkeypatch, every=2.0)
    for _ in range(400):
        col.update(0.5)
        assert len(col.foods) <= C.FOOD_ITEMS_MAX


def test_kinds_and_prey_events(monkeypatch):
    w, col = foragers(monkeypatch, seed=2, every=10.0)
    prey = []
    emit = col.events.emit

    def spy(kind, x, y, ant=None):
        if kind == "prey":
            prey.append(ant)
        emit(kind, x, y, ant)
    col.events.emit = spy
    log = []
    kinds = []
    while len(log) < 200:
        run(w, col, 200, log, kinds)
    assert set(log) <= {"seed", "prey", "crop"}
    assert {"seed", "prey", "crop"} <= set(log)
    assert all(C.FOOD_KINDS[k][2] == c for k, c in kinds)
    assert prey and len(prey) >= log.count("prey")


@pytest.mark.parametrize("seed", [1, 2])
def test_far_surface_has_path_home(monkeypatch, seed):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    f = WK.chamber_field(col)
    cx = WK.entrance_x(col.nest)
    for x in (cx - WK.forage_range(col), cx + WK.forage_range(col)):
        x = min(C.GRID_W - 1, max(0, x))
        y = w.surface[x] - 1
        assert f.dist[y * C.GRID_W + x] >= 0


def test_full_store_lowers_forage(monkeypatch):
    w, col = foragers(monkeypatch)
    assert col.decide()["forage"] == 1.0
    col.food = C.FOOD_MAX
    assert col.decide()["forage"] == 0


def test_repick_waits_for_unload(monkeypatch):
    w, col = foragers(monkeypatch, every=1e12)
    a = col.workers[0]
    WK.go_home(a, col)
    a.carrying, a.role_t = "crop", 0.0
    before = col.food
    col.pick_role(a)
    assert a.role == "forage" and a.task == "home" and a.carrying == "crop"
    for _ in range(2400):
        col.update(0.5)
        if a.carrying is None:
            break
    assert a.carrying is None
    assert col.finds >= 1
    assert col.food >= before + C.FOOD_LOAD - 1e-9 or col.food == C.FOOD_MAX or col.food_back
    a.role_t = 0.0
    col.pick_role(a)
    assert a.role_t > 0


class _Col:
    def __init__(self, n):
        self.workers = [None] * n


def test_forage_range_steps():
    assert WK.forage_range(_Col(10)) == 90
    assert WK.forage_range(_Col(60)) == 120
    assert WK.forage_range(_Col(64)) == 120
    assert WK.forage_range(_Col(150)) == 200
    assert WK.forage_range(_Col(400)) == 200


def test_search_turns_back_at_wide_range(monkeypatch):
    """Past 90 but inside 200 the searcher wanders on; past 200 it turns back."""
    w, col = foragers(monkeypatch)
    col.foods = []
    monkeypatch.setattr(C, "FORAGE_PER_WORKER", 1000.0)
    assert WK.forage_range(col) == 200
    cx = WK.entrance_x(col.nest)
    a = col.workers[0]
    turned = []
    monkeypatch.setattr(type(a), "seek", lambda self, *args: turned.append(True))
    for dx, back in ((150, False), (205, True)):
        turned.clear()
        x = cx + dx
        a.x, a.y = x, w.surface[x] - 1
        a.task, a.timer, a.heading = "search", 100.0, 0     # heading 0: away from the entrance
        WK._run_forage(a, 0.01, col)
        assert bool(turned) == back
        if back:
            assert a.heading == 4
