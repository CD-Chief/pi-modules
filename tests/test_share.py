"""Food passed mouth to mouth (phase 9 block 1): crops, the contact pass and begging."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import share as SR
from modules.antfarm import workers as WK

from test_death import born
from test_opening import fast, opened_colony


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    return w, col


def floor_cells(w, col, n):
    """n walkable floor cells of the founding chamber, side by side (one row)."""
    rows = {}
    for x, y in sorted(col.nest.floor):
        if w.walk[y * C.GRID_W + x]:
            rows.setdefault(y, []).append((x, y))
    row = max(rows.values(), key=len)
    assert len(row) >= n
    return row[:n]


def ant(col, x, y, role="idle", hunger=0.0, crop=0.0, task="rest"):
    a = born(col, x, y)
    a.role, a.hunger, a.crop, a.task, a.timer = role, hunger, crop, task, 1e9
    return a


def books(col):
    return col.food + sum(a.crop for a in col.workers if a.carrying != "crop")


def contact(col):
    col.share_acc = 0.0
    return SR.step(col, C.SHARE_CHECK_S)


# Step 1: the crop and the store

def test_honeydew_take_fills_crop(opened, monkeypatch):
    w, col = opened
    (x, y), = floor_cells(w, col, 1)
    a = ant(col, x, y, role="forage", task="search")
    a.y = w.surface[a.x] - 1
    monkeypatch.setattr(WK.FD, "touching", lambda c, x, y: {"kind": "x"})
    monkeypatch.setattr(WK.FD, "take", lambda c, it: "crop")
    monkeypatch.setattr(WK, "above_ground", lambda world, a: True)
    WK._run_forage(a, 0.1, col)
    assert a.carrying == "crop" and a.crop == C.FOOD_LOAD


def test_honeydew_take_keeps_residual(opened, monkeypatch):
    w, col = opened
    (x, y), = floor_cells(w, col, 1)
    a = ant(col, x, y, role="forage", task="search", crop=0.3)
    a.y = w.surface[a.x] - 1
    col.food_in = 5.0
    monkeypatch.setattr(WK.FD, "touching", lambda c, x, y: {"kind": "x"})
    monkeypatch.setattr(WK.FD, "take", lambda c, it: "crop")
    monkeypatch.setattr(WK, "above_ground", lambda world, a: True)
    WK._run_forage(a, 0.1, col)
    assert a.crop == pytest.approx(C.FOOD_LOAD + 0.3)
    assert col.food_in == pytest.approx(4.7)     # counted again when the load is used


def test_partial_unload(opened):
    w, col = opened
    (x, y), = floor_cells(w, col, 1)
    a = ant(col, x, y, role="forage", task="home")
    a.carrying, a.crop = "crop", 0.008
    col.food = 0.1
    fin, finds = col.food_in, col.finds
    WK._run_forage(a, 0.1, col)
    assert a.carrying is None and a.crop == 0.0
    assert col.food == pytest.approx(0.108)
    assert col.food_in == pytest.approx(fin + 0.008)
    assert col.finds == finds + 1
    b = ant(col, x, y, role="forage", task="home")
    b.carrying = "seed"
    WK._run_forage(b, 0.1, col)
    assert col.food == pytest.approx(0.108 + C.FOOD_LOAD)


def test_eats_own_crop_first(opened):
    w, col = opened
    (x, y), = floor_cells(w, col, 1)
    a = ant(col, x, y, hunger=0.5, crop=0.01)
    col.food = 1.0
    start, used = books(col), col.food_used
    WK.eat(a, col)
    assert a.crop == 0.0
    assert col.food == pytest.approx(1.0 - (0.5 * C.MEAL_FOOD - 0.01))
    assert a.hunger == pytest.approx(0.0)
    assert books(col) == pytest.approx(start - (col.food_used - used))


def test_hungry_ant_eats_crop_before_store(opened):
    w, col = opened
    (x, y), = floor_cells(w, col, 1)
    a = ant(col, x, y, hunger=C.EAT_AT + 0.05, crop=0.01, task="")
    col.food = 1.0
    WK.update(a, 0.1, col)
    assert a.crop < 0.01 and a.hunger < C.EAT_AT
    assert a.task != "eat" and col.food == 1.0


# Step 2: the contact pass

def test_forager_feeds_hungry_nestmate(opened):
    w, col = opened
    (x0, y), (x1, _) = floor_cells(w, col, 2)
    d = ant(col, x0, y, role="forage", crop=C.FOOD_LOAD, task="home")
    d.carrying = "crop"
    r = ant(col, x1, y, hunger=0.2)
    fin, used = col.food_in, col.food_used
    assert contact(col)
    got = C.MEAL_FOOD * 0.2
    assert r.hunger == pytest.approx(0.0)
    assert r.crop == pytest.approx(C.CROP_KEEP)
    assert d.crop == pytest.approx(C.FOOD_LOAD - got - C.CROP_KEEP)
    assert col.food_used == pytest.approx(used + got)
    assert col.food_in == pytest.approx(fin + got + C.CROP_KEEP)
    assert col.shares == 1 and col.share_others == pytest.approx(got)
    assert d.share_t == r.share_t == C.SHARE_S and d.share_food and r.share_food
    assert d.dir == 0 and r.dir == 4
    assert any(e["kind"] == "share" and e["ant"] is d for e in col.events.items)


def test_hungriest_fed_first(opened):
    w, col = opened
    (x0, y), (x1, _), (x2, _), (x3, _) = floor_cells(w, col, 4)
    ant(col, x1, y, crop=0.004)
    a = ant(col, x0, y, hunger=0.3)
    b = ant(col, x2, y, hunger=0.6)
    c = ant(col, x3, y, hunger=0.2)
    contact(col)
    assert b.share_t > 0 and b.hunger < 0.6
    assert a.hunger == 0.3 and c.hunger == 0.2 and a.share_t == c.share_t == 0


def test_sated_and_far_not_fed(opened):
    w, col = opened
    cells = floor_cells(w, col, 1)
    x, y = cells[0]
    ant(col, x, y, crop=C.FOOD_LOAD)
    sated = ant(col, x + 1, y, hunger=C.SHARE_AT - 0.01)
    far = ant(col, x + C.SHARE_DX + 1, y, hunger=0.8)
    assert not contact(col)
    assert sated.share_t == far.share_t == 0 and far.hunger == 0.8


def test_no_share_above_ground(opened):
    w, col = opened
    x = 20
    y = w.surface[x] - 1
    ant(col, x, y, crop=C.FOOD_LOAD)
    r = ant(col, x + 1, y, hunger=0.8)
    assert not contact(col)
    assert r.hunger == 0.8


def test_still_during_share_then_moves_on(opened):
    w, col = opened
    (x0, y), (x1, _) = floor_cells(w, col, 2)
    d = ant(col, x0, y, crop=C.FOOD_LOAD)
    r = ant(col, x1, y, hunger=0.8)
    contact(col)
    for _ in range(int(C.SHARE_S / 0.5) - 1):
        for a in (d, r):
            WK.update(a, 0.5, col)
            assert a.share_t > 0
    assert (d.x, d.y, r.x, r.y) == (x0, y, x1, y)
    for a in (d, r):
        WK.update(a, 0.5, col)
        assert a.share_t == 0.0 and not a.share_food


def test_kept_crop_passed_on_in_chain(opened):
    w, col = opened
    (x0, y), (x1, _), (x2, _) = floor_cells(w, col, 3)
    a = ant(col, x0, y, role="forage", crop=C.FOOD_LOAD, task="home")
    a.carrying = "crop"
    b = ant(col, x1, y, hunger=0.2)
    c = ant(col, x1, y, hunger=0.0)
    contact(col)
    assert b.crop == pytest.approx(C.CROP_KEEP)
    for t in (a, b):
        t.share_t = 0.0
    a.crop = 0.0
    c.x, c.hunger = x2, 0.5
    contact(col)
    assert c.hunger < 0.5 and b.crop < C.CROP_KEEP


def test_books_balance_over_run(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 0.3
    start = books(col) - col.food_in + col.food_used
    (x, y) = sorted(col.nest.floor)[0]
    for i in range(6):
        a = born(col, x, y)
        a.role = "forage" if i % 2 == 0 else "idle"
        a.hunger = 0.1 * i
    for _ in range(2000):
        col.update(0.5)
        assert books(col) == pytest.approx(start + col.food_in - col.food_used, abs=1e-9)


# Step 3: begging

def test_two_empty_asks_then_store(opened):
    w, col = opened
    (x0, y), (x1, _) = floor_cells(w, col, 2)
    a = ant(col, x0, y, hunger=0.5, task="")
    b = ant(col, x1, y)
    col.food = 1.0
    a.task, a.asks = "eat", C.ASK_MAX
    for _ in range(C.ASK_MAX):
        a.share_t = b.share_t = 0.0
        a.x, a.y = x0, y
        contact(col)
        assert a.share_t == C.ASK_S and not a.share_food
    a.share_t = b.share_t = 0.0
    contact(col)
    assert a.share_t == 0 and a.asks == 0 and col.asks == C.ASK_MAX
    for _ in range(400):
        WK.update(a, 0.25, col)
        if a.task != "eat":
            break
    assert a.task != "eat" and col.food < 1.0


def test_ask_beside_crop_is_fed(opened):
    w, col = opened
    (x0, y), (x1, _) = floor_cells(w, col, 2)
    a = ant(col, x0, y, hunger=0.5, task="eat")
    a.asks = C.ASK_MAX
    b = ant(col, x1, y, crop=0.01)
    col.food = 1.0
    contact(col)
    assert a.share_food and b.share_food and col.shares == 1
    assert a.hunger < 0.5 and b.crop < 0.01
    while a.share_t > 0:
        WK.update(a, 0.5, col)
    assert col.food == 1.0


def test_eat_task_resets_asks(opened, monkeypatch):
    w, col = opened
    (x, y), = floor_cells(w, col, 1)
    a = ant(col, x, y, hunger=0.5, task="")
    monkeypatch.setattr(WK, "_run_eat", lambda a, dt, col: None)
    col.food = 1.0
    WK.update(a, 0.01, col)
    assert a.task == "eat" and a.asks == C.ASK_MAX


def test_fed_ant_drops_eat(opened):
    w, col = opened
    (x0, y), (x1, _) = floor_cells(w, col, 2)
    a = ant(col, x0, y, hunger=0.35, task="eat")
    ant(col, x1, y, role="forage", crop=C.FOOD_LOAD, task="home").carrying = "crop"
    col.food = 1.0
    contact(col)
    assert a.task == "" and a.hunger < C.EAT_AT and col.food == 1.0


def test_asks_never_past_max(opened):
    w, col = opened
    (x0, y), (x1, _) = floor_cells(w, col, 2)
    a = ant(col, x0, y, hunger=0.5, task="eat")
    a.asks = C.ASK_MAX
    b = ant(col, x1, y)
    for _ in range(6):
        a.share_t = b.share_t = 0.0
        contact(col)
    assert a.asks == 0 and col.asks == C.ASK_MAX
