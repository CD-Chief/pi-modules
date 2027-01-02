"""Worker poses (phase 12 block 1): which standing workers in view wave an antenna, clean
it, rest low or groom a nestmate, and which pose frame each shows now. Draw only: the
caller keeps the state dict and an rng that is not the colony's. No pygame here."""

from . import config as C
from .workers import court_slot, queen_of

IDLE = ((None, 0.8), ("up", 0.27), (None, 0.4), ("fwd", 0.33), ("tap", 0.2), ("fwd", 0.13),
        ("tap", 0.2), ("fwd", 0.2))
CLEAN = (("c1", 0.2), ("c2", 0.2), ("c1", 0.2), ("c2", 0.2), ("c3", 0.2), ("c1", 0.2),
         ("c2", 0.2), ("dip", 0.27), ("c1", 0.2), ("c2", 0.2))
GROOMER = (("gdown", 0.27), (None, 0.2)) * 4
LIFT_S = 0.67

# Queen and brood (phase 12 block 2). Sequences at 15 fps from the look sheet.
LAY_PULSE = (("q_sqz", 0.27), ("q_tip", 0.33), ("q_sqz", 0.27), ("q_tip", 0.4))
Q_CLEAN = (("q_c1", 0.2), ("q_c2", 0.2), ("q_c1", 0.2), ("q_c2", 0.2), ("q_cdip", 0.33),
           ("q_c1", 0.2), ("q_c2", 0.2))
TEND = ((None, 0.4), ("gdown", 0.27), (None, 0.2), ("gdown", 0.27), (None, 0.2),
        ("gdown", 0.27), (None, 2.4))
FPS = 15


def _total(seq):
    return sum(d for _, d in seq)


SEQ = {"idle": IDLE, "clean": CLEAN, "groom": GROOMER}
LEN = {k: _total(v) for k, v in SEQ.items()}
LAY_PULSE_LEN = _total(LAY_PULSE)
Q_CLEAN_LEN = _total(Q_CLEAN)
TEND_LEN = _total(TEND)

# entry: (kind, start, until, ant, x, y, normal, face, lift_at); a "tear" entry keeps the
# callow it bites at in the last slot, a "tend" entry loops TEND from its start.
KIND, START, UNTIL, ANT, X, Y, NORMAL, FACE, LIFT = range(9)


def eligible(a):
    """Standing, born, free: may show a pose."""
    return (a.kind == "worker" and a.role != "test" and not a.small and a.carrying is None and getattr(a, "pot", None) is None
            and a.climb == 0 and a.share_t <= 0 and a.sip <= 0 and a.normal != (0, 0)
            and (a.pause > 0 or a.task == "rest"))


def _resting_floor(a):
    return a.task == "rest" and a.normal == (0, -1)


def _still_ok(e, a):
    if (a.x, a.y, a.normal) != (e[X], e[Y], e[NORMAL]):
        return False
    if e[KIND] == "tend":
        return a.task == "court"
    if not eligible(a):
        return False
    if e[KIND] == "tear":
        return e[LIFT].emerge > 0
    if e[KIND] in ("low", "groom", "groomed"):
        return _resting_floor(a)
    return True


def _entry(kind, now, until, a, face=None, lift=0.0):
    return (kind, now, until, a, a.x, a.y, a.normal, face, lift)


OUTSIDE_CAP = ("tend", "tear")      # these do not count toward POSE_MAX


def _counts(act):
    anim = sum(1 for e in act.values() if e[KIND] != "low" and e[KIND] not in OUTSIDE_CAP)
    low = sum(1 for e in act.values() if e[KIND] == "low")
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
    if kind == "tend":
        return _seq_at(TEND, (now - entry[START]) % TEND_LEN)
    if kind == "tear":
        return nurse_frame(entry[LIFT])
    t = now - entry[START]
    for name, d in SEQ[kind]:
        if t < d:
            return name
        t -= d
    return None


def _seq_at(seq, t):
    for name, d in seq:
        if t < d:
            return name
        t -= d
    return seq[-1][0]


def _queen_ok(q):
    return (q.kind == "queen" and q.phase not in ("flying", "dead") and not q.winged
            and q.normal != (0, 0))


