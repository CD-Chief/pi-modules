from types import SimpleNamespace as E

import pygame

from main import dispatch
from runner.gestures import Gestures


class Rec:
    def __init__(self):
        self.calls = []

    def handle_touch(self, x, y):
        self.calls.append(("touch", x, y))

    def handle_gesture(self, kind, *args):
        self.calls.append((kind,) + args)


class Dimmer:
    def __init__(self, dim):
        self.dim = dim
        self.backlight = self

    def wake(self):
        was, self.dim = self.dim, False
        return was


def ev(t, x, y, **kw):
    return E(type=t, button=1, buttons=(1, 0, 0), pos=(x, y), **kw)


def press(evs, dimmer):
    g, m = Gestures(), Rec()
    for e in evs:
        dispatch(e, g, m, dimmer)
    return m.calls


def test_tap_reaches_both():
    calls = press([ev(pygame.MOUSEBUTTONDOWN, 10, 20), ev(pygame.MOUSEBUTTONUP, 10, 20)],
                  Dimmer(False))
    assert calls == [("tap", 10, 20), ("touch", 10, 20)]


def test_wake_press_gives_nothing():
    calls = press([ev(pygame.MOUSEBUTTONDOWN, 10, 20), ev(pygame.MOUSEMOTION, 80, 90),
                   ev(pygame.MOUSEBUTTONUP, 80, 90)], Dimmer(True))
    assert calls == []


def test_drag_no_tap():
    calls = press([ev(pygame.MOUSEBUTTONDOWN, 10, 20), ev(pygame.MOUSEMOTION, 60, 20),
                   ev(pygame.MOUSEBUTTONUP, 60, 20)], None)
    assert calls == [("drag", 50, 0), ("release",)]
