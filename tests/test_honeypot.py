"""Honeypot ants (phase 19 block 3)."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import honeypot as HP
from modules.antfarm import state as S
from modules.antfarm import store as ST
from modules.antfarm import workers as WK
from modules.antfarm import world as W

from test_death import born
from test_pantry import colony, finish_pantry
from test_opening import fast


def pot(col, food=0.0):
    """A honeypot, not yet at a place."""
    x, y = col.nest.floor[0]
    a = born(col, x, y - 1)
    a.pot, a.task = food, "hang"
    col.pots.append(a)
    col._food = None
    return a


def tall(monkeypatch, seed=1):
    """A colony with a tall food room, and places in it."""
    for s in range(seed, seed + 8):
        w, col = colony(monkeypatch, workers=40)
        _grow(w, col, s)
        if HP.places(col):
            return w, col
    raise AssertionError("no places")


def _grow(w, col, seed):
    from test_pantry import RM
    import random
    n = col.nest
    for k in range(60):
        site = RM.plan_room(w, n, random.Random(seed * 13 + k), False, C.POT_ROOM + 250)
        if site is not None:
            break
    for c in RM.work_cells(w, site):
        w.dig(*c)
    cache, rng = RM.new_cache(), random.Random(seed)
    while len(RM.chamber_cells(w, site)) < site["target"]:
        faces = RM.grow_faces(w, site, cache, rng, 1)
        if not faces:
            break
        w.dig(*faces[0])
        RM.grow_dug(site, faces[0], cache)
    RM.grow_finish(w, site)
    site["done"] = True
    n.rooms.append(site)


def test_places_keep_to_the_rule(monkeypatch):
    w, col = tall(monkeypatch)
    spots = HP.places(col)
    assert spots is HP.places(col)
    for room, x, top in spots:
        pile = ST._pile(col, room)[0]
        assert w.walk[(top // 2) * C.GRID_W + x // 2]
        for c in range(x - C.POT_R, x + C.POT_R + 1):
            assert pile.floor[c] >= top + HP.BODY + 2 * C.POT_R + 2
    for room, x, _ in spots:
        assert all(abs(x - o) >= 2 * C.POT_R + 1 + HP.GAP
                   for r2, o, _ in spots if r2 == room and o != x)


def test_a_first_food_room_has_none(monkeypatch):
    w, col = colony(monkeypatch)
    finish_pantry(w, col)
    assert HP.places(col) == []


def test_books(monkeypatch):
    fast(monkeypatch)
    w, col = colony(monkeypatch)
    a, b = pot(col, 0.1), pot(col, 0.2)
    col.loose = 0.05
    col._food = None
    assert HP.holders(col) == [a, b]
    assert col.honey == pytest.approx(0.35) == pytest.approx(col.food)
    assert ST.add_honey(col, 9.0) == pytest.approx(C.HONEY_MAX - 0.35)
    assert col.honey == pytest.approx(C.HONEY_MAX)
    col.loose = 0.05
    col._food = None
    assert ST.eat(col, 0.1) == pytest.approx(0.1)          # drops first, then the fullest
    assert col.loose == 0 and b.pot == pytest.approx(0.15) and a.pot == pytest.approx(0.1)
    assert ST.eat(col, 0.04, pot=a) == pytest.approx(0.04)
    assert a.pot == pytest.approx(0.06) and col.food == pytest.approx(0.21)
    col.food = 0.5
    assert a.pot == b.pot == 0 and col.loose == col.food == 0.5


def test_saved(monkeypatch):
    w, col = colony(monkeypatch)
    a = pot(col, 0.2)
    a.target = (101, 300)
    col.loose, col.pot_fills, col.pot_drinks = 0.1, 3, 4
    col._food = None
    d = S.colony_to_dict(col)
    c2 = S.colony_from_dict(d, W.World.from_state(w.to_state()))
    assert [p.pot for p in c2.pots] == [0.2] and c2.pots[0].target == (101, 300)
    assert c2.loose == pytest.approx(0.1) and c2.food == pytest.approx(col.food)
    assert (c2.pot_fills, c2.pot_drinks) == (3, 4)
    for x in d["workers"]:             # a save from before honeypots
        del x["pot"]
    del d["pot_fills"], d["pot_drinks"]
    c3 = S.colony_from_dict(d, W.World.from_state(w.to_state()))
    assert c3.pots == [] and c3.loose == pytest.approx(0.3) and c3.pot_fills == 0


def hang_all(col, limit=1500.0):
    """Run until the wanted honeypots hang."""
    t = 0.0
    while t < limit:
        col.update(0.5)
        t += 0.5
        if col.pots and len(col.pots) == HP.want(col) and all(map(HP.hung, col.pots)):
            return
    raise AssertionError("never hung")


def calm(monkeypatch, loose=1.0):
    """A tall food room, everyone free, nobody leaving or hungry."""
    w, col = tall(monkeypatch)
    for name in ("STARVE_D",):
        monkeypatch.setattr(C, name, 1e9)
    for a in col.workers:
        a.role, a.task, a.crop, a.hunger, a.carrying, a.held = "idle", "", 0.0, 0.0, None, None
        a.role_t, a.life_d, a.small = 1e9, 1e9, False
    col.room_acc = -1e9
    col.food = loose
    return w, col


def test_the_youngest_free_ants_hang(monkeypatch):
    w, col = calm(monkeypatch)
    born_n = HP._born(col)
    assert HP.want(col) == min(C.POT_MOST, born_n // C.POT_PER, len(HP.places(col))) > 0
    young = next(a for a in col.workers if a.role != "test")
    young.age, young.y = -1.0, col.nest.floor[0][1] - 1
    HP.step(col, C.POT_CHECK_S)
    assert col.pots == [young] and young.task == "hang" and young.pot == 0.0
    hang_all(col)
    assert len({a.target for a in col.pots}) == len(col.pots) == HP.want(col)


def test_the_drops_move_into_the_bellies(monkeypatch):
    w, col = calm(monkeypatch)
    hang_all(col)
    before, loose = col.food, col.loose
    for _ in range(200):
        col.update(0.5)
    assert col.loose < loose and any(a.pot > 0 for a in col.pots)
    assert col.food == pytest.approx(before, abs=0.01)


def test_a_dead_honeypot_leaves_its_honeydew(monkeypatch):
    w, col = calm(monkeypatch, loose=0.0)
    hang_all(col)
    a = col.pots[0]
    for b in col.pots:
        b.pot = 0.1
    a.pot = C.POT_MAX
    col._food = None
    before = col.food
    col.kill(a, "age")
    assert a not in col.pots and col.food == pytest.approx(before)
    assert col.loose == pytest.approx(C.POT_MAX)
    for _ in range(600):
        col.update(0.5)
    assert len(col.pots) == HP.want(col)
    assert col.loose < 0.01 and col.food == pytest.approx(before, abs=0.01)


def test_left_alone(monkeypatch):
    from modules.antfarm import alarm, intruder, poses
    w, col = calm(monkeypatch)
    hang_all(col)
    a = col.pots[0]
    assert not alarm._can_react(col, a) and not intruder._may_carry(a) and not poses.eligible(a)
    a.role_t = 0.0
    col.pick_role(a)
    assert (a.role, a.task) == ("idle", "hang")


def test_stops_when_empty_and_too_many(monkeypatch):
    w, col = calm(monkeypatch, loose=0.0)
    hang_all(col)
    a, col.pot_want = col.pots[0], 0
    HP.run(a, 0.5, col)
    assert a.pot is None and a.task == "" and a not in col.pots


def full_room(monkeypatch, each=0.1):
    """Honeypots hanging, each holding `each`, and one ordinary ant on the room's floor."""
    w, col = calm(monkeypatch, loose=0.0)
    hang_all(col)
    for p in col.pots:
        p.pot = each
    col._food = None
    room = HP.room_of(col, col.pots[0])
    x, y = WK.room_floor(col, room)[0]
    a = born(col, x, y)
    a.role_t = 1e9
    return w, col, a


