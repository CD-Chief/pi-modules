"""Big prey in the simulation (phase 16 block 3)."""
import json

import pytest

from modules.antfarm import alarm as AL
from modules.antfarm import bigprey as BP
from modules.antfarm import captions
from modules.antfarm import config as C
from modules.antfarm import shelter as SH
from modules.antfarm import spider as SP
from modules.antfarm import state
from modules.antfarm import workers as WK

from test_spider import make


def ready(kind="caterpillar", workers=40):
    """A colony with a prey due now."""
    col = make(workers)
    for x, y in col.nest.shaft + col.nest.chamber:
        col.world.dig(x, y)         # a way down for the ants that walk home
    col.spider_wait = 1e9
    col.big_wait = 0.0
    col.big_wet = 0.0
    col.wx["rain"] = 0.0
    return col


def come(col, dt=1.0):
    BP.step(col, dt)
    q = col.quarry
    assert q is not None
    return q


@pytest.mark.parametrize("why", ["off", "nest", "shut", "few", "indoors", "plug", "spider",
                                 "wait"])
def test_each_condition_alone_stops_it(monkeypatch, why):
    col = ready()
    if why == "off":
        monkeypatch.setattr(C, "BIG_ON", False)
    elif why == "nest":
        col.nest = None
    elif why == "shut":
        col.nest.opened = False
    elif why == "few":
        col = ready(workers=C.BIG_MIN_WORKERS - 1)
    elif why == "indoors":
        monkeypatch.setattr(BP, "indoors", lambda c: True)
    elif why == "plug":
        col.rain_plug = True
    elif why == "spider":
        SP.spawn(col)
    else:
        col.big_wait = 100.0
    BP.step(col, 1.0)
    assert col.quarry is None


def test_worm_only_when_wet():
    col = ready()
    kinds = set()
    for _ in range(200):
        col.big_wait, col.quarry = 0.0, None
        kinds.add(come(col).kind)
    assert kinds == {"caterpillar", "grub"}
    col.wx["rain"] = 1.0
    for _ in range(200):
        col.big_wait, col.quarry = 0.0, None
        kinds.add(come(col).kind)
    assert "worm" in kinds
    col.wx["rain"] = 0.0
    BP.step(col, C.BIG_WET_S + 1)
    assert col.big_wet == 0.0


@pytest.mark.parametrize("dt", [0.05, 7.0])
def test_rise_crawl_turn_and_leave(dt):
    col = ready()
    q = come(col)
    assert q.state == "rise" and q.out == 0.0
    home = WK.entrance_x(col.nest)
    assert abs(q.x - home) >= C.BIG_NEAR + q.half
    seen, turns, d = {q.state}, 0, q.dir
    for _ in range(int(2 * C.BIG_STAY_S / dt)):
        BP.step(col, dt)
        if col.quarry is None:
            break
        seen.add(q.state)
        turns += q.dir != d
        d = q.dir
        for c in (q.x - q.half + 1, q.x, q.x + q.half - 1):
            assert not col.nest.in_keep(c)
        assert abs(q.x - home) <= WK.forage_range(col)
        assert q.y == int(col.world.surface[q.x]) - 1
    assert col.quarry is None and {"rise", "crawl", "leave"} <= seen and turns
    assert col.big_away == 1 and C.BIG_GAP_S[0] <= col.big_wait <= C.BIG_GAP_S[1]


def test_rain_plug_sends_it_under_at_once():
    col = ready()
    q = come(col)
    col.rain_plug = True
    BP.step(col, 1.0)
    assert q.state == "leave"


def test_col_rng_is_not_drawn():
    col = ready()
    state = col.rng.getstate()
    come(col)
    for _ in range(2000):
        BP.step(col, 1.0)
    assert col.rng.getstate() == state


def test_demo_comes_again_without_workers_or_season(monkeypatch):
    col = ready(workers=2)
    monkeypatch.setattr(BP, "indoors", lambda c: True)
    BP.demo(col, "worm")
    assert come(col).kind == "worm"
    col.quarry.timer = C.BIG_STAY_S
    col.quarry.state = "crawl"
    for _ in range(20):
        BP.step(col, 1.0)
        if col.quarry is None:
            break
    assert col.quarry is None and col.big_wait == BP.DEMO_GAP_S
    for _ in range(6):
        BP.step(col, 1.0)
    assert col.quarry is not None


@pytest.mark.parametrize("state", ["stalk", "leap", "eat"])
def test_spider_demo_does_not_vanish_mid_hunt(state):
    col = ready()
    SP.demo(col)
    SP.spawn(col)
    s = col.spider
    s.fx = float(WK.entrance_x(col.nest) + SP.DEMO_AHEAD + 30)
    s.state = state
    assert not SP._gone(col, s)
    s.state = "run"
    assert SP._gone(col, s)


