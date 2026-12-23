import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import palette  # noqa: E402
from modules.antfarm import sprites as S  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm.config import COLORKEY  # noqa: E402


def dims(g):
    return len(g[0]), len(g)


def test_grids_rectangular_and_sizes():
    groups = {
        "we": (S.WORKER_E_TEXT, (7, 4)), "wn": (S.WORKER_NE_TEXT, (6, 6)),
        "qe": (S.QUEEN_E_TEXT, (11, 5)), "qn": (S.QUEEN_NE_TEXT, (8, 8)),
    }
    for texts, size in groups.values():
        for t in texts:
            g = S.parse(t)
            assert len({len(r) for r in g}) == 1
            assert dims(g) == size
    for f in (0, 1):
        g = S.winged(f)
        assert len({len(r) for r in g}) == 1
        assert dims(g) == (11, 7)
    assert dims(S.parse(S.WINGS_ITEM_TEXT)) == (6, 2)


def test_eight():
    e = S.parse(S.WORKER_E_TEXT[0])
    ne = S.parse(S.WORKER_NE_TEXT[0])
    d = S.eight(e, ne)
    assert len(d) == 8
    assert d[4] == S.flip_x(e)
    assert d[6] == S.rot_ccw(e)
    assert dims(d[6]) == (4, 7)
    assert d[2] == S.rot_cw(e)
    assert S.rot_cw(S.rot_ccw(e)) == e


@pytest.fixture
def pg():
    pygame.init()
    pygame.display.set_mode((10, 10))
    yield
    pygame.quit()


def test_surfaces(pg):
    bank = S.SpriteBank()
    s = bank.worker[0][0]
    assert s.get_size() == (7, 4)
    assert tuple(s.get_at((0, 2)))[:3] == palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]["body"]
    assert tuple(s.get_at((0, 0)))[:3] == COLORKEY
    assert S.winged(1)[0][8] == "W"
    assert S.winged(0)[0][8] != "W"
    assert bank.wings_item.get_size() == (10, 3)


def test_place():
    assert S.place(7, 4, 100, 50, (0, -1)) == (97, 47)
    assert S.place(7, 4, 100, 50, (1, 0)) == (100, 48)
    assert S.place(7, 4, 100, 50, (-1, 0)) == (94, 48)
    assert S.place(7, 4, 100, 50, (0, 0)) == (97, 48)


def test_pellet_pos_and_bank():
    assert S.pellet_pos(11, 5, 0, 0, 0) == (11, 1)
    assert S.pellet_pos(5, 11, 0, 0, 6) == (1, -3)
    bank = S.SpriteBank()
    assert len(bank.pellet) == 3 and bank.pellet[1].get_size() == (3, 3)
    assert tuple(bank.pellet[2].get_at((0, 0)))[:3] == palette.WORLD["spoil"][2]


def test_fine_grids_rectangular():
    for texts in (S.QUEEN_E_FINE_TEXT, S.QUEEN_NE_FINE_TEXT, S.QUEEN_SIDE_FINE_TEXT,
                  S.QUEEN_WINGED_FINE_TEXT, S.WORKER_E_FINE_TEXT, S.WORKER_SIDE_FINE_TEXT):
        for t in texts:
            assert len({len(r) for r in S.parse(t)}) == 1
    qw = dims(S.parse(S.QUEEN_SIDE_FINE_TEXT[0]))[0]
    ww = dims(S.parse(S.WORKER_SIDE_FINE_TEXT[0]))[0]
    assert 1.4 <= qw / ww <= 1.8


def test_fine_bank_keys(pg):
    bank = S.SpriteBank()
    keys = set(S.side_views(S.parse(S.WORKER_SIDE_FINE_TEXT[0])))
    for f in (0, 1):
        for top in (bank.worker_top, bank.queen_top):
            assert len(top[f]) == 8
        for side in (bank.worker_side, bank.queen_side):
            assert set(side[f]) == keys
        assert len(bank.winged[0]) == 2 and len(bank.winged[1]) == 2


