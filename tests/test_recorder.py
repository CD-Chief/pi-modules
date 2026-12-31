import json
import os

from main import Recorder, main, parse_args, save_settings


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


class SaveStub(Stub):
    save_interval = 30.0

    def __init__(self):
        self.saves = 0

    def save(self):
        self.saves += 1


def test_save_calls(tmp_path):
    m = SaveStub()
    rec = Recorder(m, str(tmp_path / "s.jsonl"), 1, 10, persist=True)
    rec.run_ticks(1800, 0.1)
    assert m.saves == 6
    m2 = SaveStub()
    rec2 = Recorder(m2, str(tmp_path / "t.jsonl"), 1, 10)
    rec2.run_ticks(1800, 0.1)
    assert m2.saves == 0


def test_objects_in_record(tmp_path):
    p = tmp_path / "s.jsonl"
    Recorder(Stub(), str(p), 1, 10).run_ticks(600, 0.1)
    assert isinstance(json.loads(p.read_text().splitlines()[0])["objects"], int)


def test_cli_and_save_settings():
    a = parse_args(["--new-world", "--persist"])
    assert a.new_world and a.persist
    assert save_settings(parse_args([]), "d", "antfarm") == os.path.join("d", "antfarm", "save.json")
    assert save_settings(parse_args(["--ticks", "5"]), "d", "antfarm") is None
    assert save_settings(parse_args(["--ticks", "5", "--persist"]), "d", "antfarm") is not None


def test_main_persist(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    d1, d2 = tmp_path / "a", tmp_path / "b"
    base = ["--ticks", "50", "--seed", "3", "--settings", str(tmp_path / "none.json")]
    main(base + ["--persist", "--new-world", "--data-dir", str(d1)])
    assert (d1 / "antfarm" / "save.json").exists()
    main(base + ["--data-dir", str(d2)])
    assert not (d2 / "antfarm" / "save.json").exists()


def test_ticks_run_keeps_every_row(tmp_path, monkeypatch):
    import main as main_mod
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")

    class Tiny(main_mod.StatsWriter):
        def __init__(self, path):
            super().__init__(path, max_bytes=50)

    monkeypatch.setattr(main_mod, "StatsWriter", Tiny)
    main(["--ticks", "3000", "--tps", "1", "--seed", "3", "--new-world",
          "--settings", str(tmp_path / "none.json"), "--data-dir", str(tmp_path)])
    d = tmp_path / "antfarm"
    assert [f for f in os.listdir(d) if f.startswith("stats")] == ["stats.jsonl"]
    assert len((d / "stats.jsonl").read_text().splitlines()) > 4
    p = tmp_path / "live.jsonl"             # the running display still rotates
    rec = Recorder(Stub(), str(p), 1, 10)
    rec.run_ticks(3000, 0.1)
    assert len(p.read_text().splitlines()) == 1 and (tmp_path / "live.3.jsonl").exists()


def test_cpu_pct(tmp_path, monkeypatch):
    import main as main_mod
    cpu = iter([0.0, 3.0, 4.0])
    wall = iter([100.0, 100.0, 110.0, 120.0])
    monkeypatch.setattr(main_mod.time, "process_time", lambda: next(cpu))
    monkeypatch.setattr(main_mod.time, "monotonic", lambda: next(wall))
    p = tmp_path / "s.jsonl"
    rec = Recorder(Stub(), str(p), 1, 10)
    rec.run_ticks(1200, 0.1)
    rows = [json.loads(l) for l in p.read_text().splitlines()]
    assert [r["cpu_pct"] for r in rows] == [30.0, 10.0]


class Growing(Stub):
    def __init__(self):
        self.n = 0

    def update(self, dt):
        self.n += 1

    def stats(self):
        return {"workers": self.n // 700}


def test_until_stops_at_first_flush_past_n(tmp_path):
    m = Growing()
    rec = Recorder(m, str(tmp_path / "s.jsonl"), 1, 10)
    rec.run_ticks(100000, 0.1, until=lambda: m.stats()["workers"] >= 3)
    assert m.n == 2400        # workers reach 3 at tick 2100; flushes every 600 ticks


def test_no_until_runs_every_tick(tmp_path):
    m = Growing()
    rec = Recorder(m, str(tmp_path / "s.jsonl"), 1, 10)
    rec.run_ticks(3000, 0.1)
    assert m.n == 3000
