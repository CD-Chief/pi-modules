"""The honeypot ant's look (phase 19 block 3, sheet A)."""
import pygame
import pytest

from modules.antfarm import config as C
from modules.antfarm import honeypot as HP
from modules.antfarm.palette import WORLD
from modules.antfarm.sprites import SpriteBank

from test_honeypot import calm, hang_all
from test_render import make


@pytest.fixture(autouse=True)
def screen():
    pygame.display.init()
    return pygame.display.set_mode((800, 480))


def test_the_belly_grows():
    assert HP.radius(0.0) == 3 and HP.radius(C.POT_MAX) == C.POT_R
    assert HP.radius(C.POT_MAX / 2) == 4 and HP.radius(9.0) == C.POT_R


def test_sprite(screen):
    bank = SpriteBank()
    small, _ = bank.honeypot(3)
    big, mid = bank.honeypot(C.POT_R)
    assert big.get_height() - small.get_height() == 2 * (C.POT_R - 3)
    assert big is bank.honeypot(C.POT_R)[0]
    low = big.get_height() - 1 - C.POT_R
    assert big.get_at((mid, low))[:3] in [tuple(c)[:3] for c in WORLD["pot"]]
    dark = bank.honeypot(C.POT_R, 0.5)[0]
    assert sum(dark.get_at((mid, low))[:3]) < sum(big.get_at((mid, low))[:3])


def test_drawn_and_outlined(screen, monkeypatch):
    w, col = calm(monkeypatch)
    hang_all(col)
    r = make(w, colony=col)
    a = col.pots[0]
    x, top = a.target
    view = (x - 200, top - 120, 400, 240, 2)
    r.draw(screen, view, follow=a)
    sprite, mid = r.bank.honeypot(HP.radius(a.pot), r.light)
    assert (sprite, (x - mid, top)) in r.blit_list
    assert r.follow_parts == [(sprite, (x - mid, top))]
    assert sum(1 for s, _ in r.blit_list if s is sprite) >= 1
    col.version += 1
    a.pot = C.POT_MAX if a.pot < 0.1 else 0.0
    r.draw(screen, view, follow=a)
    assert r.bank.honeypot(HP.radius(a.pot), r.light)[0] is r.follow_parts[0][0]
