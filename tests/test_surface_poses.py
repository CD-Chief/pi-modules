"""Phase 12 block 3: creature pose sprites, frames, aphid shift and drop."""
from modules.antfarm import config as C
from modules.antfarm import sprites as S


def test_pose_grids_same_size_and_differ():
    for kind, poses in S.CREATURE_POSE_GRIDS.items():
        base = poses["base"]
        for name, g in poses.items():
            assert (len(g), len(g[0])) == (len(base), len(base[0])), (kind, name)
            if name != "base":
                assert g != base, (kind, name)


def test_frame_sprites():
    bank = S.SpriteBank()
    a = bank.creature("beetle", 1.0, False, False, "walk")
    b = bank.creature("beetle", 1.0, False, False)
    assert a is not b and a.get_width() == C.CREATURE_WIDTHS["beetle"] == 32
    assert bank.creature("beetle", 1.0, False, False, "walk") is a


def test_left_is_mirror():
    """Nearest-neighbour scaling is not exactly symmetric, so compare the opaque mass of each
    half: the left sprite has the right one's halves swapped."""
    bank = S.SpriteBank()
    r = bank.creature("woodlouse", 1.0, False, False, "walk")
    l = bank.creature("woodlouse", 1.0, True, False, "walk")
    w, h = r.get_size()
    assert l.get_size() == (w, h)

    def mass(s, x0, x1):
        return sum(s.get_at((x, y)) != (255, 0, 255, 255) for x in range(x0, x1) for y in range(h))
    half = w // 2
    assert abs(mass(r, 0, half) - mass(l, w - half, w)) <= 10
    assert abs(mass(r, w - half, w) - mass(l, 0, half)) <= 10


def test_no_frame_keeps_size():
    bank = S.SpriteBank()
    for kind in S.CREATURE_TEXT:
        g = S.parse(S.CREATURE_TEXT[kind])
        w = C.CREATURE_WIDTHS[kind]
        assert bank.creature(kind).get_size() == (w, max(1, round(len(g) * w / len(g[0]))))


# Step 2: frames, aphid shift and drop.
import random  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from modules.antfarm import poses as P  # noqa: E402
from modules.antfarm.creatures import Creature  # noqa: E402


def _cr(kind, state, timer=0.0):
    c = Creature(kind, 10.0, 1)
    c.state, c.timer = state, timer
    return c


def test_beetle_legs_and_antenna():
    c = _cr("beetle", "walk")
    seen = {P.creature_frame(c, i * 0.01, 0.0) for i in range(2000)}
    assert {"base", "walk", "walk_up"} <= seen
    assert P.creature_frame(c, 0.0, 0.0) == "base"
    assert P.creature_frame(c, 0.14, 0.0) in ("walk", "walk_up", "walk_dn")


def test_springtail_states():
    assert P.creature_frame(_cr("springtail", "rest", 0.3), 5.0, 0.0) == "crouch"
    seen = {P.creature_frame(_cr("springtail", "rest", 2.0), i * 0.01, 0.0) for i in range(300)}
    assert seen == {"base", "ant"}
    assert P.creature_frame(_cr("springtail", "hop"), 1.0, 0.0) == "base"


def test_ladybird_states():
    assert P.creature_frame(_cr("ladybird", "wait", 0.4), 3.0, 0.0) == "open"
    seen = {P.creature_frame(_cr("ladybird", "wait", 50), i * 0.01, 0.0) for i in range(600)}
    assert seen == {"base", "lift", "open"}
    assert P.creature_frame(_cr("ladybird", "fly"), 1.0, 0.0) == "open"
    assert P.creature_frame(_cr("ladybird", "gone"), 1.0, 0.0) is None
    assert P.creature_frame(_cr("slug", "walk"), 1.0, 0.0) is None


def test_aphid_shift():
    rng, st = random.Random(1), {}
    cls = [(0, 6, 100), (1, 5, 5000)]
    started = False
    for i in range(200):
        now = i * C.POSE_CHECK_S
        act = P.aphid_shift(st, cls, now, rng, (0, 400))
        assert set(act) <= {0}
        started = started or 0 in act
        for e in act.values():
            assert e[1] > now and e[1] - now <= C.APHID_SHIFT_S[1] + 1e-9
    assert started
    st2 = {"aph": {0: (1, 1e9, 0, 1)}}
    assert P.aphid_shift(st2, cls, 0.0, rng, (1000, 2000)) == {}
    act = P.aphid_shift({"aph": {0: (1, 3.0, 0, 1)}}, cls, 3.5, rng, (0, 400))
    assert 0 not in act or act[0][1] > 3.5


