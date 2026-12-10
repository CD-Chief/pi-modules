"""Load local settings with defaults merged underneath."""
import json
import os
import sys

DEFAULTS = {
    "location": None,
    "data_dir": "data",
    "backlight": {
        "enabled": True,
        "path": "/sys/class/backlight/10-0045/brightness",
        "day": 255,
        "night": 40,
        "evening": 160,
        "night_from": "22:00",
        "wake_seconds": 60,
    },
    "touch": {"gestures": "fallback"},
    "weather": {"live": True},
}
GESTURE_MODES = ("fallback", "pinch")


def _check(settings):
    touch = settings.get("touch")
    if not isinstance(touch, dict):
        touch = settings["touch"] = dict(DEFAULTS["touch"])
    if touch.get("gestures") not in GESTURE_MODES:
        print(f"touch.gestures: unknown value {touch.get('gestures')!r}, using fallback",
              file=sys.stderr)
        touch["gestures"] = "fallback"
    weather = settings.get("weather")
    if not isinstance(weather, dict):
        weather = settings["weather"] = dict(DEFAULTS["weather"])
    if not isinstance(weather.get("live"), bool):
        print(f"weather.live: not true or false {weather.get('live')!r}, using true",
              file=sys.stderr)
        weather["live"] = True
    return settings


def _merge(base, over):
    out = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_settings(path="settings.local.json"):
    if not os.path.exists(path):
        return _check(_merge(DEFAULTS, {}))
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in settings file {path}: {exc.msg}") from None
    if not isinstance(data, dict):
        raise ValueError(f"Settings file {path} must contain a JSON object")
    return _check(_merge(DEFAULTS, data))
