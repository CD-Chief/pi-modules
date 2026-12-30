"""A 400x240 save carried into the 1200x360 world (phase 8 block 1)."""
import base64
import copy
import gzip
import json
import os
import random
import zlib

import pytest

from modules.antfarm import config as C
from modules.antfarm import state as S
from modules.antfarm import world as W
from modules.antfarm.ants import Ant
from modules.antfarm.colony import Colony, Queen

FIXTURE = os.path.join(os.path.dirname(__file__), "data", "save-400x240.json.gz")
OX, OY = (C.GRID_W - 400) // 2, C.GRID_H - 240


@pytest.fixture(scope="module")
def old():
    with gzip.open(FIXTURE, "rb") as f:
        return json.loads(f.read())


@pytest.fixture(scope="module")
def migrated(old):
    d = copy.deepcopy(old)
    world, colony, t = S.restore(d)
    return world, colony, t


def test_fixture_is_an_old_save_with_a_colony(old):
    assert (old["world"]["w"], old["world"]["h"]) == (400, 240) and old["format"] == 1
    c = old["colony"]
    assert c["nest"] is not None and c["nest"]["rooms"] and c["nest"]["opened"]
    assert len(c["workers"]) >= 10 and c["brood"] and c["foods"] and c["items"] and c["grains"]


def test_offsets():
    assert (OX, OY) == (400, 120)


def test_restore_gives_the_new_size(migrated):
    world, colony, t = migrated
    assert world.cells.shape == (C.GRID_H, C.GRID_W) and len(world.surface) == C.GRID_W
    assert t > 0 and len(colony.nest.ground) == C.GRID_W


def test_pasted_block_equals_the_old_cells(old, migrated):
    import numpy as np
    world = migrated[0]
    raw = zlib.decompress(base64.b64decode(old["world"]["cells"]))
    cells = np.frombuffer(raw, np.uint8).reshape(240, 400)
    assert np.array_equal(world.cells[OY:OY + 240, OX:OX + 400], cells)
    assert world.surface[OX:OX + 400] == [v + OY for v in old["world"]["surface"]]
    assert (world.cells[:OY] == W.AIR).all()
    assert world.version == old["world"]["version"]


def test_surface_meets_the_seams_in_steps(migrated):
    s = migrated[0].surface
    assert all(abs(s[i] - s[i + 1]) <= C.MAX_STEP for i in range(len(s) - 1))
    assert min(s) >= C.SKY_TOP and max(s) < C.GRID_H


def test_things_sit_on_the_old_material(old, migrated):
    import numpy as np
    world, colony, _ = migrated
    cells = np.frombuffer(zlib.decompress(base64.b64decode(old["world"]["cells"])),
                          np.uint8).reshape(240, 400)
    oc = old["colony"]
    for o, a in zip(oc["workers"], colony.workers):
        assert (a.x, a.y) == (o["x"] + OX, o["y"] + OY)
        assert world.material(a.x, a.y) == cells[o["y"], o["x"]]
    for o, it in zip(oc["items"], colony.items):
        assert (it["x"], it["y"]) == (o["x"] + OX, o["y"] + OY)
        assert world.material(it["x"], it["y"]) == cells[o["y"], o["x"]]
    for o, f in zip(oc["foods"], colony.foods):
        assert world.material(f["x"], f["y"]) == cells[o["y"], o["x"]]
    for o, g in zip(oc["grains"], colony.grains):
        assert g[2] == o[2] and world.material(g[0], g[1]) == cells[o[1], o[0]]
    q, oq = colony.queen, oc["queen"]
    assert (q.x, q.y) == (oq["x"] + OX, oq["y"] + OY)
    assert world.material(q.x, q.y) == cells[oq["y"], oq["x"]]


