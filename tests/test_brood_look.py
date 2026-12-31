"""Brood look (phase 11 block 8): sprites, look keys, low heap layout, animation."""
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import sprites as S


@pytest.fixture(scope="module")
def bank():
    return S.SpriteBank()


def test_cocoon_shapes_parse_and_sizes_match():
    assert len(S.COCOON_FINE_TEXT) == 6
    for i, t in enumerate(S.COCOON_FINE_TEXT):
        g = S.parse(t)
        assert len({len(r) for r in g}) == 1
        assert 8 <= len(g[0]) <= 10 and 4 <= len(g) <= 5
        assert B.COCOON_SIZES[i] == (len(g[0]), len(g))
        assert B.sprite_size({"stage": "pupa", "shape": i}) == (len(g[0]), len(g))


def test_flip_is_the_mirror_and_tones_differ(bank):
    it = {"stage": "pupa", "shape": 4, "flip": False, "tone": 0}
    a = bank.brood_sprite(it)
    b = bank.brood_sprite(dict(it, flip=True))
    w, h = a.get_size()
    assert b.get_size() == (w, h)
    for x in range(w):
        for y in range(h):
            assert a.get_at((x, y)) == b.get_at((w - 1 - x, y))
    cols = {tuple(bank.brood_sprite(dict(it, tone=t)).get_at((2, 2))) for t in range(3)}
    assert len(cols) == 3


def test_bare_item_gives_todays_cocoon(bank):
    s = bank.brood_sprite({"stage": "pupa"})
    assert s.get_size() == (9, 4)
    assert s is bank.brood_sprite({"stage": "pupa", "shape": 0, "flip": False, "tone": 0})


def test_carried_cocoon_uses_held_look(bank):
    held = {"stage": "pupa", "shape": 2, "flip": True, "tone": 1}
    ant = SimpleNamespace(carrying="pupa", held=held)
    assert bank.carried_pupa(ant) is bank.brood_sprite(held)
    ant2 = SimpleNamespace(carrying="brood", held=held)
    assert bank.carried_pupa(ant2) is bank.brood_sprite(held)
    assert bank.carried_pupa(SimpleNamespace(carrying="pupa", held=None)).get_size() == (9, 4)


@pytest.mark.parametrize("age_d", [0.0, 3.0, 20.0])
def test_larva_flip_and_wriggle_frame(bank, age_d):
    it = {"stage": "larva", "age": age_d * C.LIFE_DAY_S}
    n = B.larva_size(it)
    a, up = bank.brood_sprite(it), bank.brood_sprite(it, up=True)
    assert up.get_width() == a.get_width() and up.get_height() == a.get_height() + 1
    for x in range(a.get_width()):          # same bottom row
        assert tuple(up.get_at((x, up.get_height() - 1))) == tuple(a.get_at((x, a.get_height() - 1)))
    f = bank.brood_sprite(dict(it, flip=True))
    w = a.get_width()
    assert tuple(f.get_at((0, 0))) == tuple(a.get_at((w - 1, 0)))
    assert n in (0, 1, 2)


# ---- step 2: look keys ----

import random  # noqa: E402

from modules.antfarm import state  # noqa: E402

KEYS = ("shape", "flip", "tone", "spot", "order")


def _mix(n_egg=4, n_larva=6, n_pupa=5):
    out = [{"stage": "egg", "age": 0.0, "fed": 0.0, "pile": 0, "small": True} for _ in range(n_egg)]
    out += [{"stage": "larva", "age": 1.0, "fed": 0.0, "pile": 0, "small": True} for _ in range(n_larva)]
    out += [{"stage": "pupa", "age": 1.0, "fed": 0.0, "pile": 0, "small": True} for _ in range(n_pupa)]
    return out


def test_dress_gives_keys_and_is_idempotent():
    br = _mix()
    B.dress(br, random.Random(1))
    for b in br:
        assert all(k in b for k in KEYS)
        assert 0 <= b["shape"] <= 5 and b["tone"] in (0, 1, 2) and -2.5 <= b["spot"] <= 2.5
        assert ("stray" in b) == (b["stage"] == "larva")
        if b["stage"] == "larva":
            assert 0 <= b["stray_at"] <= 1
    orders = [b["order"] for b in br]
    assert orders == list(range(len(br)))
    snap = [dict(b) for b in br]
    B.dress(br, random.Random(99))
    assert br == snap


