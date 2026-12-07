import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import soak  # noqa: E402


def recs(n, rss=lambda i: 100.0, obj=lambda i: 20000):
    rnd = random.Random(1)
    return [{"sim_time": i * 60.0, "rss_mb": rss(i) + rnd.uniform(-0.2, 0.2),
             "objects": obj(i) + rnd.randint(-50, 50), "tick_ms_avg": 0.6, "m_saves": i // 5}
            for i in range(n)]


def test_flat():
    assert soak.judge(recs(1000))[0] == 0


def test_rss_growth():
    assert soak.judge(recs(1000, rss=lambda i: 100 + 0.01 * i))[0] == 1


def test_objects_growth():
    assert soak.judge(recs(1000, obj=lambda i: 20000 + i * 1.5))[0] == 1


def test_too_short():
    assert soak.judge(recs(5))[0] == 2


def test_rotated_in_order(tmp_path):
    base = tmp_path / "stats.jsonl"
    (tmp_path / "stats.2.jsonl").write_text(json.dumps({"n": 1}) + "\n")
    (tmp_path / "stats.1.jsonl").write_text(json.dumps({"n": 2}) + "\n")
    base.write_text(json.dumps({"n": 3}) + "\n")
    assert [r["n"] for r in soak.load(str(base))] == [1, 2, 3]
