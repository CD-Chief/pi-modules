"""Print the traits saved in a farm save: python3 tools/traits.py <save>"""
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from modules.antfarm import traits as TR  # noqa: E402


def load(path):
    op = gzip.open if open(path, "rb").read(2) == b"\x1f\x8b" else open
    with op(path, "rt") as f:
        return json.load(f)


def find(d):
    """(traits or None, seed) from a save dict."""
    col = d.get("colony", d)
    w = d.get("world", {})
    return col.get("traits"), w.get("seed", d.get("seed", 0))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    d = load(argv[0])
    t, seed = find(d)
    if t:
        print(TR.line(t))
    else:
        print("none saved, rolls:", TR.line(TR.fill({}, seed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
