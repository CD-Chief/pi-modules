"""How the earthworm is drawn (phase 18 block 2, look A)."""
from datetime import datetime, timezone

import pytest

pygame = pytest.importorskip("pygame")

from modules.antfarm import earthworm as EW    # noqa: E402
from modules.antfarm import palette            # noqa: E402
from modules.antfarm import world as W         # noqa: E402
from modules.antfarm.render import Renderer    # noqa: E402
from modules.antfarm.sky import Sky            # noqa: E402
from runner.sun import SkyClock                # noqa: E402

from test_flood import G, scene                # noqa: E402

Y = G + 60
VIEW = (2 * 280 - 100, 2 * Y - 70, 200, 140, 1)


@pytest.fixture
def screen():
    pygame.display.init()
    yield pygame.display.set_mode(VIEW[2:4])
    pygame.display.quit()


def make():
    col = scene(workers=0)
    clock = SkyClock(at=datetime(2026, 6, 21, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    return Renderer(col.world, palette.WORLD, sky, col, mono=lambda: 0.0), col


def add(col, sealed=True):
    """A level tunnel 3 high and a worm in it, head at column 290."""
    w = col.world
    cells = [(x, y) for x in range(250, 311) for y in range(Y - 1, Y + 2)]
    for c in cells:
        w.set_cell(*c, W.HOLLOW if sealed else W.TUNNEL)
    hole = dict(EW.new_tunnel(), cells=cells, at=[0] * len(cells), open=not sealed)
    w.hollows.append(hole)
    route = EW.Route([(250.0 + k, float(Y)) for k in range(61)], [], False)
    col.worm = EW.Worm(route, hole)
    col.worm.s = 40.0
    col.version += 1
    return col.worm


def frame(r, screen):
    r.draw(screen, VIEW)
    return screen.copy()


def diff(a, b):
    return sum(1 for x in range(VIEW[2]) for y in range(VIEW[3])
               if a.get_at((x, y)) != b.get_at((x, y)))


@pytest.mark.parametrize("sealed", (True, False))
def test_it_is_drawn_in_its_tunnel(screen, sealed):
    r, col = make()
    s = add(col, sealed)
    col.worm = None
    plain = frame(r, screen)
    col.worm = s
    worm = frame(r, screen)
    assert diff(plain, worm) > 100
    col.worm = None
    assert diff(plain, frame(r, screen)) == 0


def test_nothing_made_out_of_view_or_when_still(screen):
    r, col = make()
    s = add(col)
    frame(r, screen)
    n = r.worm_builds
    assert r.draw(screen, VIEW) is False and r.worm_builds == n
    s.s += 1.0
    frame(r, screen)
    assert r.worm_builds == n + 1
    r.draw(screen, (0, VIEW[1], 200, 140, 1))
    assert r.worm_blit is None and r.worm_builds == n + 1