def queen_frame(q, now, state, rng, key=""):
    """The queen's pose frame: the laying pulse read from her own timer, or a cleaning run
    now and then while she rests. None is her ordinary sprite. key keeps the entries of
    another queen apart."""
    act, nxt = "queen" + key, "qnext" + key
    if not _queen_ok(q):
        state.pop(act, None)
        return None
    if q.task == "lay":
        state.pop(act, None)
        if q.timer < 0 or q.timer > LAY_PULSE_LEN:
            return None
        return _seq_at(LAY_PULSE, LAY_PULSE_LEN - q.timer)
    if q.task != "rest":
        state.pop(act, None)
        return None
    key = (q.x, q.y, q.normal, q.task)
    cur = state.get(act)
    if cur is not None:
        if cur[2] != key or now >= cur[1]:
            del state[act]
        else:
            return _seq_at(Q_CLEAN, now - cur[0])
    if now >= state.get(nxt, 0.0):
        state[nxt] = now + C.POSE_CHECK_S
        if rng.random() < C.QPOSE_RATE * C.POSE_CHECK_S:
            state[act] = (now, now + Q_CLEAN_LEN, key)
            return Q_CLEAN[0][0]
    return None


def tend_pick(state, col, now, rng, view=None):
    """Court tenders standing in their slot loop the TEND grooming, each from a random
    offset so they are out of step. Entries end when the tender moves or leaves court."""
    act = state.setdefault("act", {})
    if now < state.get("tnext", 0.0):
        return act
    state["tnext"] = now + C.POSE_CHECK_S
    ranks = {}
    lo = hi = None
    if view is not None:
        lo, hi = view[0] - C.POSE_MARGIN_PX, view[0] + view[2] + C.POSE_MARGIN_PX
    for a in col.workers:
        if a.task != "court":
            continue
        whom = getattr(a, "whom", 0)
        rank = ranks.get(whom, 0)
        q = queen_of(col, whom) if whom else None       # None: the founding queen
        gone = whom and q is None
        slot = court_slot(col, rank, q) if not gone and rank < C.COURT_N[1] else None
        ranks[whom] = rank + 1
        if (slot is None or (a.x, a.y) != slot or id(a) in act or a.small or a.role == "test"
                or a.carrying is not None or a.normal == (0, 0)):
            continue
        if lo is not None and not lo <= 2 * a.x <= hi:
            continue
        act[id(a)] = _entry("tend", now - rng.uniform(0, TEND_LEN), float("inf"), a)
    return act


