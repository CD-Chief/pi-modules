from modules.antfarm import config as C
from modules.antfarm.director import Director, wide_target
from modules.antfarm.events import Events


class Ant:
    def __init__(self, x, y):
        self.x, self.y = x, y


def ev(events, kind, x, y, t, ant=None):
    events.t = t
    events.emit(kind, x, y, ant)


def always(a):
    return True


def run(d, events, t0, t1, alive=always):
    t = t0
    while t <= t1 + 1e-9:
        d.step(t, events, alive)
        t += C.CAM_DIRECT_S


def test_starts_wide_and_first_event():
    d, e = Director(), Events()
    assert d.step(0.0, e, always) == wide_target() and d.kind == "wide"
    ev(e, "dig", 50, 100, 31.0)            # hatch now cuts in at once (preempt), so not hatch
    run(d, e, 0.5, 31.0)
    assert d.kind == "dig" and d.target() == (3, 101, 201)
    assert e.items == []


def test_hold():
    d, e = Director(), Events()
    ev(e, "dig", 50, 100, 100.0)
    d.step(100.0, e, always)
    assert d.kind == "dig" and d.start == 100.0
    ev(e, "prey", 300, 50, 110.0)
    run(d, e, 100.5, 119.5)
    assert d.kind == "dig"
    run(d, e, 120.0, 121.0)
    assert d.kind == "prey"


def test_preempt():
    for kind in C.CAM_PREEMPT:
        d, e = Director(), Events()
        ev(e, "dig", 50, 100, 100.0)
        d.step(100.0, e, always)
        ev(e, kind, 200, 120, 101.0)
        d.step(101.0, e, always)
        assert d.kind == kind


def test_wide_after_close_ups_held():
    d, e = Director(), Events()
    t = 100.0
    for i, kind in enumerate(("lay", "hatch", "prey")):
        ev(e, kind, 30 + 60 * i, 100, t)
        d.step(t, e, always)
        assert d.kind == kind
        t += C.CAM_HOLD_S
    ev(e, "dig", 10, 10, t)
    d.step(t, e, always)
    assert d.kind == "wide" and d.target() == wide_target()
    ev(e, "refuse", 10, 10, t + 1)
    run(d, e, t + 1, t + C.CAM_WIDE_S - 1)
    assert d.kind == "wide"
    run(d, e, t + C.CAM_WIDE_S, t + C.CAM_WIDE_S + 1)
    assert d.kind in ("refuse", "dig")


def test_wide_when_nothing_scores():
    d, e = Director(), Events()
    ev(e, "lay", 50, 100, 100.0)
    d.step(100.0, e, always)
    ev(e, "dig", 50, 100, 0.0)           # long decayed
    shots = d.shots
    d.step(100.0 + C.CAM_HOLD_S, e, always)
    assert d.kind == "wide" and d.shots == shots + 1
    run(d, e, 200.0, 300.0)
    assert d.kind == "wide" and d.shots == shots + 1


def test_repeat_penalty():
    d, e = Director(), Events()
    ev(e, "prey", 50, 100, 100.0)
    d.step(100.0, e, always)
    t = 100.0 + C.CAM_HOLD_S
    ev(e, "prey", 300, 100, t, Ant(1, 1))
    ev(e, "refuse", 100, 100, t)
    d.step(t, e, always)
    assert d.kind == "refuse"


def test_follow_box():
    d, e = Director(), Events()
    a = Ant(100, 100)
    ev(e, "prey", a.x, a.y, 100.0, a)
    d.step(100.0, e, always)
    assert (d.zoom, d.cx, d.cy) == (2, 201, 201)
    a.x += 20                              # 40 px of a 400 px wide view: inside
    d.step(100.5, e, always)
    assert (d.cx, d.cy) == (201, 201)
    a.x += 60                              # 160 px off centre: outside the 100 px half box
    d.step(101.0, e, always)
    assert (d.cx, d.cy) == (361, 201)


