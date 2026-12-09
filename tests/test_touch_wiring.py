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


# Tap to drop food (phase 5 block 3)

class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def farm_with_nest():
    import random
    from modules.antfarm import AntFarm
    from modules.antfarm.camera import Camera
    from modules.antfarm.colony import Colony
    from modules.antfarm.world import World
    clock = Clock()
    m = AntFarm({"seed": 1}, mono=clock)
    m.world = World(1)
    m.colony = Colony(m.world, random.Random(1 ^ 0x5A17))
    while m.colony.nest is None:
        m.colony.update(0.5)
    m.colony.foods = []
    m.colony.food_next = 1e12
    m.camera = Camera(mono=clock)
    m.camera.set_view(1, 400, 240)           # the left third, top: frame (0, 0)
    return m, clock


def tap_x(m):
    return (m.colony.nest.keep[1] + 20) * 2


def test_tap_to_cell_mapping():
    from modules.antfarm.camera import view_size
    m, clock = farm_with_nest()
    assert m.to_cell(101, 51) == (50, 25)
    m.camera.zoom = 3
    w, h = view_size(3)
    m.camera.cx, m.camera.cy = 500.0, 300.0
    vx, vy, _, _ = m.camera.view()
    assert m.to_cell(90, 60) == (int((vx + 30) // 2), int((vy + 20) // 2))


def test_tap_at_a_panned_zoom1_view():
    from modules.antfarm import config as C
    from modules.antfarm.camera import FRAME_W
    m, clock = farm_with_nest()
    m.camera.set_view(1, FRAME_W, 0)               # clamped: the far right, top
    vx, vy, _, _ = m.camera.view()
    assert vx == FRAME_W - 800
    assert m.to_cell(100, 50) == ((vx + 100) // 2, (vy + 50) // 2)
    assert m.to_cell(100, 50)[0] == (C.GRID_W * 2 - 800 + 100) // 2
    m.camera = None                                # no camera: the frame centre view
    cx, cy = m.to_cell(100, 50)
    assert cx == (C.GRID_W * 2 - 800) // 2 // 2 + 50 and cy == (C.GRID_H * 2 - 480) // 2 // 2 + 25
    m.handle_touch(100, 50)
    assert m.last_tap == (cx, cy)


def test_tap_drops_after_wait():
    from modules.antfarm import config as C
    m, clock = farm_with_nest()
    m.handle_touch(tap_x(m), 4)
    assert m.last_tap == (tap_x(m) // 2, 2)
    m.update(0.1)
    assert m.colony.foods == []                       # wait not passed yet
    clock.t += C.FOOD_TAP_WAIT_S
    m.update(0.1)
    assert len(m.colony.foods) == 1 and m.colony.foods[0]["dropped"]
    assert m.drop_at is None


def test_double_tap_cancels():
    from modules.antfarm import config as C
    m, clock = farm_with_nest()
    m.handle_gesture("tap", tap_x(m), 4)
    m.handle_touch(tap_x(m), 4)
    clock.t += 0.2
    m.handle_gesture("tap", tap_x(m), 4)
    m.handle_touch(tap_x(m), 4)
    m.handle_gesture("double_tap", tap_x(m), 4)
    clock.t += C.FOOD_TAP_WAIT_S + 1
    m.update(0.1)
    assert m.colony.foods == []


def test_no_drop_on_end_card():
    from modules.antfarm import config as C
    m, clock = farm_with_nest()
    m.summary = {"colony": 1}
    m.end_left = 100.0
    m.handle_touch(tap_x(m), 4)
    clock.t += C.FOOD_TAP_WAIT_S + 1
    m.colony.foods = []
    m._drop_pending()
    assert m.colony.foods == []
