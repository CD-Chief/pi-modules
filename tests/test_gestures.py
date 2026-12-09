from types import SimpleNamespace as E

import pygame

from runner.gestures import Gestures


class Clock:
    t = 100.0

    def __call__(self):
        return self.t


def mdown(x, y, touch=False):
    return E(type=pygame.MOUSEBUTTONDOWN, button=1, pos=(x, y), touch=touch)


def mmove(x, y, touch=False):
    return E(type=pygame.MOUSEMOTION, buttons=(1, 0, 0), pos=(x, y), touch=touch)


def mup(x, y, touch=False):
    return E(type=pygame.MOUSEBUTTONUP, button=1, pos=(x, y), touch=touch)


def fdown(i, x, y):
    return E(type=pygame.FINGERDOWN, finger_id=i, x=x / 800, y=y / 480)


def fmove(i, x, y):
    return E(type=pygame.FINGERMOTION, finger_id=i, x=x / 800, y=y / 480)


def fup(i, x, y):
    return E(type=pygame.FINGERUP, finger_id=i, x=x / 800, y=y / 480)


def run(g, evs):
    out = []
    for e in evs:
        out += g.feed(e)
    return out


def tap(g, clk, x, y, hold=0.1):
    out = g.feed(mdown(x, y))
    clk.t += hold
    return out + g.feed(mup(x, y))


def test_tap():
    clk = Clock()
    g = Gestures(mono=clk)
    assert tap(g, clk, 10, 20) == [("tap", 10, 20)]


def test_slow_press_no_tap():
    clk = Clock()
    g = Gestures(mono=clk)
    assert tap(g, clk, 10, 20, hold=0.4) == []


def test_double_tap():
    clk = Clock()
    g = Gestures(mono=clk)
    tap(g, clk, 100, 100)
    clk.t += 0.1
    assert tap(g, clk, 110, 105) == [("tap", 110, 105), ("double_tap", 110, 105)]
    clk.t += 0.1
    assert tap(g, clk, 110, 105) == [("tap", 110, 105)]


def test_taps_apart_no_double():
    clk = Clock()
    g = Gestures(mono=clk)
    tap(g, clk, 100, 100)
    clk.t += 0.45
    assert tap(g, clk, 100, 100) == [("tap", 100, 100)]


def test_drag_sums_to_move():
    clk = Clock()
    g = Gestures(mono=clk)
    out = run(g, [mdown(100, 100), mmove(105, 100), mmove(120, 104), mmove(150, 130),
                  mup(150, 130)])
    drags = [o for o in out if o[0] == "drag"]
    assert sum(d[1] for d in drags) == 50 and sum(d[2] for d in drags) == 30
    assert ("tap", 150, 130) not in out and out[-1] == ("release",)


def test_pinch_apart():
    clk = Clock()
    g = Gestures("pinch", mono=clk)
    out = run(g, [fdown(1, 380, 240), fdown(2, 420, 240), fmove(1, 360, 240),
                  fmove(2, 440, 240), fup(1, 360, 240), fup(2, 440, 240)])
    pinches = [o for o in out if o[0] == "pinch"]
    assert pinches and all(p[1] > 1 for p in pinches)
    assert pinches[-1][2:] == (400, 240)
    assert not any(o[0] == "tap" for o in out) and out[-1] == ("release",)


def test_touch_mouse_ignored_in_pinch_used_in_fallback():
    clk = Clock()
    g = Gestures("pinch", mono=clk)
    assert run(g, [mdown(5, 5, True), mup(5, 5, True)]) == []
    assert run(g, [mdown(5, 5), mup(5, 5)]) == [("tap", 5, 5)]
    f = Gestures("fallback", mono=clk)
    assert run(f, [mdown(5, 5, True), mup(5, 5, True)]) == [("tap", 5, 5)]
    assert run(f, [fdown(1, 5, 5), fup(1, 5, 5)]) == []


def test_cancel_drops_press():
    clk = Clock()
    g = Gestures(mono=clk)
    g.cancel()
    assert run(g, [mdown(5, 5), mmove(60, 60), mup(60, 60)]) == []
    assert tap(g, clk, 7, 7) == [("tap", 7, 7)]
    p = Gestures("pinch", mono=clk)
    p.cancel()
    assert run(p, [fmove(1, 50, 50), fup(1, 50, 50)]) == []
    assert run(p, [fdown(2, 9, 9), fup(2, 9, 9)]) == [("tap", 9, 9)]
