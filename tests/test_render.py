import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402


@pytest.fixture(autouse=True)
def legacy_size(monkeypatch):
    """These tests were written for the 400x240 world whose frame is the screen: they read
    pixels at frame coordinates. Run them at that size; the view tests of the real size are
    in test_render_view.py."""
    from modules.antfarm import blend, camera
    for name, value in (("GRID_W", 400), ("GRID_H", 240), ("GROUND_W", 400),
                        ("GROUND_H", 240), ("SKY_TOP", 0), ("SKY_H", 72),
                        ("CLAY_ROW", 0.82 * 240), ("STONE_COUNT", 70), ("STAR_COUNT", 40),
                        ("MAX_CLOUDS", 12), ("CLOUD_Y", (3, 29)), ("QUEEN_FLY_Y", (8, 24))):
        monkeypatch.setattr(C, name, value)
    monkeypatch.setattr(camera, "FRAME_W", 800)
    monkeypatch.setattr(camera, "FRAME_H", 480)
    monkeypatch.setattr(blend, "PX_H", 480)
    monkeypatch.setattr(blend, "PX_W", 800)


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def make(world, hour=12, colony=None):
    from datetime import datetime, timezone
    clock = SkyClock(at=datetime(2026, 12, 7, hour, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    sky.set_weather(0)
    return Renderer(world, palette.WORLD, sky, colony)


def px(screen, gx, gy):
    return tuple(screen.get_at((gx * C.SCALE, gy * C.SCALE)))[:3]


def test_size_and_blocks(screen):
    w = W.World(1)
    r = make(w)
    r.plants = []                  # blades are not flat: this test is about the ground
    r.shrubs = []
    r.clusters = []
    r._paint_flora()
    r.draw(screen)
    assert screen.get_size() == (800, 480)
    assert r.base.get_size() == (800, 480)
    arr = pygame.surfarray.array3d(screen).transpose(1, 0, 2)
    blocks = arr.reshape(C.GRID_H, 2, C.GRID_W, 2, 3)
    same = (blocks == blocks[:, :1, :, :1, :]).all(axis=(1, 3, 4))
    openm = np.pad((w.cells == W.AIR) | (w.cells == W.TUNNEL), 1, mode="edge")
    n = sum(openm[1 + dy:1 + dy + C.GRID_H, 1 + dx:1 + dx + C.GRID_W].astype(int)
            for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    flat = n == 9          # open space stays flat; solid ground is textured per pixel
    assert same[flat].all()
    assert not same[~flat].all()            # rounding is really on


def dig_square(w, x, y, n=4):
    for yy in range(y, y + n):
        for xx in range(x, x + n):
            w.dig(xx, yy)


def deep_dirt(w):
    ys, xs = np.where(w.cells == W.DIRT)
    i = int(np.argmax(ys < C.GRID_H - 60))
    return int(xs[i]) + 20, int(ys[i]) + 30


def test_air_is_sky(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    assert px(screen, 0, 0) == palette.SKY["day"][0]


def test_dug_cell_is_tunnel(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    x, y = deep_dirt(w)
    dig_square(w, x, y)
    r.draw(screen)
    assert px(screen, x + 2, y + 2) == palette.WORLD["tunnel"]
    assert not w.dirty


def test_single_dug_cell_shows(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    x, y = deep_dirt(w)
    w.dig(x, y)
    r.draw(screen)
    cols = {tuple(screen.get_at((2 * x + i, 2 * y + j)))[:3] for i in (0, 1) for j in (0, 1)}
    assert cols & {palette.WORLD["tunnel"], palette.WORLD["tunnel_edge"]}


def test_dig_touches_only_its_tiles(screen):
    from modules.antfarm import edges as E
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    builds, tiles = r.edge_builds, r.edge_tiles
    x, y = deep_dirt(w)
    w.dig(x, y)
    n = len(E.tiles_for({(x, y)}))
    r.draw(screen)
    assert r.edge_builds == builds and r.edge_tiles == tiles + n
    assert r.edge_ms > 0


def line_px(r):
    from modules.antfarm import edges as E
    ys, xs = np.nonzero(r.mat2 == E.LINE)
    return int(xs[0]), int(ys[0])


def test_wall_line_colour_and_light(screen):
    w = W.World(1)
    r = make(w)
    x, y = deep_dirt(w)
    dig_square(w, x, y, 6)
    r.draw(screen)
    lx, ly = line_px(r)
    assert tuple(r.base.get_at((lx, ly)))[:3] == palette.WORLD["tunnel_edge"]
    builds = r.edge_builds
    assert r.set_tone(0.5)
    assert r.edge_builds == builds
    dark = tuple(r.base.get_at((lx, ly)))[:3]
    assert all(d < c for d, c in zip(dark, palette.WORLD["tunnel_edge"]))


def test_unchanged_frame_returns_false(screen):
    r = make(W.World(1))
    assert r.draw(screen) is True
    snap = pygame.image.tostring(screen, "RGB")
    assert r.draw(screen) is False
    assert pygame.image.tostring(screen, "RGB") == snap


def test_dig_makes_next_draw_true(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    ys, xs = np.where(w.cells == W.DIRT)
    w.dig(int(xs[0]), int(ys[0]))
    assert r.draw(screen) is True


def test_night_ground_darker(screen):
    w = W.World(1)
    ys, xs = np.where(w.cells == W.CLAY)
    x, y = int(xs[0]), int(ys[0])
    day = make(w, 12)
    day.draw(screen)
    d = px(screen, x, y)
    n = make(W.World(1), 0)
    n.draw(screen)
    night = px(screen, x, y)
    k = round((1 - C.NIGHT_GROUND_DIM) * C.LIGHT_LEVELS) / C.LIGHT_LEVELS
    for a, b in zip(d, night):
        assert abs(b - a * k) <= 1.5


def test_colony_ants(screen):
    import random
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1))
    q = col.queen
    for _ in range(2000):
        col.update(0.1)
        if q.phase == "landed":
            break
    assert q.phase == "landed"
    r = make(w, colony=col)
    assert r.draw(screen)
    sp = palette.SPECIES[palette.ACTIVE_SPECIES]["queen"]
    found = False
    for dx in range(-8, 9):
        for dy in range(-8, 3):
            c = px(screen, q.lx + dx, q.ly + dy)
            if c in (sp["body"], sp["dark"]):
                found = True
    assert found
    assert not r.draw(screen)
    builds = r.scene_builds
    v = col.version
    for _ in range(100):
        col.update(0.1)
    assert col.version != v
    assert r.draw(screen)
    assert r.scene_builds == builds


def test_spoil_shade_colour(screen):
    w = W.World(1)
    w.set_cell(50, 10, W.SPOIL, 1)
    r = make(w)
    r.draw(screen)
    # a lone spoil cell is all rim: each pixel touches open space (BLEND_RIM)
    want = tuple(int(v * C.BLEND_RIM + 0.5) for v in palette.WORLD["spoil"][1])
    assert px(screen, 50, 10) == want


def test_queen_pellet_drawn(screen):
    import random
    from modules.antfarm.colony import Colony
    from modules.antfarm.sprites import pellet_pos, place_fine
    w = W.World(1)
    col = Colony(w, random.Random(1))
    q = col.queen
    q.winged = False
    q.x, q.y, q.dir, q.frame = 200, w.surface[200] - 1, 0, 0
    q.normal = (0, -1)
    q.carrying = 0
    r = make(w, colony=col)
    r.draw(screen)
    s = r.bank.sprite_for(q)
    pos = place_fine(s.get_width(), s.get_height(), q.x, q.y, q.normal)
    px_, py_ = pellet_pos(s.get_width(), s.get_height(), pos[0], pos[1], q.dir)
    for dx in range(3):
        for dy in range(3):
            assert tuple(screen.get_at((px_ + dx, py_ + dy)))[:3] == palette.WORLD["spoil"][0]


def ant_pixels(screen, x, y, normal, dir=0):
    """Screen pixels changed by drawing one worker at (x, y) in a dug room."""
    import random
    from modules.antfarm.ants import Ant
    from modules.antfarm.colony import Colony
    w = W.World(1)
    for yy in range(100, 110):
        for xx in range(100, 112):
            w.dig(xx, yy)
    col = Colony(w, random.Random(1))
    col.queen.x, col.queen.y = 10, 10          # out of the way, winged in the sky
    r = make(w, colony=col)
    r.draw(screen)
    before = pygame.surfarray.array3d(screen).copy()
    a = Ant("worker", x, y, dir, C.WORKER_SPEED, random.Random(2), w)
    assert a.normal == normal
    a.dir = dir
    col.workers.append(a)
    col.version += 1
    assert r.draw(screen)
    diff = np.any(pygame.surfarray.array3d(screen) != before, axis=2)
    xs, ys = np.nonzero(diff)
    return xs, ys


def test_floor_worker_feet_on_floor(screen):
    xs, ys = ant_pixels(screen, 105, 109, (0, -1))
    assert ys.max() == 2 * 109 + 1


def test_wall_worker_legs_touch_wall(screen):
    xs, ys = ant_pixels(screen, 111, 104, (-1, 0), dir=6)
    assert xs.max() == 2 * 111 + 1
    xs, ys = ant_pixels(screen, 100, 104, (1, 0), dir=6)
    assert xs.min() == 2 * 100


def test_back_wall_worker_centred(screen):
    xs, ys = ant_pixels(screen, 105, 104, (0, 0), dir=0)
    assert abs((xs.min() + xs.max()) / 2 - (2 * 105 + 1)) <= 1
    assert abs((ys.min() + ys.max()) / 2 - (2 * 104 + 1)) <= 1


def _sealed_with_brood():
    import random
    from modules.antfarm import brood as B
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1 ^ 0x5A17))
    while col.queen.phase != "sealed":
        col.update(0.5)
    col.brood = [B.new_egg(), {"stage": "pupa", "age": 0.0, "fed": 0.0, "pile": 0}]
    col.version += 1
    return w, col


def test_brood_under_queen(screen):
    w, col = _sealed_with_brood()
    r = make(w, colony=col)
    assert r.draw(screen)
    surfs = [s for s, _ in r.blit_list]
    brood = [r.bank.brood_sprite(b, r.light) for b in col.brood]
    qi = surfs.index(r.bank.sprite_for(col.queen))
    assert all(surfs.index(s) < qi for s in brood)
    br = palette.SPECIES[palette.ACTIVE_SPECIES]["brood"]
    (_, (left, top)) = r.blit_list[surfs.index(brood[1])]
    assert tuple(screen.get_at((left + 2, top + 1)))[:3] == br["cocoon"]
    assert not r.draw(screen)


def test_pellet_on_drawn_head(screen):
    import random
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1))
    q = col.queen
    q.winged = False
    q.x, q.y, q.frame = 200, w.surface[200] - 1, 0
    q.normal = (0, -1)
    q.hface = -1
    q.dir = 2                      # straight down: the sprite keeps facing west
    q.carrying = 0
    r = make(w, colony=col)
    r.draw(screen)
    s = r.bank.sprite_for(q)
    pos = [p for sp, p in r.blit_list if sp is s][0]
    pel = [p for sp, p in r.blit_list if sp is r.bank.pellet[0]][0]
    assert pel[0] + 1 < pos[0] + s.get_width() // 2
    assert not r.draw(screen)


def _forager(carrying):
    import random
    from modules.antfarm.ants import Ant
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1))
    a = Ant("worker", 120, w.surface[120] - 1, 0, 6.0, col.rng, w)
    a.role, a.normal, a.dir, a.frame, a.carrying = "forage", (0, -1), 0, 0, carrying
    col.workers.append(a)
    return w, col, a


