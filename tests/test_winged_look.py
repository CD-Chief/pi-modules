"""The look of winged brood and the ants that wait (phase 15 block 2)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import brood as B  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette, sun  # noqa: E402
from modules.antfarm import sprites as S  # noqa: E402
from modules.antfarm.render import Renderer, draw_rank  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from test_flight import make  # noqa: E402

CASTES = (None, "male", "queen")


@pytest.fixture(scope="module")
def bank():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield S.SpriteBank()
    pygame.quit()


def items():
    for caste in CASTES:
        for stage, age in (("egg", 0), ("larva", 0), ("larva", 8), ("larva", 20), ("pupa", 0)):
            b = {"stage": stage, "age": age * C.LIFE_DAY_S, "shape": 0, "flip": False,
                 "tone": 0}
            if caste:
                b["caste"] = caste
            yield b


def test_sizes_equal_sprite_size(bank):
    for b in items():
        assert bank.brood_sprite(b).get_size() == B.sprite_size(b), b
        if b["stage"] == "larva":
            w, h = B.sprite_size(b)
            assert bank.brood_sprite(b, up=True).get_size() == (w, h + 1), b


def test_both_sides_tones_and_light_levels(bank):
    for b in items():
        for flip in (False, True):
            for tone in range(3):
                for lv in range(C.LIGHT_LEVELS + 1):
                    d = dict(b, flip=flip, tone=tone)
                    assert bank.brood_sprite(d, lv / C.LIGHT_LEVELS)


def test_the_workers_brood_is_unchanged(bank):
    for b in items():
        if "caste" not in b:
            continue
        plain = {k: v for k, v in b.items() if k != "caste"}
        queen = b["caste"] == "queen" and (b["stage"] == "pupa"
                                           or (b["stage"] == "larva" and B.larva_size(b) == 3))
        assert (bank.brood_sprite(b) is bank.brood_sprite(plain)) != queen


def test_a_waiting_ant_is_drawn_behind_a_working_one(monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", True)
    pygame.init()
    pygame.display.set_mode((800, 480))
    col = make()
    col.brood = list(items())
    carrier = col.workers[0]
    carrier.held, carrier.carrying = dict(col.brood[-1]), "pupa"
    now = [0.0]
    sky = Sky(1, (50.0, 14.0), sun.SkyClock("2026-06-21T12:00:00", 1.0))
    r = Renderer(col.world, palette.WORLD, sky, col, mono=lambda: now[0])
    r._build_blits()
    n = len(r.blit_list)
    a = col.winged.pop()
    r._build_blits()
    assert len(r.blit_list) < n
    a.task, worker = "rest", col.workers[1]
    worker.task, worker.carrying = "feed", "crop"
    assert draw_rank(a) < draw_rank(worker)
    pygame.quit()
