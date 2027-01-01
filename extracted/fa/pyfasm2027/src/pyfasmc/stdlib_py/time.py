"""Pure-FASM compiled `time` stdlib module (monotonic, wall clock, sleep, strftime)."""

from __future__ import annotations

from _pyfasmc_native import time_monotonic, time_sleep, time_wall


def monotonic() -> float:
    return time_monotonic()


def perf_counter() -> float:
    return time_monotonic()


def time() -> float:
    return time_wall()


def time_ns() -> int:
    """Wall-clock Unix time in nanoseconds (derived from float64 `time_wall`)."""
    return int(time_wall() * 1000000000.0)


def monotonic_ns() -> int:
    """Monotonic clock in nanoseconds (derived from float64 `time_monotonic`)."""
    return int(time_monotonic() * 1000000000.0)


def perf_counter_ns() -> int:
    """Performance counter in nanoseconds (derived from float64 `time_monotonic`)."""
    return int(time_monotonic() * 1000000000.0)


def sleep(seconds: float) -> None:
    time_sleep(seconds)


def _pad2(v: int) -> str:
    return ("0" + str(v)) if v < 10 else str(v)


def _pad4(v: int) -> str:
    s: str = str(v)
    while len(s) < 4:
        s = "0" + s
    return s


def _civil_from_days(z: int) -> tuple[int, int, int]:
    """Howard Hinnant's exact proleptic Gregorian conversion from Unix day count."""
    z2: int = z + 719468
    era: int = (z2 if z2 >= 0 else z2 - 146096) // 146097
    doe: int = z2 - era * 146097
    yoe: int = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y: int = yoe + era * 400
    doy: int = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp: int = (5 * doy + 2) // 153
    d: int = doy - (153 * mp + 2) // 5 + 1
    m: int = mp + (3 if mp < 10 else -9)
    if m <= 2:
        y += 1
    return y, m, d


def strftime(fmt: str, ts: float = -1.0) -> str:
    """Format UTC Unix timestamp with `%Y`, `%m`, `%d`, `%H`, `%M`, `%S`, `%%`."""
    raw: float = time_wall() if ts < 0.0 else ts
    secs: int = int(raw)
    days: int = secs // 86400
    rem: int = secs - days * 86400
    if rem < 0:
        days -= 1
        rem += 86400
    year, month, day = _civil_from_days(days)
    hour: int = rem // 3600
    minute: int = (rem - hour * 3600) // 60
    second: int = rem - hour * 3600 - minute * 60
    out: list[str] = []
    i: int = 0
    n: int = len(fmt)
    while i < n:
        ch: str = fmt[i]
        if ch == "%" and i + 1 < n:
            code: str = fmt[i + 1]
            if code == "Y":
                out.append(_pad4(year))
            elif code == "m":
                out.append(_pad2(month))
            elif code == "d":
                out.append(_pad2(day))
            elif code == "H":
                out.append(_pad2(hour))
            elif code == "M":
                out.append(_pad2(minute))
            elif code == "S":
                out.append(_pad2(second))
            elif code == "%":
                out.append("%")
            else:
                out.append("%" + code)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


class struct_time:
    """Calendar breakdown returned by `time.gmtime` / `time.localtime` (UTC)."""

    tm_year: int
    tm_mon: int
    tm_mday: int
    tm_hour: int
    tm_min: int
    tm_sec: int
    tm_wday: int
    tm_yday: int
    tm_isdst: int

    def __init__(
        self,
        tm_year: int,
        tm_mon: int,
        tm_mday: int,
        tm_hour: int,
        tm_min: int,
        tm_sec: int,
        tm_wday: int = 0,
        tm_yday: int = 1,
        tm_isdst: int = 0,
    ) -> None:
        self.tm_year = tm_year
        self.tm_mon = tm_mon
        self.tm_mday = tm_mday
        self.tm_hour = tm_hour
        self.tm_min = tm_min
        self.tm_sec = tm_sec
        self.tm_wday = tm_wday
        self.tm_yday = tm_yday
        self.tm_isdst = tm_isdst


def _is_leap(y: int) -> bool:
    return (y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)


def _day_of_year(y: int, m: int, d: int) -> int:
    mdays: list[int] = [31, 29 if _is_leap(y) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    total: int = d
    i: int = 0
    while i < m - 1:
        total += mdays[i]
        i += 1
    return total


def gmtime(ts: float = -1.0) -> struct_time:
    """Convert Unix timestamp to UTC `struct_time` via Hinnant algorithm."""
    raw: float = time_wall() if ts < 0.0 else ts
    secs: int = int(raw)
    days: int = secs // 86400
    rem: int = secs - days * 86400
    if rem < 0:
        days -= 1
        rem += 86400
    year, month, day = _civil_from_days(days)
    hour: int = rem // 3600
    minute: int = (rem - hour * 3600) // 60
    second: int = rem - hour * 3600 - minute * 60
    wday: int = (days + 3) % 7  # 1970-01-01 was Thursday (3)
    if wday < 0:
        wday += 7
    yday: int = _day_of_year(year, month, day)
    return struct_time(year, month, day, hour, minute, second, wday, yday, 0)


def localtime(ts: float = -1.0) -> struct_time:
    """Return `struct_time` for timestamp (UTC fallback without OS timezone DB)."""
    return gmtime(ts)