def _pellet_box(r, a):
    from modules.antfarm.sprites import pellet_pos, place_fine
    s = r.bank.sprite_for(a)
    pos = place_fine(s.get_width(), s.get_height(), a.x, a.y, a.normal)
    return pellet_pos(s.get_width(), s.get_height(), pos[0], pos[1], r.bank.facing(a))


def test_forager_prey_bit_drawn(screen):
    w, col, a = _forager("prey")
    r = make(w, colony=col)
    r.draw(screen)
    want = r.bank.prey_sprite(r.light).get_at((0, 0))[:3]
    px_, py_ = _pellet_box(r, a)
    for dx in range(3):
        for dy in range(3):
            assert tuple(screen.get_at((px_ + dx, py_ + dy)))[:3] == tuple(want)


def test_forager_crop_draws_nothing(screen):
    w, col, a = _forager("crop")
    r = make(w, colony=col)
    r.draw(screen)
    px_, py_ = _pellet_box(r, a)
    got = [tuple(screen.get_at((px_ + dx, py_ + dy)))[:3] for dx in range(3) for dy in range(3)]
    a.carrying = None
    col.version += 1
    r.draw(screen)
    assert got == [tuple(screen.get_at((px_ + dx, py_ + dy)))[:3]
                   for dx in range(3) for dy in range(3)]


