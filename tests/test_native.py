"""The C path search gives the same fields as the Python one."""
import os
import random
import shutil

import pytest

from modules.antfarm import config as C
from modules.antfarm import native, nav
from modules.antfarm import world as W

needs_gcc = pytest.mark.skipif(shutil.which("gcc") is None, reason="no gcc")


def dug(seed):
    """A world with a random warren, and some of its cells."""
    w = W.World(seed)
    rng = random.Random(seed)
    x = rng.randrange(100, C.GRID_W - 100)
    y = w.surface[x]
    cells = []
    for _ in range(2500):
        w.dig(x, y)
        cells.append((x, y))
        x = min(max(x + rng.choice((-1, 0, 1)), 1), C.GRID_W - 2)
        y = min(max(y + rng.choice((-1, 0, 1, 1)), w.surface[x]), C.GRID_H - 1)
    return w, cells


@needs_gcc
def test_the_c_search_is_in_use(monkeypatch):
    monkeypatch.delenv("ANTFARM_NATIVE", raising=False)
    assert native.load() is not None


@needs_gcc
@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_same_fields(seed, monkeypatch):
    monkeypatch.delenv("ANTFARM_NATIVE", raising=False)
    fn = native.load()
    w, cells = dug(seed)
    rng = random.Random(seed)
    edge = [(0, w.surface[0] - 1, 0), (C.GRID_W - 1, w.surface[-1] - 1, 3)]
    cases = [[], edge, [(-1, 5, 0), (5, C.GRID_H, 0)], [(*cells[0], 0)]]
    for _ in range(4):
        cases.append([(*rng.choice(cells), rng.randrange(30)) for _ in range(6)])
    for src in cases:
        for limit in (0, 7, C.NAV_MAX_DIST):
            want = nav.py_bfs(w, src, limit)
            got = nav.c_bfs(fn, w, src, limit)
            assert got.typecode == want.typecode and got == want
    assert max(want) > 7


def test_switched_off(monkeypatch):
    monkeypatch.setenv("ANTFARM_NATIVE", "0")
    assert native.load() is None


def test_no_gcc_falls_back(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTFARM_NATIVE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("PATH", str(tmp_path))
    assert native.load() is None
    assert os.listdir(native.cache_dir()) == []      # nothing half built is left
    monkeypatch.setattr(nav, "_native", None)
    w, cells = dug(5)
    src = [(*cells[0], 0)]
    assert nav.bfs(w, src) == nav.py_bfs(w, src)


@needs_gcc
@pytest.mark.parametrize("damage", [
    lambda b: b"", lambda b: b[:len(b) // 4], lambda b: b[:len(b) // 2], lambda b: b[:-1],
    lambda b: b[:len(b) // 2] + bytes(len(b) - len(b) // 2)])
def test_a_broken_file_is_built_again(damage, monkeypatch, tmp_path):
    monkeypatch.delenv("ANTFARM_NATIVE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    path = native.lib_path()
    os.makedirs(native.cache_dir())
    native._build(path)
    with open(path, "rb") as f:
        good = f.read()
    with open(path, "wb") as f:
        f.write(damage(good))
    assert not native._whole(path)
    assert native.load() is not None
    assert native._whole(path)
