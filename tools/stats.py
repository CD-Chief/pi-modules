"""Summarise a stats.jsonl file. Standard library only."""
import json
import sys


def main(argv):
    if len(argv) != 2:
        print("usage: python3 tools/stats.py PATH")
        return 2
    rows = []
    with open(argv[1], encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if not rows:
        print("no records")
        return 0
    print(f"records: {len(rows)}")
    first, last = rows[0], rows[-1]
    print(f"wall time: {first.get('wall_time')} to {last.get('wall_time')}")
    if "sim_time" in first and "sim_time" in last:
        print(f"sim time covered: {last['sim_time'] - first['sim_time']:.1f} s "
              f"({first['sim_time']} to {last['sim_time']})")
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    print(f"{'column':<20}{'first':>12}{'last':>12}{'min':>12}{'max':>12}")
    for k in keys:
        vals = [r[k] for r in rows if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)]
        if not vals:
            continue
        print(f"{k:<20}{vals[0]:>12g}{vals[-1]:>12g}{min(vals):>12g}{max(vals):>12g}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
