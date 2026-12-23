import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from modules.antfarm import state  # noqa: E402
import pygame  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from test_colony_end import make, run_to_end  # noqa: E402
from test_opening import fast, opened_colony  # noqa: E402


def test_hooks_in_a_growing_colony(monkeypatch):
    fast(monkeypatch)
    seen = set()

    def check(w, col):
        for ev in col.events.items:
            seen.add(ev["kind"])

    w, col = opened_colony(1, check)
    assert {"arrive", "dig", "lay"} <= seen
    arrive = [ev for ev in col.events.items if ev["kind"] == "arrive"]
    assert not arrive or arrive[0]["ant"] is col.queen
    t_open = col.start_t + col.t
    # Every item an insect from here on, so a forager meets prey whatever the run's draw
    # (with mixed food a take of prey in this short-lived colony was luck; phase 9 fix 1).
    for it in col.foods:
        it["kind"] = "insect"
    monkeypatch.setitem(C.FOOD_KINDS, "seed", (1, 0.0, "seed"))
    monkeypatch.setitem(C.FOOD_KINDS, "honeydew", (8, 0.0, "crop"))

    def check(w, col):
        for ev in col.events.items:
            k = ev["kind"]
            if k != "dig" or ev["t"] > t_open:     # a later dig is a worker at a face
                seen.add(k if k != "dig" else "face")
    for _ in range(7200):
        col.update(0.5)
        check(w, col)
        if {"hatch", "prey", "refuse"} <= seen:
            break
    assert {"hatch", "prey", "refuse"} <= seen, seen
    assert all(ev["t"] <= col.start_t + col.t for ev in col.events.items)


def test_restore_has_no_events(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    assert col.events.items
    snap = state.snapshot(w, col, col.t, 0.0, None)
    assert "events" not in snap["colony"]
    w2, col2, *_ = state.restore(snap)
    assert col2.events.items == []
    for _ in range(10):
        col2.update(0.5)


def test_end_event(monkeypatch):
    monkeypatch.setattr(C, "QUEEN_LIFE_D", (0.02, 0.02))
    pygame.init()
    pygame.display.set_mode((800, 480))
    m = make()
    run_to_end(m)
    assert m.director.kind == "end"      # the director cut to it and took the event
    pygame.quit()


def test_worker_cutting_a_face_emits_dig(monkeypatch):
    from modules.antfarm import workers as WK
    from test_rooms import dug_colony
    w, col, site = dug_colony(monkeypatch, 1)
    col.events.clear()
    a = col.workers[0]
    c = next(c for c in col.nest.work if w.is_solid(*c))
    a.task, a.target, a.timer = "cut", c, 0.0
    WK._run_dig(a, 0.1, col)
    assert [(ev["kind"], ev["x"], ev["y"]) for ev in col.events.items] == [("dig", c[0], c[1])]


def test_follow_emits_trail(monkeypatch):
    from test_trails import one_forager
    w, col, a, it, cx = one_forager(monkeypatch, dx=40)
    col.foods = []
    monkeypatch.setattr(C, "PHER_HALF_S", 1e9)
    # A patch wider than one update's walk (3 cells), so the ant checks inside it; hunger
    # high but short of starving (1.0 dies on the next hunger check).
    for x in range(a.x - 12, a.x + 13):
        for y in range(a.y - 3, a.y + 1):
            col.trails.lay(x, y, 3.0)
    a.liberty, a.hunger, a.trail_wait = 0.0, 0.95, 0.0
    col.events.clear()
    for _ in range(40):
        col.update(0.5)
        if col.trail_follows:
            break
    assert col.trail_follows >= 1
    ev = [e for e in col.events.items if e["kind"] == "trail"]
    assert len(ev) == 1 and ev[0]["ant"] is a
