import logging
import os

import pytest

import main as main_mod
from runner import applog


@pytest.fixture(autouse=True)
def reset_log():
    yield
    log = logging.getLogger(applog.NAME)
    for h in list(log.handlers):
        h.close()
        log.removeHandler(h)


def test_rotation_bounded(tmp_path):
    log = applog.open_log(str(tmp_path), max_bytes=200, keep=2)
    for i in range(200):
        log.info("line %d with some padding text", i)
    names = sorted(os.listdir(tmp_path))
    assert names == ["farm.log", "farm.log.1", "farm.log.2"]


def test_handler_added_once(tmp_path):
    applog.open_log(str(tmp_path))
    log = applog.open_log(str(tmp_path))
    assert len(log.handlers) == 1
    assert log.propagate is False


def test_bad_folder_gives_null_handler(tmp_path):
    f = tmp_path / "file"
    f.write_text("x")
    log = applog.open_log(str(f / "sub"))
    assert isinstance(log.handlers[0], logging.NullHandler)
    log.info("no crash")


def test_commit_is_text():
    c = applog.commit()
    assert isinstance(c, str) and c


def test_main_start_and_stop(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    main_mod.main(["--ticks", "5", "--persist", "--data-dir", str(tmp_path),
                   "--seed", "1", "--settings", str(tmp_path / "none.json")])
    text = (tmp_path / "farm.log").read_text()
    assert "start pid=" in text and "commit=" in text and "--ticks" in text
    assert "stop clean" in text


def test_no_log_without_persist(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    main_mod.main(["--ticks", "5", "--data-dir", str(tmp_path), "--seed", "1",
                   "--settings", str(tmp_path / "none.json")])
    assert not (tmp_path / "farm.log").exists()


class Boom:
    stats_interval = 60.0

    def start(self):
        pass

    def update(self, dt):
        raise RuntimeError("kaboom")

    def stats(self):
        return {}

    def save(self):
        pass

    def stop(self):
        pass


def test_crash_traceback_logged(tmp_path, monkeypatch):
    import modules
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setattr(modules, "load_module", lambda name, settings: Boom())
    with pytest.raises(RuntimeError):
        main_mod.main(["--ticks", "5", "--persist", "--data-dir", str(tmp_path),
                       "--settings", str(tmp_path / "none.json")])
    text = (tmp_path / "farm.log").read_text()
    assert "ERROR crash" in text and "Traceback" in text and "kaboom" in text
