import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import sprites as S  # noqa: E402


@pytest.fixture(scope="module")
def bank():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield S.SpriteBank()
    pygame.quit()


class FakeAnt:
    def __init__(self, kind="worker", normal=(0, -1), small=False):
        self.kind, self.normal, self.dir, self.frame = kind, normal, 0, 0
        self.winged = False
        self.small = small


QBASE = S.parse(S.QUEEN_SIDE_FINE_TEXT[0])
QNAMES = ("q_c1", "q_c2", "q_cdip", "q_sqz", "q_tip")


def test_queen_grids_shape_and_differ():
    assert set(S.QUEEN_POSE_GRIDS) == set(QNAMES)
    for g in S.QUEEN_POSE_GRIDS.values():
        assert len(g) == 8 and all(len(r) == 22 for r in g)
        assert g != QBASE


def test_queen_sprite_for_pose(bank):
    q = FakeAnt("queen")
    f = bank.facing(q)
    s = bank.sprite_for(q, "q_c1")
    assert s is bank.queen_pose["q_c1"][((0, 1), bank.facing(q))]
    assert s.get_size() == bank.sprite_for(q).get_size()
    assert s is not bank.sprite_for(q)
    assert f in (0, 4)


def test_pose_names_do_not_cross(bank):
    q, w = FakeAnt("queen"), FakeAnt("worker")
    assert bank.sprite_for(q, "up") is bank.sprite_for(q)
    assert bank.sprite_for(w, "q_c1") is bank.sprite_for(w)
    assert bank.sprite_for(w, "up") is bank.worker_pose["up"][((0, 1), bank.facing(w))]


def test_callow_differs_from_worker(bank):
    w = FakeAnt("worker")
    c = bank.callow_sprite(w, "base", 0)
    base = bank.worker_side[0][((0, 1), 0)]
    assert c.get_size() == base.get_size()
    assert pygame.image.tostring(c, "RGBA") != pygame.image.tostring(base, "RGBA")
    for name in ("base", "walk2", "up"):
        assert bank.callow_sprite(w, name, 4).get_size() == base.get_size()
        assert bank.callow_sprite(FakeAnt(small=True), name, 0).get_size() == (10, 6)
    assert bank.emerge_cocoon.get_size() == (9, 4)
    assert bank.emerge_case.get_size() == (9, 4)


# Frames and picks (phase 12 block 2 step 3)
import random  # noqa: E402
import types  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import poses as P  # noqa: E402


def queen(task="rest", timer=5.0, **kw):
    d = dict(kind="queen", phase="colony", winged=False, normal=(0, -1), task=task,
             timer=timer, x=50, y=60)
    d.update(kw)
    return types.SimpleNamespace(**d)


def worker(x=10, y=60, task="rest", **kw):
    d = dict(kind="worker", role="idle", small=False, carrying=None, climb=0, share_t=0, sip=0,
             normal=(0, -1), pause=0.0, task=task, x=x, y=y, dir=0, emerge=0.0, hface=1)
    d.update(kw)
    return types.SimpleNamespace(**d)


def test_lay_frames_follow_the_timer():
    q, st, rng = queen("lay", 1.2), {}, random.Random(1)
    assert P.queen_frame(q, 0, st, rng) == "q_sqz"
    seen = []
    t = P.LAY_PULSE_LEN
    while t > 0:
        q.timer = t
        seen.append(P.queen_frame(q, 0, st, rng))
        t -= 0.01
    names = [n for i, n in enumerate(seen) if i == 0 or n != seen[i - 1]]
    assert names == ["q_sqz", "q_tip", "q_sqz", "q_tip"]
    q.timer = 2.0
    assert P.queen_frame(q, 0, st, rng) is None
    q.timer = -1.0
    assert P.queen_frame(q, 0, st, rng) is None


def test_queen_pose_none_when_winged_dead_or_back_wall():
    rng = random.Random(1)
    for kw in ({"winged": True}, {"phase": "dead"}, {"normal": (0, 0)}):
        assert P.queen_frame(queen("lay", 0.5, **kw), 0, {}, rng) is None


def test_resting_queen_cleans_then_stops():
    q, st, rng = queen("rest"), {}, random.Random(1)
    now, start = 0.0, None
    for _ in range(600):
        now += C.POSE_CHECK_S
        f = P.queen_frame(q, now, st, rng)
        if f is not None:
            start = now
            break
    assert start is not None and f == "q_c1"
    assert P.queen_frame(q, start + 0.5, st, rng) in ("q_c1", "q_c2")
    assert P.queen_frame(q, start + P.Q_CLEAN_LEN + 0.01, st, rng) in (None, "q_c1")
    q.x += 1
    st2 = {"queen": (start, start + P.Q_CLEAN_LEN, (50, 60, (0, -1), "rest")), "qnext": 1e9}
    assert P.queen_frame(q, start + 0.5, st2, rng) is None


