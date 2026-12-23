"""Judge a whole-life run from a stats.jsonl file: the first colony grows, levels off,
has no hunger spiral, stays under the safety limit, its queen dies of age, it ends and a
new world starts. Prints one PASS or FAIL line per check; exits 1 if any fails.
Standard library only.

Usage: python3 tools/lifecycle.py STATS
(rotated parts beside it, STATS.1 and up with the same extension, are read first)
"""
import json
import os
import sys

WINDOW_START_D = 250.0      # colony day the levelling window starts
WINDOW_MIN_D = 60.0         # the window (to the queen's death) must be this long
PEAK_MIN = 40               # grows: m_peak at least this
LEVEL_MEAN = (45.0, 75.0)   # levels off: mean workers in the window
HALVES_DIFF = 0.30          # levels off: the halves' means differ by under this share (owner, 2026-12-23)
HUNGER_SHARE = 0.10         # worker hunger deaths at most this share of born workers
LARVAE_SHARE = 0.25         # dead larvae at most this share of eggs laid
SPAN_D = 10.0               # no span of this many days in the window with ...
SPAN_HUNGER = 5             # ... more than this many worker hunger deaths
COLONY_MAX = 120            # the safety limit, as config.COLONY_MAX


def parts(path):
    """The rotated files (stats.N.jsonl, oldest first) then path itself."""
    base, ext = os.path.splitext(path)
    old = []
    i = 1
    while os.path.exists(f"{base}.{i}{ext}"):
        old.append(f"{base}.{i}{ext}")
        i += 1
    return old[::-1] + [path]


def load(path):
    rows = []
    for p in parts(path):
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def num(r, k):
    v = r.get(k, 0)
    return v if isinstance(v, (int, float)) else 0


def window(first):
    """Rows of the first colony from WINDOW_START_D while the queen lives."""
    return [r for r in first if num(r, "m_queen_age_d") >= WINDOW_START_D
            and r.get("m_queen") != "dead"]


def checks(rows):
    """[(name, ok, detail)] for the run in rows."""
    first = [r for r in rows if r.get("m_colony_n") == 1]
    out = []
    if not first:
        return [("rows", False, "no rows with m_colony_n 1")]
    last = first[-1]
    win = window(first)
    span = (num(win[-1], "m_queen_age_d") - num(win[0], "m_queen_age_d")) if win else 0.0
    out.append(("window", span >= WINDOW_MIN_D,
                f"days {WINDOW_START_D:g} to {WINDOW_START_D + span:g}, {span:.1f} days "
                f"(need {WINDOW_MIN_D:g})"))

    peak = max(num(r, "m_peak") for r in first)
    out.append(("grows", peak >= PEAK_MIN, f"peak {peak} (need {PEAK_MIN})"))

    if win:
        mean = sum(num(r, "m_workers") for r in win) / len(win)
        mid = num(win[0], "m_queen_age_d") + span / 2
        a = [num(r, "m_workers") for r in win if num(r, "m_queen_age_d") < mid]
        b = [num(r, "m_workers") for r in win if num(r, "m_queen_age_d") >= mid]
        ma = sum(a) / len(a) if a else 0.0
        mb = sum(b) / len(b) if b else 0.0
        diff = abs(ma - mb) / max(ma, mb) if max(ma, mb) > 0 else 0.0
        ok = LEVEL_MEAN[0] <= mean <= LEVEL_MEAN[1] and diff < HALVES_DIFF and a and b
        out.append(("levels off", bool(ok),
                    f"mean workers {mean:.1f} (need {LEVEL_MEAN[0]:g} to {LEVEL_MEAN[1]:g}), "
                    f"halves {ma:.1f} and {mb:.1f}, differ {diff:.0%} "
                    f"(need under {HALVES_DIFF:.0%})"))
    else:
        out.append(("levels off", False, "no rows in the window"))

    hunger, born = num(last, "m_deaths_hunger"), num(last, "m_born")
    larvae, laid = num(last, "m_dead_larvae"), num(last, "m_laid")
    worst, j = 0, 0
    for i, r in enumerate(win):
        while j < len(win) and num(win[j], "m_queen_age_d") - num(r, "m_queen_age_d") <= SPAN_D:
            j += 1
        worst = max(worst, num(win[j - 1], "m_deaths_hunger") - num(r, "m_deaths_hunger"))
    ok = hunger <= HUNGER_SHARE * born and larvae <= LARVAE_SHARE * laid and worst <= SPAN_HUNGER
    out.append(("no hunger spiral", ok,
                f"hunger deaths {hunger} of {born} born (need at most {HUNGER_SHARE:.0%}), "
                f"dead larvae {larvae} of {laid} laid (need at most {LARVAE_SHARE:.0%}), "
                f"most in {SPAN_D:g} days {worst} (need at most {SPAN_HUNGER})"))

    most = max(num(r, "m_workers") + num(r, "m_eggs") + num(r, "m_larvae") + num(r, "m_pupae")
               for r in first)
    out.append(("under the safety limit", most < COLONY_MAX,
                f"most workers plus brood {most} (limit {COLONY_MAX})"))

    dead = [r for r in first if r.get("m_queen") == "dead"]
    age_ok = any(num(r, "m_queen_age_d") >= num(r, "m_queen_life_d") - 1 for r in dead)
    if dead:
        d = dead[0]
        detail = f"dead at day {num(d, 'm_queen_age_d'):g} of {num(d, 'm_queen_life_d'):g}"
    else:
        detail = "the queen never died"
    out.append(("the queen dies of age", age_ok, detail))

    ended = any(r.get("m_ended") for r in first)
    out.append(("the colony ends", ended, "ended" if ended else "never ended"))

    second = any(r.get("m_colony_n") == 2 for r in rows)
    out.append(("a new world starts", second,
                "colony 2 seen" if second else "no row with m_colony_n 2"))
    return out


def main(argv):
    if len(argv) != 2:
        print("usage: python3 tools/lifecycle.py STATS")
        return 2
    results = checks(load(argv[1]))
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