def test_wall_sprite_legs_on_wall_side(pg):
    bank = S.SpriteBank()
    leg = palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]["leg"]
    s = bank.worker_side[0][((1, 0), 6)]           # wall to the right
    w, h = s.get_size()
    assert h > w
    col = [tuple(s.get_at((w - 1, y)))[:3] for y in range(h)]
    assert leg in col
    s = bank.worker_side[0][((-1, 0), 6)]          # wall to the left
    assert leg in [tuple(s.get_at((0, y)))[:3] for y in range(h)]


class FakeAnt:
    def __init__(self, normal, dir, kind="worker"):
        self.kind, self.normal, self.dir, self.frame = kind, normal, dir, 0
        self.winged = False


def test_sprite_for_by_normal(pg):
    bank = S.SpriteBank()
    a = FakeAnt((0, -1), 0)
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    a.dir = 6                                        # straight up: keep east
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    a.dir = 3
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 4)]
    assert bank.sprite_for(FakeAnt((0, 1), 0)) is bank.worker_side[0][((0, -1), 0)]
    assert bank.sprite_for(FakeAnt((-1, 0), 2)) is bank.worker_side[0][((1, 0), 2)]
    assert bank.sprite_for(FakeAnt((1, 0), 7)) is bank.worker_side[0][((-1, 0), 6)]
    assert bank.sprite_for(FakeAnt((0, 0), 5)) is bank.worker_top[0][5]
    assert bank.sprite_for(FakeAnt((0, 0), 5, "queen")) is bank.queen_top[0][5]


def test_unknown_letter_raises(pg):
    with pytest.raises(KeyError):
        S.to_surface(S.parse("B X"), {"B": (1, 2, 3)})


def test_place_fine():
    assert S.place_fine(14, 7, 10, 20, (0, -1)) == (14, 35)   # bottom row 41 = 2y+1
    assert S.place_fine(7, 14, 10, 20, (-1, 0)) == (15, 34)   # right col 21 = 2x+1
    assert S.place_fine(7, 14, 10, 20, (1, 0)) == (20, 34)
    assert S.place_fine(14, 7, 10, 20, (0, 1)) == (14, 40)
    assert S.place_fine(14, 7, 10, 20, (0, 0)) == (14, 38)


    for t in (S.EGG_FINE_TEXT,) + S.COCOON_FINE_TEXT + S.LARVA_UP_FINE_TEXT + S.LARVA_FINE_TEXT \
    for t in (S.EGG_FINE_TEXT, S.COCOON_FINE_TEXT0,) + S.COCOON_FINE_TEXT[1:] + S.LARVA_UP_FINE_TEXT) + S.LARVA_FINE_TEXT \
            + S.NANITIC_SIDE_FINE_TEXT + S.NANITIC_E_FINE_TEXT + S.NANITIC_NE_FINE_TEXT:
        assert len({len(r) for r in S.parse(t)}) == 1
    nw = dims(S.parse(S.NANITIC_SIDE_FINE_TEXT[0]))[0]
    ww = dims(S.parse(S.WORKER_SIDE_FINE_TEXT[0]))[0]
    assert nw < ww
    assert dims(S.parse(S.NANITIC_E_FINE_TEXT[0]))[0] < dims(S.parse(S.WORKER_E_FINE_TEXT[0]))[0]


def test_nanitic_bank_keys(pg):
    from modules.antfarm import config as C
    bank = S.SpriteBank()
    keys = set(S.side_views(S.parse(S.WORKER_SIDE_FINE_TEXT[0])))
    assert len(bank.nanitic_top) == len(bank.nanitic_side) == C.CALLOW_LEVELS
    for lv in range(C.CALLOW_LEVELS):
        for f in (0, 1):
            assert len(bank.nanitic_top[lv][f]) == 8
            assert set(bank.nanitic_side[lv][f]) == keys
    side = bank.nanitic_side[0][0][((0, 1), 0)]
    assert side.get_width() < bank.worker_side[0][((0, 1), 0)].get_width()


def _lum(s):
    w, h = s.get_size()
    px = [tuple(s.get_at((x, y)))[:3] for y in range(h) for x in range(w)]
    px = [p for p in px if p != COLORKEY]
    return sum(sum(p) for p in px) / len(px)


