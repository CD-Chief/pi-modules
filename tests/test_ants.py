import random

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.ants import Ant, quantise, surface_normal, turn, walkable


Y = C.SKY_TOP   # rows of sky added above the old ground (phase 8)


def room(w, x0=100, y0=100, rw=6, rh=4):
    y0 += Y
    for y in range(y0, y0 + rh):
        for x in range(x0, x0 + rw):
            w.dig(x, y)


def test_walkable_surface():
    w = W.World(1)
    x = 50
    s = w.surface[x]
    assert walkable(w, x, s - 1)
    assert not walkable(w, x, s - 2)
    assert not walkable(w, x, s + 3)


def test_room_cells_and_normals():
    w = W.World(1)
    room(w)
    assert walkable(w, 102, Y + 103)               # floor
    assert walkable(w, 100, Y + 100)               # wall cell, left wall
    assert walkable(w, 105, Y + 101)               # right wall
    assert walkable(w, 102, Y + 101)               # middle, back wall
    assert walkable(w, 102, Y + 100)               # ceiling row middle
    assert surface_normal(w, 102, Y + 103) == (0, -1)
    assert surface_normal(w, 100, Y + 101) == (1, 0)
    assert surface_normal(w, 105, Y + 101) == (-1, 0)
    assert surface_normal(w, 102, Y + 100) == (0, 1)
    assert surface_normal(w, 102, Y + 101) == (0, 0)


def test_ant_crosses_open_room():
    w = W.World(1)
    room(w, 100, 100, 12, 9)
    rng = random.Random(3)
    a = Ant("worker", 100, Y + 104, 0, C.WORKER_SPEED, rng, w)
    seen_back = False
    for _ in range(4000):
        a.update(0.1, w, rng)
        assert walkable(w, a.x, a.y)
        if a.normal == (0, 0):
            seen_back = True
    assert seen_back


def test_quantise_turn():
    assert quantise(3, -1) == 0
    assert quantise(2, -2) == 7
    assert quantise(0, 3) == 2
    assert quantise(0, 0) is None
    assert turn(0, 4) == 4
    assert turn(7, 1) == 2


def run_worker(seed):
    w = W.World(1)
    rng = random.Random(seed)
    x = 200
    a = Ant("worker", x, w.surface[x] - 1, 0, C.WORKER_SPEED, rng, w)
    path = []
    return w, rng, a, path


def test_worker_walks_and_pauses():
    w, rng, a, path = run_worker(5)
    x0 = a.x
    paused = walking = 0
    for _ in range(6000):
        px, py = a.x, a.y
        a.update(0.1, w, rng)
        assert walkable(w, a.x, a.y)
        assert max(abs(a.x - px), abs(a.y - py)) <= 1
        if a.walking:
            walking += 1
        else:
            paused += 1
            assert a.frame == 0
        path.append((a.x, a.y))
    assert a.x != x0 or len(set(path)) > 1
    assert paused > 0 and walking > 0


def test_dead_end():
    w = W.World(1)
    w.dig(100, 100)
    rng = random.Random(1)
    a = Ant("worker", 100, 100, 0, C.WORKER_SPEED, rng, w)
    a.pause = 0
    a.bout = 100
    a.acc = 1.0
    a.update(0.0, w, rng)
    assert a.heading == 4
    assert a.pause == C.DEAD_END_PAUSE_S
    assert (a.x, a.y) == (100, 100)


def test_deterministic():
    p1 = run_worker(9)
    p2 = run_worker(9)
    for _ in range(500):
        p1[2].update(0.1, p1[0], p1[1])
        p2[2].update(0.1, p2[0], p2[1])
        assert (p1[2].x, p1[2].y) == (p2[2].x, p2[2].y)


def _flat(w, x0, x1):
    """Level the surface between x0 and x1 at the row of x0."""
    s = w.surface[x0]
    for x in range(x0, x1 + 1):
        for y in range(s - 20, s):
            w.set_cell(x, y, W.AIR)
        for y in range(s, s + 3):
            w.set_cell(x, y, W.SPOIL)
    return s


def test_two_row_step_keeps_floor_pose():
    from modules.antfarm import ants as A
    w = W.World(1)
    x0 = 300
    s = _flat(w, x0 - 4, x0 + 6)
    for y in (s - 1, s - 2):
        for x in range(x0 + 1, x0 + 6):
            w.set_cell(x, y, W.SPOIL)
    a = Ant("worker", x0 - 2, s - 1, 0, 10.0, random.Random(1), w)
    before = A.POSE_FLIPS[0]
    # right, right, up, up-right onto the top, right
    for d in (0, 0, 6, 7, 0):
        a._take(w, d)
        assert walkable(w, a.x, a.y)
        assert a.normal == (0, -1), (a.x, a.y, a.normal)
    assert (a.x, a.y) == (x0 + 2, s - 3)
    assert A.POSE_FLIPS[0] == before


def test_tall_wall_keeps_wall_pose():
    from modules.antfarm import ants as A
    w = W.World(1)
    x0 = 300
    s = _flat(w, x0 - 4, x0 + 6)
    for y in range(s - 4, s):
        w.set_cell(x0 + 1, y, W.SPOIL)
    assert surface_normal(w, x0, s - 2) == (-1, 0)
    assert surface_normal(w, x0, s - 3) == (-1, 0)
    assert surface_normal(w, x0, s - 4) == (-1, 0)
    a = Ant("worker", x0, s - 1, 0, 10.0, random.Random(1), w)
    before = A.POSE_FLIPS[0]
    a._take(w, 6)          # up the wall: wall pose
    assert a.normal == (-1, 0)
    a._take(w, 2)          # back down: floor again, a flip
    assert a.normal == (0, -1)
    assert A.POSE_FLIPS[0] == before + 1