def emerge_frame(a):
    """(stage, out, callow, tearing) of a worker coming out, from its emerge countdown:
    stage "cocoon", "out" (the front `out` of 14 steps shows) or "free"; callow is the frame
    name (base, walk2, up). Matches the look sheet at 15 fps."""
    k = max(0, min(int(C.EMERGE_S * FPS) - 1, int((C.EMERGE_S - a.emerge) * FPS)))
    out = 0 if k < 20 else min(14, (k - 20) // 3 + 1)
    kicking = 20 <= k < 70
    callow = "walk2" if kicking and (k // 2) % 2 else "base"
    if k < 20:
        stage = "cocoon"
    elif out < 14:
        stage = "out"
    else:
        stage = "free"
        if not kicking and (k // 6) % 2 == 0:
            callow = "up"
    tearing = k < 20 or (20 <= k < 56 and (k // 3) % 2 == 0)
    return stage, out, callow, tearing


def nurse_frame(callow_ant):
    k = max(0, min(int(C.EMERGE_S * FPS) - 1, int((C.EMERGE_S - callow_ant.emerge) * FPS)))
    _, _, _, tearing = emerge_frame(callow_ant)
    return "gdown" if tearing and (k // 2) % 2 == 0 else None


def _head_side(a):
    if a.dir == 0:
        return 1
    if a.dir == 4:
        return -1
    return 1 if getattr(a, "hface", 1) > 0 else -1


def nurse_pick(state, emerging, ants, now):
    """A standing worker on the callow's head side, 1 to NURSE_CELLS columns away, bites at
    the cocoon while it comes out: the nearest one on the same row and floor."""
    act = state.setdefault("act", {})
    if not emerging:
        return act
    served = {id(e[LIFT]) for e in act.values() if e[KIND] == "tear"}
    for c in emerging:
        if id(c) in served or c.emerge <= 0 or c.normal == (0, 0):
            continue
        side = _head_side(c)
        best, best_d = None, None
        for a in ants:
            if a is c or id(a) in act or a.y != c.y or a.normal != c.normal or not eligible(a):
                continue
            d = (a.x - c.x) * side
            if 1 <= d <= C.NURSE_CELLS and (best is None or d < best_d):
                best, best_d = a, d
        if best is not None:
            act[id(best)] = _entry("tear", now, float("inf"), best,
                                   0 if c.x > best.x else 4, c)
    return act


def sig(state, now):
    """(id, frame) of the entries that show a pose now, sorted: changes when a shown frame does."""
    out = []
    for k, e in state.get("act", {}).items():
        f = frame(e, now)
        if f is not None:
            out.append((k, f))
    return tuple(sorted(out))


# Surface (phase 12 block 3): creature legs and idle moves, aphid shifts and the drop.
CR_WALK = {"springtail": 0.27, "woodlouse": 0.4, "ladybird": 0.27, "beetle": 0.27}
SP_TWITCH = (("base", 0.67), ("ant", 0.13), ("base", 0.2), ("ant", 0.13), ("base", 0.8))
WL_FEEL = (("base", 0.93), ("up", 0.4), ("base", 0.4), ("up", 0.27), ("base", 2.0))
BT_SWEEP = (("base", 0.53), ("up", 0.27), ("base", 0.2), ("dn", 0.27), ("base", 0.2),
            ("up", 0.27), ("base", 2.27))
LB_LIFT = (("base", 1.07), ("lift", 0.2), ("open", 0.27), ("lift", 0.2), ("base", 0.93),
           ("lift", 0.13), ("base", 1.2))
_ANTENNA = {"woodlouse": WL_FEEL, "beetle": BT_SWEEP}
_SHIFTS = ((0, -1), (0, 1), (-1, 0), (1, 0))


def _loop(seq, t):
    return _seq_at(seq, t % _total(seq))


def creature_frame(cr, now, t0):
    """Pose frame name of a passing creature, or None (unknown kind, gone). t0 is a
    per-creature clock offset so two creatures do not step together."""
    k, st = cr.kind, cr.state
    if k not in CR_WALK or st == "gone":
        return None
    t = now - t0
    leg = int(t / (CR_WALK[k] / 2)) % 2
    if k == "springtail":
        if st == "rest":
            return "crouch" if cr.timer <= C.SP_CROUCH_S else _loop(SP_TWITCH, t)
        if st == "hop":
            return "base"
        return "walk" if leg else "base"
    if k in _ANTENNA:
        f = _loop(_ANTENNA[k], t)
        if not leg:
            return f
        return "walk" if f == "base" else "walk_" + f
    if st == "wait":
        return "open" if cr.timer <= C.LB_OPEN_S else _loop(LB_LIFT, t)
    if st == "fly":
        return "open"
    return "walk" if leg else "base"


def aphid_shift(state, clusters, now, rng, span):
    """state["aph"] = {cluster: (aphid, until, dx, dy)}. clusters is a list of (index,
    aphid count, frame px x); only those within span (lo, hi) shift. Returns the dict."""
    act = state.setdefault("aph", {})
    inside = {ci: n for ci, n, x in clusters if span[0] <= x <= span[1]}
    for ci in [ci for ci, e in act.items() if e[1] <= now or ci not in inside]:
        del act[ci]
    if now - state.get("aph_at", -1e9) < C.POSE_CHECK_S:
        return act
    state["aph_at"] = now
    p = C.APHID_SHIFT_RATE * C.POSE_CHECK_S
    for ci, n in inside.items():
        if ci in act or n < 1:
            continue
        if rng.random() < p:
            dx, dy = rng.choice(_SHIFTS)
            act[ci] = (rng.randrange(n), now + rng.uniform(*C.APHID_SHIFT_S), dx, dy)
    return act


def aphid_drop(cl, stem_i, workers):
    """Index of the aphid nearest a milking worker in the second half of its stroke."""
    for a in workers:
        if a.task == "milk" and a.perch == stem_i and a.climb > 0 \
                and a.climb_t <= C.MILK_S / 2:
            return min(range(len(cl["aphids"])), key=lambda i: abs(-cl["aphids"][i][1] - a.climb))
    return None