def test_callow_paler(pg):
    from modules.antfarm import config as C
    bank = S.SpriteBank()
    k = ((0, 1), 0)
    assert _lum(bank.nanitic_side[0][0][k]) > _lum(bank.nanitic_side[C.CALLOW_LEVELS - 1][0][k])
    wk = palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]
    last = bank.nanitic_side[C.CALLOW_LEVELS - 1][0][k]
    assert wk["body"] in {tuple(last.get_at((x, y)))[:3] for x in range(10) for y in range(6)}


def test_sprite_for_nanitic_level(pg):
    from modules.antfarm import config as C
    bank = S.SpriteBank()
    a = FakeAnt((0, -1), 0)
    a.small, a.age = True, 0.0
    assert bank.sprite_for(a) is bank.nanitic_side[0][0][((0, 1), 0)]
    a.age = C.CALLOW_D * C.LIFE_DAY_S * 10
    assert bank.sprite_for(a) is bank.nanitic_side[C.CALLOW_LEVELS - 1][0][((0, 1), 0)]
    a.normal = (0, 0)
    assert bank.sprite_for(a) is bank.nanitic_top[C.CALLOW_LEVELS - 1][0][0]


def test_brood_light(pg):
    bank = S.SpriteBank()
    br = palette.SPECIES[palette.ACTIVE_SPECIES]["brood"]
    egg = {"stage": "egg", "age": 0.0, "fed": 0.0, "pile": 0}
    s = bank.brood_sprite(egg, 1.0)
    assert tuple(s.get_at((0, 0)))[:3] == br["egg"]
    assert tuple(s.get_at((0, 1)))[:3] == br["egg_shade"]
    night = bank.brood_sprite(egg, 0.55)
    assert sum(tuple(night.get_at((0, 0)))[:3]) < sum(br["egg"])
    big = {"stage": "larva", "age": 1e9, "fed": 1.0, "pile": 0}
    assert bank.brood_sprite(big).get_size() == (7, 4)
    assert bank.brood_sprite({"stage": "pupa", "age": 0, "fed": 0, "pile": 0}).get_size() == (9, 4)


def test_facing(pg):
    bank = S.SpriteBank()
    a = FakeAnt((0, -1), 3)
    bank.sprite_for(a)
    assert bank.facing(a) == 4
    a = FakeAnt((0, 1), 1)
    bank.sprite_for(a)
    assert bank.facing(a) == 0
    a = FakeAnt((1, 0), 1)
    bank.sprite_for(a)
    assert bank.facing(a) == 2
    a = FakeAnt((-1, 0), 7)
    bank.sprite_for(a)
    assert bank.facing(a) == 6
    assert bank.facing(FakeAnt((0, 0), 5)) == 5


def test_prey_per_light(pg):
    bank = S.SpriteBank()
    assert len(bank.prey) == C.LIGHT_LEVELS + 1
    full = bank.prey_sprite(1.0)
    assert full.get_size() == (3, 3)
    assert tuple(full.get_at((1, 1)))[:3] == palette.WORLD["prey"]
    half = tuple(bank.prey_sprite(0.5).get_at((0, 0)))[:3]
    assert half == S.dim(palette.WORLD["prey"], 0.5)
    import types
    a = types.SimpleNamespace(carrying="crop")
    assert bank.carried(a) is None
    a.carrying = "prey"
    assert bank.carried(a) is full
    a.carrying = 2
    assert bank.carried(a) is bank.pellet[2]


