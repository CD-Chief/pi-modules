"""The camera: a view rectangle of the world frame (2 px per cell) at whole zoom steps 1 to 4.
The view is screen sized at zoom 1 (800x480 px, 400x240 cells) and shrinks as the zoom grows."""
import math
import time

from . import config as C

FRAME_W = C.GRID_W * C.SCALE
FRAME_H = C.GRID_H * C.SCALE
SCREEN_W, SCREEN_H = 800, 480      # the screen; a view shows this much at zoom 1
AUTO_TARGET = (1, FRAME_W / 2, FRAME_H / 2)
DT_CAP = 0.25


def view_size(zoom):
    return math.ceil(SCREEN_W / zoom), math.ceil(SCREEN_H / zoom)


class Camera:
    def __init__(self, mono=time.monotonic):
        self.mono = mono
        self.zoom = 1
        self.cx, self.cy = FRAME_W / 2, FRAME_H / 2
        self.mode = "auto"
        self.last_touch = mono()
        self.pinch_acc = 0.0
        self.touches = 0
        self.backs = 0
        self.pressed = False       # a drag or pinch press is going (counted once)
        self.last_tick = None
        self.step_acc = 0.0
        self.last_view = self.view()
        self.target = AUTO_TARGET

    def set_target(self, zoom, cx, cy):
        self.target = (min(max(int(zoom), 1), C.CAM_ZOOM_MAX), float(cx), float(cy))

    def view(self):
        w, h = view_size(self.zoom)
        x = min(max(round(self.cx - w / 2), 0), FRAME_W - w)
        y = min(max(round(self.cy - h / 2), 0), FRAME_H - h)
        return x, y, w, h

    def _clamp(self):
        w, h = view_size(self.zoom)
        self.cx = min(max(self.cx, w / 2), FRAME_W - w / 2)
        self.cy = min(max(self.cy, h / 2), FRAME_H - h / 2)

    def _touch(self, press=False):
        if not (press and self.pressed):
            self.touches += 1
        if press:
            self.pressed = True
        self.mode = "manual"
        self.last_touch = self.mono()

    def pan(self, dx, dy):
        self._touch(press=True)
        self.cx -= dx / self.zoom
        self.cy -= dy / self.zoom
        self._clamp()

    def _zoom_to(self, new, sx, sy):
        new = min(max(int(new), 1), C.CAM_ZOOM_MAX)
        if new == self.zoom:
            return
        x, y, _, _ = self.view()
        fx, fy = x + sx / self.zoom, y + sy / self.zoom
        w, h = view_size(new)
        self.zoom = new
        self.cx = fx - sx / new + w / 2
        self.cy = fy - sy / new + h / 2
        self._clamp()

    def zoom_about(self, new_zoom, sx, sy):
        self._touch()
        self._zoom_to(new_zoom, sx, sy)

    def pinch(self, factor, sx, sy):
        self._touch(press=True)
        if factor <= 0:
            return
        self.pinch_acc += math.log(factor)
        step = math.log(C.CAM_PINCH_STEP)
        if self.pinch_acc >= step - 1e-9:
            self._zoom_to(self.zoom + 1, sx, sy)
            self.pinch_acc = 0.0
        elif self.pinch_acc <= -step + 1e-9:
            self._zoom_to(self.zoom - 1, sx, sy)
            self.pinch_acc = 0.0

    def double_tap(self, sx, sy, mode):
        self._touch()
        if mode == "pinch" or self.zoom >= C.CAM_ZOOM_MAX:
            self.to_auto()
        else:
            self._zoom_to(self.zoom + 1, sx, sy)

    def release(self):
        self.pressed = False
        self.pinch_acc = 0.0
        self.last_touch = self.mono()

    def to_auto(self):
        self.mode = "auto"
        self.step_acc = 0.0

    def snap(self):
        """Jump to the auto target (a new camera starts on the wide shot, not mid frame)."""
        self.zoom = self.target[0]
        self.cx, self.cy = self.target[1], self.target[2]
        self._clamp()
        self.last_view = self.view()

    def set_view(self, zoom, cx, cy):
        self.zoom = min(max(int(zoom), 1), C.CAM_ZOOM_MAX)
        self.cx, self.cy = float(cx), float(cy)
        self._clamp()
        self.mode = "manual"
        self.last_touch = self.mono()

    def tick(self):
        now = self.mono()
        dt = 0.0 if self.last_tick is None else min(max(now - self.last_tick, 0.0), DT_CAP)
        self.last_tick = now
        if self.mode == "manual":
            if now - self.last_touch >= C.CAM_IDLE_S:
                self.to_auto()
                self.backs += 1
        else:
            tz, tx, ty = self.target
            w, h = view_size(tz)
            tx = min(max(tx, w / 2), FRAME_W - w / 2)
            ty = min(max(ty, h / 2), FRAME_H - h / 2)
            if self.zoom != tz:
                self.step_acc += dt
                if self.step_acc >= C.CAM_STEP_S:
                    self.step_acc = 0.0
                    self.zoom += 1 if tz > self.zoom else -1
            k = 1 - math.exp(-dt / C.CAM_EASE_S) if dt > 0 else 0.0
            self.cx += (tx - self.cx) * k
            self.cy += (ty - self.cy) * k
            if abs(tx - self.cx) < 0.5:
                self.cx = tx
            if abs(ty - self.cy) < 0.5:
                self.cy = ty
            self._clamp()
        v = self.view()
        changed = v != self.last_view
        self.last_view = v
        return changed
