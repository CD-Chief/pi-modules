from modules.antfarm import config as C
from modules.antfarm.camera import FRAME_H, FRAME_W, Camera, view_size


class Clock:
    t = 1000.0

    def __call__(self):
        return self.t


def cam():
    clk = Clock()
    return Camera(mono=clk), clk


def test_view_sizes():
    c, _ = cam()
    sizes = []
    for z in (1, 2, 3, 4):
        c.set_view(z, 400, 240)
        sizes.append(c.view()[2:])
    assert sizes == [(800, 480), (400, 240), (267, 160), (200, 120)]
    c.set_view(1, 10, 10)
    assert c.view() == (0, 0, 800, 480)


def test_pan_at_zoom_2():
    c, _ = cam()
    c.set_view(2, 400, 240)
    x0, y0, _, _ = c.view()
    c.pan(-40, -20)
    x1, y1, _, _ = c.view()
    assert (x1 - x0, y1 - y0) == (20, 10) and c.mode == "manual"


def test_clamp_edges():
    c, _ = cam()
    c.set_view(2, 400, 240)
    c.pan(5000, 5000)
    assert c.view()[:2] == (0, 0)
    w, h = view_size(2)
    c.pan(-9000, -9000)
    assert c.view()[:2] == (FRAME_W - w, FRAME_H - h)
    c.pan(9000, 0)
    assert c.view()[:2] == (0, FRAME_H - h)
    c.pan(-9000, 9000)
    assert c.view()[:2] == (FRAME_W - w, 0)


def test_world_is_wider_than_the_view():
    c, _ = cam()
    assert FRAME_W == 2400 and FRAME_H == 720
    c.set_view(1, 0, 0)
    assert c.view() == (0, 0, 800, 480)
    c.pan(-99999, 0)
    assert c.view()[:2] == (FRAME_W - 800, 0)
    c.pan(99999, 99999)
    assert c.view()[:2] == (0, 0)
    c.pan(0, -99999)
    assert c.view()[:2] == (0, FRAME_H - 480)


def test_zoom_about_keeps_point():
    c, _ = cam()
    c.set_view(2, 400, 240)
    x, y, _, _ = c.view()
    sx, sy = 300, 200
    fx, fy = x + sx / 2, y + sy / 2
    c.zoom_about(4, sx, sy)
    x, y, _, _ = c.view()
    assert abs(x + sx / 4 - fx) <= 1 and abs(y + sy / 4 - fy) <= 1


def test_pinch_steps():
    c, _ = cam()
    c.pinch(1.2, 400, 240)
    assert c.zoom == 1
    c.pinch(1.2, 400, 240)
    assert c.zoom == 2
    c.pinch(0.7, 400, 240)
    assert c.zoom == 1
    c.pinch(0.5, 400, 240)
    assert c.zoom == 1


def test_fallback_double_tap_cycle():
    c, _ = cam()
    seen = []
    for _ in range(4):
        c.double_tap(400, 240, "fallback")
        seen.append((c.zoom, c.mode))
    assert seen == [(2, "manual"), (3, "manual"), (4, "manual"), (4, "auto")]


def test_pinch_mode_double_tap_auto():
    c, _ = cam()
    c.set_view(3, 400, 240)
    c.double_tap(100, 100, "pinch")
    assert c.mode == "auto"


def test_idle_back_to_auto_and_ease():
    c, clk = cam()
    c.pan(1, 1)
    c.set_view(4, 100, 100)
    c.release()
    clk.t += 29
    c.tick()
    assert c.mode == "manual"
    clk.t += 2
    c.tick()
    assert c.mode == "auto" and c.backs == 1
    for _ in range(120):
        clk.t += 1 / 15
        c.tick()
    assert c.zoom == 1 and c.view() == ((FRAME_W - 800) // 2, (FRAME_H - 480) // 2, 800, 480)


def test_tick_false_when_still():
    c, clk = cam()
    c.tick()
    clk.t += 0.1
    assert c.tick() is False
    c.set_view(2, 200, 200)
    assert c.tick() is True
    assert c.tick() is False


def test_touch_counted_once_per_press():
    c, _ = cam()
    c.pan(20, 0)
    c.pan(20, 0)
    c.pinch(1.1, 0, 0)
    c.release()
    c.pan(5, 0)
    assert c.touches == 2
    assert C.CAM_ZOOM_MAX == 4


def ticks(c, clk, n):
    for _ in range(n):
        clk.t += 1 / 15
        c.tick()


def test_auto_eases_to_target():
    c, clk = cam()
    c.tick()
    c.set_target(2, 300, 180)
    ticks(c, clk, 90)
    assert c.zoom == 2 and c.view() == (100, 60, 400, 240)


def test_target_clamped_for_its_zoom():
    c, clk = cam()
    c.tick()
    c.set_target(9, 0, 0)
    assert c.target[0] == C.CAM_ZOOM_MAX
    ticks(c, clk, 60)
    assert c.view() == (0, 0, 200, 120)


def test_manual_ignores_target_then_auto_heads_for_it():
    c, clk = cam()
    c.tick()
    c.pan(1, 1)
    c.release()
    view = c.view()
    c.set_target(3, 600, 300)
    ticks(c, clk, 30)
    assert c.mode == "manual" and c.view() == view
    clk.t += C.CAM_IDLE_S
    c.tick()
    assert c.mode == "auto"
    ticks(c, clk, 60)
    assert c.zoom == 3 and (c.cx, c.cy) == (600, 300)
