"""The event sign: hints, countdowns, the news and the board."""
import os
import time
from datetime import datetime, timezone
from types import SimpleNamespace as NS

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import flight as FL  # noqa: E402
from modules.antfarm import intruder as IN  # noqa: E402
from modules.antfarm import sign as SG  # noqa: E402
from modules.antfarm import sign_look as SL  # noqa: E402
from modules.antfarm import spider as SP  # noqa: E402
from modules.antfarm import state  # noqa: E402

DAY = C.LIFE_DAY_S
NOON = 1_767_355_200


def colony(**kw):
    """A colony as the sign sees it, in the first summer, with nothing going on."""
    c = NS(t=0.0, queen=NS(phase="colony"), heirs=0, queens_lost=0, queens_back=0,
           deaths_spider=0, routs=0, deaths_beetle=0, beetle_ate=0, big_kills=0,
           world=NS(hollows=[]), spider=None, intruder=None, flood=None, flight=None,
           quarry=None, worm=None, winged=[], spider_wait=9e9, beetle_wait=9e9,
           flight_wait=600.0, wx={"rain": 0.0}, rain_plug=False, day=1.0, brood=[],
           workers=[], shelter=False, winter=False)
    for k, v in kw.items():
        setattr(c, k, v)
    return c


@pytest.fixture(autouse=True)
def may(monkeypatch):
    """Threats and flights are allowed unless a test says otherwise, and the seasons run."""
    monkeypatch.setattr(C, "SEASONS_ON", True)
    for m in (SP, IN):
        monkeypatch.setattr(m, "allowed", lambda col: True)
    monkeypatch.setattr(FL, "allowed", lambda col: col.day >= C.FLIGHT_DAY and not col.wx["rain"])


def look(sign, col, dt=1.0):
    col.t += dt
    sign.step(col)
    return sign.line


@pytest.mark.parametrize("s, text", [(20, "a minute"), (61, "2 min"), (3600, "1 h"),
                                     (12000, "3 h 20 min"), (126000, "35 h")])
def test_span(s, text):
    assert SG.span(s) == text


@pytest.mark.parametrize("name", ["spider_wait", "beetle_wait"])
def test_two_hints_then_the_name(name):
    sign, col = SG.Sign(), colony()
    setattr(col, name, C.SIGN_QUIET_S + 1)
    assert look(sign, col)[0] == SG.CALM
    setattr(col, name, C.SIGN_QUIET_S)
    assert look(sign, col) == SG.QUIET_LINE
    setattr(col, name, C.SIGN_CLOSE_S)
    assert look(sign, col) == SG.CLOSE_LINE
    if name == "spider_wait":
        col.spider = NS(near=False, state="run")
        assert look(sign, col) == SG.CLOSE_LINE          # still on its way
        col.spider.near = True
        assert look(sign, col)[:2] == (SG.THREAT, "Spider")
    else:
        col.intruder = NS(state="walk")
        assert look(sign, col) == SG.CLOSE_LINE
        col.intruder.state = "dig"
        assert look(sign, col)[:2] == (SG.THREAT, "Beetle")


def test_a_spider_has_its_name_from_the_first_hunt():
    sign, col = SG.Sign(), colony(spider=NS(near=False, state="run"))
    assert look(sign, col) == SG.CLOSE_LINE
    col.spider.state = "stalk"
    assert look(sign, col)[1] == "Spider"
    col.spider.state = "run"                            # the next run, still far off
    assert look(sign, col)[1] == "Spider"


def test_a_held_up_threat_gives_no_hint(monkeypatch):
    sign, col = SG.Sign(), colony(spider_wait=60.0)
    assert look(sign, col) == SG.CLOSE_LINE
    monkeypatch.setattr(SP, "allowed", lambda col: False)
    assert look(sign, col)[0] == SG.CALM


def test_season_countdown():
    col = colony(t=(148 - 2) * DAY)
    assert SG.coming(col) == (SG.CALM, "Autumn", f"in {SG.span(2 * DAY)}")
    col.t = (148 + 86 + 49 + 1) * DAY
    assert SG.coming(col)[1] == "Summer"


def test_the_flight_says_what_it_waits_for():
    col = colony(t=10 * DAY, winged=[1])
    assert SG.coming(col) == (SG.CALM, "Mating flight",
                              f"in {SG.span(30 * DAY + 600)} at the earliest")
    col.t = 50 * DAY
    assert SG.coming(col)[2] == "in 10 min"
    col.day = 0.1
    assert SG.coming(col)[2] == "waiting for daylight"
    col.wx["rain"] = 0.5
    assert SG.coming(col)[2] == "waiting for dry weather"
    col.winged = []
    assert SG.coming(col)[1] == "Autumn"


def test_news_of_a_spider_and_a_flight():
    sign, col = SG.Sign(wall=lambda: NOON), colony()
    look(sign, col)
    col.spider = NS(near=True, state="run")
    look(sign, col)
    assert sign.news == [{"t": NOON, "text": "Spider out hunting"}]
    col.deaths_spider, col.spider = 2, None
    look(sign, col)
    col.flight = NS()
    assert look(sign, col)[1] == "Mating flight"
    col.queens_back, col.flight = 1, None
    look(sign, col)
    assert [n["text"] for n in sign.news] == ["Spider: caught 2 ants",
                                              "Mating flight: 1 queen came back"]


def test_news_of_the_queens_and_what_was_before_a_start():
    sign, col = SG.Sign(), colony(heirs=3, queens_lost=2)
    look(sign, col)
    assert sign.news == []
    col.queen.phase = "dead"
    assert look(sign, col)[1:] == ("The queen", "has died")
    col.queen, col.heirs = NS(phase="colony"), 4
    assert look(sign, col)[1:] == ("A new queen", "has taken over")
    assert [n["text"] for n in sign.news] == ["The queen died", "A new queen took over"]
    look(sign, col, C.SIGN_FLASH_S)
    assert sign.line[1] == "Autumn"


