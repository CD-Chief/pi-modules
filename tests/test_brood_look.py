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
