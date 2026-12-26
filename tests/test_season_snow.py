"""Snow, frost, flakes and what lies on the ground in winter (phase 14 block 3)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm import plants as PL  # noqa: E402

from test_season_look import NAMES, Weather, colours, make, make_sky, view_of  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    yield pygame.display.set_mode((800, 480))
    pygame.quit()


def snow_colours(r):
    return {r._tone(P.SNOW[n]) for n in ("body", "shade", "top")}


def column(r, lo=8):
    """A column inside the painted span with no plant near, and its surface row."""
    for x in range(r.flora_span[0] // 2 + lo, r.flora_span[1] // 2):
        if not r.plant_cols[x - 40:x + 40].any():
            return x, int(r.world.surface[x])
    return r.flora_span[0] // 2 + lo, int(r.world.surface[r.flora_span[0] // 2 + lo])


def at(surf, x, y):
    return tuple(surf.get_at((x, y)))[:3]


def top_snow_y(r, surf, x, ox=0):
    """The highest snow pixel of the snow block of column x (walking up from the surface)."""
    y = 2 * int(r.world.surface[x]) - r.flora_y0
    while y > 0 and at(surf, 2 * x - ox, y - 1) in snow_colours(r):
        y -= 1
    return y


def test_same_seed_same_depths_and_plants_unchanged():
    before = PL.make(42), PL.shrubs(42), PL.flowers(42)
    assert PL.snow(42) == PL.snow(42) != PL.snow(43)
    assert len(PL.snow(42)) == C.GRID_W
    assert all(C.SNOW_PX[0] <= d <= C.SNOW_PX[1] for d in PL.snow(42))
    assert (PL.make(42), PL.shrubs(42), PL.flowers(42)) == before


def test_snow_in_winter_only(screen):
    for season in NAMES:
        r = make(season=season)
        x, sf = column(r)
        got = at(r.flora, 2 * x, 2 * sf - r.flora_y0 - r.snow[x])
        assert (got == r._tone(P.SNOW["top"])) == (season == "winter")
        if season != "winter":
            assert not snow_colours(r) & colours(r.flora)


def test_snow_depth_of_a_column(screen):
    r = make(season="winter")
    x, sf = column(r)
    assert top_snow_y(r, r.flora, x) == 2 * sf - r.snow[x] - r.flora_y0


def test_plant_tops_are_frost(screen):
    r = make(season="winter")
    frost = r._tone(P.SNOW["frost"])
    assert frost in colours(r.flora)
    w, h = r.flora.get_size()
    for bx in range(r.flora_span[0], r.flora_span[1]):
        col = [at(r.flora, bx, y) for y in range(h)]
        first = next((c for c in col if c != C.COLORKEY), None)
        if first is not None and first not in snow_colours(r):
            assert first == frost
            return
    raise AssertionError("no plant in view")


def test_sway_frames_hold_the_snow(screen):
    r = make(season="winter", wind=1.0)
    x, _ = column(r)
    r.sway_ws = 1.0
    fr = r._paint_flora(0)
    ox = r.flora_span[0]
    for y in range(r.flora.get_height()):
        if at(r.flora, 2 * x, y) in snow_colours(r):
            assert at(fr, 2 * x - ox, y) == at(r.flora, 2 * x, y)


def test_changed_surface_repaints_once(screen):
    r = make(season="winter")
    v = view_of(r)
    r.draw(screen, v)
    x, sf = column(r)
    builds = r.flora_builds
    r.world.surface[x] = sf - 1
    r.world.surface_rev += 1
    r.draw(screen, v)
    r.draw(screen, v)
    assert r.flora_builds == builds + 1
    assert top_snow_y(r, r.flora, x) == 2 * (sf - 1) - r.snow[x] - r.flora_y0


def test_rain_wet_does_not_grey_the_snow(screen):
    sky = make_sky()
    sky.weather = Weather()
    sky.weather.wet = 1.0
    wet = make(season="winter", sky=sky)
    assert wet.wet == 0.0
    x, sf = column(wet)
    assert at(wet.flora, 2 * x, 2 * sf - wet.flora_y0 - wet.snow[x]) == wet._tone(P.SNOW["top"])
    assert make(season="winter").light == wet.light


def test_night_snow_is_darker(screen):
    out = []
    for hour in (12, 0):
        sky = make_sky(hour)
        sky.weather = Weather()
        r = make(season="winter", sky=sky)
        x, sf = column(r)
        out.append(sum(at(r.flora, 2 * x, 2 * sf - r.flora_y0 - r.snow[x])))
    assert out[1] < out[0]
