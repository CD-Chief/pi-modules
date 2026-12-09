"""Small rotating log file in the data folder, for runs that persist."""
import logging
import os
import subprocess
from logging.handlers import RotatingFileHandler

NAME = "farm"


def open_log(data_dir, max_bytes=1_000_000, keep=2):
    """Logger `farm` writing <data_dir>/farm.log, rotated at max_bytes with keep older files.
    Never raises: when the folder cannot be made the logger gets a NullHandler."""
    log = logging.getLogger(NAME)
    log.setLevel(logging.INFO)
    log.propagate = False
    if log.handlers:
        return log
    try:
        os.makedirs(data_dir, exist_ok=True)
        h = RotatingFileHandler(os.path.join(data_dir, "farm.log"),
                                maxBytes=max_bytes, backupCount=keep)
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    except OSError:
        h = logging.NullHandler()
    log.addHandler(h)
    return log


def commit():
    """Short commit of the folder holding main.py, else "unknown"."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=here,
                             capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    s = out.stdout.strip()
    return s if out.returncode == 0 and s else "unknown"
