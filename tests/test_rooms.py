import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from modules.antfarm import world as W
from modules.antfarm.colony import good_site
from modules.antfarm.nest import plan_nest


def founded(seed):
    """A plain world with the founding nest dug, the colony not run."""
    w = W.World(seed)
    x = next(x for x in range(150, 330) if good_site(w, x, w.surface[x] - 1))
    n = plan_nest(w, (x, w.surface[x] - 1), random.Random(seed))
    for c in n.shaft + n.chamber:
        w.dig(*c)
    n.todo = []
    n.opened = True
    return w, n


def grow(seed, count=C.ROOM_MAX, check=None):
    w, n = founded(seed)
    rng = random.Random(seed * 7 + 1)
    for _ in range(count * 3):
        if len(n.rooms) >= count:
            break
        site = RM.plan_room(w, n, rng)
        if site is None:
            continue
        if check:
            check(w, n, site)
        for c in RM.work_cells(w, site):
            w.dig(*c)
        site["done"] = True
        n.rooms.append(site)
    return w, n


def rules(w, n, site):
    assert RM.valid(w, n, site)
    new = [c for c in site["cells"] if not w.is_open(*c)]
    assert new
    clay = RM.clay_row()
    for x, y in site["cells"]:
        assert C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE
        assert y < clay
    for x, y in new:
        assert w.material(x, y) != W.STONE
    for x, y in site["cells"][site["tunnel"]:]:
        assert y >= w.surface[x] + C.ROOM_TOP
    assert site["path"] <= C.ROOM_PATH_MAX
    assert site["floor"] and all(y == site["floor_y"] for _, y in site["floor"])


@pytest.mark.parametrize("seed", range(1, 11))
def test_sites_keep_the_rules(seed):
    w, n = grow(seed, check=rules)
    assert len(n.rooms) >= 1


def test_gap_from_other_rooms():
    w, n = grow(3, count=2)
    if len(n.rooms) < 2:
        pytest.skip("only one room")
    a, b = n.rooms
    first = b["cells"][0]
    for x, y in b["cells"][b["tunnel"]:]:
        for ax, ay in a["cells"][a["tunnel"]:]:
            if abs(ax - first[0]) <= C.ROOM_GAP + C.TUNNEL_W + 2:
                continue
            assert max(abs(ax - x), abs(ay - y)) > C.ROOM_GAP


def test_same_seed_same_sites():
    _, a = grow(5)
    _, b = grow(5)
    assert [r["cells"] for r in a.rooms] == [r["cells"] for r in b.rooms]


def test_kinds_vary():
    kinds = set()
    for seed in range(1, 11):
        _, n = grow(seed)
        kinds.update(r["kind"] for r in n.rooms)
    assert len(kinds) >= 2


def test_stone_everywhere_gives_none():
    w, n = founded(4)
    for y in range(n.ctop + C.CHAMBER_H, C.GRID_H):
        for x in range(C.GRID_W):
            if not w.is_open(x, y):
                w.set_cell(x, y, W.STONE)
    for x, y in n.chamber:
        for dx in (-30, -20, -10, 10, 20, 30):
            if 0 <= x + dx < C.GRID_W and not w.is_open(x + dx, y):
                w.set_cell(x + dx, y, W.STONE)
    assert RM.plan_room(w, n, random.Random(1)) is None


class _A:
    def __init__(self, role="idle"):
        self.role = role


class _Col:
    def __init__(self, ants, brood):
        self.workers = [_A() for _ in range(ants)] + [_A("test")]
        self.brood = [{}] * brood


def test_need():
    col = _Col(8, 18)
    assert RM.room_need(col) == C.ROOM_QUEEN + 6 * 8 + 2 * 18 == 104


@pytest.mark.parametrize("share,plans", [(0.79, False), (0.81, True)])
def test_trigger(monkeypatch, share, plans):
    from modules.antfarm.colony import Colony
    w, n = founded(6)
    col = Colony(w, random.Random(1))
    col.nest = n
    room = RM.room_cells(n, w)
    monkeypatch.setattr(RM, "room_need", lambda c: share * room)
    col.room_check(C.ROOM_CHECK_S)
    assert bool(n.rooms or col.room_fails) == plans
    if plans:
        assert n.rooms and n.work
