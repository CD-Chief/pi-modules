"""Run the test files side by side, one pytest process per file, and add up the results.

The slowest files of the last run start first (kept in .run-block/suite.json; new files by
size), so no long one is left for the end. For a machine with memory to spare: the Pi's
2 GB take one or two files at a time.

Usage: python3 tools/suite.py [--jobs N] [tests/test_a.py ...]
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TIMES = os.path.join(ROOT, ".run-block", "suite.json")


def last_times():
    try:
        with open(TIMES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def order(files, times):
    """Files without a time first, the biggest leading, then the slowest."""
    return sorted(files, key=lambda f: (f in times, -times.get(f, os.path.getsize(f))))


def run_file(path):
    t0 = time.monotonic()
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", path],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return path, p.returncode, time.monotonic() - t0, p.stdout


def counts(text):
    """{"passed": 3, "failed": 1} from pytest's last line."""
    lines = text.strip().splitlines()
    return {k: int(n) for n, k in
            re.findall(r"(\d+) (passed|failed|skipped|error)", lines[-1] if lines else "")}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("files", nargs="*")
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 1) - 2))
    args = p.parse_args(argv)
    os.chdir(ROOT)
    files = args.files or sorted(glob.glob("tests/test_*.py"))
    times = last_times()
    total, bad = {}, []
    t0 = time.monotonic()
    with ThreadPoolExecutor(max(1, args.jobs)) as pool:
        for job in as_completed([pool.submit(run_file, f) for f in order(files, times)]):
            path, code, secs, text = job.result()
            times[path] = round(secs, 1)
            for k, n in counts(text).items():
                total[k] = total.get(k, 0) + n
            if code != 0:
                bad.append(path)
                print(f"--- {path} (exit {code})\n{text}", flush=True)
    os.makedirs(os.path.dirname(TIMES), exist_ok=True)
    with open(TIMES, "w", encoding="utf-8") as f:
        json.dump(times, f, indent=0, sort_keys=True)
    slow = sorted(files, key=lambda f: -times[f])[:5]
    print("slowest: " + ", ".join(f"{f} {times[f]:.0f} s" for f in slow))
    print(f"{len(files)} files, " + ", ".join(f"{n} {k}" for k, n in sorted(total.items()))
          + f" in {time.monotonic() - t0:.0f} s")
    for f in sorted(bad):
        print(f"FAILED {f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
