import json

from main import Recorder


class Stub:
    stats_interval = 60.0

    def update(self, dt):
        pass

    def stats(self):
        return {}


def test_exact_sim_time(tmp_path):
    p = tmp_path / "s.jsonl"
    rec = Recorder(Stub(), str(p), 1, 10)
    rec.run_ticks(1800, 0.1)
    times = [json.loads(l)["sim_time"] for l in p.read_text().splitlines()]
    assert times == [60.0, 120.0, 180.0]


def test_flips_counted_and_reset(tmp_path):
    p = tmp_path / "s.jsonl"
    rec = Recorder(Stub(), str(p), 1, 10, brightness=lambda: 40)
    rec.add_flip()
    rec.add_flip()
    rec.run_ticks(600, 0.1)
    rec.run_ticks(600, 0.1)
    rows = [json.loads(l) for l in p.read_text().splitlines()]
    assert [r["flips"] for r in rows] == [2, 0]
    assert rows[0]["brightness"] == 40
