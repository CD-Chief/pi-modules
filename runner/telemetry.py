"""Tuning data: JSON Lines stats with rotation, plus helpers for the runner."""
import gc
import json
import os


class StatsWriter:
    def __init__(self, path, max_bytes=5_000_000, keep=3):
        self.path = path
        self.max_bytes = max_bytes
        self.keep = keep        # rotated files kept; None never rotates

    def _rotated(self, i):
        base, ext = os.path.splitext(self.path)
        return f"{base}.{i}{ext}"

    def _rotate(self):
        oldest = self._rotated(self.keep)
        if os.path.exists(oldest):
            os.remove(oldest)
        for i in range(self.keep - 1, 0, -1):
            src = self._rotated(i)
            if os.path.exists(src):
                os.replace(src, self._rotated(i + 1))
        os.replace(self.path, self._rotated(1))

    def write(self, record):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        if (self.keep is not None and os.path.exists(self.path)
                and os.path.getsize(self.path) >= self.max_bytes):
            self._rotate()
        line = json.dumps(record, separators=(",", ":"))
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def rss_mb():
    try:
        with open("/proc/self/statm") as f:
            pages = int(f.read().split()[1])
        return round(pages * os.sysconf("SC_PAGE_SIZE") / 1048576, 2)
    except (OSError, ValueError, IndexError):
        return 0.0


def swap_mb(path="/proc/self/status"):
    """The process's swapped out memory (VmSwap) in MB; 0.0 when unreadable."""
    try:
        with open(path) as f:
            for line in f:
                if line.startswith("VmSwap:"):
                    return round(int(line.split()[1]) / 1024, 2)
    except (OSError, ValueError, IndexError):
        pass
    return 0.0


def build_record(wall_time, sim_time, speed, tps, ticks, tick_ms, draw_ms, fps, module_stats, extra=None):
    rec = {
        "wall_time": wall_time,
        "sim_time": round(sim_time, 3),
        "speed": speed,
        "tps": tps,
        "ticks": ticks,
        "tick_ms_avg": round(tick_ms, 4),
        "draw_ms_avg": round(draw_ms, 4),
        "fps": round(fps, 2),
        "rss_mb": rss_mb(),
        "swap_mb": swap_mb(),
        "objects": len(gc.get_objects()),
    }
    if extra:
        rec.update(extra)
    for key, value in module_stats.items():
        rec["m_" + key] = value
    return rec
