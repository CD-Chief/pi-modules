"""Worker roles by a response-threshold rule (no pygame). decide() is the one colony hook."""
from . import config as C

TASKS = ("nurse", "dig", "forage")


def age_days(ant):
    return ant.age / C.LIFE_DAY_S


def plug_solid_share(colony):
    n = colony.nest
    if n is None or not n.plug:
        return 0.0
    w = colony.world
    return sum(1 for c in n.plug if w.is_solid(*c)) / len(n.plug)


def decide(colony):
    """Stimuli in 0 to 1 for each task, from what the colony looks like now."""
    q, n = colony.queen, colony.nest
    workers = [a for a in colony.workers if a.role != "test"]
    dig = 0.0
    if (n is not None and q.phase in ("sealed", "colony")
            and any(age_days(a) >= C.OPEN_AGE_D for a in workers)):
        dig = plug_solid_share(colony)
    hungry = sum(1 for b in colony.brood if b["stage"] == "larva" and b["fed"] < 1.0)
    nurses = sum(1 for a in workers if a.role == "nurse")
    nurse = min(1.0, hungry / (C.NURSE_LARVAE * max(1, nurses)))
    forage = 0.0
    if n is not None and getattr(n, "opened", False):
        forage = max(0.0, 1.0 - colony.food / C.FOOD_MAX)
    return {"nurse": nurse, "dig": dig, "forage": forage}


def prefs(days):
    if days < C.NURSE_AGE_D:
        return ("nurse", "dig", "forage")
    if days < C.DIG_AGE_D:
        return ("dig", "nurse", "forage")
    return ("forage", "dig", "nurse")


def engage(s, theta):
    d = s * s + theta * theta
    return s * s / d if d > 0 else 0.0


def pick_role(ant, stim, rng):
    for i, task in enumerate(prefs(age_days(ant))):
        theta = C.THETA_PREF if i == 0 else C.THETA_OTHER
        if rng.random() < engage(stim.get(task, 0.0), theta):
            return task
    return "idle"
