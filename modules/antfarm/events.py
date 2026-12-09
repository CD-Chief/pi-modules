"""Simulation events for the auto director: a kind, a place, a time and an optional ant.

Held in memory only (never saved). The simulation calls emit; the director reads them.
"""
import math

from . import config as C


def score(ev, now):
    weight, decay, _ = C.CAM_EVENTS[ev["kind"]]
    return weight * math.exp(-(now - ev["t"]) / decay)


class Events:
    def __init__(self):
        self.t = 0.0
        self.items = []

    def emit(self, kind, x, y, ant=None):
        if kind not in C.CAM_EVENTS:
            return
        for ev in self.items:
            if ev["kind"] != kind:
                continue
            if ant is not None:
                same = ev["ant"] is ant
            else:
                same = (ev["ant"] is None and abs(ev["x"] - x) <= C.CAM_MERGE_CELLS
                        and abs(ev["y"] - y) <= C.CAM_MERGE_CELLS)
            if same:
                ev["x"], ev["y"], ev["t"] = x, y, self.t
                return
        self.items.append({"kind": kind, "x": x, "y": y, "t": self.t, "ant": ant})
        if len(self.items) > C.CAM_EVENTS_MAX:
            weakest = min(self.items, key=lambda e: score(e, self.t))
            self.items.remove(weakest)

    def score(self, ev, now):
        return score(ev, now)

    def take(self, ev):
        if ev in self.items:
            self.items.remove(ev)

    def clear(self):
        self.items.clear()
