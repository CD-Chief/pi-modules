import random
from collections import deque

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.ants import DX, DY, Ant, moves, walkable
from modules.antfarm.nav import Nav, arrived, bfs

GW = C.GRID_W


def dug_world():
    w = W.World(5)
    x = 200
    s = w.surface[x]
    for y in range(s, s + 12):
        for c in (x, x + 1):
            w.dig(c, y)
    for y in range(s + 12, s + 18):
        for c in range(x - 6, x + 8):
            w.dig(c, y)
    return w, x, s


def slow_bfs(w, sources, max_dist):
    dist = {}
    q = deque()
    for x, y, st in sources:
        if st == 0 and walkable(w, x, y):
            dist[(x, y)] = 0
            q.append((x, y))
    while q:
        x, y = q.popleft()
        d = dist[(x, y)]
        if d >= max_dist:
            continue
        for k in moves(w, x, y):
            n = (x + DX[k], y + DY[k])
            if n not in dist:
                dist[n] = d + 1
                q.append(n)
    return dist


def test_surface_row_grows():
    w = W.World(5)
    sx = 100
    sy = w.surface[sx] - 1
    d = bfs(w, [(sx, sy, 0)])
    assert d[sy * GW + sx] == 0
    for k in range(1, 6):
        x = sx + k
        y = w.surface[x] - 1
        assert d[y * GW + x] >= 0
        # one step per column, or fewer if a diagonal saves a row
        assert d[y * GW + x] <= k


def test_every_reached_has_lower_move_and_matches_slow():
    w, x, s = dug_world()
    src = [(x - 3, w.surface[x - 3] - 1, 0)]
    d = bfs(w, src)
    ref = slow_bfs(w, src, C.NAV_MAX_DIST)
    reached = 0
    for i in range(GW * C.GRID_H):
        v = d[i]
        y, xx = divmod(i, GW)
        if v < 0:
            assert (xx, y) not in ref
            continue
        reached += 1
        assert ref[(xx, y)] == v
        if v > 0:
            assert any(0 <= d[(y + DY[k]) * GW + xx + DX[k]] < v for k in moves(w, xx, y))
    assert reached > 100
    assert reached == len(ref)


def test_max_dist():
    w = W.World(5)
    sx = 100
    d = bfs(w, [(sx, w.surface[sx] - 1, 0)], max_dist=10)
    assert max(d) == 10
    assert d[(w.surface[sx + 40] - 1) * GW + sx + 40] == -1


def test_two_sources_start_and_walled_off():
    w = W.World(5)
    # walled-off pocket: a closed room under the ground
    for y in range(120, 124):
        for x in range(50, 54):
            w.dig(x, y)
    sx = 100
    sy = w.surface[sx] - 1
    src = [(51, 121, 0), (sx, sy, 4)]
    d = bfs(w, src)
    assert d[sy * GW + sx] == 4
    rng = random.Random(1)
    a = Ant("worker", sx + 20, w.surface[sx + 20] - 1, 0, 6.0, rng, w)
    a.pause = 0
    for _ in range(3000):
        a.seek(0.1, w, rng, d, 6.0)
    assert arrived(w, d, a.x, a.y)
    assert (a.x, a.y) == (sx, sy)


def test_nav_cache():
    w = W.World(5)
    nav = Nav(w)
    sx = 100
    src = lambda: [(sx, w.surface[sx] - 1, 0)]  # noqa: E731
    f = nav.field(("drop", sx), src)
    assert nav.field(("drop", sx), src) is f
    w.set_cell(10, 10, W.AIR)
    nav.tick(0.1)
    assert nav.field(("drop", sx), src) is f
    nav.tick(0.3)
    g = nav.field(("drop", sx), src)
    assert g is not f and nav.builds == 2
    for k in range(20):
        nav.field(("drop", k), src)
    assert len(nav.cache) <= C.NAV_CACHE


def test_seek_reaches_and_stays():
    w = W.World(5)
    rng = random.Random(2)
    sx = 100
    sy = w.surface[sx] - 1
    d = bfs(w, [(sx, sy, 0)])
    a = Ant("worker", sx + 30, w.surface[sx + 30] - 1, 0, 6.0, rng, w)
    a.pause = 0
    for _ in range(2000):
        a.seek(0.1, w, rng, d, 6.0)
        if (a.x, a.y) == (sx, sy):
            break
    assert (a.x, a.y) == (sx, sy)
    for _ in range(100):
        a.seek(0.1, w, rng, d, 6.0)
    assert (a.x, a.y) == (sx, sy)
