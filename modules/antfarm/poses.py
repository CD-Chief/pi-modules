"""Worker poses (phase 12 block 1): which standing workers in view wave an antenna, clean
it, rest low or groom a nestmate, and which pose frame each shows now. Draw only: the
caller keeps the state dict and an rng that is not the colony's. No pygame here."""

from . import config as C

IDLE = ((None, 0.8), ("up", 0.27), (None, 0.4), ("fwd", 0.33), ("tap", 0.2), ("fwd", 0.13),
        ("tap", 0.2), ("fwd", 0.2))
CLEAN = (("c1", 0.2), ("c2", 0.2), ("c1", 0.2), ("c2", 0.2), ("c3", 0.2), ("c1", 0.2),
         ("c2", 0.2), ("dip", 0.27), ("c1", 0.2), ("c2", 0.2))
GROOMER = (("gdown", 0.27), (None, 0.2)) * 4
LIFT_S = 0.67


def _total(seq):
    return sum(d for _, d in seq)


SEQ = {"idle": IDLE, "clean": CLEAN, "groom": GROOMER}
LEN = {k: _total(v) for k, v in SEQ.items()}

# entry: (kind, start, until, ant, x, y, normal, face, lift_at)
KIND, START, UNTIL, ANT, X, Y, NORMAL, FACE, LIFT = range(9)


def eligible(a):
    """Standing, born, free: may show a pose."""
    return (a.kind == "worker" and a.role != "test" and not a.small and a.carrying is None
            and a.climb == 0 and a.share_t <= 0 and a.normal != (0, 0)
            and (a.pause > 0 or a.task == "rest"))


def _resting_floor(a):
    return a.task == "rest" and a.normal == (0, -1)


def _still_ok(e, a):
    if (a.x, a.y, a.normal) != (e[X], e[Y], e[NORMAL]) or not eligible(a):
        return False
    if e[KIND] in ("low", "groom", "groomed"):
        return _resting_floor(a)
    return True


def _entry(kind, now, until, a, face=None, lift=0.0):
    return (kind, now, until, a, a.x, a.y, a.normal, face, lift)


def _counts(act):
    anim = sum(1 for e in act.values() if e[KIND] != "low")
    low = len(act) - anim
    return anim, low


def pick(state, ants, now, rng, view):
    """Drop ended entries, and every POSE_CHECK_S start new ones. view is (x, y, w, h) in
    frame px. Returns the entries {id(ant): entry}."""
    act = state.setdefault("act", {})
    for k in [k for k, e in act.items() if e[UNTIL] <= now or not _still_ok(e, e[ANT])]:
        del act[k]
    if now < state.get("next", 0.0):
        return act
    state["next"] = now + C.POSE_CHECK_S
    lo, hi = view[0] - C.POSE_MARGIN_PX, view[0] + view[2] + C.POSE_MARGIN_PX
    cand = [a for a in ants if lo <= 2 * a.x <= hi and eligible(a)]
    if not cand:
        return act
    rng.shuffle(cand)
    anim, low = _counts(act)
    kinds = [k for k, _ in C.POSE_KIND_W]
    weights = [w for _, w in C.POSE_KIND_W]
    p_pose = C.POSE_RATE * C.POSE_CHECK_S
    for a in cand:
        k = id(a)
        e = act.get(k)
        if e is not None and e[KIND] != "low":
            continue
        rest_floor = _resting_floor(a)
        if rest_floor and anim + 2 <= C.POSE_MAX and rng.random() < C.GROOM_P:
            mates = [b for b in cand if b is not a and _resting_floor(b) and b.y == a.y
                     and 6 <= abs(b.x - a.x) <= C.GROOM_CELLS
                     and act.get(id(b), (None,))[KIND] in (None, "low")]
            if mates:
                b = rng.choice(mates)
                until = now + LEN["groom"]
                if e is not None:
                    low -= 1
                if id(b) in act:
                    low -= 1
                act[k] = _entry("groom", now, until, a, 0 if b.x > a.x else 4)
                act[id(b)] = _entry("groomed", now, until, b, 0 if a.x > b.x else 4)
                anim += 2
                continue
        if e is not None:
            continue
        if rest_floor and low < C.POSE_LOW_MAX and rng.random() < C.POSE_LOW_P:
            dur = rng.uniform(*C.POSE_LOW_S)
            lift = now + rng.uniform(0.5, max(0.5, dur - LIFT_S))
            act[k] = _entry("low", now, now + dur, a, None, lift)
            low += 1
            continue
        if anim < C.POSE_MAX and rng.random() < p_pose:
            kind = rng.choices(kinds, weights)[0]
            act[k] = _entry(kind, now, now + LEN[kind], a)
            anim += 1
    return act


def frame(entry, now):
    """The pose frame name the entry shows at now; None is the ordinary sprite."""
    kind = entry[KIND]
    if now >= entry[UNTIL]:
        return None
    if kind == "low":
        return "low2" if entry[LIFT] <= now < entry[LIFT] + LIFT_S else "low"
    if kind == "groomed":
        return "up"
    t = now - entry[START]
    for name, d in SEQ[kind]:
        if t < d:
            return name
        t -= d
    return None


def sig(state, now):
    """(id, frame) of the entries that show a pose now, sorted: changes when a shown frame does."""
    out = []
    for k, e in state.get("act", {}).items():
        f = frame(e, now)
        if f is not None:
            out.append((k, f))
    return tuple(sorted(out))
