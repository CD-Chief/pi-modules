"""Big prey drawn (phase 16 block 3)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import math  # noqa: E402
import random  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import bigprey as BP  # noqa: E402
from modules.antfarm import bigprey_look as BPL  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import food as FD  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402

from test_render_view import make, view  # noqa: E402

KINDS = list(C.BIG_PREY)
STATES = ("crawl", "fight", "dead")


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


@pytest.mark.parametrize("kind", KINDS)
def test_part_counts_from_full_to_one_load(kind):
    loads = C.BIG_PREY[kind][0]
    n = BPL.SHAPES[kind][0]
    counts = [len(BPL.parts(kind, 0.0, "dead", k / loads)) for k in range(loads, -1, -1)]
    assert counts[0] == n and counts[-1] == 0 and counts[-2] >= 1
    assert counts == sorted(counts, reverse=True)
    assert [i for _, _, i in BPL.parts(kind, 0.0, "dead", 0.5)] == list(range(math.ceil(n / 2)))


def scene(kind="caterpillar"):
    world = W.World(1)
    for x in range(560, 660):       # bumpy ground
        world.surface[x] = 150 + (x // 3) % 4
    col = Colony(world, random.Random(1))
    r = make(world, col)
    q = col.quarry = BP.Quarry(kind, 600, 1)
    q.state, q.out = "crawl", 1.0
    q.y = int(world.surface[600]) - 1
    return world, col, r, q


def looking(x=600, y=150):
    return view(C.SCALE * x - 400, C.SCALE * y - 240)


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("state", STATES)
def test_feet_stay_on_the_ground(screen, kind, state):
    world, col, r, q = scene(kind)
    for direction in (1, -1):
        for t in (0.0, 0.3, 1.1):
            for s, (left, top) in r._prey_blits(kind, 600, direction,
                                                BPL.parts(kind, t, state), False):
                mid = left + s.get_width() / 2
                ground = {C.SCALE * int(world.surface[int((mid + d) // C.SCALE)])
                          for d in (-1, 0, 1)}
                assert top + s.get_height() <= max(ground) + 1


def test_facing_west_mirrors_the_body(screen):
    world, col, r, q = scene()
    parts = BPL.parts("worm", 0.0, "dead")
    mid = C.SCALE * 600 + 1
    east = r._prey_blits("worm", 600, 1, parts, False)
    west = r._prey_blits("worm", 600, -1, parts, False)
    for (a, (la, _)), (b, (lb, _)) in zip(east, west):
        assert abs((la + a.get_width() / 2 - mid) + (lb + b.get_width() / 2 - mid)) <= 1


def test_a_living_one_moves_in_view_only_and_builds_nothing(screen, monkeypatch):
    world, col, r, q = scene()
    now = [0.0]
    r.mono = lambda: now[0]
    builds = []
    real = r._build_blits
    monkeypatch.setattr(r, "_build_blits", lambda: (builds.append(1), real()))
    assert r.draw(screen, looking())
    n = len(builds)
    first = list(r.quarry_blits)
    now[0] = 0.5
    assert r.draw(screen, looking())
    assert r.quarry_blits != first and len(builds) == n
    r.draw(screen, looking(200))
    assert not r.quarry_blits
    now[0] = 1.0
    assert not r._quarry_step(looking(200)[:4])


def test_a_dead_one_gets_shorter_and_lies_on_the_snow(screen):
    world, col, r, q = scene()
    col.quarry = None
    it = FD.lay_prey(col, "caterpillar", 600, 1)
    def shown():
        r.draw(screen, looking())
        return len(r._prey_blits("caterpillar", 600, 1,
                                 BPL.parts("caterpillar", 0, "dead", it["left"] / 16), True))
    full = shown()
    for _ in range(12):
        FD.take(col, it)
    col.version += 1
    assert shown() < full
    r.season = "summer"
    a = r._prey_blits("caterpillar", 600, 1, BPL.parts("caterpillar", 0, "dead"), True)
    r.season = "winter"
    b = r._prey_blits("caterpillar", 600, 1, BPL.parts("caterpillar", 0, "dead"), True)
    assert all(yb[1] < ya[1] for (_, ya), (_, yb) in zip(a, b))
    r.set_tone(r.light, 0.0, "winter")
    r.draw(screen, looking())
