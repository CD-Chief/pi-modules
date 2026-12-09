"""The auto director: picks a shot (zoom, centre in frame pixels) from simulation events."""
from . import config as C
from .camera import FRAME_H, FRAME_W, view_size
from .events import score

WIDE = (1, FRAME_W / 2, FRAME_H / 2)


def _point(x, y):
    return x * C.SCALE + C.SCALE / 2, y * C.SCALE + C.SCALE / 2


class Director:
    def __init__(self):
        self.shots = 0
        self.reset()

    def reset(self):
        self.kind = "wide"
        self.zoom, self.cx, self.cy = WIDE
        self.ant = None
        self.start = 0.0
        self.close = 0
        self.last = {}
        self.next_t = 0.0

    def target(self):
        return self.zoom, self.cx, self.cy

    def _follow(self, alive):
        a = self.ant
        if a is None:
            return
        if not alive(a):
            self.ant = None
            return
        px, py = _point(a.x, a.y)
        w, h = view_size(self.zoom)
        if (abs(px - self.cx) > w * C.CAM_FOLLOW_BOX / 2
                or abs(py - self.cy) > h * C.CAM_FOLLOW_BOX / 2):
            self.cx, self.cy = px, py

    def _best(self, now, events):
        best, best_s, raw = None, 0.0, 0.0
        for ev in events.items:
            s = score(ev, now)
            r = s
            if now - self.last.get(ev["kind"], -float("inf")) < C.CAM_REPEAT_S:
                s *= C.CAM_REPEAT_K
            if best is None or s > best_s:
                best, best_s, raw = ev, s, r
        return best, best_s, raw

    def _start_event(self, ev, now, events):
        kind = ev["kind"]
        self.kind = kind
        self.zoom = C.CAM_EVENTS[kind][2]
        a = ev["ant"]
        self.cx, self.cy = _point(a.x, a.y) if a is not None else _point(ev["x"], ev["y"])
        self.ant = a
        self.start = now
        self.last[kind] = now
        if kind != "end":
            self.close += 1
        self.shots += 1
        events.take(ev)

    def _start_wide(self, now):
        self.kind = "wide"
        self.zoom, self.cx, self.cy = WIDE
        self.ant = None
        self.start = now
        self.close = 0
        self.shots += 1

    def step(self, now, events, alive):
        if now < self.next_t:
            return self.target()
        self.next_t = now + C.CAM_DIRECT_S
        self._follow(alive)
        best, best_s, raw = self._best(now, events)
        if (best is not None and best["kind"] in C.CAM_PREEMPT
                and raw >= C.CAM_MIN_SCORE and best["kind"] != self.kind):
            self._start_event(best, now, events)
            return self.target()
        hold = C.CAM_WIDE_S if self.kind == "wide" else C.CAM_HOLD_S
        if now - self.start >= hold:
            if self.close >= C.CAM_WIDE_EVERY or best is None or best_s < C.CAM_MIN_SCORE:
                if self.kind != "wide":
                    self._start_wide(now)
            else:
                self._start_event(best, now, events)
        return self.target()
