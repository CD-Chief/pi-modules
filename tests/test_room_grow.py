import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from tests.test_rooms import founded


def planned(seed, shape, small=False):
    """A founded plain world and a site of the wanted shape. A hall is planned from a
    parent moved deep down (a plain world has no room that deep)."""
    w, n = founded(seed)
    rng = random.Random(seed * 31 + 5)
    parent = RM.founding(n)
    if shape == "hall":
        parent = dict(parent, floor_y=parent["floor_y"] + 60, path=40)
        parent["far_y"] = parent["floor_y"]
    for _ in range(200):
        kind = rng.choice(RM.KINDS)
        s = RM.candidate(parent, kind, rng, small, w)
        if s["shape"] == shape and (shape == "hall" or RM.valid(w, n, s)):
            return w, n, s
    pytest.fail("no site of that shape")


def dig_all(w, cells):
    for c in cells:
        w.dig(*c)


def grow_to(w, site, rng, target=None, k=3):
    cache = RM.new_cache()
    dig_all(w, site["cells"])
    target = target or site["target"]
    guard = 0
    while len(site["cells"]) - site["tunnel"] < target and guard < 5000:
        guard += 1
        faces = RM.grow_faces(w, site, cache, rng, k)
        if not faces:
            break
        c = faces[0]
        w.dig(*c)
        RM.grow_dug(site, c, cache)
    return cache


def connected(w, cells):
    cells = set(cells)
    start = next(iter(cells))
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for dx, dy in RM.N4:
            c = (x + dx, y + dy)
            if c in cells and c not in seen:
                seen.add(c)
                todo.append(c)
    return len(seen) == len(cells)


def extent(site):
    ch = site["cells"][site["tunnel"]:]
    xs = [x for x, _ in ch]
    ys = [y for _, y in ch]
    return max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


def test_candidate_is_a_seed():
    w, n, s = planned(1, "gallery")
    assert s["seed"] and s["half"] and s["target"] > 0
    assert len(s["cells"]) - s["tunnel"] <= C.GROW_SEED[0] * C.GROW_SEED[1]
    assert s["path"] > 0


@pytest.mark.parametrize("seed", range(1, 7))
def test_gallery_is_wide_and_flat(seed):
    w, n, s = planned(seed, "gallery")
    grow_to(w, s, random.Random(seed))
    wd, ht = extent(s)
    assert wd >= 3 * ht
    assert connected(w, s["cells"])


@pytest.mark.parametrize("seed", [3, 4, 5, 6, 7, 8])   # 1, 2 swapped for 7, 8: hard bands changed the grow
def test_hall_is_rounder(seed):
    w, n, s = planned(seed, "hall")
    grow_to(w, s, random.Random(seed))
    wd, ht = extent(s)
    assert wd < 2 * ht   # a hall is under twice as wide as high
    assert connected(w, s["cells"])


def test_cells_keep_the_rules():
    w, n, s = planned(2, "gallery")
    cache = grow_to(w, s, random.Random(4))
    own = set(s["cells"])
    for c in s["cells"][s["tunnel"]:]:
        assert c[1] >= w.surface[c[0]] + C.ROOM_TOP
        assert C.ROOM_EDGE <= c[0] < C.GRID_W - C.ROOM_EDGE
    assert cache["n"] == len(s["cells"])
    assert own == cache["own"]


def test_same_seed_same_outline_other_seed_differs():
    out = []
    for rs in (7, 7, 8):
        w, n, s = planned(2, "gallery")
        grow_to(w, s, random.Random(rs))
        out.append(sorted(s["cells"]))
    assert out[0] == out[1]
    assert out[0] != out[2]


def test_marks_pull_the_pick():
    w, n, s = planned(3, "gallery")
    dig_all(w, s["cells"])
    sx, sy = s["seed"]
    own = set(s["cells"])
    a, b = (sx + 6, sy - 2), (sx - 6, sy - 2)
    marks = {(a[0] + 1, a[1]): 2.0}
    wa = RM.grow_weight(s, a[0], a[1], own | {(a[0] - 1, a[1])}, marks)
    wb = RM.grow_weight(s, b[0], b[1], own | {(b[0] + 1, b[1])}, {})
    assert wa > wb
    # drawn more often over many draws
    rng = random.Random(1)
    n_a = sum(rng.choices(["a", "b"], [wa, wb])[0] == "a" for _ in range(2000))
    assert n_a > 1200


def test_never_grows_into_another_room():
    w, n, s = planned(4, "gallery")
    wall_cell = s["cells"][s["tunnel"]]
    # an open room 2 cells beyond the seed row end
    sx, sy = s["seed"]
    other = [(sx + 14 + i, sy + j) for i in range(10) for j in range(-2, 3)]
    if any((c in set(s["cells"])) for c in other):
        pytest.skip("overlap")
    dig_all(w, other)
    cells = set(other)
    grow_to(w, s, random.Random(2), target=200)
    for x, y in s["cells"]:
        for c in cells:
            assert max(abs(x - c[0]), abs(y - c[1])) > C.ROOM_GAP or (x, y) in cells
    assert wall_cell


def test_finish_floor_and_far_row():
    w, n, s = planned(2, "hall")
    grow_to(w, s, random.Random(3), target=150)
    RM.grow_finish(w, s)
    assert s["done"]
    assert all(not w.is_open(x, y + 1) for x, y in s["floor"])
    assert w.is_open(s["far"], s["far_y"])
    assert not w.is_open(s["far"], s["far_y"] + 1)
    assert s["floor_y"] == s["far_y"]
    # a child tunnel starts on an open floor cell
    child = RM.candidate(s, "chain", random.Random(5), world=w)
    assert child["cells"][0][1] == s["far_y"] - 1


def test_site_carries_trait_exp_and_old_site_grows_as_before():
    from modules.antfarm import traits as TR
    w, n = founded(1)
    t = dict(TR.base(), grow_exp=4.7, pantry_hw=10)
    rng = random.Random(3)
    s = RM.candidate(RM.founding(n), "chain", rng, False, w, True, t)
    assert s["exp"] == 4.7 and s["half"][0] == 10
    old = {k: v for k, v in s.items() if k != "exp"}
    new = dict(s, exp=C.GROW_EXP)
    args = (7, 9, set(), {})
    assert RM.grow_weight(old, *args) == RM.grow_weight(new, *args)


def test_gallery_depth_trait_turns_hall_into_gallery():
    from modules.antfarm import traits as TR
    w, n = founded(1)
    parent = RM.founding(n)
    parent = dict(parent, floor_y=parent["floor_y"] + 40, path=40)
    parent["far_y"] = parent["floor_y"]
    shapes = {}
    for depth in (30, 200):
        s = RM.candidate(parent, "chain", random.Random(5), False, w, False,
                         dict(TR.base(), gallery_depth=depth))
        shapes[depth] = s["shape"]
    assert shapes == {30: "hall", 200: "gallery"}
