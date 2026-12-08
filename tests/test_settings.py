import json

import pytest

from runner.settings import load_settings


def test_defaults_when_missing(tmp_path):
    s = load_settings(str(tmp_path / "none.json"))
    assert s["location"] is None and s["data_dir"] == "data"
    assert s["backlight"]["night"] == 40 and s["backlight"]["enabled"] is True


def test_partial_backlight_override(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"backlight": {"night": 0}}))
    s = load_settings(str(p))
    assert s["backlight"]["night"] == 0 and s["backlight"]["day"] == 255


def test_file_overrides_and_merges(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"location": {"lat": 1.5, "lon": 2.5}, "extra": 1}))
    s = load_settings(str(p))
    assert s["location"] == {"lat": 1.5, "lon": 2.5}
    assert s["data_dir"] == "data" and s["extra"] == 1


def test_deep_merge():
    from runner.settings import _merge
    assert _merge({"a": {"x": 1, "y": 2}}, {"a": {"y": 3}}) == {"a": {"x": 1, "y": 3}}


def test_bad_json_names_file(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{nope")
    with pytest.raises(ValueError, match="bad.json"):
        load_settings(str(p))


def test_touch_default_and_bad_value(tmp_path, capsys):
    s = load_settings(str(tmp_path / "none.json"))
    assert s["touch"]["gestures"] == "fallback"
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"touch": {"gestures": "pinch"}}))
    assert load_settings(str(p))["touch"]["gestures"] == "pinch"
    p.write_text(json.dumps({"touch": {"gestures": "wild"}}))
    assert load_settings(str(p))["touch"]["gestures"] == "fallback"
    assert "touch.gestures" in capsys.readouterr().err
