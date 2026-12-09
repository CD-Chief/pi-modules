import math

from modules.antfarm import config as C
from modules.antfarm.events import Events, score


def test_emit_and_score():
    e = Events()
    e.t = 10.0
    e.emit("lay", 5, 6)
    assert e.items == [{"kind": "lay", "x": 5, "y": 6, "t": 10.0, "ant": None}]
    w, d, _ = C.CAM_EVENTS["lay"]
    assert math.isclose(score(e.items[0], 10.0 + d), w * math.exp(-1))


def test_merge_by_place():
    e = Events()
    e.emit("dig", 10, 10)
    e.t = 5.0
    e.emit("dig", 10 + C.CAM_MERGE_CELLS, 10 - 3)
    assert len(e.items) == 1 and e.items[0]["t"] == 5.0 and e.items[0]["x"] == 10 + C.CAM_MERGE_CELLS
    e.emit("dig", 200, 10)
    assert len(e.items) == 2


def test_merge_by_ant_and_two_ants():
    a, b = object(), object()
    e = Events()
    e.emit("prey", 0, 0, a)
    e.emit("prey", 300, 200, a)
    assert len(e.items) == 1 and e.items[0]["x"] == 300
    e.emit("prey", 300, 200, b)
    assert len(e.items) == 2


def test_cap_drops_weakest():
    e = Events()
    e.emit("dig", 0, 0)          # weakest weight, oldest
    e.t = 1.0
    for i in range(C.CAM_EVENTS_MAX):
        e.emit("hatch", 30 * (i + 1), 0)
    assert len(e.items) == C.CAM_EVENTS_MAX
    assert all(ev["kind"] == "hatch" for ev in e.items)


def test_unknown_kind_ignored():
    e = Events()
    e.emit("parade", 1, 1)
    assert e.items == []


def test_take_and_clear():
    e = Events()
    e.emit("lay", 1, 1)
    e.emit("hatch", 1, 1)
    e.take(e.items[0])
    assert [ev["kind"] for ev in e.items] == ["hatch"]
    e.clear()
    assert e.items == []
