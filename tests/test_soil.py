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


def _flat_world():
    w = W.World(2)
    return w


def test_tunnel_no_world_or_no_stone_is_as_before():
    plain = RM.tunnel(100, 60, 1, 12, 3)
    assert RM.tunnel(100, 60, 1, 12, 3, None) == plain
    w = _flat_world()
    w.cells[w.cells == W.STONE] = W.DIRT
    assert RM.tunnel(100, 60, 1, 12, 3, w) == plain


def test_tunnel_bends_round_a_stone():
    w = _flat_world()
    w.cells[w.cells == W.STONE] = W.DIRT
    x, y, rows, slant, s = 100, 60, 12, 3, 1
    straight = RM.tunnel(x, y, s, rows, slant)
    sx = straight[4 * 5][0]
    w.cells[y + 5, sx] = W.STONE
    t = RM.tunnel(x, y, s, rows, slant, w)
    assert t != straight
    assert not any(w.cells[cy, cx] == W.STONE for cx, cy in t)
    assert RM.tunnel(x, y, s, rows, slant, w) == t
    byrow = {}
    for cx, cy in t:
        byrow.setdefault(cy, []).append(cx)
    assert all(len(v) == C.TUNNEL_W for v in byrow.values())
    for r in range(1, rows):
        assert set(byrow[y + r]) & set(byrow[y + r - 1])
    assert max(abs(byrow[y + r][0] - straight[r * C.TUNNEL_W][0]) for r in range(rows)) <= C.BEND_MAX


def test_valid_after_bend_where_straight_fails():
    from tests.test_rooms import founded
    w, n = founded(2)
    parent = RM.founding(n)
    found = 0
    for rs in range(40):
        rng = random.Random(rs)
        s0 = RM.candidate(parent, "chain", random.Random(rs), False, w)
        if not RM.valid(w, n, s0):
            continue
        tun = s0["cells"][:s0["tunnel"]]
        mid = tun[len(tun) // 2]
        saved = w.cells[mid[1], mid[0]]
        w.cells[mid[1], mid[0]] = W.STONE
        try:
            bent = RM.candidate(parent, "chain", random.Random(rs), False, w)
            assert not any(w.cells[cy, cx] == W.STONE for cx, cy in bent["cells"][:bent["tunnel"]])
            if RM.valid(w, n, bent):
                found += 1
        finally:
            w.cells[mid[1], mid[0]] = saved
        del rng
        if found:
            break
    assert found
