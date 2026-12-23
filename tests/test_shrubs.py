import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import plants  # noqa: E402

SEEDS = (1, 2, 3, 42)


def test_plants_make_unchanged_by_shrubs():
    ps = plants.make(42)
    assert (len(ps), ps[0]["x"], ps[-1]["x"]) == (108, 32, 1056)


def test_same_seed_same_list_other_seed_differs():
    assert plants.shrubs(42) == plants.shrubs(42)
    assert plants.shrubs(42) != plants.shrubs(43)


@pytest.mark.parametrize("seed", SEEDS)
def test_count_gap_sides_forms(seed):
    ss = plants.shrubs(seed)
    assert len(ss) == max(1, round(C.GRID_W * C.SHRUBS_PER_400 / 400)) == 4
    assert {s["form"] for s in ss} == {"bush", "sapling", "twigs"}
    xs = sorted(s["x"] for s in ss)
    for a, b in zip(xs, xs[1:]):
        assert b - a >= C.SHRUB_GAP
    assert xs[0] >= C.PLANT_EDGE + 40 and xs[-1] < C.GRID_W - C.PLANT_EDGE - 40


@pytest.mark.parametrize("seed", SEEDS)
def test_sizes_and_points_inside(seed):
    rng = {"bush": C.SHRUB_BUSH_H, "sapling": C.SHRUB_SAPLING_H, "twigs": C.SHRUB_TWIGS_H}
    for s in plants.shrubs(seed):
        lo, hi = rng[s["form"]]
        assert lo <= s["h"] <= hi
        for dx, dy, r, shade in s["leaves"]:
            assert abs(dx) + r <= s["reach"] and -dy + r <= s["h"] and 0 <= shade <= 2
        for st in s["stems"]:
            for dx, dy in st["pts"]:
                assert abs(dx) <= s["reach"] and -s["h"] <= dy <= 0
        assert C.SHRUB_ROOTS[0] <= sum(1 for ln in s["root_lines"] if ln["pts"][0] == (0, 0)) \
            <= C.SHRUB_ROOTS[1]
        x0, y0, x1, y1 = s["root_box"]
        for ln in s["root_lines"]:
            assert len(ln["w"]) == len(ln["pts"]) - 1
            for dx, dy in ln["pts"]:
                assert x0 <= dx <= x1 and 0 <= dy <= y1
        assert C.SHRUB_ROOT_DEPTH[0] <= y1 - 2 <= C.SHRUB_ROOT_DEPTH[1]


# --- the renderer ---------------------------------------------------------------------

import numpy as np  # noqa: E402
import pygame  # noqa: E402

from modules.antfarm import palette  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def make(world, hour=12):
    from datetime import datetime, timezone
    clock = SkyClock(at=datetime(2026, 12, 7, hour, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    sky.set_weather(0)
    return Renderer(world, palette.WORLD, sky, None)


def rgb(c):
    return tuple(c)[:3]


def view_at(r, sh):
    from modules.antfarm.camera import view_size
    w, h = view_size(1)
    by = 2 * int(r.world.surface[sh["x"]]) + 1
    return (max(0, min(2400 - w, 2 * sh["x"] + 1 - w // 2)), max(0, by - h // 2), w, h, 1)


def test_shrubs_painted_into_the_flora_layer(screen):
    w = W.World(42)
    r = make(w)
    assert r.shrubs_shown == 4
    leaves = {rgb(r._tone(c)) for c in palette.WORLD["shrub_leaf"]}
    blades = {rgb(r._tone(c)) for c in palette.WORLD["blade"]}
    blades |= {rgb(r._tone(palette.WORLD[k])) for k in ("clover", "clover_hi", "stalk")}
    key = rgb(r.flora.get_colorkey())
    found = False
    for sh in r.shrubs:
        bx, by = 2 * sh["x"] + 1, 2 * int(w.surface[sh["x"]]) + 1 - r.flora_y0
        assert by - sh["h"] >= 0                      # the band reaches the shrub's top
        for dx, dy, rad, _ in sh["leaves"]:
            if rgb(r.flora.get_at((bx + dx, by + dy))) in leaves:
                found = True
                break
    assert found
    arr = pygame.surfarray.array3d(r.flora)
    assert (arr != np.array(key)).any()
    # shrubs stand in front of the grass (owner, 2026-12-23): every leaf pixel of a
    # shrubs-only paint keeps its colour with the grass painted too
    plants = r.plants
    r.plants = []
    r._paint_flora()
    bare = pygame.surfarray.array3d(r.flora).copy()
    r.plants = plants
    r._paint_flora()
    full = pygame.surfarray.array3d(r.flora)
    leafarr = np.zeros(bare.shape[:2], bool)
    for c in leaves:
        leafarr |= (bare == np.array(c)).all(axis=2)
    assert leafarr.any()
    assert (full[leafarr] == bare[leafarr]).all()
    # and the grass is still there next to them
    assert (full != bare).any()


def root_pixel(r, sh, i):
    spr, (fx, fy) = r.root_spr[i]
    key = rgb(spr.get_colorkey())
    for yy in range(8, spr.get_height()):
        for xx in range(spr.get_width()):
            if rgb(spr.get_at((xx, yy))) != key:
                return fx + xx, fy + yy
    raise AssertionError("no root pixel")


def test_roots_show_in_soil_and_a_dug_cell_shows_the_tunnel(screen):
    w = W.World(42)
    r = make(w)
    i = 0
    sh = r.shrubs[i]
    roots = {rgb(r._tone(c)) for c in palette.WORLD["root"]}
    v = view_at(r, sh)
    r.draw(screen, v)
    x, y = root_pixel(r, sh, i)
    assert rgb(screen.get_at((x - v[0], y - v[1]))) in roots
    builds = r.root_builds
    assert w.dig(x // 2, y // 2) is not None
    r.draw(screen, v)
    assert rgb(screen.get_at((x - v[0], y - v[1]))) not in roots
    assert r.root_builds == builds + 1


def test_dirty_cell_away_from_roots_and_tone_change(screen):
    w = W.World(42)
    r = make(w)
    sh = r.shrubs[0]
    v = view_at(r, sh)
    r.draw(screen, v)
    builds = r.root_builds
    x = sh["x"] + 150
    y = int(w.surface[x]) + 12
    assert w.dig(x, y) is not None
    r.draw(screen, v)
    assert r.root_builds == builds
    assert r.set_tone(0.5, 0.0)
    assert r._roots_update()
    assert r.root_builds == builds + 4
    assert r.root_ms > 0