def test_saved_keys_win_and_order_grows():
    br = _mix(1, 0, 2)
    br[0].update(shape=3, flip=True, tone=2, spot=0.5, order=10)
    B.dress(br, random.Random(2))
    assert (br[0]["shape"], br[0]["flip"], br[0]["tone"], br[0]["order"]) == (3, True, 2, 10)
    assert br[1]["order"] == 11 and br[2]["order"] == 12


def test_stage_change_keeps_look_clears_place():
    b = {"stage": "egg", "age": C.EGG_D * C.LIFE_DAY_S, "fed": 0.0, "pile": 0, "small": True}
    br = [b]
    B.dress(br, random.Random(3))
    look = (b["shape"], b["flip"], b["tone"])
    q = SimpleNamespace(reserve=1.0)
    B._sub(br, q, 1.0, False, None, True, [])
    assert b["stage"] == "larva" and not any(k in b for k in B.PLACE_KEYS)
    assert (b["shape"], b["flip"], b["tone"]) == look
    B.dress(br, random.Random(4))
    assert "stray" in b and b["order"] == 0
    b["age"] = C.LARVA_D * C.LIFE_DAY_S
    b["fed"] = 1.0
    B._sub(br, q, 1.0, False, None, True, [])
    assert b["stage"] == "pupa" and not any(k in b for k in B.PLACE_KEYS)
    assert (b["shape"], b["flip"], b["tone"]) == look


def test_dress_does_not_touch_colony_rng(monkeypatch):
    from test_state import _mid_brood
    w, col = _mid_brood(monkeypatch)
    before = col.rng.getstate()
    B.dress(col.brood, col.look_rng)
    assert col.rng.getstate() == before
    assert col.look_rng is not col.rng


def test_roundtrip_dressed_brood_and_look_rng(monkeypatch):
    from test_state import _mid_brood, roundtrip
    w, col = _mid_brood(monkeypatch)
    B.dress(col.brood, col.look_rng)
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert c2.brood == col.brood
    assert state.snapshot(w2, c2, 1.0) == snap
    assert c2.look_rng.getstate() != col.look_rng.getstate() or col.queen.laid == 0


def test_nurse_drop_clears_place_keys(monkeypatch):
    from test_brood_rooms import nursing
    w, col, idx = nursing(monkeypatch, 5)
    b = {"stage": "pupa", "age": 1.0, "fed": 0.0, "pile": 0, "small": False}
    col.brood.append(b)
    B.dress(col.brood, col.look_rng)
    look = (b["shape"], b["flip"], b["tone"])
    a = col.workers[0]
    a.held, a.carrying, a.task = b, "pupa", "move"
    col.brood.remove(b)
    a.target = (idx[0], -1)
    a.x, a.y = col.pile_anchor(idx[0])[:2]
    for _ in range(40):
        col.update(0.5)
        if a.held is None:
            break
    assert a.held is None and b in col.brood
    assert b["pile"] == idx[0] and "order" not in b      # re-dressed at the next draw
    assert (b["shape"], b["flip"], b["tone"]) == look


# ---- step 3: low heap layout ----

from test_brood import _nest, _room_nest  # noqa: E402
from modules.antfarm import food as FD  # noqa: E402


def _dressed(pile, n_egg=6, n_larva=8, n_pupa=10, seed=7):
    out = []
    for b in _mix(n_egg, n_larva, n_pupa):
        b["pile"] = pile
        out.append(b)
    for k, b in enumerate(out):
        if b["stage"] == "larva":
            b["age"] = (1 + k % 3 * 6) * C.LIFE_DAY_S
    B.dress(out, random.Random(seed))
    return out


def _floor_px(n, i):
    floor, _ = B.pile_floor(n, i)
    fl = {}
    for x, y in floor:
        fl[2 * x] = fl[2 * x + 1] = 2 * y + 2
    return fl