def test_dead_ant_keeps_place():
    d, e = Director(), Events()
    a = Ant(100, 100)
    ev(e, "prey", a.x, a.y, 100.0, a)
    d.step(100.0, e, always)
    a.x = 300
    d.step(100.5, e, lambda ant: False)
    assert d.ant is None and (d.cx, d.cy) == (201, 201)
    d.step(101.0, e, always)
    assert (d.cx, d.cy) == (201, 201)


def test_between_steps_nothing_changes():
    d, e = Director(), Events()
    d.step(100.0, e, always)
    ev(e, "arrive", 50, 50, 100.1)
    assert d.step(100.2, e, always) == wide_target()
    assert d.kind == "wide" and len(e.items) == 1
    d.step(100.5, e, always)
    assert d.kind == "arrive"


def test_reset():
    d, e = Director(), Events()
    ev(e, "end", 200, 120, 5.0)
    d.step(5.0, e, always)
    assert d.kind == "end"
    d.reset()
    assert d.kind == "wide" and d.target() == wide_target() and d.last == {}


def test_module_back_to_auto_heads_for_director_target():
    from modules import load_module
    mod = load_module("antfarm", {"seed": 4, "weather_fixed": "clear"})
    mod.start()
    clk = [1000.0]
    cam = mod.camera
    cam.mono = lambda: clk[0]
    cam.last_tick = None
    mod.handle_gesture("drag", 30, 10)
    mod.handle_gesture("release")
    mod.colony.events.t = mod.sim_time
    mod.colony.events.emit("arrive", 50, 60)
    mod.update(0.5)
    assert mod.director.kind == "arrive"
    want = mod.director.target()
    assert cam.target == (want[0], float(want[1]), float(want[2]))
    clk[0] += C.CAM_IDLE_S + 1
    cam.tick()
    assert cam.mode == "auto"
    for _ in range(60):
        clk[0] += 1 / 15
        cam.tick()
    assert cam.zoom == want[0]
    s = mod.stats()
    assert s["cam_kind"] == "arrive" and s["cam_shots"] >= 1 and "cam_events" in s
    assert mod.stats()["cam_shots"] == 0


def test_an_hour_of_a_fast_colony(monkeypatch):
    from test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(1)
    d = Director()
    alive = lambda a: a is col.queen or a in col.workers  # noqa: E731
    kinds, shots = [], d.shots
    t0 = col.start_t + col.t
    while col.start_t + col.t - t0 < 3600.0:
        col.update(0.5)
        d.step(col.start_t + col.t, col.events, alive)
        if d.shots != shots:
            shots = d.shots
            kinds.append(d.kind)
    close = set(kinds) - {"wide"}
    assert len(close) >= 3 and "wide" in kinds, kinds


def test_drop_cuts_in_at_next_step():
    import random
    from modules.antfarm import food as FD
    from modules.antfarm.colony import Colony
    from modules.antfarm.world import World
    w = World(1)
    col = Colony(w, random.Random(1 ^ 0x5A17))
    while col.nest is None:
        col.update(0.5)
    col.foods = []
    col.events.clear()
    d = Director()
    now = col.events.t
    ev(col.events, "dig", 50, 100, now)
    d.step(now, col.events, always)
    assert d.kind == "dig"
    it = FD.drop(col, col.nest.keep[1] + 20, 0)
    assert it is not None
    d.step(now + C.CAM_DIRECT_S, col.events, always)
    assert d.kind == "drop"
    z, cx, cy = d.target()
    assert z == C.CAM_EVENTS["drop"][2]


def test_trail_event_one_per_ant():
    e = Events()
    a, b = Ant(10, 10), Ant(12, 10)
    for t in range(5):
        ev(e, "trail", 10 + t, 10, float(t), a)
    ev(e, "trail", 12, 10, 5.0, b)
    trails = [x for x in e.items if x["kind"] == "trail"]
    assert len(trails) == 2 and {x["ant"] for x in trails} == {a, b}


