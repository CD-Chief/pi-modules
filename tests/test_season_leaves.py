"""Fallen and falling autumn leaves (phase 14 block 3)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm import plants as PL  # noqa: E402
from modules.antfarm import wind as WD  # noqa: E402

from test_season_look import NAMES, colours, make, view_of  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    yield pygame.display.set_mode((800, 480))
    pygame.quit()


def leaf_colours(r):
    return {r._tone(c) for c in P.FALLEN}


def shown_leaf(r):
    for f in r.fallen:
        bx = 2 * f["x"]
        if r.flora_span[0] < bx < r.flora_span[1] - 8 and PL.fallen_shown(r.world, f):
            return f, bx, 2 * int(r.world.surface[f["x"]]) - r.flora_y0
    raise AssertionError("no leaf in view")


def test_fallen_is_per_seed_and_changes_no_other_list():
    before = PL.make(42), PL.shrubs(42), PL.flowers(42), PL.snow(42)
    assert PL.fallen(42) == PL.fallen(42) != PL.fallen(43)
    assert len(PL.fallen(42)) == round(C.GRID_W * C.FALLEN_PER_400 / 400)
    assert all(C.PLANT_EDGE + 4 <= f["x"] < C.GRID_W - C.PLANT_EDGE - 4 and 0 <= f["c"] < 4
               for f in PL.fallen(42))
    assert (PL.make(42), PL.shrubs(42), PL.flowers(42), PL.snow(42)) == before


@pytest.mark.parametrize("season", NAMES)
def test_lying_leaves_in_autumn_only(screen, season):
    r = make(season=season)
    assert bool(leaf_colours(r) & colours(r.flora)) == (season == "autumn")


def test_no_leaf_over_an_opened_column(screen):
    r = make(season="autumn")
    v = view_of(r)
    r.draw(screen, v)
    f, bx, y = shown_leaf(r)
    x = f["x"] + 1
    top = int(r.world.surface[x])
    assert tuple(r.flora.get_at((bx, y - 1)))[:3] in leaf_colours(r)
    builds = r.flora_builds
    r.world.open[top * C.GRID_W + x] = 1
    r.world.surface_rev += 1
    r.draw(screen, v)
    assert not PL.fallen_shown(r.world, f)
    assert r.flora_builds == builds + 1


def autumn(screen, wind=0.0, shrubs=True):
    clock = [0.0]
    r = make(season="autumn", wind=wind, clk=lambda: clock[0])
    if not shrubs:
        r.shrubs, r.shrub_box = [], []
        r._paint_flora()
    sh = r.shrubs[0] if shrubs else None
    v = view_of(r)
    if sh:
        x = max(0, min(2 * C.GRID_W - v[2], 2 * sh["x"] - v[2] // 2))
        v = (x, 2 * int(r.world.surface[sh["x"]]) - 330) + v[2:]
    r.draw(screen, v)
    return r, clock, v[:4]


def run(r, clock, view, seconds, wind=0.0):
    seen, most = [], 0
    for _ in range(int(seconds / 0.3)):
        clock[0] += 0.3
        r.drift.step(r.world, wind, view)
        for it in r.drift.items:
            if all(it is not s for s, _ in seen):
                seen.append((it, (it[0], it[1])))
        most = max(most, r.drift.air())
    return seen, most


def test_calm_autumn_leaf_falls_from_a_shrub_and_settles(screen):
    r, clock, view = autumn(screen)
    spots = set(r.drift.spots)
    seen, most = run(r, clock, view, 120)
    assert seen and all(start in spots for _, start in seen)
    assert most <= C.DRIFT_MAX
    st = r.drift.settled()
    assert st and all(it[3] in range(len(P.FALLEN)) for it in st)
    r.drift.draw(screen, view, r.light)
    assert r.drift.sprites.get(r.light, True)[2][3][0].get_at((3, 1))[:3] == tuple(
        int(v * WD._light_idx(r.light) / C.LIGHT_LEVELS) for v in P.FALLEN[3])


def test_wind_never_holds_more_than_the_cap(screen):
    r, clock, view = autumn(screen, wind=1.0)
    _, most = run(r, clock, view, 200, wind=1.0)
    assert 0 < most <= C.DRIFT_MAX


def test_no_shrub_and_calm_means_no_leaves(screen):
    r, clock, view = autumn(screen, shrubs=False)
    assert run(r, clock, view, 120) == ([], 0)


def test_winter_clears_the_drift_and_spawns_nothing(screen):
    r, clock, view = autumn(screen)
    run(r, clock, view, 60)
    assert r.drift.items
    r.fixed_season = "winter"
    r.draw(screen, view + (1,))
    assert r.drift.items == []
    assert run(r, clock, view, 60, wind=1.0) == ([], 0)


def test_summer_drift_is_unchanged(screen):
    r = make(season="summer")
    view = view_of(r)[:4]
    out = []
    for season in (None, "summer"):
        clock = [0.0]
        d = WD.Drift(7, lambda: clock[0])
        if season:
            d.set_season(season)
        for _ in range(400):
            clock[0] += 0.3
            d.step(r.world, 1.0, view)
        out.append(d.items)
    assert out[0] == out[1] and out[0]