def _body_scene(screen):
    import random
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1))
    col.queen.x, col.queen.y = 10, 10
    x = 200
    it = col.add_refuse("body", x, w.surface[x] - 1, True, dir=0, small=False)
    r = make(w, colony=col)
    r.draw(screen)
    return w, col, r, it


def test_body_item_dries(screen):
    from modules.antfarm.sprites import place_fine
    w, col, r, it = _body_scene(screen)
    assert any(s is r.bank.body_fresh[(False, 0)] for s, _ in r.blit_list)
    col.refuse_step(C.DRY_D * C.LIFE_DAY_S)
    col.version += 1
    r.draw(screen)
    dry = r.bank.refuse_sprite(it, r.light)
    assert dry is not r.bank.body_fresh[(False, 0)]
    pos = place_fine(dry.get_width(), dry.get_height(), it["x"], it["y"], (0, -1))
    assert (dry, pos) in r.blit_list


def test_carried_body_ahead_of_head(screen):
    import random
    from modules.antfarm.ants import Ant
    from modules.antfarm.sprites import carry_pos, place_fine
    w, col, r, it = _body_scene(screen)
    col.items = []
    for d, face in ((0, 1), (4, -1)):
        a = Ant("worker", 150, w.surface[150] - 1, d, C.WORKER_SPEED, random.Random(2), w)
        a.dir, a.hface, a.carrying, a.role = d, face, "body", "clean"
        col.workers = [a]
        col.version += 1
        r.draw(screen)
        s = r.bank.sprite_for(a)
        pos = place_fine(s.get_width(), s.get_height(), a.x, a.y, a.normal)
        b = r.bank.body_fresh[(False, d)]
        bp = carry_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                       b.get_width(), b.get_height(), d)
        assert (b, bp) in r.blit_list
        if d == 0:
            assert bp[0] > pos[0] + s.get_width() // 2
        else:
            assert bp[0] + b.get_width() < pos[0] + s.get_width() // 2
        assert bp[1] + b.get_height() <= pos[1] + s.get_height() - 4


