"""Sun position (NOAA formulas, no refraction) and the sky clock."""
import time
from datetime import date, datetime, timedelta, timezone
from math import acos, asin, cos, degrees, radians, sin, tan


def _julian_day(utc):
    y, m = utc.year, utc.month
    d = utc.day + (utc.hour * 3600 + utc.minute * 60 + utc.second + utc.microsecond / 1e6) / 86400
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def _solar(when, lon):
    """Return (declination degrees, true solar time in minutes)."""
    utc = when.astimezone(timezone.utc)
    jc = (_julian_day(utc) - 2451545) / 36525
    L = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360
    M = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)
    e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)
    Mr = radians(M)
    C = (sin(Mr) * (1.914602 - jc * (0.004817 + 0.000014 * jc))
         + sin(2 * Mr) * (0.019993 - 0.000101 * jc) + sin(3 * Mr) * 0.000289)
    omega = radians(125.04 - 1934.136 * jc)
    app = L + C - 0.00569 - 0.00478 * sin(omega)
    eps0 = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * cos(omega)
    decl = degrees(asin(sin(radians(eps)) * sin(radians(app))))
    y = tan(radians(eps / 2)) ** 2
    Lr = radians(L)
    eqt = 4 * degrees(y * sin(2 * Lr) - 2 * e * sin(Mr) + 4 * e * y * sin(Mr) * cos(2 * Lr)
                      - 0.5 * y * y * sin(4 * Lr) - 1.25 * e * e * sin(2 * Mr))
    minutes = utc.hour * 60 + utc.minute + utc.second / 60 + utc.microsecond / 6e7
    tst = (minutes + eqt + 4 * lon) % 1440
    return decl, tst


def solar_elevation(when, lat, lon):
    """Sun elevation in degrees at an aware datetime."""
    decl, tst = _solar(when, lon)
    ha = radians(tst / 4 - 180)
    la, de = radians(lat), radians(decl)
    arg = sin(la) * sin(de) + cos(la) * cos(de) * cos(ha)
    return 90 - degrees(acos(max(-1.0, min(1.0, arg))))


def is_morning(when, lon):
    """True when local solar time is before noon."""
    return _solar(when, lon)[1] < 720


def sun_times(day, lat, lon, tz):
    """(sunrise, sunset) as aware datetimes in tz for the local date, or None."""
    start = datetime(day.year, day.month, day.day, tzinfo=tz)
    # Step in UTC so DST changes cannot skew the scan.
    start_utc = start.astimezone(timezone.utc)
    end_utc = (datetime(day.year, day.month, day.day) + timedelta(days=1)).replace(tzinfo=tz)
    end_utc = end_utc.astimezone(timezone.utc)
    limit = -0.833
    rise = sset = None
    step = timedelta(minutes=10)
    t = start_utc
    prev = solar_elevation(t, lat, lon) - limit
    while t < end_utc:
        nxt = min(t + step, end_utc)
        cur = solar_elevation(nxt, lat, lon) - limit
        if (prev < 0) != (cur < 0):
            lo, hi = t, nxt
            while (hi - lo).total_seconds() > 5:
                mid = lo + (hi - lo) / 2
                if (solar_elevation(mid, lat, lon) - limit < 0) == (prev < 0):
                    lo = mid
                else:
                    hi = mid
            found = (lo + (hi - lo) / 2).astimezone(tz)
            if prev < 0 and rise is None:
                rise = found
            elif prev >= 0 and sset is None:
                sset = found
        t, prev = nxt, cur
    return rise, sset


def default_location(tz_offset_hours):
    """Used when no location is set: sunrise near 06:00, sunset near 18:00."""
    return (0.0, 15.0 * tz_offset_hours)


def local_offset_hours():
    off = datetime.now().astimezone().utcoffset()
    return off.total_seconds() / 3600 if off else 0.0


class SkyClock:
    """Real local time, or a fixed start that runs at a speed."""

    def __init__(self, at=None, speed=1.0, wall=None, mono=time.monotonic):
        self.wall = wall or (lambda: datetime.now().astimezone())
        self.mono = mono
        self.speed = speed
        self.live = at is None and speed == 1
        if at is None:
            self.start = self.wall()
        else:
            if isinstance(at, str):
                at = datetime.fromisoformat(at)
            self.start = at if at.tzinfo else at.astimezone()
        self.mono0 = mono()

    def now(self):
        if self.live:
            return self.wall()
        return self.start + timedelta(seconds=(self.mono() - self.mono0) * self.speed)