def go(col, a, limit=400):
    """Run a alone until it is no longer visiting; True when it passed food."""
    for _ in range(limit * 4):
        for p in col.pots:
            p.share_t = max(0.0, p.share_t - 0.25)
        WK.update(a, 0.25, col)
        if a.task != "drink":
            return a.share_t > 0
    raise AssertionError("still visiting")


def test_a_forager_fills_the_fullest(monkeypatch):
    w, col, a = full_room(monkeypatch)
    best = col.pots[-1]
    best.pot = 0.2
    a.role, a.task, a.carrying, a.crop = "forage", "home", "crop", C.FOOD_LOAD
    assert WK.unload_room(a, col) == HP.room_of(col, best)
    before, fed = col.food, col.food_in
    WK.update(a, 0.25, col)
    assert a.task == "drink" and a.target == (best.x, best.y)
    assert go(col, a) and best.share_t > 0
    assert best.pot == pytest.approx(0.2 + C.FOOD_LOAD) and col.loose == 0
    assert col.food == pytest.approx(before + C.FOOD_LOAD)
    assert col.food_in == pytest.approx(fed + C.FOOD_LOAD)
    assert a.carrying is None and a.crop == 0 and col.pot_fills == 1
    assert abs(a.x - best.x) == C.POT_MOUTH[0] and a.y - best.y == C.POT_MOUTH[1]


def test_what_does_not_fit_goes_on(monkeypatch):
    w, col, a = full_room(monkeypatch, each=C.POT_MAX)
    col.pots[0].pot = C.POT_MAX - 0.005
    col._food = None
    n = len(col.pots)
    assert HP.pour(col, col.pots[0], 0.02) == pytest.approx(min(0.02, C.HONEY_MAX - n * 0.3 + 0.005))
    assert col.pots[0].pot == pytest.approx(C.POT_MAX)
    assert col.honey <= C.HONEY_MAX + 1e-9