def test_nest_cells_are_open(migrated):
    world, colony, _ = migrated
    n = colony.nest
    for x, y in n.shaft + n.chamber + n.floor:
        assert world.is_open(x, y)
    for r in n.rooms:
        if r["done"]:
            assert all(world.is_open(x, y) for x, y in r["cells"])
            assert all(world.is_open(x, y) for x, y in r["floor"])
            assert r["near"] - OX >= 0 and r["floor_y"] > OY
    assert n.x0 > OX and n.keep[0] > OX and n.ground[OX + 10] > OY
    assert n.ground[:OX] == migrated[0].surface[:OX]
    for x in range(OX, OX + 400):
        assert n.ground[x] >= migrated[0].surface[x]


def test_worker_targets_follow_their_task(old, migrated):
    colony = migrated[1]
    for o, a in zip(old["colony"]["workers"], colony.workers):
        t = o["target"]
        if t is None:
            assert a.target is None
        elif o["task"] in S.CELL_TASKS:
            assert tuple(a.target) == (t[0] + OX, t[1] + OY)
        elif o["task"] == "carry":
            assert tuple(a.target) == (t[0] + OX, t[1])
        else:
            assert tuple(a.target) == tuple(t)


def test_every_field_is_classified(old):
    def classified(owner, name):
        return any(name in t.get(owner, ()) for t in
                   (S.SHIFT_X, S.SHIFT_Y, S.SHIFT_PAIRS, S.SPECIAL, S.NOT_COORD))

    for name in S._slots(Ant):
        assert classified("ant", name), f"Ant.{name}"
    for name in S._slots(Queen):
        assert classified("queen", name) or classified("ant", name), f"Queen.{name}"
    from modules.antfarm.nest import Nest
    for name in vars(Nest()):
        assert classified("nest", name), f"Nest.{name}"
    oc = old["colony"]
    rooms = oc["nest"]["rooms"]
    assert rooms
    for r in rooms:
        for k in r:
            assert classified("room", k), f"room {k}"
    for owner, key in (("item", "items"), ("food", "foods"), ("brood", "brood")):
        for it in oc[key]:
            for k in it:
                assert classified(owner, k), f"{owner} {k}"
    structured = {"queen", "workers", "items", "nest", "grains", "brood", "foods", "rng"}
    for k, v in oc.items():
        assert k in structured or not isinstance(v, (list, dict)), f"colony {k}"
    # every shifted name exists on its owner
    for owner, slots in (("ant", S._slots(Ant)), ("queen", S._slots(Queen))):
        for t in (S.SHIFT_X, S.SHIFT_Y, S.SHIFT_PAIRS):
            for name in t.get(owner, ()):
                assert name in slots, f"{owner}.{name}"


def test_the_colony_runs_on(old):
    d = copy.deepcopy(old)
    world, colony, t = S.restore(d)
    n_workers = len(colony.workers)
    rng_state = colony.rng.getstate()
    assert rng_state
    for i in range(20000):
        colony.update(0.1)
        if i % 500 == 0:
            for a in colony.workers + [colony.queen]:
                assert 0 <= a.x < C.GRID_W and 0 <= a.y < C.GRID_H
    for a in colony.workers + [colony.queen]:
        assert 0 <= a.x < C.GRID_W and 0 <= a.y < C.GRID_H
    n = colony.nest
    assert colony.queen.phase in ("colony", "dead")
    if colony.queen.phase == "colony":
        cx = {c[0] for c in n.chamber} | {c[0] for r in n.rooms for c in r["cells"]}
        assert min(cx) <= colony.queen.x <= max(cx)
    assert len(colony.workers) >= min(n_workers, 5)


def test_save_and_load_round_trips(old):
    d = copy.deepcopy(old)
    world, colony, t = S.restore(d)
    for _ in range(300):
        colony.update(0.1)
    snap = S.snapshot(world, colony, t)
    assert (snap["world"]["w"], snap["world"]["h"]) == (C.GRID_W, C.GRID_H)
    assert snap["format"] == 1
    again = json.loads(json.dumps(snap))
    w2, c2, t2 = S.restore(again)
    assert (w2.cells == world.cells).all() and w2.surface == world.surface
    assert [(a.x, a.y) for a in c2.workers] == [(a.x, a.y) for a in colony.workers]
    assert c2.nest.x0 == colony.nest.x0 and t2 == t


