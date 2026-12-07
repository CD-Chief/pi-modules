"""Judge a soak run's stats file: memory and object counts must stay flat.

Usage: python3 tools/soak.py PATH [--warmup F]
Exit 0 pass, 1 fail, 2 too short.
"""
import argparse
import glob
import json
import os
import re
import statistics
import sys

MAX_RSS_GROWTH_MB = 2.0
MAX_OBJ_GROWTH_PCT = 2.0
MAX_OBJ_GROWTH = 2000
MIN_RECORDS = 8


def files_for(path):
    base, ext = os.path.splitext(path)
    rotated = []
    for p in glob.glob(f"{base}.*{ext}"):
        m = re.fullmatch(re.escape(base) + r"\.(\d+)" + re.escape(ext), p)
        if m:
            rotated.append((int(m.group(1)), p))
    out = [p for _, p in sorted(rotated, reverse=True)]
    if os.path.exists(path):
        out.append(path)
    return out


def load(path):
    recs = []
    for p in files_for(path):
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    recs.append(json.loads(line))
    return recs


def med(rows, key):
    return statistics.median(r.get(key, 0) for r in rows)


def judge(recs, warmup=0.2):
    rest = recs[int(len(recs) * warmup):]
    if len(rest) < MIN_RECORDS:
        return 2, ["too short"]
    q = max(1, len(rest) // 4)
    first, last = rest[:q], rest[-q:]
    lines = [f"records {len(rest)} of {len(recs)}, sim time {rest[0]['sim_time']:.0f} to "
             f"{rest[-1]['sim_time']:.0f} s"]
    reasons = []
    rss0, rss1 = med(first, "rss_mb"), med(last, "rss_mb")
    ob0, ob1 = med(first, "objects"), med(last, "objects")
    lines.append(f"rss_mb first {rss0:.2f} last {rss1:.2f}")
    lines.append(f"objects first {ob0:.0f} last {ob1:.0f}")
    ticks = [r.get("tick_ms_avg", 0) for r in rest]
    lines.append(f"tick_ms_avg median {statistics.median(ticks):.3f} max {max(ticks):.3f}")
    lines.append(f"m_saves {rest[-1].get('m_saves', 0)}")
    if rss1 - rss0 > MAX_RSS_GROWTH_MB:
        reasons.append(f"rss grew {rss1 - rss0:.2f} MB")
    grow = ob1 - ob0
    if grow > MAX_OBJ_GROWTH or (ob0 and grow / ob0 * 100 > MAX_OBJ_GROWTH_PCT):
        reasons.append(f"objects grew {grow:.0f} ({grow / ob0 * 100:.1f} percent)" if ob0 else f"objects grew {grow:.0f}")
    if reasons:
        lines.append("FAIL: " + "; ".join(reasons))
        return 1, lines
    lines.append("PASS")
    return 0, lines


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--warmup", type=float, default=0.2)
    a = p.parse_args(argv)
    code, lines = judge(load(a.path), a.warmup)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
