import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import sprites as S  # noqa: E402


@pytest.fixture(scope="module")
def pg():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


class FakeAnt:
    def __init__(self, normal, dir, kind="worker"):
        self.kind, self.normal, self.dir, self.frame = kind, normal, dir, 0
        self.winged = False


BASE = S.parse(S.WORKER_SIDE_FINE_TEXT[0])
NAMES = ("up", "fwd", "tap", "c1", "c2", "c3", "dip", "low", "low2", "gdown")


def test_pose_grids_shape_and_differ():
    assert set(S.WORKER_POSE_GRIDS) == set(NAMES)
    for name, g in S.WORKER_POSE_GRIDS.items():
        assert len(g) == 7 and all(len(r) == 14 for r in g), name
        assert g != BASE, name


def test_low_rests_on_the_floor():
    for name in ("low", "low2"):
        g = S.WORKER_POSE_GRIDS[name]
        assert all(c == "." for r in (0, 1) for c in g[r])
        assert any(c != "." for c in g[6])


def test_sprite_for_pose(pg):
    bank = S.SpriteBank()
    assert len(bank.worker_pose) == 10
    a = FakeAnt((0, -1), 0)
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    assert bank.sprite_for(a, "up") is bank.worker_pose["up"][((0, 1), 0)]
    assert bank.sprite_for(a, "up", 4) is bank.worker_pose["up"][((0, 1), 4)]
    w = FakeAnt((1, 0), 6)
    assert bank.sprite_for(w, "tap") is bank.worker_pose["tap"][((-1, 0), 6)]
    assert bank.sprite_for(w, "tap", 4) is bank.worker_pose["tap"][((-1, 0), 6)]
    q = FakeAnt((0, -1), 0, kind="queen")
    assert bank.sprite_for(q, "up") is bank.sprite_for(q)
    back = FakeAnt((0, 0), 5)
    assert bank.sprite_for(back, "up") is bank.worker_top[0][5]


def test_face_kept_on_base_frame(pg):
    bank = S.SpriteBank()
    a = FakeAnt((0, -1), 0)
    a.hface = 1
    assert bank.sprite_for(a, None, 4) is bank.worker_side[0][((0, 1), 4)]
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    w = FakeAnt((1, 0), 6)
    assert bank.sprite_for(w, None, 4) is bank.worker_side[0][((-1, 0), 6)]


# ---- picker (step 2) ----
import random  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import poses as P  # noqa: E402
from modules.antfarm.ants import Ant  # noqa: E402

VIEW = (0, 0, 800, 480)


def mk(x, y=50, task="rest", role="idle", normal=(0, -1)):
    a = Ant("worker", x, y, 0, 1.0, random.Random(0))
    a.role, a.task, a.normal, a.pause = role, task, normal, 0.0
    return a


def run(ants, checks, rng, state=None, t0=0.0, each=None):
    state = {} if state is None else state
    now = t0
    for _ in range(checks):
        P.pick(state, ants, now, rng, VIEW)
        if each:
            each(state, now)
        now += C.POSE_CHECK_S
    return state


