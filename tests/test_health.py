import json
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import health  # noqa: E402

T0 = datetime(2026, 12, 1, 0, 0, 0)


def make(hrs, rss=lambda h: 100.0, swap=lambda h: 0.0, obj=lambda h: 39000, cpu=lambda h: 10.0,
         fps=lambda h: 15.0, start=T0, sim0=0.0, skip=None):
    out = []
    for i in range(int(hrs * 60)):
        h = i / 60
        if skip and skip[0] <= h < skip[1]:
            continue
        r = {"wall_time": (start + timedelta(minutes=i)).isoformat(), "sim_time": sim0 + i * 60.0,
             "rss_mb": rss(h), "objects": obj(h), "cpu_pct": cpu(h), "fps": fps(h)}
        if swap is not None:
            r["swap_mb"] = swap(h)
        out.append(r)
    return out


def judge(recs):
    return {n: ok for n, ok, _ in health.checks(health.rows(recs))}


def write(tmp_path, recs, log=None):
    d = tmp_path / "antfarm"
    d.mkdir(exist_ok=True)
    (d / "stats.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    if log is not None:
        (tmp_path / "farm.log").write_text(log)
    return str(tmp_path)


def test_flat_passes():
    assert all(judge(make(72)).values())


def test_rss_growth_fails():
    assert not judge(make(72, rss=lambda h: 100 + 10 * h / 24))["memory slope"]


def test_swap_counted():
    res = judge(make(72, rss=lambda h: 100 - 10 * h / 24, swap=lambda h: 10 * h / 24))
    assert res["memory slope"]


def test_peak_fails():
    assert not judge(make(72, rss=lambda h: 400.0))["memory peak"]


def test_objects_growth_fails():
    assert not judge(make(72, obj=lambda h: 39000 + 3000 * h / 24))["objects slope"]


def test_cpu_fails():
    assert not judge(make(72, cpu=lambda h: 40.0))["cpu"]


def test_fps_fails():
    assert not judge(make(72, fps=lambda h: 10.0))["frame rate"]


def test_gaps():
    assert not judge(make(72, skip=(10, 10 + 20 / 60)))["gaps"]
    assert judge(make(72, skip=(10, 10 + 2 / 60)))["gaps"]


def test_restart_splits_runs():
    a = make(36, rss=lambda h: 150.0)
    b = make(36, rss=lambda h: 90.0, start=T0 + timedelta(hours=36))
    rs = health.rows(a + b)
    assert len(health.segments(rs)) == 2
    assert all(judge(a + b).values())


def test_main_codes(tmp_path):
    assert health.main([str(tmp_path / "none")]) == 2
    d = write(tmp_path, make(24), log="")
    assert health.main([d, "--min-days", "3"]) == 2
    d = write(tmp_path, make(72.1), log="2026-12-01 00:00:00,000 INFO start pid=1\n")
    assert health.main([d]) == 0


def test_since_drops_leak(tmp_path):
    leak = make(24, rss=lambda h: 100 + 50 * h)
    flat = make(72, start=T0 + timedelta(hours=24), sim0=1e7)
    d = write(tmp_path, leak + flat, log="")
    assert health.main([d]) == 1
    since = (T0 + timedelta(hours=24)).isoformat()
    assert health.main([d, "--since", since, "--min-days", "2.9"]) == 0


def test_since_with_offset(tmp_path):
    leak = make(24, rss=lambda h: 100 + 50 * h)
    flat = make(72, start=T0 + timedelta(hours=24), sim0=1e7)
    d = write(tmp_path, leak + flat, log="")
    since = (T0 + timedelta(hours=24)).astimezone().isoformat()
    assert "+" in since or "-" in since[19:]
    assert health.main([d, "--since", since, "--min-days", "2.9"]) == 0


def L(h, msg):
    return f"{(T0 + timedelta(hours=h)).strftime('%Y-%m-%d %H:%M:%S')},000 INFO {msg}\n"


def logres(tmp_path, since=None):
    return {n: (ok, d) for n, ok, d in health.log_checks(health.log_events(str(tmp_path), since))}


def test_clean_restart(tmp_path):
    (tmp_path / "farm.log").write_text(L(0, "start pid=1") + L(1, "stop signal 15") + L(2, "start pid=2"))
    r = logres(tmp_path)
    assert r["crashes"][0] and r["unclean starts"][0]
    assert "1 clean" in r["unclean starts"][1]


def test_unclean_start(tmp_path):
    (tmp_path / "farm.log").write_text(L(0, "start pid=1") + L(2, "start pid=2"))
    assert not logres(tmp_path)["unclean starts"][0]


def test_crash_with_traceback(tmp_path):
    (tmp_path / "farm.log").write_text(
        L(0, "start pid=1").replace("INFO", "INFO") + L(1, "crash").replace("INFO", "ERROR")
        + "Traceback (most recent call last):\n  File \"x\", line 1\nstart nonsense\n")
    ev = health.log_events(str(tmp_path))
    assert [k for _, k in ev] == ["start", "crash"]
    assert not logres(tmp_path)["crashes"][0]


def test_rotated_order(tmp_path):
    (tmp_path / "farm.log.2").write_text(L(0, "start pid=1"))
    (tmp_path / "farm.log.1").write_text(L(1, "stop clean"))
    (tmp_path / "farm.log").write_text(L(2, "start pid=2"))
    ev = health.log_events(str(tmp_path))
    assert [k for _, k in ev] == ["start", "stop", "start"]
    assert logres(tmp_path)["unclean starts"][0]


def test_since_drops_crash(tmp_path):
    (tmp_path / "farm.log").write_text(L(0, "crash") + L(2, "start pid=2"))
    assert logres(tmp_path, T0 + timedelta(hours=1))["crashes"][0]


def test_missing_log(tmp_path):
    r = logres(tmp_path)
    assert not r["crashes"][0] and not r["unclean starts"][0]
