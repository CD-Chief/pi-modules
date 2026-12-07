"""Dim the display backlight after dark, with a tap-to-wake."""
import sys
import time


def level_for(elev, day, night):
    """day at or above +3 degrees, night at or below -6, linear between."""
    if elev >= 3:
        return int(day)
    if elev <= -6:
        return int(night)
    return int(round(night + (day - night) * (elev + 6) / 9))


class Backlight:
    def __init__(self, path, day=255, night=40, wake_seconds=60, mono=time.monotonic):
        self.path = path
        self.day = day
        self.night = night
        self.wake_seconds = wake_seconds
        self.mono = mono
        self.original = None
        self.level = None
        self.enabled = False
        self.wake_until = 0.0
        self.target = None

    def open(self):
        try:
            with open(self.path) as f:
                self.original = int(f.read().strip())
            with open(self.path, "a"):
                pass
        except (OSError, ValueError) as exc:
            print(f"backlight disabled ({self.path}): {exc}", file=sys.stderr)
            self.enabled = False
            return False
        self.enabled = True
        return True

    def _write(self, value):
        try:
            with open(self.path, "w") as f:
                f.write(str(int(value)))
        except OSError as exc:
            print(f"backlight write failed ({self.path}): {exc}", file=sys.stderr)
            self.enabled = False
            return False
        self.level = int(value)
        return True

    def waking(self):
        return self.mono() < self.wake_until

    def update(self, elev):
        if not self.enabled:
            return
        self.target = level_for(elev, self.day, self.night)
        want = self.day if self.waking() else self.target
        if want != self.level:
            self._write(want)

    def wake(self):
        """Start a wake if dimmed. True means the tap is used up."""
        if not self.enabled or self.level is None or self.level >= self.day:
            return False
        self.wake_until = self.mono() + self.wake_seconds
        self._write(self.day)
        return True

    def restore(self):
        if self.enabled and self.original is not None:
            self._write(self.original)
