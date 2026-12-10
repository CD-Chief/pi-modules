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


def clock_minutes(text):
    """"HH:MM" to minutes after midnight."""
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def evening_floor(minute, evening, night, night_from, ramp=30):
    """Lowest level allowed at this local time, or None for no floor.

    From noon the screen stays at least at the evening level; it eases down to night over
    the ramp minutes before night_from, and from night_from until noon only the sun counts.
    """
    if minute < 12 * 60 or minute >= night_from:
        return None
    start = night_from - ramp
    if minute <= start:
        return int(evening)
    return int(round(evening + (night - evening) * (minute - start) / ramp))


class Backlight:
    def __init__(self, path, day=255, night=40, wake_seconds=60, mono=time.monotonic,
                 evening=None, night_from="22:00"):
        self.path = path
        self.day = day
        self.night = night
        self.evening = evening
        self.night_from = clock_minutes(night_from)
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

    def update(self, elev, minute=None):
        """minute: local minutes after midnight; with an evening level set it keeps the
        screen brighter after sunset until night_from."""
        if not self.enabled:
            return
        self.target = level_for(elev, self.day, self.night)
        if self.evening is not None and minute is not None:
            floor = evening_floor(minute, self.evening, self.night, self.night_from)
            if floor is not None:
                self.target = max(self.target, floor)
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
