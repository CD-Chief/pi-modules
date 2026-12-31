"""The path search in C (bfs.c), built with gcc on first use and kept in the user's cache.

load() returns the C function, or None when there is no gcc, the build fails or
ANTFARM_NATIVE=0 is set; nav.py then uses its Python search, with the same results.
"""
import ctypes
import hashlib
import os
import platform
import subprocess
import tempfile

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bfs.c")
FLAGS = ["-O2", "-shared", "-fPIC"]


def cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "antfarm")


def lib_path():
    """Where the built file for this source and processor goes."""
    with open(SOURCE, "rb") as f:
        text = f.read()
    key = hashlib.sha256(text + " ".join(FLAGS + [platform.machine()]).encode()).hexdigest()
    return os.path.join(cache_dir(), f"bfs-{key[:16]}.so")


def _build(path):
    """Compile next to path, then move into place, so another process never sees half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".so", dir=os.path.dirname(path))
    os.close(fd)
    try:
        subprocess.run(["gcc", *FLAGS, "-o", tmp, SOURCE], check=True, timeout=60,
                       stdin=subprocess.DEVNULL, capture_output=True)
        with open(tmp, "rb+") as f:
            f.write(hashlib.sha256(f.read()).digest())     # at the end, for _whole
            f.flush()
            os.fsync(f.fileno())          # whole on disk before it gets its name
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _whole(path):
    """The file still ends in the hash of the rest. Loading a damaged one kills the process."""
    with open(path, "rb") as f:
        data = f.read()
    return len(data) > 32 and hashlib.sha256(data[:-32]).digest() == data[-32:]


def _open(path):
    if not _whole(path):
        raise OSError(f"damaged: {path}")
    fn = ctypes.CDLL(path).antfarm_bfs
    p, i = ctypes.c_void_p, ctypes.c_int32
    fn.argtypes = [p, p, i, i, p, p, i, i, p, p]
    fn.restype = None
    return fn


def load():
    if os.environ.get("ANTFARM_NATIVE") == "0":
        return None
    try:
        path = lib_path()
        if os.path.exists(path):
            try:
                return _open(path)
            except (OSError, AttributeError):
                pass                      # a broken file: build it again
        _build(path)
        return _open(path)
    except (OSError, AttributeError, subprocess.SubprocessError):
        return None
