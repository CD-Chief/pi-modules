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