def test_caps():
    ants = [mk(20 + 3 * i, y=50 + i // 10) for i in range(30)]
    rng = random.Random(1)
    top = [0, 0]

    def each(state, now):
        act = state["act"]
        top[0] = max(top[0], sum(1 for e in act.values() if e[P.KIND] != "low"))
        top[1] = max(top[1], sum(1 for e in act.values() if e[P.KIND] == "low"))
    run(ants, 2000, rng, each=each)
    assert 0 < top[0] <= C.POSE_MAX
    assert 0 < top[1] <= C.POSE_LOW_MAX


def test_ineligible_never_posed():
    bad = [mk(10, role="test"), mk(20), mk(30), mk(40), mk(50, task="go"),
           mk(60, normal=(0, 0))]
    bad[1].carrying = 3
    bad[2].climb = 1.0
    bad[3].share_t = 1.0
    state = run(bad, 3000, random.Random(2))
    assert state["act"] == {}


def test_moving_drops_entry():
    a = mk(40)
    rng = random.Random(3)
    state = {}
    now = 0.0
    while not state.get("act") and now < 2000:
        P.pick(state, [a], now, rng, VIEW)
        now += C.POSE_CHECK_S
    assert state["act"]
    a.x += 1
    P.pick(state, [a], now, rng, VIEW)
    assert id(a) not in state["act"]


def test_frame_walks_clean():
    a = mk(40)
    e = P._entry("clean", 10.0, 10.0 + P.LEN["clean"], a)
    t = 10.0
    for name, d in P.CLEAN:
        assert P.frame(e, t + d / 2) == name
        t += d
    assert P.frame(e, e[P.UNTIL]) is None
    assert P.frame(e, e[P.UNTIL] + 5) is None


def test_low_lift():
    a = mk(40)
    e = P._entry("low", 0.0, 20.0, a, None, 5.0)
    assert P.frame(e, 1.0) == "low"
    assert P.frame(e, 5.3) == "low2"
    assert P.frame(e, 6.0) == "low"


def test_groom_pair_faces_each_other():
    a, b = mk(40), mk(47)
    rng = random.Random(4)
    state = {}
    now = 0.0
    seen = None
    while seen is None and now < 1000:
        P.pick(state, [a, b], now, rng, VIEW)
        act = state["act"]
        if act.get(id(a), (None,))[0] == "groom":
            seen = (act[id(a)], act[id(b)])
        elif act.get(id(b), (None,))[0] == "groom":
            seen = (act[id(b)], act[id(a)])
        now += C.POSE_CHECK_S
    assert seen is not None
    g, o = seen
    assert o[P.KIND] == "groomed"
    assert {g[P.FACE], o[P.FACE]} == {0, 4}
    first = g[P.ANT] if g[P.ANT].x < o[P.ANT].x else o[P.ANT]
    assert (g if g[P.ANT] is first else o)[P.FACE] == 0


def test_far_pair_never_grooms():
    a, b = mk(40), mk(52)
    state = run([a, b], 4000, random.Random(5),
                each=lambda s, n: None)
    assert all(e[P.KIND] != "groom" for e in state["act"].values())
    seen = set()
    rng = random.Random(6)
    st = {}
    for i in range(4000):
        P.pick(st, [a, b], i * C.POSE_CHECK_S, rng, VIEW)
        seen.update(e[P.KIND] for e in st["act"].values())
    assert "groom" not in seen and "groomed" not in seen


def test_starts_spread():
    ants = [mk(20 + 3 * i, task="go") for i in range(12)]
    for a in ants:
        a.pause = 1e9
    rng = random.Random(7)
    state = {}
    starts = set()
    for i in range(1200):
        P.pick(state, ants, i * C.POSE_CHECK_S, rng, VIEW)
        for e in state["act"].values():
            starts.add((id(e[P.ANT]), e[P.START]))
    assert len({s for _, s in starts}) > 5


# ---- renderer (step 3) ----
import test_render as TR  # noqa: E402

_sealed_with_brood, make = TR._sealed_with_brood, TR.make
legacy_size, screen = TR.legacy_size, TR.screen   # fixtures reused here


def _born(col, x, task="rest"):
    a = Ant("worker", x, col.queen.y, 0, 1.0, random.Random(1))
    a.role, a.task, a.normal, a.pause = "idle", task, (0, -1), 0.0
    col.workers.append(a)
    return a


def test_renderer_draws_pose_and_redraws_only_on_a_frame_change(screen, monkeypatch):
    w, col = _sealed_with_brood()
    a = _born(col, col.queen.x + 3)
    col.version += 1
    r = make(w, colony=col)
    t = [0.0]
    r.mono = lambda: t[0]
    monkeypatch.setattr(C, "POSE_RATE", 0.0)
    monkeypatch.setattr(C, "POSE_LOW_P", 0.0)
    monkeypatch.setattr(C, "GROOM_P", 0.0)
    assert r.draw(screen)
    base = r.bank.sprite_for(a)
    assert any(s is base for s, _ in r.blit_list)
    r.poses["act"] = {id(a): P._entry("clean", 0.0, P.LEN["clean"], a)}
    t[0] = 0.1
    assert r.draw(screen)
    posed = r.bank.sprite_for(a, "c1", None)
    assert any(s is posed for s, _ in r.blit_list)
    assert not any(s is base for s, _ in r.blit_list)
    t[0] = 0.15
    assert not r.draw(screen)                  # same frame: nothing redrawn
    t[0] = 0.25
    assert r.draw(screen)                      # c2
    assert any(s is r.bank.sprite_for(a, "c2", None) for s, _ in r.blit_list)
    t[0] = P.LEN["clean"] + 1.0
    assert r.draw(screen)                      # entry over: base sprite is back
    assert not r.poses["act"]
    assert any(s is base for s, _ in r.blit_list)
    assert not r.draw(screen)