def test_other_size_mismatch_still_raises(old):
    d = copy.deepcopy(old)
    d["world"]["w"], d["world"]["h"] = 300, 200
    with pytest.raises(ValueError):
        S.restore(d)


def test_a_colony_without_a_nest_migrates():
    w = W.World(3)
    # build a 400x240 save by hand from the old shape: a flying queen, no nest
    d = {"format": 1, "module": "antfarm", "sim_time": 5.0, "end_left": 0.0, "summary": None}
    import numpy as np
    cells = np.zeros((240, 400), np.uint8)
    surf = [60] * 400
    cells[60:] = W.DIRT
    pack = lambda a: base64.b64encode(zlib.compress(a.tobytes(), 6)).decode("ascii")  # noqa: E731
    d["world"] = {"w": 400, "h": 240, "seed": 3, "surface": surf, "cells": pack(cells),
                  "shade": pack(np.zeros_like(cells)), "version": 0}
    col = Colony(w, random.Random(1))
    snap = S.colony_to_dict(col)
    q = copy.deepcopy(snap["queen"])      # migrate works in place
    assert snap["nest"] is None
    d["colony"] = snap
    world, colony, _ = S.restore(d)
    assert colony.nest is None
    assert colony.queen.sx == q["sx"] + OX and colony.queen.fy == q["fy"] + OY


def _topsoil_end(world, x):
    y = world.surface[x]
    while y < C.GRID_H and int(world.cells[y, x]) in (W.GRASS, W.TOPSOIL, W.SPOIL, W.AIR):
        y += 1
    return y


def test_side_land_continues_the_old_world_at_both_seams(migrated):
    """No ridge: the new land follows the old world's own hill and layer curves, so at each
    seam the ground and the topsoil line meet within a cell or two."""
    world, _, _ = migrated
    s = world.surface
    for a, b in ((OX - 1, OX), (OX + 399, OX + 400)):
        assert abs(s[a] - s[b]) <= C.MAX_STEP
        assert abs(_topsoil_end(world, a) - _topsoil_end(world, b)) <= 2
    side = list(range(0, OX)) + list(range(OX + 400, C.GRID_W))
    span = [s[x] for x in side[OX - C.SEAM_BLEND:OX] + side[OX:OX + C.SEAM_BLEND]]
    assert max(span) - min(span) <= 12     # no climb to a peak at the seam


def test_spoil_heaped_on_an_old_edge_is_not_followed(old):
    """A spoil heap at the old world's edge column does not pull the side land up to it."""
    d = copy.deepcopy(old)
    w = d["world"]
    cells = W.World.carried(w, OX, OY).cells[OY:OY + 240, OX:OX + 400].copy()
    surf = list(w["surface"])
    top = surf[0]
    for y in range(top - 10, top):
        cells[y, 0] = W.SPOIL
    surf[0] = top - 10
    w["cells"] = base64.b64encode(zlib.compress(cells.tobytes(), 6)).decode("ascii")
    w["surface"] = surf
    world = W.World.carried(w, OX, OY)
    assert abs(world.surface[OX - 1] - (top + OY)) <= C.MAX_STEP


def test_save_without_stand_loads():
    from modules.antfarm import state as S
    from modules.antfarm.ants import Ant
    a = Ant("worker", 3, 4, 0, 1.0, __import__("random").Random(1))
    d = S.ant_to_dict(a)
    del d["stand"]
    assert S.ant_from_dict(d).stand is None
    d["stand"] = [3, 4]
    assert S.ant_from_dict(d).stand == (3, 4)
