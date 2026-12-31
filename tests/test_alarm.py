"""The alarm and the defence (phase 16 block 2)."""
import pytest

from modules.antfarm import alarm as AL
from modules.antfarm import captions
from modules.antfarm import config as C
from modules.antfarm import shelter as SH
from modules.antfarm import spider as SP
from modules.antfarm import state
from modules.antfarm import workers as WK

from test_spider import Roll, make, place


def outside(n=1, x=300):
    """A colony with n workers on the ground at column x."""
    col = make()
    for c in range(x - 40, x + 40):
        col.world.surface[c] = col.world.surface[x]
    ants = col.workers[:n]
    for a in ants:
        place(col, a, x)
        a.task, a.role, a.role_t = "rest", "idle", 100.0
        a.timer = 100.0
    return col, ants


def test_level_falls_with_distance_and_age():
    col, _ = outside()
    AL.puff(col, 300, 100, 1.0)
    assert AL.level(col, 300, 100) == 1.0
    assert 0 < AL.level(col, 304, 100) < 1.0
    assert AL.level(col, 300 + C.ALARM_R0, 100) == 0.0
    col.alarms[0][2] = C.ALARM_HALF_S
    assert AL.level(col, 300, 100) == pytest.approx(0.5)


def test_young_puff_and_cap():
    col, _ = outside()
    AL.puff(col, 300, 100, 1.0)
    AL.puff(col, 302, 100, 1.0)
    assert len(col.alarms) == 1
    for i in range(1, 20):
        AL.puff(col, 300 + 20 * i, 100, 0.5 + i / 100)
    assert len(col.alarms) == C.ALARM_MAX and max(p[3] for p in col.alarms) == 1.0


def test_puff_ends():
    col, _ = outside(0)
    AL.puff(col, 300, 100, 1.0)
    col.alarmed.add(1)
    for _ in range(900):
        AL.step(col, 0.1)
    assert not col.alarms and not col.alarmed


def test_relays_die_out():
    col, ants = outside(30)
    AL.puff(col, ants[0].x, ants[0].y, 1.0)
    for i in range(900):
        AL.step(col, 0.1)
    assert not col.alarms


def test_reacts_once_and_goes_home():
    col, (a,) = outside()
    AL.puff(col, a.x, a.y, 1.0)
    AL.step(col, C.ALARM_CHECK_S)
    assert a.task == "alarm" and id(a) in col.alarmed
    assert C.ALARM_RUN_S[0] <= a.timer <= C.ALARM_RUN_S[1]
    a.task = "rest"
    AL.step(col, C.ALARM_CHECK_S)
    assert a.task == "rest"
    a.task, a.timer = "alarm", 0.05
    WK.update(a, 0.1, col)
    assert a.task == "home"


@pytest.mark.parametrize("what", ("role", "emerge", "share", "held", "carry", "climb",
                                  "plug", "unplug", "attack", "deep", "indoors", "rain_plug"))
def test_what_stops_a_reaction(what):
    col, (a,) = outside()
    if what == "role":
        a.role = "test"
    elif what == "emerge":
        a.emerge = 1.0
    elif what == "share":
        a.share_t = 1.0
    elif what == "held":
        a.held = {}
    elif what == "carry":
        a.carrying = "seed"
    elif what == "climb":
        a.climb = 1.0
    elif what in ("plug", "unplug", "attack"):
        a.task = what
    elif what == "deep":
        a.y = int(col.world.surface[a.x]) + C.ALARM_DEPTH + 1
    elif what == "indoors":
        col.shelter = True
    else:
        col.rain_plug = True
    task = a.task
    AL.puff(col, a.x, a.y, 1.0)
    AL.step(col, C.ALARM_CHECK_S)
    assert a.task == task and not col.alarmed


@pytest.mark.parametrize("task", ("alarm", "attack"))
def test_saved_ant_goes_home(task):
    col, (a,) = outside()
    a.task, a.timer = task, 3.0
    w, c2, _ = state.restore(state.snapshot(col.world, col, 0.0, 0.0, None))
    b = next(b for b in c2.workers if b.task == task)
    for _ in range(40):
        WK.update(b, 0.1, c2)
    assert b.task not in ("alarm", "attack")