def test_refuse_sprites(pg):
    b = S.SpriteBank()
    sp = palette.SPECIES[palette.ACTIVE_SPECIES]
    wk = sp["worker"]
    assert len(b.refuse) == C.LIGHT_LEVELS + 1
    for g in (S.BODY_FINE_TEXT, S.NANITIC_BODY_FINE_TEXT, S.CASE_FINE_TEXT, S.HUSK_FINE_TEXT):
        rows = S.parse(g)
        assert len({len(r) for r in rows}) == 1
    full = b.refuse[C.LIGHT_LEVELS]
    dead = sp["dead"]
    cols = {tuple(full[("dry", False, 0)].get_at((x, y)))[:3]
            for x in range(14) for y in range(6)} - {COLORKEY}
    assert cols == {dead["body"], dead["thorax"], dead["sheen"], dead["leg"]}
    cc = {tuple(full["case"].get_at((x, y)))[:3] for x in range(9) for y in range(4)} - {COLORKEY}
    assert cc == set(sp["case"].values())
    hc = {tuple(full["husk"].get_at((x, y)))[:3] for x in range(3) for y in range(3)} - {COLORKEY}
    assert hc == set(sp["husk"].values())
    fresh = b.body_fresh[(False, 0)]
    fc = {tuple(fresh.get_at((x, y)))[:3] for x in range(14) for y in range(6)} - {COLORKEY}
    assert fc == {wk["body"], wk["thorax"], wk["sheen"], wk["leg"]}
    dark = b.refuse[0]["case"]
    assert tuple(dark.get_at((1, 0)))[:3] == (0, 0, 0)
    w = b.body_fresh[(True, 4)]
    e = b.body_fresh[(True, 0)]
    assert [tuple(w.get_at((x, 2))) for x in range(10)] == \
        [tuple(e.get_at((9 - x, 2))) for x in range(10)]


def test_refuse_sprite_dries(pg):
    b = S.SpriteBank()
    it = {"kind": "body", "x": 0, "y": 0, "t": 0.0, "dumped": False, "dir": 4, "small": True}
    assert b.refuse_sprite(it) is b.body_fresh[(True, 4)]
    it["t"] = C.DRY_D * C.LIFE_DAY_S
    assert b.refuse_sprite(it, 0.5) is b.refuse[4][("dry", True, 4)]
    assert b.refuse_sprite({"kind": "case"}) is b.refuse[C.LIGHT_LEVELS]["case"]


def test_queen_body_sprite(pg):
    b = S.SpriteBank()
    sp = palette.SPECIES[palette.ACTIVE_SPECIES]
    qn, dead = sp["queen"], sp["dead"]
    side = S.parse(S.QUEEN_SIDE_FINE_TEXT[0])
    assert S.parse(S.QUEEN_BODY_FINE_TEXT) == S.flip_y(side)[:-1]
    it = {"kind": "body", "x": 0, "y": 0, "t": 0.0, "dumped": False, "dir": 0, "queen": True}
    fresh = b.refuse_sprite(it)
    assert fresh is b.queen_body_fresh[0]
    w, h = fresh.get_size()
    cols = {tuple(fresh.get_at((x, y)))[:3] for x in range(w) for y in range(h)} - {COLORKEY}
    assert {qn["body"], qn["dark"], qn["sheen"]} <= cols
    it["dir"] = 4
    assert b.refuse_sprite(it) is b.queen_body_fresh[4]
    it["t"] = C.DRY_D * C.LIFE_DAY_S
    dry = b.refuse_sprite(it, 1.0)
    assert dry is b.refuse[C.LIGHT_LEVELS][("dry_queen", 4)]
    dc = {tuple(dry.get_at((x, y)))[:3] for x in range(w) for y in range(h)} - {COLORKEY}
    assert dc == {dead["body"], dead["thorax"], dead["sheen"], dead["leg"]}


def test_food_sprites_sizes_and_light(pg):
    bank = S.SpriteBank()
    for kind, loads in (("insect", 6), ("honeydew", 8)):
        widths = [bank.food_sprite({"kind": kind, "left": n}).get_width()
                  for n in (loads, loads // 2, 1)]
        assert widths[0] > widths[1] > widths[2]
    seed = bank.food_sprite({"kind": "seed", "left": 1})
    assert seed.get_size() == (4, 2)
    assert tuple(seed.get_at((1, 1)))[:3] == palette.WORLD["seed"]
    dark = bank.food_sprite({"kind": "seed", "left": 1}, 0.5)
    assert sum(dark.get_at((1, 1))[:3]) < sum(seed.get_at((1, 1))[:3])