def test_a_hungry_ant_drinks(monkeypatch):
    w, col, a = full_room(monkeypatch)
    a.role, a.task, a.hunger = "idle", "", 0.8
    before, used = col.food, col.food_used
    assert go(col, a)
    meal = before - col.food
    assert meal > 0 and col.food_used == pytest.approx(used + meal)
    assert a.hunger < 0.8 and col.pot_drinks == 1


def test_a_nurse_takes_its_crop(monkeypatch):
    w, col, a = full_room(monkeypatch)
    col.brood = [{"stage": "larva", "age": 100.0, "fed": 0.0, "pile": 0, "hunger": 0.0,
                  "neglect": 0.0}]
    a.role, a.task = "nurse", "fill"
    before = col.food
    assert go(col, a)
    assert a.task == "pile" and a.crop == pytest.approx(min(C.NURSE_CROP, before))
    assert col.food + a.crop == pytest.approx(before)


def test_a_visitor_does_not_wait_for_ever(monkeypatch):
    w, col, a = full_room(monkeypatch)
    a.role, a.task, a.carrying, a.crop = "forage", "home", "crop", C.FOOD_LOAD
    WK.update(a, 0.25, col)
    assert a.task == "drink"
    for p in col.pots:
        p.share_t = 1e9
    before = col.food
    for _ in range(4 * 100):
        WK.update(a, 0.25, col)
        if a.task != "drink":
            break
    assert a.task != "drink" and a.carrying is None
    assert col.food == pytest.approx(before + C.FOOD_LOAD) and col.pot_fills == 0


def test_a_honeypot_that_is_gone(monkeypatch):
    w, col, a = full_room(monkeypatch)
    a.role, a.task, a.hunger = "idle", "", 0.8
    WK.update(a, 0.25, col)
    assert a.task == "drink"
    for p in list(col.pots):
        HP.unhang(col, p)
    WK.update(a, 0.25, col)
    assert a.task == ""
    WK.update(a, 0.25, col)
    assert a.task in ("eat", "")


def test_a_place_not_reached_in_time(monkeypatch):
    w, col = calm(monkeypatch, loose=0.0)
    x, y = col.nest.floor[0]
    a = born(col, x, y - 1)
    a.hunger = 0.0
    first = HP.free_place(col)
    col.pot_want = HP.want(col)
    HP.hang(col, a, first)
    for _ in range(int(C.POT_WALK_S) + 1):
        a.x, a.y = x, y - 1                    # never gets any closer
        HP.run(a, 1.0, col)
        if a.pot is None:
            break
    assert a.pot is None and a.task == "" and a not in col.pots
    assert HP.free_place(col) not in (None, first)
    col.pot_bad = {(px, top) for _, px, top in HP.places(col)}
    assert HP.free_place(col) == first          # no other: it is tried again


def test_nothing_goes_to_a_honeypot_still_walking(monkeypatch):
    w, col, a = full_room(monkeypatch, each=0.0)
    walker = col.pots[1]
    walker.x, walker.y = a.x, a.y
    col.pots[0].pot = C.POT_MAX
    col._food = None
    HP.pour(col, col.pots[0], 0.02)
    assert walker.pot == 0.0


def test_an_emptied_honeypot_is_gone(monkeypatch):
    w, col, a = full_room(monkeypatch)
    col.loose = 0.2
    a.role, a.task, a.hunger = "idle", "", 0.8
    WK.update(a, 0.25, col)
    assert a.task == "drink"
    for p in col.pots:
        p.pot = 0.0
    col._food = None
    WK.update(a, 0.25, col)
    assert a.task == "" and col.pot_drinks == 0 and col.food == pytest.approx(0.2)


def test_food_is_pieces_drops_and_bellies(monkeypatch):
    w, col = calm(monkeypatch, loose=0.6)
    hang_all(col)
    col.pieces.append({"kind": "seed", "look": 1, "left": C.FOOD_LOAD,
                       "room": col.pantry(), "x": 0})
    col.pieces_n += 1
    col._food = None

    def books():
        assert col.food == pytest.approx(
            sum(p["left"] for p in col.pieces) + col.loose
            + sum(b.pot for b in col.workers if b.pot is not None))

    x, y = WK.room_floor(col, col.pantry())[0]
    mine = [born(col, x, y) for _ in range(4)]     # of their own: the others are copies
    for k in range(2400):
        if k % 600 == 0:                       # two come home full, two get hungry
            for b in mine[:2]:
                b.role, b.task, b.carrying, b.crop = "forage", "home", "crop", C.FOOD_LOAD
            for b in mine[2:]:
                b.role, b.task, b.hunger = "idle", "", 0.8
        if k == 1200:
            col.kill(max(col.pots, key=lambda p: p.pot), "age")
            books()
        col.update(0.5)
        books()
    assert col.pot_fills > 0
    assert col.pot_drinks > 0