# The swarm (step 3).

def fight(kind="caterpillar", n=8):
    """A crawling prey with n foragers on the ground beside it, searching."""
    col = ready()
    q = come(col)
    while q.state == "rise":
        BP.step(col, 1.0)
    col.big_rng.random = lambda: 0.0 if n else 1.0
    ants = col.workers[:n]
    for i, a in enumerate(ants):
        put(col, a, q.x + (i % 3 - 1))
    return col, q, ants


def put(col, a, x):
    a.x, a.y = x, int(col.world.surface[x]) - 1
    a.role, a.task, a.role_t, a.timer, a.hunger = "forage", "search", 1e9, 100.0, 0.0


def grab(col, ants):
    return [a for a in ants if BP.touch(a, col)]


def run(col, seconds, dt=0.1, ants=()):
    for _ in range(int(seconds / dt)):
        col.t += dt
        for a in list(col.workers):
            if a.task in ("grip", "report"):
                WK.update(a, dt, col)
        BP.step(col, dt)
        if col.quarry is None:
            return


def quiet(col):
    """No thrashing and nobody leaves for help."""
    col.quarry.thrash = 1e9
    col.quarry.pace = 1e9


def test_two_ants_do_not_kill_it():
    col, q, ants = fight(n=2)
    assert len(grab(col, ants)) == 2
    quiet(col)
    run(col, 60)
    assert col.quarry is q and q.state == "fight" and col.big_kills == 0


def test_eight_ants_kill_it_and_the_body_is_food():
    col, q, ants = fight(n=8)
    grab(col, ants)
    quiet(col)
    run(col, 60)
    assert col.quarry is None and col.big_kills == 1
    it, = col.foods
    assert it["kind"] == q.kind and it["left"] == C.BIG_PREY[q.kind][0] and it["dir"] == q.dir
    assert all(a.task == "search" and a.timer >= 60.0 - 0.2 for a in ants)


def test_it_recovers_and_crawls_on():
    col, q, ants = fight(n=2)
    grab(col, ants)
    quiet(col)
    run(col, 10)
    for a in ants:
        WK.go_home(a, col)
    run(col, C.BIG_HOLD_S + 2, dt=1.0)
    assert q.state == "crawl" and q.life == 1.0 and not q.foes


def test_a_passing_ant_has_one_roll_and_the_trail_always_grabs():
    col, q, ants = fight(n=2)
    col.big_rng.random = lambda: 1.0
    a, b = ants
    assert not BP.touch(a, col) and not BP.touch(a, col) and a in q.tried
    b.task = "trail"
    assert BP.touch(b, col) and b.task == "grip"


def test_full_body_takes_no_more():
    col, q, ants = fight(n=C.BIG_FOES + 1)
    assert len(grab(col, ants)) == C.BIG_FOES


def test_a_biter_leaving_moves_nobody_else():
    col, q, ants = fight(n=5)
    grab(col, ants)

    def places():
        return {a: C.BIG_SLOTS[q.places[a]] for a in q.foes}

    before = places()
    assert len(set(before.values())) == 5
    WK.go_home(ants[0], col)
    q.foes.remove(ants[0])
    del before[ants[0]]
    assert places() == before
    put(col, ants[0], q.x)
    q.tried.clear()
    assert BP.touch(ants[0], col)
    assert q.places[ants[0]] == 0       # the lowest free place


@pytest.mark.parametrize("sides", [(-1,), (1, -1)])
def test_it_does_not_come_behind_an_open_mouth(sides):
    for n in range(20):
        col = ready()
        col.big_rng.seed(n)
        home = WK.entrance_x(col.nest)
        for side in sides:
            m = home + side * 35
            col.nest.exits.append({"keep": (m - 2, m + 2), "x0": m, "x1": m, "done": True})
        q = BP.spawn(col)
        if q is None:
            continue
        for side in sides:
            assert (q.x - home) * side + q.half < 33
        break
    assert q is not None


def test_thrown_ant_lands_outside_and_comes_back():
    col, q, ants = fight(n=8)
    grab(col, ants)
    run(col, 3)
    q.pace = 1e9
    q.thrash = 0.05
    before = col.big_thrown
    BP.step(col, 0.1)
    assert col.big_thrown == before + 1
    thrown = [a for a in ants if abs(a.x - q.x) > q.half]
    assert thrown
    a = thrown[0]
    assert q.half + C.BIG_THROW[0] <= abs(a.x - q.x) <= q.half + C.BIG_THROW[1]
    assert not col.nest.in_keep(a.x) and a.pause == 1.0
    q.thrash = 1e9
    run(col, 20)
    assert col.quarry is None or abs(a.x - q.x) <= q.half