def test_a_worm_tunnel_is_no_old_hollow():
    sign, col = SG.Sign(), colony()
    look(sign, col)
    col.world.hollows.append({"kind": "worm", "open": True})
    assert look(sign, col)[1] != "Old hollow" and sign.news == []
    col.world.hollows.append({"kind": "burrow", "open": True})
    assert look(sign, col)[1] == "Old hollow"
    assert [n["text"] for n in sign.news] == ["The ants broke into an old hollow"]


@pytest.mark.parametrize("busy", [{"flood": NS()}, {"quarry": NS(kind="grub")}, {"worm": NS()}])
def test_the_quiet_hint_shows_over_a_calm_event(busy):
    sign, col = SG.Sign(), colony(spider_wait=C.SIGN_QUIET_S, **busy)
    assert look(sign, col) == SG.QUIET_LINE
    col.spider_wait = 9e9
    assert look(sign, col)[1] in ("Flood", "Beetle grub", "Earthworm")


def test_a_restart_does_not_note_a_flood_twice():
    sign, col = SG.Sign(), colony()
    look(sign, col)
    col.flood = NS()
    look(sign, col)
    again = SG.Sign(sign.news)
    look(again, col)
    assert [n["text"] for n in again.news] == ["Flood in the lowest room"]
    col.flood = None
    look(again, col)
    col.flood = NS()
    look(again, col)
    assert len(again.news) == 2                          # the next flood is news


def test_looks_once_a_second(monkeypatch):
    sign, col, n = SG.Sign(), colony(), []
    monkeypatch.setattr(SG, "_counts", lambda c, real=SG._counts: n.append(1) or real(c))
    for _ in range(40):
        look(sign, col, 0.1)
    assert 3 <= len(n) <= 5


def test_the_list_is_short_and_says_the_day():
    sign = SG.Sign(wall=lambda: NOON)
    for i in range(C.NEWS_MAX + 5):
        sign.note(str(i))
    assert len(sign.news) == C.NEWS_MAX and len(sign.rows()) == C.NEWS_ROWS
    at = time.localtime(NOON)
    clock = f"{at.tm_hour}:{at.tm_min:02d}"
    assert sign.rows()[-1] == (clock, str(C.NEWS_MAX + 4))
    sign.wall = lambda: NOON + 3 * 86400
    assert sign.rows()[-1][0] == time.strftime("%a ", at) + clock


# The board

def test_the_board_swings_only_for_a_threat():
    now = [0.0]
    b = SL.Board(lambda: now[0])
    calm = (SG.CALM, "Winter", "in 3 h")
    first = b.blits(calm, list)
    now[0] = 0.5
    assert b.blits(calm, list) == first         # the same picture: nothing to draw again
    seen = set()
    for i in range(20):
        now[0] = 1 + i * 0.2
        seen.add(id(b.blits(SG.CLOSE_LINE, list)[0][0]))
    assert len(seen) == len(SL.SWING) - 1       # it hangs straight twice in a swing
    now[0] = 1 + SL.SWING_S + 1
    assert b.blits(SG.CLOSE_LINE, list) == [b.poses[0]]


def test_the_list_opens_and_closes():
    now = [0.0]
    b = SL.Board(lambda: now[0])
    line, rows = (SG.CALM, "Winter", "in 3 h"), lambda: [("7:10", "The queen died")]
    b.blits(line, rows)
    x, y = b.box.center
    assert b.hit(x, y) and not b.hit(700, 400)
    b.tap()
    assert len(b.blits(line, rows)) == 2 and b.hit(700, 400)
    b.tap()
    assert len(b.blits(line, rows)) == 1
    b.tap()
    now[0] = 31.0
    assert len(b.blits(line, rows)) == 1 and not b.hit(700, 400)
    assert b.blits(None, rows) == [] and not b.hit(x, y)


def module(tmp_path, **kw):
    pygame.display.init()
    clock = [0.0]
    m = load_module("antfarm", {"seed": 5, "save_path": str(tmp_path / "save.json"),
                                "location": {"lat": 50.0, "lon": 8.0},
                                "sky_at": datetime(2026, 6, 21, 12, tzinfo=timezone.utc), **kw})
    m.mono = m.board.mono = lambda: clock[0]
    m.start()
    return m, clock


def test_a_tap_on_the_sign_drops_no_food(tmp_path):
    m, _ = module(tmp_path)
    s = pygame.Surface((800, 480))
    m.update(0.1)
    m.draw(s)
    assert m.board.box is not None
    m.handle_touch(*m.board.box.center)
    assert m.board.opened is not None and m.drop_at is None
    mode = m.camera.mode
    m.handle_gesture("double_tap", *m.board.box.center)
    assert m.camera.mode == mode
    m.handle_touch(600, 300)            # closes the list
    assert m.board.opened is None and m.drop_at is None
    m.handle_touch(600, 300)
    assert m.drop_at is not None


def test_news_is_saved_and_outlives_the_colony(tmp_path):
    m, _ = module(tmp_path)
    m.update(0.1)
    m.sign.note("Spider: driven off")
    m.end_colony()
    m.new_world(9, 2)
    m.save()
    again, _ = module(tmp_path)
    assert [n["text"] for n in again.sign.news] == ["Spider: driven off", "The colony died out",
                                                    "A new queen flew in"]


def test_a_save_from_before_has_no_news():
    assert state.news_of({}) == []
