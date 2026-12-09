"""Judge a multi-day run on the device from stats.jsonl (and farm.log).

Usage: python3 tools/health.py DATA_DIR [--module antfarm] [--since ISO] [--min-days 3]
Prints one PASS or FAIL line per check. Exit 0 all pass, 1 any fail, 2 no stats or too short.
"""
import argparse
import os
import statistics
import sys
from datetime import datetime

from soak import load

MIN_DAYS = 3.0           # wall days the records must cover
WARMUP_H = 1.0           # first hour of each run left out of slopes
MIN_SEG_H = 12.0         # runs shorter than this get no slope
MEM_SLOPE_MB_D = 4.0     # footprint growth allowed, MB a day
MEM_PEAK_MB = 300.0      # three quarters of MemoryMax=400M
OBJ_SLOPE_D = 1000.0     # gc object growth allowed a day
CPU_MEDIAN = 25.0        # percent of one core
CPU_P95 = 50.0           # percent of one core
FPS_MEDIAN = 13.0        # target 15
GAP_S = 300.0            # a step longer than this is a gap
GAP_MAX_S = 600.0        # longest gap allowed


def rows(recs, since=None):
    out = []
    for r in recs:
        try:
            t = datetime.fromisoformat(r["wall_time"])
        except (KeyError, TypeError, ValueError):
            continue
        if since is not None and t < since:
            continue
        r = dict(r)
        r["t"] = t
        out.append(r)
    return out


def segments(rs):
    segs = []
    for r in rs:
        if not segs or r.get("sim_time", 0) < segs[-1][-1].get("sim_time", 0):
            segs.append([])
        segs[-1].append(r)
    return segs


def slope_per_day(points):
    if len(points) < 2:
        return 0.0
    mx = sum(p[0] for p in points) / len(points)
    my = sum(p[1] for p in points) / len(points)
    sxx = sum((p[0] - mx) ** 2 for p in points)
    if sxx == 0:
        return 0.0
    sxy = sum((p[0] - mx) * (p[1] - my) for p in points)
    return sxy / sxx * 24


def hours(a, b):
    return (b - a).total_seconds() / 3600


def footprint(r):
    return r.get("rss_mb", 0) + r.get("swap_mb", 0)


def seg_slopes(segs, value):
    out = []
    for seg in segs:
        if hours(seg[0]["t"], seg[-1]["t"]) < MIN_SEG_H:
            continue
        t0 = seg[0]["t"]
        pts = [(hours(t0, r["t"]), value(r)) for r in seg if hours(t0, r["t"]) >= WARMUP_H]
        out.append(slope_per_day(pts))
    return out


def checks(rs):
    res = []
    segs = segments(rs)
    mem = seg_slopes(segs, footprint)
    if not mem:
        res.append(("memory slope", False, f"no run of {MIN_SEG_H:.0f} h"))
    else:
        d = "slopes " + ", ".join(f"{s:+.2f}" for s in mem) + f" MB/day (max {MEM_SLOPE_MB_D})"
        if not any("swap_mb" in r for r in rs):
            d += ", swap_mb missing, rss only"
        res.append(("memory slope", max(mem) <= MEM_SLOPE_MB_D, d))
    peak = max((footprint(r) for r in rs), default=0.0)
    res.append(("memory peak", peak <= MEM_PEAK_MB, f"{peak:.1f} MB (max {MEM_PEAK_MB})"))
    obj = seg_slopes(segs, lambda r: r.get("objects", 0))
    if not obj:
        res.append(("objects slope", False, f"no run of {MIN_SEG_H:.0f} h"))
    else:
        res.append(("objects slope", max(obj) <= OBJ_SLOPE_D,
                    "slopes " + ", ".join(f"{s:+.0f}" for s in obj) + f"/day (max {OBJ_SLOPE_D:.0f})"))
    cpu = [r["cpu_pct"] for r in rs if r.get("cpu_pct") is not None]
    if not cpu:
        res.append(("cpu", False, "no cpu_pct"))
    else:
        md = statistics.median(cpu)
        p95 = statistics.quantiles(cpu, n=20)[-1] if len(cpu) >= 20 else max(cpu)
        res.append(("cpu", md <= CPU_MEDIAN and p95 <= CPU_P95,
                    f"median {md:.1f}, p95 {p95:.1f} (max {CPU_MEDIAN}, {CPU_P95})"))
    fps = [r["fps"] for r in rs if r.get("fps", 0) > 0]
    if not fps:
        res.append(("frame rate", False, "no live rows"))
    else:
        mf = statistics.median(fps)
        res.append(("frame rate", mf >= FPS_MEDIAN, f"median {mf:.1f} (min {FPS_MEDIAN})"))
    gaps = []
    for a, b in zip(rs, rs[1:]):
        step = (b["t"] - a["t"]).total_seconds()
        if step > GAP_S:
            gaps.append(step)
    longest = max(gaps, default=0.0)
    res.append(("gaps", longest <= GAP_MAX_S,
                f"{len(gaps)} gaps, longest {longest / 60:.1f} min, total {sum(gaps) / 60:.1f} min, "
                f"{len(segs)} runs (max {GAP_MAX_S / 60:.0f} min)"))
    return res