def test_one_report_per_ant_and_paced():
    col, q, ants = fight(n=3)
    grab(col, ants)
    q.thrash = 1e9
    gone = []
    for i in range(400):
        run(col, 0.1)
        n = col.big_reports
        if n > len(gone):
            gone.append(i * 0.1)
    assert len(gone) >= 2
    assert all(b - a >= C.BIG_REPORT_S - 0.2 for a, b in zip(gone, gone[1:]))
    assert col.big_reports == len(q.sent)


def test_report_lays_a_trail_and_goes_out_towards_the_prey():
    col, q, ants = fight(n=1)
    a = ants[0]
    grab(col, ants)
    assert BP._fetch(col, q, a)
    x0 = a.x
    for _ in range(3000):
        if a.task != "report":
            break
        WK.update(a, 0.1, col)
    assert a.task == "out" and a.timer == C.SEARCH_S[1] and a.far == 0.0
    assert a.side == (1 if q.x >= WK.entrance_x(col.nest) else -1)
    assert col.trails.at(x0 - a.side, int(col.world.surface[x0 - a.side]) - 1) > 0


@pytest.mark.parametrize("way", ["time", "hungry", "gone", "leaving", "recall", "dead",
                                 "died", "alarm"])
def test_every_way_out_of_grip(way):
    col, q, ants = fight(n=2)
    grab(col, ants)
    a = ants[0]
    if way == "time":
        a.timer = 0.05
    elif way == "hungry":
        a.hunger, col.food = 1.0, 1.0
    elif way == "gone":
        col.quarry, col.big_wait = None, 1e9
    elif way == "leaving":
        q.state = "leave"
    elif way == "recall":
        SH.recall(col)
    elif way == "dead":
        q.life = 0.0
    elif way == "died":
        col.kill(a, "spider")
    else:
        SP.spawn(col)
        AL.puff(col, a.x, a.y, 1.0)
        for _ in range(20):
            AL.step(col, 0.1)
    run(col, 1.0)
    BP.step(col, 0.1)
    assert a.task != "grip" or a not in col.workers
    if col.quarry is not None:
        assert a not in q.foes


@pytest.mark.parametrize("way", ["recall", "gone", "winter"])
def test_every_way_out_of_report(monkeypatch, way):
    col, q, ants = fight(n=1)
    a = ants[0]
    grab(col, ants)
    BP._fetch(col, q, a)
    if way == "recall":
        SH.recall(col)
        assert a.task == "home"
        return
    if way == "gone":
        col.quarry = None
        col.big_wait = 1e9
    else:
        monkeypatch.setattr(BP, "indoors", lambda c: True)
    for _ in range(3000):
        if a.task != "report":
            break
        WK.update(a, 0.1, col)
    assert a.task == ("out" if way == "gone" else "home")


def test_saved_with_both_tasks_they_go_home_or_out():
    col, q, ants = fight(n=2)
    grab(col, ants)
    BP._fetch(col, q, ants[1])
    d = json.loads(json.dumps(state.snapshot(col.world, col, 0.0)))
    _, back, _ = state.restore(d)
    a, b = back.workers[0], back.workers[1]
    assert (a.task, b.task) == ("grip", "report") and back.quarry is None
    for _ in range(3000):
        for x in (a, b):
            if x.task in ("grip", "report"):
                WK.update(x, 0.1, back)
    assert a.task not in ("grip", "report") and b.task not in ("grip", "report")


def test_after_a_kill_all_loads_reach_the_store_and_the_books_balance():
    col, q, ants = fight(n=8)
    grab(col, ants)
    quiet(col)
    run(col, 60)
    col.food, col.food_over, col.food_in = 0.0, 0.0, 0.0
    loads = C.BIG_PREY[q.kind][0]
    for _ in range(loads):
        a = ants[0]
        put(col, a, q.x - q.dir * q.half)
        a.carrying = None
        WK._run_forage(a, 0.01, col)
        assert a.carrying == "prey"
        for _ in range(4000):
            if a.carrying is None:
                break
            WK.update(a, 0.1, col)
        assert a.carrying is None
    assert col.foods == []
    assert col.food_in + col.food_over == pytest.approx(loads * C.FOOD_LOAD)


def test_captions():
    col, q, ants = fight("caterpillar", n=1)
    grab(col, ants)
    assert captions.caption(ants[0], col)[1].startswith("biting a")
    ants[0].task = "report"
    assert captions.caption(ants[0], col)[1] == "fetching help"
