"""Worker roles by a response-threshold rule (no pygame). decide() is the one colony hook."""
from . import config as C
from . import store as ST
from .brood import wants_now
from .rooms import has_work
from .seasons import indoors

TASKS = ("nurse", "dig", "forage", "clean")


def age_days(ant):
    return ant.age / C.LIFE_DAY_S


def enough(workers, n):
    """Whether there are at least n born workers (stops counting there)."""
    if len(workers) < n:
        return False
    for a in workers:
        if n <= 0:
            break
        if a.role != "test":
            n -= 1
    return n <= 0


def plug_solid_share(colony):
    n = colony.nest
    if n is None or not n.plug:
        return 0.0
    w = colony.world
    return sum(1 for c in n.plug if w.is_solid(*c)) / len(n.plug)


def on_midden(it, surface):
    """Refuse dropped above ground (it decays there)."""
    return (it["kind"] in C.REFUSE and it.get("dumped", False)
            and it["y"] < surface[it["x"]])


def outings(col):
    """Nobody has to stay in: a cleaner may go out for a body."""
    return not (indoors(col) or getattr(col, "rain_plug", False))


def refuse_inside(col):
    """Refuse below the surface the cleaners should carry out: not yet dumped, or any
    once the nest is open (refuse waiting at the corner while sealed). Also the bodies
    the spider left outside near the nest (fallen), while nobody has to stay in."""
    w, n = col.world, col.nest
    opened = n is not None and n.opened
    out = opened and outings(col)
    wet = getattr(col, "flood_cells", ())
    return [it for it in col.items
            if it["kind"] in C.REFUSE and not it.get("queen", False)
            and (it["x"], it["y"]) not in wet
            and ((it["y"] >= w.surface[it["x"]] and (opened or not it.get("dumped", False)))
                 or (out and it.get("fallen", False)))]


def decide(colony):
    """Stimuli in 0 to 1 for each task, from what the colony looks like now."""
    q, n = colony.queen, colony.nest
    workers = [a for a in colony.workers if a.role != "test"]
    dig = 0.0
    if n is not None and q.phase in ("sealed", "colony", "dead"):
        share = plug_solid_share(colony)
        if getattr(colony, "rain_plug", False):
            dig = 0.0                   # spoil cannot go out while the rain plug is in
        elif share > 0:
            if any(age_days(a) >= C.OPEN_AGE_D for a in workers):
                dig = share
        elif n.burrow() is not None and colony.fill_target() is not None:
            dig = max(C.BURROW_STIM, C.DIG_ROOM_STIM if has_work(colony.world, n) else 0.0)
        elif has_work(colony.world, n):
            dig = C.DIG_ROOM_STIM
        elif n.spurs and colony.fill_target() is not None:
            dig = C.BACKFILL_STIM
    winter = getattr(colony, "winter", False)
    hungry = sum(1 for b in colony.brood if wants_now(b, winter))
    nurses = sum(1 for a in workers if a.role == "nurse")
    nurse = min(1.0, hungry / (C.NURSE_LARVAE * max(1, nurses)))
    if n is not None and getattr(n, "opened", False):
        for x in [q] + list(getattr(colony, "extra_queens", ())):
            if x.phase == "colony":
                nurse = max(nurse, (C.QUEEN_FEED_AT - x.reserve) / C.QUEEN_FEED_AT)
    forage = 0.0
    if n is not None and getattr(n, "opened", False):
        forage = max(C.FORAGE_BASE, 1.0 - colony.food / ST.cap(colony))
        if indoors(colony):
            forage = 0.0
    clean = min(1.0, len(refuse_inside(colony)) / C.CLEAN_N) if n is not None else 0.0
    if winter:
        dig = forage = clean = 0.0
    return {"nurse": nurse, "dig": dig, "forage": forage, "clean": clean}


def prefs(days):
    if days < C.NURSE_AGE_D:
        return ("nurse", "dig", "clean", "forage")
    if days < C.DIG_AGE_D:
        return ("dig", "clean", "nurse", "forage")     # middle-aged undertakers
    return ("forage", "clean", "dig", "nurse")


def engage(s, theta):
    d = s * s + theta * theta
    return s * s / d if d > 0 else 0.0


def pick_role(ant, stim, rng):
    for i, task in enumerate(prefs(age_days(ant))):
        theta = C.THETA_PREF if i == 0 else C.THETA_OTHER
        if task == "dig":
            theta = C.THETA_KEEN if ant.keen else theta * C.KEEN_SLACK
        if rng.random() < engage(stim.get(task, 0.0), theta):
            return task
    return "idle"
