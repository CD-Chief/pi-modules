import json
import os

from runner.telemetry import StatsWriter, build_record, swap_mb


def test_lines_valid_json(tmp_path):
    p = tmp_path / "d" / "stats.jsonl"
    w = StatsWriter(str(p))
    w.write({"a": 1, "b": "x", "c": None, "d": True})
    w.write({"a": 2})
    lines = p.read_text().splitlines()
    assert [json.loads(l)["a"] for l in lines] == [1, 2]
    assert " " not in lines[0]


def test_rotation_keeps_limit(tmp_path):
    p = tmp_path / "stats.jsonl"
    w = StatsWriter(str(p), max_bytes=50, keep=2)
    for i in range(30):
        w.write({"i": i, "pad": "x" * 20})
    names = sorted(os.listdir(tmp_path))
    assert names == ["stats.1.jsonl", "stats.2.jsonl", "stats.jsonl"]


def test_module_prefix():
    rec = build_record("t", 1.0, 1, 10, 10, 0.1, 0.2, 0, {"seed": 5})
    assert rec["m_seed"] == 5 and "seed" not in rec
    assert rec["ticks"] == 10


def test_extra_unprefixed():
    rec = build_record("t", 1.0, 1, 10, 10, 0.1, 0.2, 0, {"seed": 5},
                       extra={"flips": 3, "brightness": None})
    assert rec["flips"] == 3 and rec["brightness"] is None
    assert "m_flips" not in rec


def test_swap_mb_reads_vmswap(tmp_path):
    p = tmp_path / "status"
    p.write_text("Name:\tpython3\nVmRSS:\t  9000 kB\nVmSwap:\t  2048 kB\n")
    assert swap_mb(str(p)) == 2.0


def test_swap_mb_missing(tmp_path):
    p = tmp_path / "status"
    p.write_text("Name:\tpython3\n")
    assert swap_mb(str(p)) == 0.0
    assert swap_mb(str(tmp_path / "nope")) == 0.0


def test_record_has_swap_mb():
    rec = build_record("t", 1.0, 1, 10, 10, 0.1, 0.2, 0, {})
    assert isinstance(rec["swap_mb"], float)
