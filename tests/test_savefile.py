import os

from runner import savefile


def ident(o):
    return o


def test_write_read(tmp_path):
    p = str(tmp_path / "d" / "save.json")
    n = savefile.write(p, {"a": 1})
    assert n > 0
    assert savefile.read(p, ident) == ({"a": 1}, "save")
    assert not os.path.exists(p + ".tmp")


def test_prev_kept(tmp_path):
    p = str(tmp_path / "save.json")
    savefile.write(p, {"a": 1})
    savefile.write(p, {"a": 2})
    assert savefile.read(str(tmp_path / "save.prev.json"), ident)[0] == {"a": 1}
    assert savefile.read(p, ident)[0] == {"a": 2}


def test_truncated_falls_back(tmp_path):
    p = str(tmp_path / "save.json")
    savefile.write(p, {"a": 1})
    savefile.write(p, {"a": 2})
    with open(p, "w") as f:
        f.write('{"a": ')
    assert savefile.read(p, ident) == ({"a": 1}, "prev")
    assert os.path.exists(tmp_path / "save.bad.json")
    assert not os.path.exists(p)


def test_both_bad(tmp_path):
    p = str(tmp_path / "save.json")
    for q in (p, savefile.prev_path(p)):
        with open(q, "w") as f:
            f.write("garbage")
    assert savefile.read(p, ident) == (None, None)


def test_check_raising_is_bad(tmp_path):
    p = str(tmp_path / "save.json")
    savefile.write(p, {"a": 1})

    def check(o):
        raise ValueError("no")
    assert savefile.read(p, check) == (None, None)
    assert os.path.exists(tmp_path / "save.bad.json")


def test_missing(tmp_path):
    assert savefile.read(str(tmp_path / "x.json"), ident) == (None, None)
