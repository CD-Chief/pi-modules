"""Atomic save files: JSON with a previous copy and a bad copy. Knows nothing about ants."""
import json
import os
import sys


def prev_path(path):
    base, ext = os.path.splitext(path)
    return f"{base}.prev{ext}"


def bad_path(path):
    base, ext = os.path.splitext(path)
    return f"{base}.bad{ext}"


def write(path, obj):
    """Write obj as compact JSON. Keeps the old file as the previous one. Returns bytes."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    data = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if os.path.exists(path):
        os.replace(path, prev_path(path))
    os.replace(tmp, path)
    try:
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass
    return len(data)


def _load(path, check):
    with open(path, "r", encoding="utf-8") as f:
        obj = json.load(f)
    return check(obj)


def read(path, check):
    """Try path, then the previous file. Returns (check(obj), "save" or "prev") or (None, None)."""
    for p, source in ((path, "save"), (prev_path(path), "prev")):
        if not os.path.exists(p):
            continue
        try:
            return _load(p, check), source
        except Exception as e:
            print(f"save: {os.path.basename(p)} unusable ({type(e).__name__})", file=sys.stderr)
            if p == path:
                try:
                    os.replace(p, bad_path(path))
                except OSError:
                    pass
    return None, None