def test_aphid_drop():
    cl = {"aphids": [(2, -10), (4, -20), (2, -30)]}
    w = SimpleNamespace(task="milk", perch=3, climb=20.0, climb_t=5.0)
    assert P.aphid_drop(cl, 3, [w]) is None
    w.climb_t = 2.0
    assert P.aphid_drop(cl, 3, [w]) == 1
    assert P.aphid_drop(cl, 4, [w]) is None


# Step 3: the renderer.
import random as _random  # noqa: E402
from datetime import datetime, timezone  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import aphids as AP  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def _renderer(clock):
    col = Colony(W.World(42), _random.Random(42))
    sky = Sky(1, (51.48, 0.0), SkyClock(at=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc),
                                        speed=1e-9), mono=lambda: 0.0)
    sky.set_weather(0)
    return col, Renderer(col.world, palette.WORLD, sky, col, mono=clock)


def _shown(r):
    for i, cl in enumerate(r.clusters):
        if AP.shown(r.world, r.stems[cl["stem"]]):
            return i, cl
    raise AssertionError("no shown cluster")


def _aphid_blits(r, ci):
    r.cur_view = (0, 0, 10 ** 5, 10 ** 5)
    r._build_blits()
    spr = r.aphid_spr[0]
    return [pos for s, pos in r.blit_list if s is spr]


def test_aphid_blits_and_shift_and_drop(screen):
    t = [0.0]
    col, r = _renderer(lambda: t[0])
    ci, cl = _shown(r)
    st = r.stems[cl["stem"]]
    n_all = len(AP.clusters(42, r.stems)[0])
    base = _aphid_blits(r, ci)
    fx = 2 * st["x"] + st["bx"]
    fy = 2 * int(col.world.surface[st["x"]]) + 1
    for dx, dy in cl["aphids"]:
        assert (fx + dx - 1, fy + dy - 1) in base
    assert len(base) >= len(cl["aphids"]) and n_all >= 1
    r.poses["aph"] = {ci: (0, 1e9, 1, 0)}
    moved = _aphid_blits(r, ci)
    x0, y0 = fx + cl["aphids"][0][0] - 1, fy + cl["aphids"][0][1] - 1
    assert (x0 + 1, y0) in moved and (x0, y0) not in moved
    r.poses["aph"] = {}
    from test_death import born
    a = born(col, st["x"], col.world.surface[st["x"]] - 1)
    a.role, a.task, a.perch, a.climb, a.climb_t = "forage", "milk", cl["stem"], 20.0, 2.0
    col.version += 1
    n = len(r.blit_list)
    _aphid_blits(r, ci)
    drops = [1 for s, _ in r.blit_list if s is r.aphid_spr[1]]
    assert len(drops) == 1 and r.aphid_spr[1].get_size() == (2, 2)
    assert n >= 0


def test_creature_frames_blit(screen):
    t = [0.0]
    col, r = _renderer(lambda: t[0])
    c = _cr("beetle", "walk")
    c.fx = 100.0
    c.y = int(col.world.surface[100]) - 1
    col.creature = c
    r.cur_view = (0, 0, 10 ** 5, 10 ** 5)
    r._build_blits()
    r._creature_frame(c)
    r.cr_t0 = 0.0
    bank = r.bank
    t[0] = 0.0
    r._build_blits()
    s0 = r.blit_list[-1][0]
    t[0] = 0.14
    r._build_blits()
    s1 = r.blit_list[-1][0]
    assert s0 is bank.creature("beetle", r.light, False, False, "base")
    assert s1 is bank.creature("beetle", r.light, False, False, "walk")


def test_still_scene_no_redraw(screen):
    col, r = _renderer(lambda: 0.0)
    view = (0, 0, 800, 480, 1)
    assert r.draw(screen, view) is not False
    assert r.draw(screen, view) is False