def _rect(b, left, top):
    w, h = B.sprite_size(b)
    return left, top, left + w, top + h


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


@pytest.mark.parametrize("side", [1, -1])
def test_layout_deterministic_and_nothing_floats(side):
    n = _room_nest(side)
    items = _dressed(1)
    pos = B.pile_layout(items, n)
    assert pos == B.pile_layout(items, n) and len(pos) == len(items)
    fl = _floor_px(n, 1)
    placed = []
    for b, left, top in pos:
        w, h = B.sprite_size(b)
        a = left + w // 4
        mid = range(a, max(a + 1, left + w - w // 4))
        yb = top + h - 1
        on_floor = any(fl[c] == yb + 1 or fl[c] == yb for c in mid)
        on_brood = any(r[0] <= c < r[2] and r[1] <= yb + 1 < r[3] + 1 for c in mid for r in placed)
        assert on_floor or on_brood, (b["stage"], left, top)
        placed.append(_rect(b, left, top))


@pytest.mark.parametrize("side", [1, -1])
def test_reach_seven_px_on_a_flat_room(side):
    n = _room_nest(side, 40)    # 80 px: two layers of 9 px cocoons hold 12 (18 cells, 36 px, cannot)
    items = [dict(b) for b in _dressed(1, 0, 0, 12)]
    pos = B.pile_layout(items, n)
    floor_px = 2 * 120 + 2
    for b, left, top in pos:
        assert floor_px - top <= C.BROOD_REACH, top
        assert top >= 2 * (116 + 1)


def test_bare_dicts_spread_by_the_candidate_walk():
    n = _room_nest(1, 40)
    items = [{"stage": "pupa", "age": 0.0, "fed": 0.0, "pile": 1, "small": False} for _ in range(12)]
    pos = B.pile_layout(items, n)
    assert all(2 * 120 + 2 - t <= C.BROOD_REACH for _, _, t in pos)


@pytest.mark.parametrize("side", [1, -1])
def test_thirty_items_on_a_short_floor_stay_inside(side):
    n = _room_nest(side, 8)
    items = _dressed(1, 10, 10, 10)
    xs = [x for x, _ in n.rooms[0]["floor"]]
    for b, left, top in B.pile_layout(items, n):
        w, h = B.sprite_size(b)
        assert top >= 2 * (116 + 1)
        assert 2 * min(xs) <= left and left + w - 1 <= 2 * max(xs) + 1


@pytest.mark.parametrize("side", [1, -1])
def test_no_overlap_with_the_store_heap(side):
    n = _nest(side)
    n.rooms = []
    items = _dressed(0, 12, 12, 12)
    store = [(FD.STORE_W[k], FD.STORE_HT[k], left, top) for k, left, top in FD.store_layout(n, C.STORE_PELLETS)]
    boxes = [(left, top, left + w, top + h) for w, h, left, top in store]
    assert boxes
    for b, left, top in B.pile_layout(items, n):
        r = _rect(b, left, top)
        assert not any(_overlap(r, s) for s in boxes), (b["stage"], r)


def test_removing_the_last_dropped_item_moves_nothing():
    n = _room_nest(1)
    items = _dressed(1)
    full = B.pile_layout(items, n)
    last = max(items, key=lambda b: b["order"])
    rest = [b for b in items if b is not last]
    part = B.pile_layout(rest, n)
    assert [(id(b), l, t) for b, l, t in full if b is not last] == [(id(b), l, t) for b, l, t in part]


def test_stage_groups_and_heap_near_anchor():
    n = _room_nest(1, 18)
    items = _dressed(1, 8, 12, 12)
    pos = B.pile_layout(items, n)
    ax, _ = B.pile_anchor(n, 1)

    def mid(b, left):
        return left + B.sprite_size(b)[0] / 2

    def mean(sel):
        v = [mid(b, left) for b, left, _ in pos if sel(b)]
        return sum(v) / len(v)
    pup = mean(lambda b: b["stage"] == "pupa")
    egg = mean(lambda b: b["stage"] == "egg")
    lar = mean(lambda b: b["stage"] == "larva" and not b["stray"])
    assert egg > pup > lar                       # the wall is at the right for side 1
    assert (2 * ax + 1 - pup) / 2 <= C.HEAP_NEAR + 1


# ---- step 4: a little life ----

class FakeRng:
    def __init__(self, v):
        self.v = v

    def random(self):
        return self.v


def _lay(items, step=20):
    return [(b, 100 + step * i, 100) for i, b in enumerate(items)]


def _larvae(n, hunger=0.0):
    return [{"stage": "larva", "age": 0.0, "hunger": hunger} for _ in range(n)]


def test_never_more_than_three_animated():
    items = _lay(_larvae(20) + [{"stage": "pupa", "age": 0.0}] * 5)
    st = {}
    act = B.anim_pick(st, items, [], 0.0, FakeRng(0.0))
    assert len(act) == C.BROOD_ANIM_MAX == 3
    for i in range(1, 40):
        act = B.anim_pick(st, items, [], i * 0.5, FakeRng(0.0))
        assert len(act) <= 3


def test_twitch_starts_when_a_worker_is_near_only():
    p = {"stage": "pupa", "age": 0.0, "shape": 0}
    items = _lay([p])
    left, top = items[0][1:]
    cell = ((left + 4) // 2, (top + 3) // 2)
    rng = FakeRng(0.2)       # under TWITCH_NEAR_P, over the spontaneous rate
    assert B.anim_pick({}, items, [], 0.0, rng) == {}
    assert B.anim_pick({}, items, [(cell[0] + 9, cell[1])], 0.0, rng) == {}
    act = B.anim_pick({}, items, [(cell[0] + 3, cell[1] - 3)], 0.0, rng)
    assert [e[1] for e in act.values()] == ["twitch"]
    # once per visit: a worker that stays does not twitch it again
    st = {}
    B.anim_pick(st, items, [cell], 0.0, rng)
    assert B.anim_pick(st, items, [cell], 5.0, rng) == {}


def test_twitch_when_a_neighbour_was_taken():
    items = _lay([{"stage": "pupa", "age": 0.0}])
    left, top = items[0][1:]
    assert B.anim_pick({}, items, [], 0.0, FakeRng(0.9), gone=[(left + 6, top - 3)])
    assert not B.anim_pick({}, items, [], 0.0, FakeRng(0.9), gone=[(left + 30, top)])


def test_hungry_larvae_wriggle_more():
    def starts(hunger, seed):
        rng, st, n, prev = random.Random(seed), {}, 0, set()
        items = _lay(_larvae(1, hunger))
        for i in range(1000):
            act = B.anim_pick(st, items, [], i * 0.5, rng)
            cur = set(act)
            n += len(cur - prev)
            prev = cur
        return n
    fed = starts(0.0, 1)
    hungry = starts(C.LARVA_DANGER, 1)
    assert hungry > fed * 1.5 and fed > 0


def test_frames_swap_every_swap_s_and_return():
    st = {}
    items = _lay(_larvae(1))
    act = B.anim_pick(st, items, [], 10.0, FakeRng(0.0))
    e = next(iter(act.values()))
    assert e[1] == "wriggle" and e[0] == pytest.approx(10.0 + C.WRIGGLE_S)
    seen = [B.anim_on(e, 10.0 + k * 0.1 + 0.01) for k in range(14)]
    assert seen[:3] == [True] * 3 and seen[3:6] == [False] * 3 and seen[6:9] == [True] * 3
    assert not B.anim_on(e, 10.0 + C.WRIGGLE_S + 0.01)
    assert not B.anim_pick(st, items, [], 12.0, FakeRng(0.9))      # expired and dropped


def test_removed_item_drops_out():
    items = _lay(_larvae(2))
    st = {}
    B.anim_pick(st, items, [], 0.0, FakeRng(0.0))
    assert len(st["act"]) == 2
    B.anim_pick(st, items[:1], [], 0.1, FakeRng(0.9))
    assert list(st["act"]) == [id(items[0][0])]