def test_wings_item_unchanged(screen):
    w, col, r, it = _body_scene(screen)
    col.items = [{"kind": "wings", "x": 100, "y": 50}]
    col.version += 1
    r.draw(screen)
    assert any(s is r.bank.wings_item for s, _ in r.blit_list)


def test_carried_pupa_ahead_of_head(screen):
    import random
    from modules.antfarm.ants import Ant
    from modules.antfarm.sprites import carry_pos, place_fine
    w, col, r, it = _body_scene(screen)
    col.items = []
    for d, face in ((0, 1), (4, -1)):
        a = Ant("worker", 150, w.surface[150] - 1, d, C.WORKER_SPEED, random.Random(2), w)
        a.dir, a.hface, a.carrying, a.role = d, face, "pupa", "nurse"
        a.held = {"stage": "pupa", "age": 0.0, "fed": 0.0, "pile": 0}
        col.workers = [a]
        col.version += 1
        r.draw(screen)
        s = r.bank.sprite_for(a)
        pos = place_fine(s.get_width(), s.get_height(), a.x, a.y, a.normal)
        b = r.bank.brood_sprite({"stage": "pupa"}, r.light)
        bp = carry_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                       b.get_width(), b.get_height(), d)
        assert (b, bp) in r.blit_list
        if d == 0:
            assert bp[0] > pos[0] + s.get_width() // 2
        else:
            assert bp[0] + b.get_width() < pos[0] + s.get_width() // 2