def test_wide_shot_on_the_nest_entrance():
    import random
    from modules.antfarm import workers as WK
    from modules.antfarm.camera import FRAME_H, FRAME_W, Camera, view_size
    from modules.antfarm.colony import Colony
    from modules.antfarm.world import World
    w = World(1)
    col = Colony(w, random.Random(1 ^ 0x5A17))
    while col.nest is None:
        col.update(0.5)
    ex = WK.entrance_x(col.nest)
    z, cx, cy = wide_target(col)
    assert z == 1 and cx == ex * 2 + 1
    # the same rows as the old picture: frame row 2 * SKY_TOP at the top of the view
    assert cy - view_size(1)[1] / 2 == 2 * C.SKY_TOP
    cam = Camera()
    cam.set_target(z, cx, cy)
    cam.snap()
    vx, vy, vw, vh = cam.view()
    assert vy == 2 * C.SKY_TOP
    assert abs((vx + vw / 2) - cx) <= 1 or vx in (0, FRAME_W - vw)
    # a nest at x 900: column 900 sits in the middle of the view
    col.nest.x0, col.nest.x1 = 897, 903
    z, cx, cy = wide_target(col)
    cam.set_target(z, cx, cy)
    cam.snap()
    vx, _, vw, _ = cam.view()
    assert abs((vx + vw / 2) - 2 * 900) <= 2 and FRAME_H > 0


def test_wide_shot_before_a_nest_is_on_the_queen():
    import random
    from modules.antfarm.camera import FRAME_W
    from modules.antfarm.colony import Colony
    from modules.antfarm.world import World
    col = Colony(World(1), random.Random(1))
    assert col.nest is None
    q = col.queen
    q.x = 500                      # she starts off screen; the shot is clamped to the frame
    assert wide_target(col)[1] == 1001
    col.queen.x = -14
    assert wide_target(col)[1] == 0
    q.x = 500
    d = Director()
    d.reset(col)
    assert d.target()[1] == 1001
    q.x = 1000
    assert d.step(10.0, Events(), always, col)[1] == 2001
    q.phase = "dead"
    assert wide_target(col)[1] == FRAME_W / 2
    assert wide_target(None)[1] == FRAME_W / 2


def test_wide_shot_follows_the_queen_until_a_nest_exists():
    import random
    from modules.antfarm.colony import Colony
    from modules.antfarm.world import World
    col = Colony(World(1), random.Random(1))
    d = Director()
    e = Events()
    xs = []
    t = 0.0
    for _ in range(10):
        col.queen.x += 60
        t += 1.0
        xs.append(d.step(t, e, always, col)[1])
    assert xs == sorted(xs) and xs[-1] > xs[0]


def test_module_starts_on_the_wide_shot_and_ends_on_the_nest():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from modules import load_module
    from modules.antfarm.camera import FRAME_W, view_size
    m = load_module("antfarm", {"seed": 5, "save_path": None, "new_world": True})
    m.start()
    vx, vy, vw, vh = m.camera.view()
    assert (vw, vh) == view_size(1) and vy == 2 * C.SKY_TOP
    assert m.camera.target == m.director.target()
    assert m.camera.cx == min(max(m.director.cx, vw / 2), FRAME_W - vw / 2)
    m.colony.nest = None
    m.end_colony()
    ev = m.colony.events.items[-1]
    assert ev["kind"] == "end" and ev["x"] == C.GRID_W // 2
    assert ev["y"] == m.world.surface[C.GRID_W // 2]
    m.stop()


def test_share_wins_close_up():
    assert "share" in C.CAM_EVENTS and "share" not in C.CAM_PREEMPT
    d, e = Director(), Events()
    ev(e, "share", 50, 100, 100.0, Ant(50, 100))
    d.step(100.0, e, always)
    assert d.kind == "share" and d.target()[0] == C.CAM_EVENTS["share"][2]