def log_events(data_dir, since=None):
    """(t, kind) events from farm.log and its rotated parts, oldest first; None if no log."""
    names = ["farm.log.2", "farm.log.1", "farm.log"]
    paths = [os.path.join(data_dir, n) for n in names if os.path.exists(os.path.join(data_dir, n))]
    if not paths:
        return None
    events = []
    for p in paths:
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    t = datetime.fromisoformat(line[:19])
                except ValueError:
                    continue
                parts = line.rstrip("\n").split(" ", 3)
                msg = parts[3] if len(parts) > 3 else ""
                if msg.startswith("start "):
                    kind = "start"
                elif msg.startswith("stop "):
                    kind = "stop"
                elif msg.startswith("crash"):
                    kind = "crash"
                else:
                    continue
                if since is not None and t < since:
                    continue
                events.append((t, kind))
    return events


def log_checks(events):
    if events is None:
        return [("crashes", False, "no farm.log"), ("unclean starts", False, "no farm.log")]
    crashes = [t for t, k in events if k == "crash"]
    d = f"{len(crashes)} crashes"
    if crashes:
        d += f", first {crashes[0].isoformat()}"
    res = [("crashes", not crashes, d)]
    unclean, clean = [], 0
    last = None
    for t, k in events:
        if k == "start":
            if last == "start":
                unclean.append(t)
            elif last == "stop":
                clean += 1
        last = k
    d = f"{len(unclean)} unclean"
    if unclean:
        d += " (" + ", ".join(t.isoformat() for t in unclean[:3]) + ")"
    d += f", {clean} clean restarts"
    res.append(("unclean starts", not unclean, d))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Judge a multi-day run from stats.jsonl and farm.log.")
    ap.add_argument("data_dir")
    ap.add_argument("--module", default="antfarm")
    ap.add_argument("--since", type=datetime.fromisoformat, default=None)
    ap.add_argument("--min-days", type=float, default=MIN_DAYS)
    a = ap.parse_args(argv)
    if a.since is not None and a.since.tzinfo is not None:
        a.since = a.since.astimezone().replace(tzinfo=None)  # stats and farm.log are naive local time
    path = os.path.join(a.data_dir, a.module, "stats.jsonl")
    if not os.path.exists(path):
        print(f"no stats at {path}")
        return 2
    rs = rows(load(path), a.since)
    if not rs:
        print(f"no stats at {path}")
        return 2
    days = (rs[-1]["t"] - rs[0]["t"]).total_seconds() / 86400
    short = days < a.min_days
    if short:
        print(f"too short: {days:.2f} days (need {a.min_days:g})")
    res = checks(rs) + log_checks(log_events(a.data_dir, a.since))
    for name, ok, detail in res:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    print(f"days {days:.2f}, runs {len(segments(rs))}")
    if short:
        return 2
    return 0 if all(ok for _, ok, _ in res) else 1


if __name__ == "__main__":
    sys.exit(main())
