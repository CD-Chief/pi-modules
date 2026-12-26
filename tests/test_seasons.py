"""The season clock and how the colony lives through winter (phase 14 block 1)."""
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import seasons as SE
from modules.antfarm import state as ST
from modules.antfarm import world as W
from modules.antfarm.colony import Colony

from test_shelter import colony

# day of the year each season starts on, counted from spring
SPRING, SUMMER, AUTUMN, WINTER = 0, 82, 230, 316


@pytest.fixture(autouse=True)
def seasons_on(seasons_off, monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def t_of(doy):
    """Colony sim s at which day doy of the year is first reached."""
    return (doy - C.SEASON_START_D) % 365 * C.LIFE_DAY_S


def set_day(col, doy):
    col.t = t_of(doy)


# The clock

def test_lengths_add_up_to_a_year():
    assert sum(n for _, n in C.SEASON_DAYS) == 365


def test_start_is_the_first_day_of_summer():
    assert SE.at(0.0) == ("summer", 0.0, 1)


@pytest.mark.parametrize("before,after", [("spring", "summer"), ("summer", "autumn"),
                                          ("autumn", "winter"), ("winter", "spring")])
def test_boundaries(before, after):
    start = {"summer": SUMMER, "autumn": AUTUMN, "winter": WINTER, "spring": SPRING}[after]
    t = t_of(start) or 365 * C.LIFE_DAY_S
    assert SE.at(t - 1.0)[0] == before
    assert SE.at(t + 1.0)[0] == after


def test_year_turns_at_day_283():
    assert SE.at(282.9 * C.LIFE_DAY_S)[::2] == ("winter", 1)
    assert SE.at(283.1 * C.LIFE_DAY_S)[::2] == ("spring", 2)


def test_off_is_always_summer(monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", False)
    assert SE.at(t_of(WINTER) + 1.0) == ("summer", 0.0, 1)
    assert not SE.holding(t_of(WINTER) + 1.0)


def test_holding_starts_30_days_before_winter():
    assert not SE.holding(t_of(WINTER - 30) - 1.0)
    assert SE.holding(t_of(WINTER - 30) + 1.0)
    assert SE.holding(t_of(WINTER) + 1.0)
    assert not SE.holding(t_of(SPRING) + 1.0)


def test_a_sealed_nest_is_not_put_into_winter():
    col = Colony(W.World(3), random.Random(3))
    set_day(col, WINTER + 1)
    col.update(0.5)
    assert col.season == "winter" and not col.winter and not col.hold and col.pace == 1.0


def test_season_survives_a_save(monkeypatch):
    w, col = colony(monkeypatch)
    set_day(col, WINTER + 1)
    col.update(0.5)
    again = ST.colony_from_dict(ST.colony_to_dict(col), W.World.from_state(w.to_state()))
    again.update(0.5)
    assert (again.season, again.winter, again.hold, again.pace) == ("winter", True, True, 0.1)
    s = again.stats()
    assert s["season"] == "winter" and s["year"] == 1 and 1.0 <= s["season_d"] < 2.0