def test_queen_body_draws(screen):
    import random
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1))
    x = 200
    col.queen.x, col.queen.y = x, w.surface[x] - 1
    col.kill_queen("age")
    r = make(w, colony=col)
    r.draw(screen)
    it = [i for i in col.items if i.get("queen")][0]
    assert any(s is r.bank.queen_body_fresh[it["dir"]] for s, _ in r.blit_list)
    aph = r._aphid_sprites()
    assert len([b for b in r.blit_list if b[0] not in aph]) == len(col.items)   # the dead queen is not drawn as an ant
    col.refuse_step(C.DRY_D * C.LIFE_DAY_S)
    col.version += 1
    r.draw(screen)
    dry = r.bank.refuse[round(r.light * C.LIGHT_LEVELS)][("dry_queen", it["dir"])]
    assert any(s is dry for s, _ in r.blit_list)


def test_zoom1_same_as_no_view(screen):
    r1 = make(W.World(3))
    r1.draw(screen)
    a = pygame.image.tostring(screen, "RGB")
    screen.fill((0, 0, 0))
    r2 = make(W.World(3))
    r2.draw(screen, (0, 0, 800, 480, 1), None)
    assert pygame.image.tostring(screen, "RGB") == a


def test_zoom2_cell_is_4px(screen):
    r = make(W.World(3))
    r.draw(screen)
    ref = tuple(screen.get_at((0, 0)))
    r.draw(screen, (0, 0, 400, 240, 2))
    assert {tuple(screen.get_at((x, y))) for x in range(4) for y in range(4)} == {ref}
    cell = tuple(screen.get_at((200 * 2, 120 * 2)))
    r.draw(screen)
    assert cell == tuple(screen.get_at((200, 120)))


def test_card_not_zoomed_and_hides_badge(screen):
    from modules.antfarm.render import CARD_X, CARD_Y, build_badge
    summary = {"colony": 1, "queen_cause": "age", "queen_life_y": 1.0, "screen_days": 2.0,
               "born": 1, "peak": 1, "laid": 1, "rooms": 1, "finds": 1, "deaths_age": 1,
               "deaths_hunger": 0}
    r = make(W.World(3))
    r.set_end(summary, 100)
    badge = build_badge(2)
    r.draw(screen, (100, 100, 400, 240, 2), badge)
    want = tuple(r.card.get_at((2, 2)))[:3]
    got = tuple(screen.get_at((CARD_X + 2, CARD_Y + 2)))[:3]
    r.set_end(None, 0)
    r.draw(screen, (100, 100, 400, 240, 2), None)
    plain = tuple(screen.get_at((CARD_X + 2, CARD_Y + 2)))[:3]
    assert got != plain and all(abs(a - b) <= 40 for a, b in zip(got, want))