def test_tenders_out_of_step(monkeypatch):
    monkeypatch.setattr(P, "court_slot", lambda col, k, q=None: (10 + 5 * k, 60))
    a, b = worker(10, task="court"), worker(15, task="court")
    col = types.SimpleNamespace(workers=[a, b])
    st, rng = {}, random.Random(1)
    P.tend_pick(st, col, 100.0, rng)
    ea, eb = st["act"][id(a)], st["act"][id(b)]
    assert ea[P.START] != eb[P.START]
    assert P.frame(ea, 100.0 + 1.0) == P.frame(ea, 100.0 + 1.0 + P.TEND_LEN)
    names = {P.frame(ea, 100.0 + i * 0.05) for i in range(100)}
    assert "gdown" in names
    a.x = 11                                       # leaves its slot
    P.pick(st, [a, b], 100.2, rng, (0, 0, 800, 480))
    assert id(a) not in st["act"] and id(b) in st["act"]
    b.task = "rest"
    P.pick(st, [a, b], 100.4, rng, (0, 0, 800, 480))
    assert id(b) not in st["act"]


@pytest.mark.parametrize("left,expect", [(6.0, ("cocoon", 0)), (4.6, ("out", 1)),
                                          (3.0, ("out", 9)), (1.9, ("free", 14)),
                                          (1.0, ("free", 14))])
def test_emerge_frame_stages(left, expect):
    stage, out, callow, tearing = P.emerge_frame(types.SimpleNamespace(emerge=left))
    assert (stage, out) == expect
    assert callow in ("base", "walk2", "up")
    if left == 6.0:
        assert tearing and callow == "base"
    if left == 1.0:
        assert not tearing and callow in ("base", "up")


def test_nurse_ahead_tears():
    c = worker(30, emerge=6.0, dir=0)
    near = worker(33, task="rest")
    far = worker(38, task="rest")
    behind = worker(27, task="rest")
    st = {}
    P.nurse_pick(st, [c], [c, near, far, behind], 0.0)
    assert list(st["act"]) == [id(near)]
    e = st["act"][id(near)]
    assert e[P.KIND] == "tear" and e[P.FACE] == 4
    assert P.frame(e, 0.0) == "gdown"
    c.emerge = 0.0
    P.pick(st, [c, near], 1.0, random.Random(1), (0, 0, 800, 480))
    assert st["act"] == {}


# Renderer (phase 12 block 2 step 4)
import random as _random  # noqa: E402

import test_render as TR  # noqa: E402
from modules.antfarm.ants import Ant  # noqa: E402

screen, make = TR.screen, TR.make


def _born(col, x, task="rest"):
    a = Ant("worker", x, col.queen.y, 0, 1.0, _random.Random(1))
    a.role, a.task, a.normal, a.pause = "idle", task, (0, -1), 0.0
    col.workers.append(a)
    return a


def _renderer(screen, monkeypatch):
    w, col = TR._sealed_with_brood()
    col.items = []
    monkeypatch.setattr(C, "POSE_RATE", 0.0)
    monkeypatch.setattr(C, "POSE_LOW_P", 0.0)
    monkeypatch.setattr(C, "GROOM_P", 0.0)
    monkeypatch.setattr(C, "QPOSE_RATE", 0.0)
    return w, col


def test_renderer_queen_lay_pose(screen, monkeypatch):
    w, col = _renderer(screen, monkeypatch)
    col.queen.normal = (0, -1)
    col.queen.task, col.queen.timer = "lay", 0.5
    col.version += 1
    r = make(w, colony=col)
    r.mono = lambda: 0.0
    assert r.draw(screen)
    want = r.bank.sprite_for(col.queen, "q_sqz")
    tip = r.bank.sprite_for(col.queen, "q_tip")
    assert any(s is want or s is tip for s, _ in r.blit_list)
    assert not any(s is r.bank.sprite_for(col.queen) for s, _ in r.blit_list)
    assert not r.draw(screen)


def test_renderer_emergence(screen, monkeypatch):
    w, col = _renderer(screen, monkeypatch)
    a = _born(col, 500)                  # inside the default view (frame px 800 to 1600)
    a.small = False
    col.items = [{"kind": "case", "x": a.x, "y": a.y, "t": 0.0, "dumped": False}]
    a.emerge = C.EMERGE_S
    col.version += 1
    r = make(w, colony=col)
    r.mono = lambda: 0.0
    assert r.draw(screen)
    bank = r.bank
    case_pos = (bank.refuse_sprite(col.items[0], r.light),
                S.place_fine(9, 4, a.x, a.y, (0, -1)))
    assert any(s is bank.emerge_cocoon for s, _ in r.blit_list)
    assert case_pos not in r.blit_list
    assert not any(s is bank.sprite_for(a) for s, _ in r.blit_list)
    a.emerge = 3.0
    assert r.draw(screen)
    shown = [s for s, _ in r.blit_list]
    assert any(s is bank.emerge_case for s in shown)
    assert not any(s is bank.emerge_cocoon for s in shown)
    assert not any(s is bank.sprite_for(a) for s in shown)
    a.emerge = 1.0
    assert r.draw(screen)
    face = bank.facing(a)
    free = [bank.callow_sprite(a, n, face) for n in ("base", "walk2", "up")]
    assert any(s is f for s, _ in r.blit_list for f in free)
    a.emerge = 0.0
    assert r.draw(screen)
    assert any(s is bank.sprite_for(a) for s, _ in r.blit_list)
    assert case_pos in r.blit_list
    assert not r.draw(screen)
