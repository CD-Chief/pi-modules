import pytest

from modules.antfarm import config as C
from modules.antfarm import workers as WK
from modules.antfarm.roles import on_midden, refuse_inside

from test_opening import fast, opened_colony


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.items = [it for it in col.items if it["kind"] == "wings"]
    return w, col


def kinds(col, k):
    return [it for it in col.items if it["kind"] == k]


def test_case_per_hatch(opened):
    w, col = opened
    col.hatch([{"small": False}] * 3)
    cases = kinds(col, "case")
    assert len(cases) == 3
    stand = {(x, y) for x, y, _ in col.pile_stand()}
    assert all((c["x"], c["y"]) in stand and not c["dumped"] for c in cases)


def test_husk_per_prey(opened, monkeypatch):
    w, col = opened
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    monkeypatch.setattr(C, "FOOD_EVERY_S", 10.0)    # enough insects on the surface
    monkeypatch.setattr(C, "DECAY_D", {**C.DECAY_D, "husk": 1e9})   # more finds: none decay
    col.food_next = 0.0
    col.items = []
    finds = col.finds
    prey = 0
    for a in col.workers:
        a.role, a.role_t, a.task, a.life_d = "forage", 1e9, "", 1e6
    held = {}
    for _ in range(2000):
        col.update(0.5)
        for a in col.workers:
            if held.get(id(a)) == "prey" and a.carrying is None:
                prey += 1
            held[id(a)] = a.carrying
    assert col.finds > finds and prey > 0
    carried = sum(1 for a in col.workers if a.carrying == "husk")
    assert len(kinds(col, "husk")) + carried == prey


def drop(col, kind, x, t=0.0):
    it = col.add_refuse(kind, x, col.world.surface[x] - 1, True)
    it["t"] = t
    return it


@pytest.mark.parametrize("kind", ["body", "case", "husk"])
def test_decay_by_kind(opened, kind):
    w, col = opened
    x = col.nest.keep[1] + 10
    days = C.DECAY_D[kind]
    it = drop(col, kind, x, (days - 0.1) * C.LIFE_DAY_S)
    col.refuse_step(C.BROOD_STEP_S)
    assert it in col.items
    rev = col.refuse_rev
    col.refuse_step(0.2 * C.LIFE_DAY_S)
    assert it not in col.items and col.refuse_rev > rev


def test_cap_removes_oldest(opened):
    w, col = opened
    x = col.nest.keep[1] + 10
    old = drop(col, "body", x, 100.0)
    for i in range(C.REFUSE_MAX):
        drop(col, "case", x + 1 + i % 20, float(i))
    col.refuse_step(C.BROOD_STEP_S)
    surf = w.surface
    assert sum(1 for it in col.items if on_midden(it, surf)) == C.REFUSE_MAX
    assert old not in col.items


def test_undumped_inside_never_decays(opened):
    w, col = opened
    x, y = col.nest.floor[0]
    it = col.add_refuse("husk", x, y, False)
    it["t"] = 1e9
    for _ in range(3):
        col.refuse_step(C.BROOD_STEP_S)
    assert it in col.items and it in refuse_inside(col)


def test_shed_wings_fade(opened):
    w, col = opened
    x = col.nest.keep[1] + 10
    it = {"kind": "wings", "x": x, "y": w.surface[x] - 1}
    col.items.append(it)
    col.refuse_step(C.BROOD_STEP_S)
    assert it in col.items and it["t"] > 0
    it["t"] = C.WINGS_D * C.LIFE_DAY_S - 1.0
    col.refuse_step(C.BROOD_STEP_S)
    assert it not in col.items


def test_dumper_back_underground_walks_out_again(opened):
    w, col = opened
    a = next(b for b in col.workers if b.role != "test")
    a.role, a.task, a.carrying = "clean", "dump", "case"
    x, y = col.nest.floor[0]
    a.x, a.y = x, y
    WK.RUN["clean"](a, 0.1, col)
    assert a.task == "out"
    a.task = "dump"
    col.shelter = True
    WK.RUN["clean"](a, 0.1, col)
    assert a.task == "corner"
