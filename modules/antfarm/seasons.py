"""The season clock (phase 14): a colony year on the colony clock (no pygame)."""
from . import config as C


def at(t):
    """(name, day in the season, year from 1) at t sim s since the colony began."""
    if not C.SEASONS_ON:
        return ("summer", 0.0, 1)
    days = t / C.LIFE_DAY_S + C.SEASON_START_D
    length = sum(n for _, n in C.SEASON_DAYS)
    year, day = int(days // length) + 1, days % length
    for name, n in C.SEASON_DAYS:
        if day < n:
            break
        day -= n
    return (name, day, year)


def holding(t):
    """No laying and no pupating: winter and the last LAY_STOP_D days of autumn."""
    name, day, _ = at(t)
    if name == "winter":
        return True
    return name == "autumn" and day >= dict(C.SEASON_DAYS)["autumn"] - C.LAY_STOP_D


def indoors(col):
    """Nobody goes out: a rain shelter or winter."""
    return getattr(col, "shelter", False) or getattr(col, "winter", False)
