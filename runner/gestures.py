"""Turns raw pygame touch and mouse events into screen-pixel gestures for modules.

Gesture tuples:
  ("tap", x, y)               a short press with little movement, sent on release
  ("double_tap", x, y)        a second tap close in time and place (the first is still a tap)
  ("drag", dx, dy)            movement of a press once it moved past TAP_MOVE_PX
  ("pinch", factor, cx, cy)   pinch mode, two fingers: distance ratio and midpoint
  ("release",)                the end of a press that dragged or pinched
"""
import math
import time

import pygame

TAP_S = 0.35
TAP_MOVE_PX = 12
DOUBLE_S = 0.40
DOUBLE_PX = 40
MODES = ("fallback", "pinch")


class Gestures:
    def __init__(self, mode="fallback", size=(800, 480), mono=time.monotonic):
        self.mode = mode if mode in MODES else "fallback"
        self.size = size
        self.mono = mono
        self.raw = set()           # finger ids down, in any mode (for the runner's wake check)
        self.fingers = {}          # pinch mode: finger id -> screen point
        self.mouse_down = False
        self.cancelled = False
        self.active = False
        self.start = self.pos = (0, 0)
        self.t0 = 0.0
        self.dragging = False
        self.pinching = False
        self.pair = None
        self.prev = None           # (distance, midpoint) of the pinch pair
        self.last_tap = None       # (t, x, y)

    def cancel(self):
        """Ignore events until the current press ends."""
        self.cancelled = True
        self.active = self.dragging = self.pinching = False
        self.pair = self.prev = None

    def feed(self, ev):
        t = ev.type
        if t in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            if t == pygame.FINGERDOWN:
                self.raw.add(ev.finger_id)
            elif t == pygame.FINGERUP:
                self.raw.discard(ev.finger_id)
            return self._finger(ev) if self.mode == "pinch" else []
        if t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            if self.mode == "pinch" and getattr(ev, "touch", False):
                return []
            return self._mouse(ev)
        return []

    # mouse (and one finger, as SDL synthesizes it)

    def _mouse(self, ev):
        t = ev.type
        if t == pygame.MOUSEBUTTONDOWN:
            if ev.button != 1:
                return []
            self.mouse_down = True
            if self.cancelled or self.fingers:
                return []
            self._down(*ev.pos)
            return []
        if t == pygame.MOUSEMOTION:
            if not ev.buttons[0] or self.cancelled or not self.active:
                return []
            return self._move(*ev.pos)
        if ev.button != 1:
            return []
        self.mouse_down = False
        if self.cancelled:
            if not self.fingers:
                self.cancelled = False
            return []
        if not self.active:
            return []
        return self._up(*ev.pos)

    # fingers (pinch mode)

    def _finger(self, ev):
        w, h = self.size
        p = (ev.x * w, ev.y * h)
        t = ev.type
        if t == pygame.FINGERDOWN:
            self.fingers[ev.finger_id] = p
            if self.cancelled:
                return []
            if len(self.fingers) == 1 and not self.mouse_down:
                self._down(*p)
            elif len(self.fingers) == 2 and self.active:
                self.pinching = True
                self.dragging = False
                self.pair = tuple(self.fingers)
                self.prev = self._pair_shape()
            return []
        if t == pygame.FINGERMOTION:
            if ev.finger_id not in self.fingers:
                return []
            self.fingers[ev.finger_id] = p
            if self.cancelled or not self.active:
                return []
            if self.pinching:
                return self._pinch_move()
            return self._move(*p)
        self.fingers.pop(ev.finger_id, None)
        if self.pair and ev.finger_id in self.pair:
            self.pair = self.prev = None
        if self.fingers:
            return []
        if self.cancelled:
            if not self.mouse_down:
                self.cancelled = False
            return []
        if not self.active:
            return []
        if self.pinching:
            self.pinching = False
            self.active = False
            return [("release",)]
        return self._up(*p)

    def _pair_shape(self):
        (ax, ay), (bx, by) = (self.fingers[i] for i in self.pair)
        return math.hypot(bx - ax, by - ay), ((ax + bx) / 2, (ay + by) / 2)

    def _pinch_move(self):
        if self.pair is None:
            return []
        d, mid = self._pair_shape()
        pd, pmid = self.prev
        self.prev = (d, mid)
        out = []
        if d >= 1 and pd >= 1 and d != pd:
            out.append(("pinch", d / pd, mid[0], mid[1]))
        dx, dy = mid[0] - pmid[0], mid[1] - pmid[1]
        if dx or dy:
            out.append(("drag", dx, dy))
        return out

    # one press

    def _down(self, x, y):
        self.active = True
        self.start = self.pos = (x, y)
        self.t0 = self.mono()
        self.dragging = False

    def _move(self, x, y):
        out = []
        if self.dragging:
            out.append(("drag", x - self.pos[0], y - self.pos[1]))
        elif math.hypot(x - self.start[0], y - self.start[1]) > TAP_MOVE_PX:
            self.dragging = True
            out.append(("drag", x - self.start[0], y - self.start[1]))
        self.pos = (x, y)
        return out

    def _up(self, x, y):
        self.active = False
        if self.dragging:
            self.dragging = False
            return [("release",)]
        now = self.mono()
        if now - self.t0 > TAP_S:
            return []
        out = [("tap", x, y)]
        lt = self.last_tap
        if lt and now - lt[0] <= DOUBLE_S and math.hypot(x - lt[1], y - lt[2]) <= DOUBLE_PX:
            out.append(("double_tap", x, y))
            self.last_tap = None
        else:
            self.last_tap = (now, x, y)
        return out
