"""tools/perf.py runs quickly and prints its numbers (phase 8 block 1)."""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
KEYS = ("ticks_med", "ticks_p95", "draw1_med", "draw1_p95", "draw2_med", "draw2_p95",
        "cpu_pct", "rss_mb", "peak_mb",
        "draw3_med", "cpu3_pct", "drawf_med", "cpuf_pct")


def test_perf_prints_numbers():
    env = dict(os.environ, SDL_VIDEODRIVER="dummy")
    r = subprocess.run([sys.executable, "tools/perf.py", "--warm", "200", "--seconds", "1"],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    for k in KEYS:
        assert isinstance(out[k], (int, float)), k
    assert out["grid"].count("x") == 1
