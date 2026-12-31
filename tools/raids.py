"""Headless raid check: restore a save (never written), call a spider several times and
print what each raid did. Seasons are off and the weather dry, so a winter save works too.

Usage: SDL_VIDEODRIVER=dummy python3 tools/raids.py SAVE [--raids 8] [--json PATH]
"""
import argparse
import gzip
import json
import os
import statistics
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DT = 0.1
LIMIT_S = 600.0


def restore(path):
    from modules.antfarm import config as C
    from modules.antfarm import state
    C.SEASONS_ON = False
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        _, col, _ = state.restore(json.load(f))
    col.set_weather("clear", 0.0, 0.0, 0.0)
    return col


def raid(col):
    """One visit, stepped until the spider is gone and the alarm is over."""
    col.spider_wait = 0.0
    before = col.deaths_spider, col.routs
    t, foes, leaps, left, ticks = 0.0, 0, 0, None, []
    bit = False
    seen = None
    while t < LIMIT_S:
        t0 = time.perf_counter()
        col.update(DT)
        ticks.append((time.perf_counter() - t0) * 1000)
        t += DT
        s = col.spider
        if s is not None:
            seen = s
            foes = max(foes, len(s.foes))
            leaps = s.leaps
            bit = bit or s.nerve < 1.0
        elif seen is not None:
            if left is None:
                left = t
            if not col.alarms and not any(a.task in ("alarm", "attack") for a in col.workers):
                break
    return {"leaps": leaps, "kills": col.deaths_spider - before[0], "foes": foes,
            "bit": bit, "fled": col.routs > before[1],
            "alarm_after_s": round(t - left, 1) if left is not None else None,
            "tick_mean_ms": round(statistics.mean(ticks), 2),
            "tick_worst_ms": round(max(ticks), 2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("save")
    ap.add_argument("--raids", type=int, default=8)
    ap.add_argument("--json")
    args = ap.parse_args()
    col = restore(args.save)
    print(f"{len(col.workers)} workers")
    out = []
    for i in range(args.raids):
        r = raid(col)
        out.append(r)
        print(f"raid {i + 1}: leaps {r['leaps']}, kills {r['kills']}, foes {r['foes']}, "
              f"{'bitten, ' if r['bit'] else ''}{'fled' if r['fled'] else 'crossed'}, "
              f"alarm {r['alarm_after_s']} s after, tick {r['tick_mean_ms']} ms "
              f"(worst {r['tick_worst_ms']})", flush=True)
    print(f"kills mean {statistics.mean(r['kills'] for r in out):.2f}, workers left "
          f"{len(col.workers)}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
