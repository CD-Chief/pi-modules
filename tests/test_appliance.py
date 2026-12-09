import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(ROOT, "scripts", "appliance-install.sh")
UNINSTALL = os.path.join(ROOT, "scripts", "appliance-uninstall.sh")

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="bash not found")


def run(script, home, code):
    env = dict(os.environ, HOME=str(home), NO_SYSTEMCTL="1", CODE_DIR=str(code),
               DATA_DIR="/data/farm", SETTINGS="/cfg/s.json")
    return subprocess.run(["bash", script], env=env, capture_output=True, text=True)


def files(home):
    return [home / ".config/systemd/user/antfarm.service",
            home / ".local/share/antfarm/session-start.sh",
            home / ".config/autostart/antfarm.desktop"]


@pytest.fixture
def code(tmp_path):
    c = tmp_path / "code"
    c.mkdir()
    (c / "main.py").write_text("")
    return c


def test_install_renders(tmp_path, code):
    home = tmp_path / "home"
    r = run(INSTALL, home, code)
    assert r.returncode == 0, r.stderr
    unit, launcher, desktop = files(home)
    for f in files(home):
        assert "@" not in f.read_text()
    u = unit.read_text()
    assert "Restart=always" in u and "RestartSec=10" in u and "MemoryMax=400M" in u
    assert f"WorkingDirectory={code}\n" in u
    assert ("ExecStart=/usr/bin/python3 main.py --settings /cfg/s.json "
            "--data-dir /data/farm\n") in u
    assert os.stat(launcher).st_mode & 0o777 == 0o755
    assert f"Exec={launcher}\n" in desktop.read_text()


def test_install_idempotent(tmp_path, code):
    home = tmp_path / "home"
    run(INSTALL, home, code)
    first = [f.read_text() for f in files(home)]
    assert run(INSTALL, home, code).returncode == 0
    assert [f.read_text() for f in files(home)] == first


def test_install_refuses_without_main(tmp_path):
    home = tmp_path / "home"
    empty = tmp_path / "empty"
    empty.mkdir()
    r = run(INSTALL, home, empty)
    assert r.returncode == 1
    assert not home.exists()


def test_uninstall_removes(tmp_path, code):
    home = tmp_path / "home"
    run(INSTALL, home, code)
    assert run(UNINSTALL, home, code).returncode == 0
    assert not any(f.exists() for f in files(home))
