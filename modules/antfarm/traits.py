"""World traits: rolled once from the world seed on their own stream, saved with the colony."""
import random

from . import config as C


def base():
    """Today's constants: a world without rolled traits."""
    return {"exit_at": list(C.EXIT_AT), "climb_p": C.CLIMB_P, "follow_climb": 1.0,
            "pantry_base": C.PANTRY_ROWS[0], "pantry_hw": C.PANTRY_HALF[0],
            "gallery_depth": C.GALLERY_DEPTH, "grow_exp": float(C.GROW_EXP),
            "lay_pace": 1.0, "scout_p": C.SCOUT_P, "trip_len": 1.0, "keen_share": C.KEEN_SHARE}


def roll(seed):
    """Deterministic traits from the seed; draws in a fixed order (block 7 appends)."""
    r = random.Random(seed ^ 0x7A175)
    n = r.choices(range(len(C.TRAIT_EXIT_WEIGHTS)), weights=C.TRAIT_EXIT_WEIGHTS)[0]
    at = []
    for k in range(n):
        at.append(r.randint(*C.TRAIT_EXIT_FIRST) if k == 0 else at[-1] + r.randint(*C.TRAIT_EXIT_STEP))
    t = {"exit_at": at,
            "climb_p": r.uniform(*C.TRAIT_CLIMB_P),
            "follow_climb": r.uniform(*C.TRAIT_FOLLOW_CLIMB),
            "pantry_base": r.randint(*C.TRAIT_PANTRY_BASE),
            "pantry_hw": r.randint(*C.TRAIT_PANTRY_HW),
            "gallery_depth": r.randint(*C.TRAIT_GALLERY_DEPTH),
            "grow_exp": r.uniform(*C.TRAIT_GROW_EXP)}
    t["lay_pace"] = r.uniform(*C.TRAIT_LAY_PACE)
    t["scout_p"] = r.uniform(*C.TRAIT_SCOUT_P)
    t["trip_len"] = r.uniform(*C.TRAIT_TRIP_LEN)
    t["keen_share"] = r.uniform(*C.TRAIT_KEEN_SHARE)
    return t


def fill(saved, seed):
    """Saved values win; keys missing from the save come from the roll (or base)."""
    t = roll(seed) if C.TRAITS_ON else base()
    t.update(saved or {})
    t["exit_at"] = [int(v) for v in t["exit_at"]]
    return t


def line(t):
    return " ".join("%s=%s" % (k, ("%.3f" % v) if isinstance(v, float) else v)
                    for k, v in sorted(t.items()))
