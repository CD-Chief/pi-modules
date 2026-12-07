"""Load local settings with defaults merged underneath."""
import json
import os

DEFAULTS = {
    "location": None,
    "data_dir": "data",
    "backlight": {
        "enabled": True,
        "path": "/sys/class/backlight/10-0045/brightness",
        "day": 255,
        "night": 40,
        "wake_seconds": 60,
    },
}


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
        return _merge(DEFAULTS, {})
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in settings file {path}: {exc.msg}") from None
    if not isinstance(data, dict):
        raise ValueError(f"Settings file {path} must contain a JSON object")
    return _merge(DEFAULTS, data)
