"""Tenders round the queen (phase 9 block 3, step 5)."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import workers as WK

from test_death import born
from test_opening import fast, opened_colony
from test_share import floor_cells


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    col.brood[:] = []
    row = floor_cells(w, col, 1)
    cells = sorted(c for c in col.nest.floor if c[1] == row[0][1] and w.walk[c[1] * C.GRID_W + c[0]])
    q = col.queen
    q.phase, q.task, q.timer = "colony", "rest", 1e9
    q.x, q.y = cells[len(cells) // 2]
    q.dir = 0
    return w, col, cells


def nurses(col, cells, n, task="tend", crop=0.0):
    out = []
    for i in range(n):
        x, y = cells[i % len(cells)]
        a = born(col, x, y)
        a.role, a.task, a.timer, a.hunger, a.crop = "nurse", task, 0.0, 0.0, crop
        out.append(a)
    return out


def step(col, n, dt=0.25):
    for _ in range(n):
        for a in list(col.workers):
            WK.update(a, dt, col)


def court(col):
    return [a for a in col.workers if a.task == "court"]


@pytest.mark.parametrize("n,cap", [(30, 2), (36, 3), (48, 4)])
def test_idle_nurses_fill_the_slots(opened, n, cap):
    w, col, cells = opened
    nurses(col, cells, n)
    assert WK.court_cap(col) == cap
    step(col, 1)
    assert len(court(col)) == cap


def test_tenders_face_the_queen_near_her(opened):
    w, col, cells = opened
    nurses(col, cells, 30)
    step(col, 1)
    for a in court(col):
        a.timer = 1e9
    step(col, 400)
    q = col.queen
    for a in court(col):
        assert abs(a.x - q.x) <= C.COURT_DX[1] + 2
        assert a.dir == (0 if q.x >= a.x else 4)


def test_tenders_follow_when_she_walks(opened):
    w, col, cells = opened
    nurses(col, cells, 30)
    step(col, 1)
    for a in court(col):
        a.timer = 1e9
    step(col, 300)
    q = col.queen
    new = [c for c in cells if abs(c[0] - q.x) == 5]
    assert new
    q.x = new[0][0]
    step(col, 800)
    assert court(col)
    for a in court(col):
        assert abs(a.x - q.x) <= C.COURT_DX[1] + 2


def test_danger_sends_them_away(opened):
    w, col, cells = opened
    nurses(col, cells, 30)
    step(col, 1)
    assert court(col)
    col.brood.append({"stage": "larva", "age": 10.0, "fed": 0.0, "pile": 0,
                      "hunger": 0.9, "neglect": 0.0})
    step(col, 1)
    assert not court(col)
    step(col, 1)
    assert not court(col)


def test_hungry_queen_is_fed_by_a_tender_with_crop(opened):
    w, col, cells = opened
    nurses(col, cells, 30, crop=C.NURSE_CROP)
    col.queen.reserve = 0.3
    step(col, 1)
    r0 = col.queen.reserve
    step(col, 800)
    assert col.queen.reserve > r0


def test_sealed_queen_has_no_court(opened):
    w, col, cells = opened
    col.queen.phase = "sealed"
    nurses(col, cells, 48)
    assert WK.court_cap(col) == 0
    step(col, 1)
    assert not court(col)
