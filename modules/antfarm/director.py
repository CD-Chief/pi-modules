"""The auto director: picks a shot (zoom, centre in frame pixels) from simulation events."""
from . import config as C
from .camera import FRAME_H, FRAME_W, view_size
from .events import score
from .workers import entrance_x


def _point(x, y):
    return x * C.SCALE + C.SCALE / 2, y * C.SCALE + C.SCALE / 2


def wide_target(colony=None):
    """The wide shot (zoom, cx, cy in frame px): zoom 1 on the nest entrance column, else on
    the queen (flying or landed), else on the world's centre column. The rows are today's
    picture: frame row 2 * SKY_TOP at the top of the view, so the surface sits near the top
    third. The camera clamps the centre to the frame."""
    cx = FRAME_W / 2
    if colony is not None:
        q = colony.queen
        if colony.nest is not None:
            cx = _point(entrance_x(colony.nest), 0)[0]
        elif q.phase != "dead":
            cx = _point(q.x, 0)[0]
    cy = C.SKY_TOP * C.SCALE + view_size(1)[1] / 2
    return 1, min(max(cx, 0.0), FRAME_W), min(max(cy, 0.0), FRAME_H)


class Director:
    def __init__(self):
        self.shots = 0
        self.reset()

    def reset(self, colony=None):
        self.kind = "wide"
        self.zoom, self.cx, self.cy = wide_target(colony)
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

    def _start_wide(self, now, colony=None):
        self.kind = "wide"
        self.zoom, self.cx, self.cy = wide_target(colony)
        self.ant = None
        self.start = now
        self.close = 0
        self.shots += 1

    def step(self, now, events, alive, colony=None):
        if now < self.next_t:
            return self.target()
        self.next_t = now + C.CAM_DIRECT_S
        self._follow(alive)
        if self.kind == "wide":     # the queen flies in before the nest exists: find her
            self.zoom, self.cx, self.cy = wide_target(colony)
        best, best_s, raw = self._best(now, events)
        if (best is not None and best["kind"] in C.CAM_PREEMPT
                and raw >= C.CAM_MIN_SCORE and best["kind"] != self.kind):
            self._start_event(best, now, events)
            return self.target()
        hold = C.CAM_WIDE_S if self.kind == "wide" else C.CAM_HOLD_S
        if now - self.start >= hold:
            if self.close >= C.CAM_WIDE_EVERY or best is None or best_s < C.CAM_MIN_SCORE:
                if self.kind != "wide":
                    self._start_wide(now, colony)
            else:
                self._start_event(best, now, events)
        return self.target()
