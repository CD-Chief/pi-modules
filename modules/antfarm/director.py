"""The auto director: picks a shot (zoom, centre in frame pixels) from simulation events."""
import random

from . import aphids as AP
from . import captions
from . import config as C
from .camera import FRAME_H, FRAME_W, view_size
from .events import score
from .workers import entrance_x


def _point(x, y):
    return x * C.SCALE + C.SCALE / 2, y * C.SCALE + C.SCALE / 2


def ant_point(a, colony):
    """Frame px of an ant: its cell, or its place up a stem."""
    if a.climb > 0 and 0 <= a.perch < len(colony.stems):
        st = colony.stems[a.perch]
        px, py = AP.point(st, a.climb)
        return (2 * st["x"] + st["bx"] + px,
                2 * int(colony.world.surface[st["x"]]) + 1 + py)
    return _point(a.x, a.y)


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
    def __init__(self, seed=0):
        self.shots = 0
        self.follows = 0
        self.rng = random.Random(seed ^ 0xF0110)     # never the colony's rng
        self.reset()

    def reset(self, colony=None):
        self.kind = "wide"
        self.zoom, self.cx, self.cy = wide_target(colony)
        self.ant = None
        self.start = 0.0
        self.close = 0
        self.last = {}
        self.next_t = 0.0
        self.next_follow = None
        self.until = self.full_until = 0.0
        self.rest_t = None
        self.caption = None
        self.caption_t = 0.0
        self.last_trip = None

    def pick(self, colony):
        """A working ant to follow, of another kind than last time when there is one."""
        groups = {}
        for a in colony.workers:
            kind = captions.trip(a)
            if kind is not None:
                groups.setdefault(kind, []).append(a)
        if len(groups) > 1:
            groups.pop(self.last_trip, None)
        if not groups:
            return None
        kind = self.rng.choice(sorted(groups))
        ants = groups[kind]
        if kind == "nurse":
            ants = [a for a in ants if a.held] or ants
        return self.rng.choice(ants)

    def start_follow(self, ant, now, colony):
        self.kind = "follow"
        self.zoom = C.CAM_FOLLOW_ZOOM
        self.cx, self.cy = ant_point(ant, colony)
        self.ant = ant
        self.start = now
        self.until = self.full_until = now + self.rng.uniform(*C.CAM_FOLLOW_S)
        self.rest_t = None
        self.last_trip = captions.trip(ant)
        self.caption = captions.caption(ant, colony)
        self.caption_t = now
        self.close += 1
        self.shots += 1
        self.follows += 1

    def _leave(self, now):
        """Another shot is about to replace this one."""
        if self.kind == "follow":
            self.next_follow = now + C.CAM_FOLLOW_GAP_S
            self.caption = None

    def _track(self, now, alive, colony):
        a = self.ant
        if a is None:
            return
        if not alive(a):
            self.ant = None
            self.caption = None
            self.until = min(self.until, now + C.CAM_FOLLOW_LOST_S)
            return
        px, py = ant_point(a, colony)
        w, h = view_size(self.zoom)
        if (abs(px - self.cx) > w * C.CAM_FOLLOW_ANT_BOX / 2
                or abs(py - self.cy) > h * C.CAM_FOLLOW_ANT_BOX / 2):
            self.cx, self.cy = px, py
        if a.task == "rest":
            if self.rest_t is None:
                self.rest_t = now
            self.until = min(self.until, self.rest_t + C.CAM_FOLLOW_REST_S)
        else:
            self.rest_t = None
            self.until = self.full_until
        text = captions.caption(a, colony)
        if (text is not None and text != self.caption
                and (self.caption is None or now - self.caption_t >= C.CAPTION_MIN_S)):
            self.caption, self.caption_t = text, now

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

    def _best(self, now, events, kinds=None):
        best, best_s, raw = None, 0.0, 0.0
        for ev in events.items:
            if kinds is not None and ev["kind"] not in kinds:
                continue
            s = score(ev, now)
            r = s
            if now - self.last.get(ev["kind"], -float("inf")) < C.CAM_REPEAT_S:
                s *= C.CAM_REPEAT_K
            if best is None or s > best_s:
                best, best_s, raw = ev, s, r
        return best, best_s, raw

    def _start_event(self, ev, now, events):
        kind = ev["kind"]
        self._leave(now)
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
        self._leave(now)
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
        if colony is not None and self.next_follow is None:
            self.next_follow = now + C.CAM_FOLLOW_FIRST_S
        following = self.kind == "follow"
        if following:
            self._track(now, alive, colony)
        else:
            self._follow(alive)
        if self.kind == "wide":     # the queen flies in before the nest exists: find her
            self.zoom, self.cx, self.cy = wide_target(colony)
        cuts = C.CAM_FOLLOW_CUT if following else C.CAM_PREEMPT
        best, _, raw = self._best(now, events, cuts if following else None)
        if (best is not None and best["kind"] in cuts
                and raw >= C.CAM_MIN_SCORE and best["kind"] != self.kind):
            self._start_event(best, now, events)
            return self.target()
        best, best_s, _ = self._best(now, events)
        if following:
            over = now >= self.until
        else:
            hold = C.CAM_WIDE_S if self.kind == "wide" else C.CAM_HOLD_S
            over = now - self.start >= hold
        if over:
            if (self.kind == "wide" and self.next_follow is not None
                    and now >= self.next_follow and colony is not None):
                ant = self.pick(colony)
                if ant is not None:
                    self.start_follow(ant, now, colony)
                    return self.target()
            if self.close >= C.CAM_WIDE_EVERY or best is None or best_s < C.CAM_MIN_SCORE:
                if self.kind != "wide":
                    self._start_wide(now, colony)
            else:
                self._start_event(best, now, events)
        return self.target()
