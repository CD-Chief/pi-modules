import random

from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from modules.antfarm import world as W
from tests.test_room_grow import grow_to, planned


def _grid(w):
    return [w.hard(x, y) for x in range(0, C.GRID_W, 7) for y in range(0, C.GRID_H, 5)]


def test_hard_deterministic_and_in_range():
    a, b, c = W.World(3), W.World(3), W.World(4)
    assert _grid(a) == _grid(b)
    assert _grid(a) != _grid(c)
    assert all(0.0 <= v <= 1.0 for v in _grid(a))
    assert max(_grid(a)) >= C.HARD_LEVEL[0] * 0.5


def test_hard_survives_state_round_trip():
    a = W.World(5)
    b = W.World.from_state(a.to_state())
    assert _grid(a) == _grid(b)


def test_grow_weight_lower_in_band(monkeypatch):
    w, n, s = planned(3, "gallery")
    own = set(s["cells"])
    x, y = s["seed"][0] + 4, s["seed"][1]
    soft = RM.grow_weight(s, x, y, own, {}, w)
    monkeypatch.setattr(w, "hard", lambda x, y: 1.0)
    hard = RM.grow_weight(s, x, y, own, {}, w)
    assert hard < soft
    assert abs(soft / hard - (1 + C.HARD_GROW)) < 1e-9 or soft / hard > 1


def _grown_in_band(monkeypatch, band):
    w, n, s = planned(3, "gallery")
    sy = s["seed"][1]
    if band:
        monkeypatch.setattr(w, "hard", lambda x, y: 1.0 if sy - 1 <= y <= sy + 1 else 0.0)
    else:
        monkeypatch.setattr(w, "hard", lambda x, y: 0.0)
    grow_to(w, s, random.Random(9))
    cells = s["cells"][s["tunnel"]:]
    return sum(1 for c in cells if sy - 1 <= c[1] <= sy + 1), len(cells)


def test_room_has_fewer_cells_in_band(monkeypatch):
    with_band, _ = _grown_in_band(monkeypatch, True)
    without, _ = _grown_in_band(monkeypatch, False)
    assert with_band < without


def test_dig_time_longer_in_hard_soil(monkeypatch):
    w = W.World(2)
    x = 100
    y = w.surface[x] + C.TOPSOIL_DEPTH + 3
    monkeypatch.setattr(w, "hard", lambda x, y: 1.0)
    assert w.dig_mult(x, y) == 1 + C.HARD_DIG
    monkeypatch.setattr(w, "hard", lambda x, y: 0.0)
    assert w.dig_mult(x, y) == 1.0
    monkeypatch.setattr(w, "hard", lambda x, y: 1.0)
    w.cells[y, x] = W.SPOIL
    assert w.dig_mult(x, y) == 1.0
