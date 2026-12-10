from runner.backlight import Backlight, evening_floor, level_for


def test_level_for():
    assert level_for(10, 255, 40) == 255
    assert level_for(3, 255, 40) == 255
    assert level_for(-6, 255, 40) == 40
    assert level_for(-20, 255, 40) == 40
    assert 40 < level_for(-1.5, 255, 40) < 255


def make(tmp_path, t, start="255"):
    p = tmp_path / "b"
    p.write_text(start)
    b = Backlight(str(p), 255, 40, 60, mono=lambda: t[0])
    assert b.open()
    return b, p


def test_writes_only_on_change(tmp_path):
    b, p = make(tmp_path, [0.0])
    b.update(-20)
    assert p.read_text() == "40"
    p.write_text("77")
    b.update(-20)
    assert p.read_text() == "77"
    b.update(10)
    assert p.read_text() == "255"


def test_missing_path_disabled(tmp_path, capsys):
    b = Backlight(str(tmp_path / "nope"))
    assert not b.open()
    b.update(-20)
    assert b.wake() is False
    b.restore()
    assert b.level is None
    assert capsys.readouterr().err.count("\n") == 1


def test_readonly_disabled(tmp_path, capsys):
    import os
    if os.geteuid() == 0:
        return
    p = tmp_path / "b"
    p.write_text("100")
    p.chmod(0o444)
    b = Backlight(str(p))
    assert not b.open()
    assert capsys.readouterr().err.count("\n") == 1


def test_wake_window(tmp_path):
    t = [0.0]
    b, p = make(tmp_path, t)
    b.update(-20)
    assert b.wake() is True
    assert p.read_text() == "255"
    t[0] = 30
    b.update(-20)
    assert p.read_text() == "255"
    t[0] = 61
    b.update(-20)
    assert p.read_text() == "40"


def test_wake_at_day(tmp_path):
    b, p = make(tmp_path, [0.0])
    b.update(20)
    assert b.wake() is False


def test_restore(tmp_path):
    b, p = make(tmp_path, [0.0], start="200")
    b.update(-20)
    b.restore()
    assert p.read_text() == "200"


def test_evening_floor():
    assert evening_floor(11 * 60, 160, 40, 22 * 60) is None
    assert evening_floor(18 * 60, 160, 40, 22 * 60) == 160
    assert evening_floor(21 * 60 + 30, 160, 40, 22 * 60) == 160
    assert evening_floor(21 * 60 + 45, 160, 40, 22 * 60) == 100
    assert evening_floor(22 * 60, 160, 40, 22 * 60) is None
    assert evening_floor(2 * 60, 160, 40, 22 * 60) is None


def test_evening_keeps_screen_up_until_night_from(tmp_path):
    p = tmp_path / "b"
    p.write_text("255")
    b = Backlight(str(p), 255, 40, 60, mono=lambda: 0.0, evening=160, night_from="22:00")
    assert b.open()
    b.update(-20, 19 * 60)
    assert p.read_text() == "160"
    b.update(-20, 22 * 60 + 5)
    assert p.read_text() == "40"
    b.update(-20, 5 * 60)
    assert p.read_text() == "40"
    b.update(-1.5)
    assert 40 < int(p.read_text()) < 255
