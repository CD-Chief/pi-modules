"""How old hollows are drawn (phase 18 block 1, look A)."""
from datetime import datetime, timezone

import pytest

pygame = pytest.importorskip("pygame")

from modules.antfarm import config as C        # noqa: E402
from modules.antfarm import edges as E         # noqa: E402
from modules.antfarm import hollows as HO      # noqa: E402
from modules.antfarm import palette            # noqa: E402
from modules.antfarm import world as W         # noqa: E402
from modules.antfarm.render import Renderer    # noqa: E402
from modules.antfarm.sky import Sky            # noqa: E402
from runner.sun import SkyClock                # noqa: E402

from test_flood import G, scene                # noqa: E402

X0, Y0, WIDE, HIGH = 260, G + 50, 24, 8
VIEW = (2 * X0 - 60, 2 * Y0 - 60, 200, 140, 1)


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


def add(col, seeds=()):
    cells = [(x, y) for y in range(Y0, Y0 + HIGH) for x in range(X0, X0 + WIDE)]
    for c in cells:
        col.world.set_cell(*c, W.HOLLOW)
    col.world.hollows.append(HO.record("burrow", [], cells, seeds))
    col.version += 1
    return cells


def frame(r, screen):
    r.draw(screen, VIEW)
    return screen.copy()


def at(shot, x, y):
    return tuple(shot.get_at((2 * x - VIEW[0], 2 * y - VIEW[1])))[:3]


def scaled(r, key):
    return tuple(int(round(v * r.light)) for v in palette.WORLD[key][:3])


def test_sealed_then_open(screen):
    r, col = make()
    plain = frame(r, screen)
    built = r.edge_tiles
    add(col, [(X0 + 4, Y0 + HIGH - 1)])
    sealed = frame(r, screen)
    assert 0 < r.edge_tiles - built <= 6          # only the tiles around it
    mid = (X0 + 12, Y0 + 3)
    assert at(sealed, *mid) == scaled(r, "hollow")
    assert at(sealed, X0 + 12, Y0) == scaled(r, "hollow_edge")
    near = (2 * X0 - 4, 2 * Y0 - 4, 2 * (X0 + WIDE) + 4, 2 * (Y0 + HIGH) + 4)
    diff = [(x, y) for x in range(VIEW[2]) for y in range(VIEW[3])
            if plain.get_at((x, y)) != sealed.get_at((x, y))]
    assert diff and all(near[0] <= x + VIEW[0] < near[2] and near[1] <= y + VIEW[1] < near[3]
                        for x, y in diff)
    seed_box = [(2 * (X0 + 4) + dx, 2 * (Y0 + HIGH - 1) + dy)
                for dx in range(-3, 5) for dy in range(-3, 2)]
    flat = {scaled(r, "hollow"), scaled(r, "hollow_edge")}

    def drawn(shot):
        return {tuple(shot.get_at((x - VIEW[0], y - VIEW[1])))[:3] for x, y in seed_box}

    assert drawn(sealed) - flat
    col.world.dig(X0 - 1, Y0 + 3)
    col.version += 1
    opened = frame(r, screen)
    assert at(opened, *mid) == scaled(r, "tunnel")
    assert at(opened, X0 + 12, Y0) == scaled(r, "tunnel_edge")
    assert drawn(opened) - {scaled(r, "tunnel"), scaled(r, "tunnel_edge")}


def test_a_world_without_hollows_has_no_hollow_line():
    col = scene(workers=0)
    mat2, _ = E.build(col.world.cells, col.world.shade)
    assert not ((mat2 == W.HOLLOW) | (mat2 == E.HLINE)).any()
    assert C.HOLLOWS_ON is False
