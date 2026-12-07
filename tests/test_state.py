import json
import random

import pytest

from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


def roundtrip(snap):
    return json.loads(json.dumps(snap))


def moments(seed):
    w = W.World(seed)
    col = Colony(w, random.Random(seed ^ 0x5A17), 3)
    q = col.queen
    got = {}
    sealed_at = None
    yield "first", w, col
    for i in range(20000):
        col.update(0.5)
        if "carry" not in got and q.phase == "digging" and q.carrying is not None:
            got["carry"] = 1
            yield "carry", w, col
        if "dig" not in got and q.phase == "digging" and col.spoil > 3:
            got["dig"] = 1
            yield "dig", w, col
        if "seal" not in got and q.phase == "sealing":
            got["seal"] = 1
            yield "seal", w, col
        if q.phase == "sealed" and sealed_at is None:
            sealed_at = i
        if sealed_at is not None and i == sealed_at + 60:
            yield "sealed", w, col
            return


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_roundtrip(seed):
    names = []
    for name, w, col in moments(seed):
        names.append(name)
        snap = roundtrip(state.snapshot(w, col, 12.5))
        w2, c2, t = state.restore(snap)
        again = state.snapshot(w2, c2, t)
        assert again == snap
        assert json.dumps(again) == json.dumps(snap)
        assert isinstance(c2.queen.normal, tuple)
        assert c2.queen.target is None or isinstance(c2.queen.target, tuple)
        if c2.nest:
            assert all(isinstance(c, tuple) for c in c2.nest.todo)
        assert col.rng.random() == c2.rng.random()
        assert bytes(w2.walk) == bytes(w.walk)
    assert names == ["first", "carry", "dig", "seal", "sealed"]


def test_from_state_refuses_bad():
    w = W.World(1)
    d = w.to_state()
    bad = dict(d, cells=d["cells"][:40])
    with pytest.raises(ValueError):
        W.World.from_state(bad)
    with pytest.raises(ValueError):
        W.World.from_state(dict(d, w=399))
    w2 = W.World.from_state(d)
    assert bytes(w2.walk) == bytes(w.walk)
    assert w2.surface == w.surface


def test_restore_wrong_format():
    with pytest.raises(ValueError):
        state.restore({"format": 2, "module": "antfarm"})
