"""Food passed mouth to mouth (trophallaxis, phase 9 block 1), no pygame.

Once a sim second, workers below ground meet the nestmates beside them. An ant with
honeydew in its crop feeds the hungriest one it touches; a hungry ant on its way to eat
asks one it touches. Each ant only senses the ants next to it."""
from . import config as C
from . import winged as WG


def _face(a, b):
    """a faces b: by x, or by y when they share a column."""
    dx, dy = b.x - a.x, b.y - a.y
    if dx:
        a.dir = 0 if dx > 0 else 4
        a.hface = 1 if dx > 0 else -1
    else:
        a.dir = 2 if dy > 0 else 6
        a.vface = 1 if dy > 0 else -1
    a.heading = a.dir
    a.frame = 0


def _hold(a, b, t, food):
    for x, y in ((a, b), (b, a)):
        x.share_t = t
        x.share_food = food
        _face(x, y)


def transfer(col, d, r):
    """Donor d feeds recipient r; both stand still for SHARE_S."""
    carrier = d.carrying == "crop"
    got = min(d.crop, C.MEAL_FOOD * r.hunger)
    d.crop -= got
    r.hunger = max(0.0, r.hunger - got / C.MEAL_FOOD)
    kept = 0.0
    if d.crop >= C.SHARE_MIN and r.role not in ("forage", "winged") and r.carrying != "crop":
        kept = min(d.crop, C.CROP_KEEP)
        d.crop -= kept
        r.crop += kept
    col.food_used += got
    if carrier:
        col.food_in += got + kept
    if r.task == "eat" and r.hunger < C.EAT_AT:
        r.task = ""
    _hold(d, r, C.SHARE_S, True)
    col.shares += 1
    col.share_food += got + kept
    if r.role != "forage":
        col.share_others += got
    col.events.emit("share", d.x, d.y, d)


def step(col, dt):
    """The contact pass, every SHARE_CHECK_S. True when any ant started a share or ask."""
    col.share_acc += dt
    if col.share_acc < C.SHARE_CHECK_S:
        return False
    col.share_acc = col.share_acc % C.SHARE_CHECK_S
    if col.nest is None:
        return False
    surf = col.world.surface
    waiting = col.winged if getattr(col, "winged", None) and WG.fed(col) else ()
    ants = [a for a in [*col.workers, *waiting]
            if a.role != "test" and a.share_t <= 0 and a.held is None and a.emerge <= 0
            and a.pot is None
            and a.task not in ("plug", "unplug", "alarm", "attack",
                               "grip", "report", "rescue") and a.y >= surf[a.x]]
    if len(ants) < 2:
        return False
    sx, sy = C.SHARE_DX, C.SHARE_DY
    buckets = {}
    for a in ants:
        buckets.setdefault((a.x // sx, a.y // sy), []).append(a)
    busy = set()

    def near(a):
        bx, by = a.x // sx, a.y // sy
        for i in (bx - 1, bx, bx + 1):
            for j in (by - 1, by, by + 1):
                for b in buckets.get((i, j), ()):
                    if (b is not a and id(b) not in busy
                            and abs(b.x - a.x) <= sx and abs(b.y - a.y) <= sy):
                        yield b

    changed = False
    for d in ants:
        if d.crop < C.SHARE_MIN or id(d) in busy:
            continue
        best = None
        for b in near(d):
            if b.hunger >= C.SHARE_AT and (best is None or b.hunger > best.hunger):
                best = b
        if best is not None:
            busy.add(id(d))
            busy.add(id(best))
            transfer(col, d, best)
            changed = True
    for a in ants:
        if a.task != "eat" or a.asks <= 0 or id(a) in busy:
            continue
        b = next(near(a), None)
        if b is None:
            continue
        busy.add(id(a))
        busy.add(id(b))
        a.asks -= 1
        col.asks += 1
        if b.crop >= C.SHARE_MIN and a.hunger >= C.SHARE_AT:
            transfer(col, b, a)
        else:
            _hold(a, b, C.ASK_S, False)
        changed = True
    return changed