def test_badge_only_when_given(screen):
    from modules.antfarm.render import BADGE_IN, build_badge
    r = make(W.World(3))
    r.draw(screen, (0, 0, 400, 240, 2), None)
    bare = pygame.image.tostring(screen, "RGB")
    b = build_badge(2)
    r.draw(screen, (0, 0, 400, 240, 2), b)
    assert pygame.image.tostring(screen, "RGB") != bare
    r2 = make(W.World(3))
    r2.draw(screen, (0, 0, 400, 240, 2), None)
    at = (800 - BADGE_IN - b.get_width() // 2, BADGE_IN + b.get_height() // 2)
    plain = tuple(screen.get_at(at))
    r.draw(screen, (0, 0, 400, 240, 2), b)
    r.draw(screen, (0, 0, 400, 240, 2), None)
    r.draw(screen, (0, 0, 400, 240, 2), b)
    assert tuple(screen.get_at(at)) != plain


def test_unchanged_view_returns_false(screen):
    r = make(W.World(3))
    v = (50, 40, 400, 240, 2)
    assert r.draw(screen, v) is True
    assert r.draw(screen, v) is False
    assert r.draw(screen, (60, 40, 400, 240, 2)) is True


def test_food_item_drawn_and_gone_after_take(screen):
    import random
    from modules.antfarm import food as FD
    from modules.antfarm.colony import Colony
    from modules.antfarm.sprites import place_fine
    w = W.World(1)
    col = Colony(w, random.Random(1))
    col.queen.x, col.queen.y = 10, 10
    x = 200
    it = {"kind": "seed", "x": x, "y": w.surface[x] - 1, "left": 1, "t": 0.0}
    col.foods = [it]
    r = make(w, colony=col)
    r.draw(screen)
    s = r.bank.food_sprite(it, r.light)
    left, top = place_fine(s.get_width(), s.get_height(), it["x"], it["y"], (0, -1))
    # Seed grid row 1, column 1 is "S".
    want = tuple(s.get_at((1, 1)))[:3]
    assert tuple(screen.get_at((left + 1, top + 1)))[:3] == want
    assert top + s.get_height() == 2 * it["y"] + 2
    FD.take(col, it)
    col.version += 1
    r.draw(screen)
    assert not any(sp is s for sp, _ in r.blit_list)
    assert tuple(screen.get_at((left + 1, top + 1)))[:3] != want


def test_carried_seed_pellet(screen):
    w, col, a = _forager("seed")
    r = make(w, colony=col)
    r.draw(screen)
    p = r.bank.carried(a, r.light)
    assert p.get_size() == (3, 2)
    px_, py_ = _pellet_box(r, a)
    assert tuple(screen.get_at((px_ + 1, py_ + 1)))[:3] == tuple(p.get_at((0, 0)))[:3]


def test_trail_overlay(screen):
    import random
    from modules.antfarm.colony import Colony
    w = W.World(1)
    col = Colony(w, random.Random(1))
    x = 30
    y = w.surface[x] - 3
    col.trails.lay(x, y, 3.0)
    off = make(w, colony=col)
    off.draw(screen)
    plain = px(screen, x, y)
    on = make(w, colony=col)
    on.show_trails = True
    on.draw(screen)
    green = px(screen, x, y)
    assert green[1] - max(green[0], green[2]) > plain[1] - max(plain[0], plain[2])
    off2 = make(w, colony=col)
    off2.draw(screen)
    assert px(screen, x, y) == plain and off2.trail_surf is None


def _colours(screen, left, top, w, h):
    return {tuple(screen.get_at((x, y)))[:3] for x in range(left, left + w)
            for y in range(top, top + h)}


def test_pieces_and_honeydew_are_drawn(screen):
    from modules.antfarm import store as ST
    w, col = _sealed_with_brood()
    col.brood = []
    col.queen.x, col.queen.y = 2, 2
    col.food = 0.0
    col.version += 1
    r = make(w, colony=col)
    r.draw(screen)
    assert ST.add(col, {"kind": "caterpillar", "look": 6, "left": C.FOOD_LOAD})
    p, left, top = ST.settle(col, 0)[0]
    pw, ph = ST.size(p)
    green = set(palette.PIECES["caterpillar"].values())
    assert not green & _colours(screen, left, top, pw, ph)
    assert r.draw(screen)                   # put down: redrawn with no ant moving
    whole = bool(r.light == 1.0)
    seen = _colours(screen, left, top, pw, ph)
    assert not whole or len(green & seen) >= 3
    ST.eat(col, C.FOOD_LOAD / 2)
    assert r.draw(screen)                   # bitten: shorter
    assert ST.settle(col, 0)[0][0] is p and ST.size(p)[0] < pw
    ST.eat(col, 1.0)
    assert r.draw(screen)
    assert not green & _colours(screen, left, top, pw, ph)
    assert r.store_blits == []
    ST.add_honey(col, C.HONEY_MAX / 2)
    assert r.draw(screen) and len(r.store_blits) == 1       # a whole heap is one blit
    own, drops = set(ST.room_cells(col, 0)), ST.drawn(col)[1]
    assert len(drops) == C.HONEY_DROPS // 2
    for x, y in drops:
        assert all((a // 2, b // 2) in own for a in range(x, x + 3) for b in range(y, y + 2))


def test_the_piece_in_the_jaws_is_the_one_put_down(screen):
    from modules.antfarm import store as ST
    w, col, a = _forager("prey")
    a.load = {"kind": "grub", "look": 11, "left": C.FOOD_LOAD}
    r = make(w, colony=col)
    r.draw(screen)
    carried = r.bank.carried(a, r.light)
    assert carried.get_size() == ST.size(a.load)
    assert carried is r.bank.piece(dict(a.load, room=3, x=7), r.light)
    assert any(s is carried for s, _ in r.blit_list)
    for d in range(8):
        from modules.antfarm.sprites import pellet_pos, piece_pos
        x, y = piece_pos(11, 7, 50, 50, d, 6, 5)
        px0, py0 = pellet_pos(11, 7, 50, 50, d)
        assert y + 5 <= py0 + 5 and (d in (1, 2, 3) or y + 5 == py0 + 3)


def make_wx(world, state, mono=lambda: 0.0):
    from datetime import datetime, timezone
    from modules.antfarm.weather import Weather
    clock = SkyClock(at=datetime(2026, 6, 21, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0, weather=Weather(1, state))
    return Renderer(world, palette.WORLD, sky, mono=mono)


def test_wet_lut_darkens_grass_not_dirt():
    from modules.antfarm.render import build_lut
    dry, wet = build_lut(palette.WORLD), build_lut(palette.WORLD, wet=1.0)
    g = palette.WORLD["grass"][0]
    assert tuple(wet[W.GRASS, 0]) == tuple(round(c * 0.7) for c in g)
    assert (wet[W.DIRT] == dry[W.DIRT]).all()


def test_rain_redraws_and_shows_drops(screen):
    from modules.antfarm.palette import SKY
    from modules.antfarm.render import mix
    t = [0.0]
    w = W.World(1)
    r = make_wx(w, "rain", mono=lambda: t[0])
    assert r.draw(screen) is True
    t[0] += 0.1
    assert r.draw(screen) is True
    color = mix(r.sky.low, SKY["drop"], 0.7)
    found = sum(1 for x, y in r.rain.drops[:r.rain.active]
                if tuple(screen.get_at((int(x), max(0, int(y)) + 1)))[:3] == color)
    assert found > 0
    for _ in range(50):
        t[0] += 0.2
        r.draw(screen)
        for x, y in r.rain.drops[:r.rain.active]:
            assert y + C.RAIN_DROP[1] < w.surface[int(x) // C.SCALE] * C.SCALE


def test_clear_second_draw_false(screen):
    r = make_wx(W.World(1), "clear")
    assert r.draw(screen) is True
    assert r.draw(screen) is False


def clump_blade(w, r):
    """A tall clump blade's middle: (plant, frame x, frame y) in sky, well above the surface."""
    from modules.antfarm import plants as PL
    p = next(p for p in r.plants if p["kind"] == "clump" and PL.shown(w, p))
    b = p["blades"][0]
    bx = 2 * p["x"] + b["dx"]
    by = 2 * w.surface[bx // 2] + 1
    return p, bx + int(b["lean"] * 0.1), by - b["h"] // 3


def blade_colours(light=1.0):
    return {tuple(c) for c in palette.WORLD["blade"]}


def test_blade_shows_in_the_sky(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    p, x, y = clump_blade(w, r)
    got = tuple(screen.get_at((x, y)))[:3]
    assert got != palette.SKY["day"][0]
    assert got in blade_colours() or got[1] > got[0]      # a green, not the sky or soil


def test_ant_draws_in_front_of_a_blade(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    p, x, y = clump_blade(w, r)
    sp = pygame.Surface((6, 6))
    sp.fill((250, 10, 10))
    r.blit_list = [(sp, (x - 3, y - 3))]
    r.card_dirty = True
    assert r.draw(screen)
    assert tuple(screen.get_at((x, y)))[:3] == (250, 10, 10)


def test_light_step_darkens_blade_and_counts_a_build(screen):
    w = W.World(1)
    r = make(w, hour=12)
    r.draw(screen)
    p, x, y = clump_blade(w, r)
    fy = y - r.flora_y0
    before = tuple(r.flora.get_at((x, fy)))[:3]
    assert before != tuple(r.flora.get_colorkey())[:3]
    builds = r.flora_builds
    assert r.set_tone(0.5, 0.0)
    after = tuple(r.flora.get_at((x, fy)))[:3]
    assert sum(after) < sum(before)
    assert r.flora_builds == builds + 1


def test_spoil_over_a_clump_hides_it(screen):
    w = W.World(1)
    r = make(w)
    r.draw(screen)
    p, x, y = clump_blade(w, r)
    n = r.flora_shown
    cx = p["roots"][0]
    top = w.surface[cx]
    w.set_cell(cx, top - 1, W.SPOIL)
    w.surface[cx] = top - 1
    w.surface_rev += 1
    assert r.draw(screen)
    assert r.flora_shown == n - 1


def test_nothing_changed_returns_false_without_repaint(screen):
    w = W.World(1)
    r = make(w)
    assert r.draw(screen)
    builds = r.flora_builds
    assert r.draw(screen) is False
    assert r.flora_builds == builds


def test_layer_stays_in_its_band(screen):
    w = W.World(1)
    r = make(w)
    assert r.flora.get_height() < 2 * (max(C.PLANT_BLADE_H) + 40)
    assert r.flora.get_width() == C.GRID_W * C.SCALE


def test_view_moving_out_of_the_painted_part_repaints(screen):
    """Only the plants near the view are painted (the layer is a window on the world)."""
    w = W.World(1)
    r = make(w)
    r.draw(screen, view=(0, 0, 200, 120, 1))
    r._paint_flora()                     # paint for this narrow view: span 0..600
    assert r.flora_span == (0, 600)
    r.draw(screen, view=(600, 0, 200, 120, 1))
    assert r.flora_span[0] > 0           # span no longer covers x 0..800
    builds = r.flora_builds
    r.draw(screen, view=(0, 0, 200, 120, 1))
    assert r.flora_builds == builds + 1
    assert r.flora_span[0] <= 0


def test_share_drop_drawn(screen):
    """An ant in a food share gets one extra blit, the honeydew drop at its mouth; an empty
    ask gets none."""
    from modules.antfarm import palette as P
    from modules.antfarm.sprites import dim
    w, col, a = _forager(None)
    r = make(w, colony=col)
    r.draw(screen)
    n = len(r.blit_list)
    a.share_t, a.share_food = 2.0, True
    col.version += 1
    r.draw(screen)
    drops = [sp for sp, _ in r.blit_list if any(sp is d for d in r.bank.share_drop)]
    assert len(r.blit_list) == n + 1 and len(drops) == 1
    assert drops[0].get_size() == (2, 2)
    want = dim(P.WORLD["honeydew"], 1.0)
    assert tuple(r.bank.share_drop[-1].get_at((0, 0)))[:3] == tuple(want)[:3]
    a.share_food = False
    col.version += 1
    r.draw(screen)
    assert len(r.blit_list) == n


def test_brood_wriggle_changes_a_frame_only_at_a_swap(screen, monkeypatch):
    w, col = _sealed_with_brood()
    col.brood = [{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0, "hunger": 0.0}]
    col.version += 1
    r = make(w, colony=col)
    t = [0.0]
    r.mono = lambda: t[0]
    monkeypatch.setattr(C, "WRIGGLE_RATE", 1e9)       # a wriggle starts at the first check
    assert r.draw(screen)                              # builds the pile
    t[0] = 1.0
    assert r.draw(screen)                              # a wriggle starts: the up frame
    assert r.anim_sig
    b, left, top = r.pile_pos[0]
    drawn = [pos for s, pos in r.blit_list if s is r.bank.brood_sprite(b, r.light, up=True)]
    assert drawn == [(left, top - 1)]
    t[0] = 1.1
    assert not r.draw(screen)                          # no swap yet: nothing redrawn
    t[0] = 1.35
    assert r.draw(screen)                              # back to frame 0
    monkeypatch.setattr(C, "WRIGGLE_RATE", 0.0)
    t[0] = 5.0
    r.draw(screen)
    t[0] = 6.0
    assert not r.draw(screen) and not r.anim_sig


@pytest.mark.parametrize("feeder_first", (True, False))
def test_feeding_ant_is_drawn_over_resting(screen, feeder_first):
    import random

    from modules.antfarm.ants import Ant
    from modules.antfarm.colony import Colony
    w = W.World(1)
    x, y = 200, w.surface[200] - 1
    col = Colony(w, random.Random(1))
    col.queen.x, col.queen.y = 10, 10
    feeder = Ant("worker", x, y, 0, C.WORKER_SPEED, random.Random(2), w)
    rester = Ant("worker", x, y, 4, C.WORKER_SPEED, random.Random(3), w)
    feeder.task, rester.task = "feed", "rest"
    col.workers[:] = [feeder, rester] if feeder_first else [rester, feeder]
    order = list(col.workers)
    r = make(w, colony=col)
    r.draw(screen)
    surfs = [s for s, _ in r.blit_list]
    assert surfs.index(r.bank.sprite_for(feeder)) > surfs.index(r.bank.sprite_for(rester))
    assert col.workers == order
