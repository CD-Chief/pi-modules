"""Big prey in the simulation (phase 16 block 3)."""
import pytest

from modules.antfarm import bigprey as BP
from modules.antfarm import config as C
from modules.antfarm import spider as SP
from modules.antfarm import workers as WK

from test_spider import make


def ready(kind="caterpillar", workers=40):
    """A colony with a prey due now."""
    col = make(workers)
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
