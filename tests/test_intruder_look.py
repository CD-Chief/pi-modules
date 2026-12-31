"""The digging beetle drawn (phase 16 block 4)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import intruder as IN  # noqa: E402
from modules.antfarm import sprites as S  # noqa: E402

from test_burrow import ANGLE, scene  # noqa: E402
from test_render_view import make, view  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def ready():
    col, x0 = scene()
    r = make(col.world, col)
    s = IN.spawn(col, x0, ANGLE, 1)
    return col, x0, r, s


def until(col, s, state, dt=0.5):
    for _ in range(3000):
        if s.state == state:
            return
        IN.step(col, dt)
    assert s.state == state


def looking(s):
    x, y, _ = s.pose()
    return view(C.SCALE * x - 400, C.SCALE * y - 240)


def rect(s):
    return looking(s)[:4]


def body(surface):
    return surface.get_bounding_rect()


def test_size_and_mirror(screen):
    east, west = S.beetle_sprite(1.0, False, 0, 0), S.beetle_sprite(1.0, True, 0, 0)
    assert 36 <= body(east).w <= 44 and 10 <= body(east).h <= 18
    a = pygame.transform.flip(east, True, False)
    for x in range(0, 64, 3):
        for y in range(0, 64, 3):
            assert a.get_at((x, y)) == west.get_at((x, y))
    assert S.beetle_sprite(1.0, False, 1, 0).get_view("2").raw != east.get_view("2").raw


@pytest.mark.parametrize("d", [1, -1])
def test_nose_first_both_ways_in_and_out(screen, d):
    col, x0, r, s = ready()
    if d < 0:                       # the same line the other way round
        room = col.nest.rooms[0]
        shift = 2 * x0 - (x0 + 25) - (x0 + 54)
        room["cells"] = [(x + shift, y) for x, y in room["cells"]]
        room["floor"] = [(x + shift, y) for x, y in room["floor"]]
        for c in room["cells"]:
            col.world.dig(*c)
        col.intruder = None
        s = IN.spawn(col, x0, ANGLE, -1)
    until(col, s, "in")
    assert r._intruder_step(rect(s))
    _, left, _, tilt, _, _ = r.beetle_key
    assert left == (d < 0) and 0 < -d * tilt <= 75          # nose down
    IN.flee(col, s)
    r._intruder_step(rect(s))
    _, left, _, tilt, _, _ = r.beetle_key
    assert left == (d > 0) and 0 < -d * tilt <= 75          # mirrored, nose up


def test_nothing_out_of_view_and_the_key_follows(screen):
    col, x0, r, s = ready()
    until(col, s, "dig")
    assert not r._intruder_step((0, 0, 800, 480)) and r.beetle_blit is None
    assert r._intruder_step(rect(s)) and r.beetle_blit is not None
    assert not r._intruder_step(rect(s))
    before = r.beetle_key
    for _ in range(8):
        IN.step(col, 0.5)
    assert r._intruder_step(rect(s)) and r.beetle_key != before
    col.intruder = None
    assert r._intruder_step(rect(s)) and r.beetle_blit is None


def test_a_moving_beetle_builds_no_blits(screen, monkeypatch):
    col, x0, r, s = ready()
    until(col, s, "in")
    cam = looking(s)
    r.draw(screen, view=cam)
    built = []
    monkeypatch.setattr(r, "_build_blits", lambda: built.append(1))
    monkeypatch.setattr(r, "_compose_big", lambda rect: built.append(2))
    monkeypatch.setattr(r, "_anim_update", lambda rect: False)
    monkeypatch.setattr(r, "_pose_update", lambda rect: False)
    for _ in range(4):
        IN.step(col, 0.3)
        r._intruder_step(cam[:4])
    assert not built