def test_no_draw_without_puffs():
    col, _ = outside(5)
    before = col.spider_rng.getstate()
    for _ in range(50):
        AL.step(col, 0.5)
    assert col.spider_rng.getstate() == before


def test_recall_and_caption():
    col, (a,) = outside()
    a.task = "alarm"
    assert captions._step(a, col) == "running in alarm"
    SH.recall(col)
    assert a.task == "home"


def fight(n, x=300, at=None):
    """A standing spider at x and n ants at their places, attacking."""
    col, ants = outside(n, x)
    s = SP.Spider(float(x), 1)
    s.x, s.y = x, int(col.world.surface[x]) - 1
    s.state, s.timer, s.look = "stop", 1000.0, 1000.0
    col.spider = s
    for i, a in enumerate(ants):
        place(col, a, x + C.ATTACK_SLOTS[i])
        a.task, a.timer = "attack", C.ATTACK_S
        s.foes.append(a)
    return col, s, ants


def tick(col, dt=0.1):
    SP.step(col, dt)
    for a in col.workers:
        if a.task in ("attack", "alarm"):
            WK.update(a, dt, col)


def test_reacting_ants_attack(monkeypatch):
    monkeypatch.setattr(C, "ATTACK_P", 1.0)
    monkeypatch.setattr(C, "ATTACK_P_OLD", 1.0)
    col, ants = outside(14)
    col.spider = SP.Spider(300.0, 1)
    AL.puff(col, 300, ants[0].y, 1.0)
    AL.step(col, C.ALARM_CHECK_S)
    assert len(col.spider.foes) == C.ATTACK_MAX
    assert sum(a.task == "attack" for a in ants) == C.ATTACK_MAX
    assert sum(a.task == "alarm" for a in ants) == 4


def test_enough_biters_drive_it_off():
    col, s, ants = fight(6)
    s.kills = C.SPIDER_KILLS_MAX
    s.meal = {"small": False}
    for _ in range(100):
        tick(col)
        if s.state == "flee":
            break
    assert s.state == "flee" and col.routs == 1 and s.meal is None
    assert [i["kind"] for i in col.items] == ["body"]
    home = WK.entrance_x(col.nest)
    assert s.way == (1 if s.fx >= home else -1)
    x0 = s.fx
    for _ in range(30):
        tick(col)
    assert (s.fx - x0) * s.way > 20
    for _ in range(100):
        tick(col)
    assert all(a.task != "attack" for a in ants)


def test_one_alone_is_not_enough():
    col, s, _ = fight(1)
    s.kills = C.SPIDER_KILLS_MAX
    for _ in range(200):
        tick(col)
    assert s.state == "stop" and s.nerve > 0


def test_outer_places_are_out_of_reach():
    col, s, ants = fight(10)
    tick(col)
    reach = [AL.biting(col, a, s) for a in ants]
    assert reach == [abs(d) <= C.BITE_REACH for d in C.ATTACK_SLOTS]
    assert len({a.x for a in ants}) == 10


def test_strikes_stop_at_the_cap():
    col, s, ants = fight(5)
    col.spider_rng = Roll(0.0)
    s.kills = C.SPIDER_KILLS_MAX - 1
    for _ in range(400):
        tick(col, 0.1)
        s.nerve = 1.0
    assert s.kills == C.SPIDER_KILLS_MAX and col.deaths_spider == 1
    assert len([i for i in col.items if i["kind"] == "body"]) == 1


def test_no_stale_foes():
    col, s, ants = fight(3)
    SH.recall(col)
    col.workers.remove(ants[0])
    SP.step(col, 0.1)
    assert s.foes == []


def test_attack_ends_without_a_spider():
    col, s, (a,) = fight(1)
    col.spider = None
    WK.update(a, 0.1, col)
    assert a.task == "home"
