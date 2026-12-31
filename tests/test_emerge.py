"""The post-hatch hold and the hatch cut (phase 12 block 2)."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import state as ST
from modules.antfarm.director import Director
from modules.antfarm.events import Events

from test_opening import fast, opened_colony


@pytest.fixture(scope="module")
def base():
    mp = pytest.MonkeyPatch()
    fast(mp)
    try:
        yield opened_colony(1)
    finally:
        mp.undo()


def one(col):
    n = len(col.workers)
    col.hatch([{"stage": "pupa", "pile": 0, "small": False}])
    assert len(col.workers) == n + 1
    return col.workers[-1]


def test_hatched_worker_holds_then_goes(base):
    w, col = base
    col.events.items.clear()
    a = one(col)
    assert a.emerge == C.EMERGE_S
    start = (a.x, a.y, a.task, a.role)
    t = 0.0
    while t < C.EMERGE_S - 0.1:
        col.update(0.1)
        t += 0.1
        assert (a.x, a.y, a.task, a.role) == start
    moved = False
    for _ in range(300):
        col.update(0.1)
        if (a.x, a.y) != start[:2] or a.task != start[2]:
            moved = True
            break
    assert moved and a.emerge == 0.0


def test_emerge_saved_additively(base):
    w, col = base
    a = one(col)
    a.emerge = 3.5
    assert ST.ant_from_dict(ST.ant_to_dict(a)).emerge == 3.5
    d = ST.ant_to_dict(a)
    del d["emerge"]
    assert ST.ant_from_dict(d).emerge == 0.0


def test_hatch_event_cooldown(base):
    w, col = base
    col.events.items.clear()
    col.hatch_cam_t = float("-inf")
    col.events.t = 1000.0
    one(col)
    col.events.t = 1010.0
    one(col)
    assert [e["kind"] for e in col.events.items].count("hatch") == 1
    ev = [e for e in col.events.items if e["kind"] == "hatch"][0]
    assert ev["ant"] is not None
    col.events.t = 1010.0 + C.HATCH_CAM_S
    b = one(col)
    hatches = [e for e in col.events.items if e["kind"] == "hatch"]
    assert len(hatches) == 2 and any(e["ant"] is b for e in hatches)


def test_hatch_cuts_in_during_a_close_up():
    d, e = Director(), Events()
    e.t = 100.0
    e.emit("dig", 50, 100)
    d.step(100.0, e, lambda a: True)
    assert d.kind == "dig"
    e.t = 101.0
    e.emit("hatch", 200, 120)
    d.step(101.0, e, lambda a: True)
    assert d.kind == "hatch" and "hatch" in C.CAM_PREEMPT
