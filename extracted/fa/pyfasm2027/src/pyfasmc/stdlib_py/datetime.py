"""Pure-FASM compiled `datetime` stdlib module (Gregorian calendar via Hinnant algorithm)."""

from __future__ import annotations

from _pyfasmc_native import time_wall


def _pad2(v: int) -> str:
    return ("0" + str(v)) if 0 <= v < 10 else str(v)


def _pad4(v: int) -> str:
    s: str = str(v)
    while len(s) < 4:
        s = "0" + s
    return s


def _pad6(v: int) -> str:
    s: str = str(v)
    while len(s) < 6:
        s = "0" + s
    return s


def _days_from_civil(y: int, m: int, d: int) -> int:
    # Howard Hinnant algorithm: days since 1970-01-01.
    yy: int = y - (1 if m <= 2 else 0)
    era: int = yy // 400
    yoe: int = yy - era * 400
    mp: int = m + (9 if m <= 2 else -3)
    doy: int = (153 * mp + 2) // 5 + d - 1
    doe: int = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def _civil_from_days(z: int) -> tuple[int, int, int]:
    zz: int = z + 719468
    era: int = zz // 146097
    doe: int = zz - era * 146097
    yoe: int = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y: int = yoe + era * 400
    doy: int = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp: int = (5 * doy + 2) // 153
    d: int = doy - (153 * mp + 2) // 5 + 1
    m: int = mp + (3 if mp < 10 else -9)
    if m <= 2:
        y += 1
    return y, m, d


_MONTH_ABBR: tuple[str, ...] = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
_MONTH_NAMES: tuple[str, ...] = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _month_abbr(m: int) -> str:
    if 1 <= m <= 12:
        return _MONTH_ABBR[m]
    return ""


def _month_name(m: int) -> str:
    if 1 <= m <= 12:
        return _MONTH_NAMES[m]
    return ""


class timedelta:
    """Time duration in days, seconds, and microseconds."""

    days: int
    seconds: int
    microseconds: int

    def __init__(
        self,
        days: float = 0.0,
        seconds: float = 0.0,
        microseconds: float = 0.0,
        minutes: float = 0.0,
        hours: float = 0.0,
    ) -> None:
        total_us: int = int(
            (days * 86400.0 + hours * 3600.0 + minutes * 60.0 + seconds) * 1000000.0
            + microseconds
        )
        self.days = total_us // 86400000000
        rem: int = total_us - self.days * 86400000000
        self.seconds = rem // 1000000
        self.microseconds = rem - self.seconds * 1000000

    def total_seconds(self) -> float:
        return self.days * 86400.0 + self.seconds + self.microseconds / 1000000.0

    def __str__(self) -> str:
        h: int = self.seconds // 3600
        m: int = (self.seconds % 3600) // 60
        s: int = self.seconds % 60
        base: str = str(h) + ":" + _pad2(m) + ":" + _pad2(s)
        if self.microseconds > 0:
            base = base + "." + _pad6(self.microseconds)
        if self.days != 0:
            noun: str = "day" if (self.days == 1 or self.days == -1) else "days"
            return str(self.days) + " " + noun + ", " + base
        return base


class _DateTimeBase:
    """Common base for date, time, and datetime providing virtual `strftime`."""

    def strftime(self, fmt: str) -> str:
        _f: str = fmt
        return ""

    def __str__(self) -> str:
        return ""


class date(_DateTimeBase):
    """Gregorian calendar date (year, month, day)."""

    year: int
    month: int
    day: int

    def __init__(self, year: int, month: int, day: int) -> None:
        self.year = year
        self.month = month
        self.day = day

    def toordinal(self) -> int:
        return _days_from_civil(self.year, self.month, self.day) + 719163

    def replace(self, year: int = -1, month: int = -1, day: int = -1) -> date:
        ny: int = self.year if year < 0 else year
        nm: int = self.month if month < 0 else month
        nd: int = self.day if day < 0 else day
        return date(ny, nm, nd)

    def __sub__(self, other: date) -> timedelta:
        return timedelta(days=self.toordinal() - other.toordinal())

    def add_delta(self, delta: timedelta) -> date:
        total_d: int = _days_from_civil(self.year, self.month, self.day) + delta.days
        y, m, d = _civil_from_days(total_d)
        return date(y, m, d)

    def sub_delta(self, delta: timedelta) -> date:
        total_d: int = _days_from_civil(self.year, self.month, self.day) - delta.days
        y, m, d = _civil_from_days(total_d)
        return date(y, m, d)

    def __lt__(self, other: date) -> bool:
        return self.toordinal() < other.toordinal()

    def __le__(self, other: date) -> bool:
        return self.toordinal() <= other.toordinal()

    def __gt__(self, other: date) -> bool:
        return self.toordinal() > other.toordinal()

    def __ge__(self, other: date) -> bool:
        return self.toordinal() >= other.toordinal()

    def __eq__(self, other: date) -> bool:  # type: ignore[override]
        return self.toordinal() == other.toordinal()

    def __ne__(self, other: date) -> bool:  # type: ignore[override]
        return self.toordinal() != other.toordinal()

    def weekday(self) -> int:
        # Monday = 0 .. Sunday = 6 (1970-01-01 was Thursday = 3)
        return (_days_from_civil(self.year, self.month, self.day) + 3) % 7

    def isoformat(self) -> str:
        return _pad4(self.year) + "-" + _pad2(self.month) + "-" + _pad2(self.day)

    def strftime(self, fmt: str) -> str:
        out: list[str] = []
        i: int = 0
        while i < len(fmt):
            if fmt[i] == "%" and i + 1 < len(fmt):
                code: str = fmt[i + 1]
                if code == "Y":
                    out.append(_pad4(self.year))
                elif code == "y":
                    out.append(_pad2(self.year % 100))
                elif code == "m":
                    out.append(_pad2(self.month))
                elif code == "b":
                    out.append(_month_abbr(self.month))
                elif code == "B":
                    out.append(_month_name(self.month))
                elif code == "d":
                    out.append(_pad2(self.day))
                elif code == "%":
                    out.append("%")
                else:
                    out.append("%" + code)
                i += 2
                continue
            out.append(fmt[i])
            i += 1
        return "".join(out)

    def __str__(self) -> str:
        return self.isoformat()

    @staticmethod
    def fromtimestamp(ts: float) -> date:
        days: int = int(ts // 86400.0)
        y, m, d = _civil_from_days(days)
        return date(y, m, d)

    @staticmethod
    def today() -> date:
        return date.fromtimestamp(time_wall())

    @staticmethod
    def fromisoformat(date_string: str) -> date:
        s: str = date_string.strip()
        if len(s) != 10 or s[4] != "-" or s[7] != "-":
            raise ValueError("Invalid isoformat string")
        y: int = int(s[0:4])
        mo: int = int(s[5:7])
        d: int = int(s[8:10])
        if y < 1 or mo < 1 or mo > 12 or d < 1 or d > 31:
            raise ValueError("Invalid isoformat string")
        cy, cmo, cd = _civil_from_days(_days_from_civil(y, mo, d))
        if cy != y or cmo != mo or cd != d:
            raise ValueError("Invalid isoformat string")
        return date(y, mo, d)


class time(_DateTimeBase):
    """Time of day (hour, minute, second, microsecond)."""

    hour: int
    minute: int
    second: int
    microsecond: int

    def __init__(
        self, hour: int = 0, minute: int = 0, second: int = 0, microsecond: int = 0
    ) -> None:
        self.hour = hour
        self.minute = minute
        self.second = second
        self.microsecond = microsecond

    def _to_us(self) -> int:
        return (
            (self.hour * 3600 + self.minute * 60 + self.second) * 1000000 + self.microsecond
        )

    def __lt__(self, other: time) -> bool:
        return self._to_us() < other._to_us()

    def __le__(self, other: time) -> bool:
        return self._to_us() <= other._to_us()

    def __gt__(self, other: time) -> bool:
        return self._to_us() > other._to_us()

    def __ge__(self, other: time) -> bool:
        return self._to_us() >= other._to_us()

    def __eq__(self, other: time) -> bool:  # type: ignore[override]
        return self._to_us() == other._to_us()

    def __ne__(self, other: time) -> bool:  # type: ignore[override]
        return self._to_us() != other._to_us()

    def isoformat(self) -> str:
        base: str = _pad2(self.hour) + ":" + _pad2(self.minute) + ":" + _pad2(self.second)
        if self.microsecond > 0:
            return base + "." + _pad6(self.microsecond)
        return base

    def strftime(self, fmt: str) -> str:
        out: list[str] = []
        i: int = 0
        while i < len(fmt):
            if fmt[i] == "%" and i + 1 < len(fmt):
                code: str = fmt[i + 1]
                if code == "H":
                    out.append(_pad2(self.hour))
                elif code == "M":
                    out.append(_pad2(self.minute))
                elif code == "S":
                    out.append(_pad2(self.second))
                elif code == "f":
                    out.append(_pad6(self.microsecond))
                elif code == "%":
                    out.append("%")
                else:
                    out.append("%" + code)
                i += 2
                continue
            out.append(fmt[i])
            i += 1
        return "".join(out)

    def __str__(self) -> str:
        return self.isoformat()


class datetime(_DateTimeBase):
    """Naive UTC Gregorian date + time."""

    year: int
    month: int
    day: int
    hour: int
    minute: int
    second: int
    microsecond: int

    def __init__(
        self,
        year: int,
        month: int,
        day: int,
        hour: int = 0,
        minute: int = 0,
        second: int = 0,
        microsecond: int = 0,
    ) -> None:
        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute
        self.second = second
        self.microsecond = microsecond

    def date(self) -> date:
        return date(self.year, self.month, self.day)

    def time(self) -> time:
        return time(self.hour, self.minute, self.second, self.microsecond)

    def timestamp(self) -> float:
        days: int = _days_from_civil(self.year, self.month, self.day)
        return (
            days * 86400.0
            + self.hour * 3600.0
            + self.minute * 60.0
            + self.second
            + self.microsecond / 1000000.0
        )

    def __lt__(self, other: datetime) -> bool:
        return self.timestamp() < other.timestamp()

    def __le__(self, other: datetime) -> bool:
        return self.timestamp() <= other.timestamp()

    def __gt__(self, other: datetime) -> bool:
        return self.timestamp() > other.timestamp()

    def __ge__(self, other: datetime) -> bool:
        return self.timestamp() >= other.timestamp()

    def __eq__(self, other: datetime) -> bool:  # type: ignore[override]
        return self.timestamp() == other.timestamp()

    def __ne__(self, other: datetime) -> bool:  # type: ignore[override]
        return self.timestamp() != other.timestamp()

    def weekday(self) -> int:
        return (_days_from_civil(self.year, self.month, self.day) + 3) % 7

    def replace(
        self,
        year: int = -1,
        month: int = -1,
        day: int = -1,
        hour: int = -1,
        minute: int = -1,
        second: int = -1,
        microsecond: int = -1,
    ) -> datetime:
        return datetime(
            self.year if year < 0 else year,
            self.month if month < 0 else month,
            self.day if day < 0 else day,
            self.hour if hour < 0 else hour,
            self.minute if minute < 0 else minute,
            self.second if second < 0 else second,
            self.microsecond if microsecond < 0 else microsecond,
        )

    def __add__(self, delta: timedelta) -> datetime:
        base_days: int = _days_from_civil(self.year, self.month, self.day)
        day_us: int = (
            (self.hour * 3600 + self.minute * 60 + self.second) * 1000000
            + self.microsecond
            + delta.seconds * 1000000
            + delta.microseconds
        )
        carry_days: int = day_us // 86400000000
        rem_us: int = day_us - carry_days * 86400000000
        y, m, d = _civil_from_days(base_days + delta.days + carry_days)
        tot_s: int = rem_us // 1000000
        us: int = rem_us - tot_s * 1000000
        hh: int = tot_s // 3600
        rem_s: int = tot_s - hh * 3600
        mm: int = rem_s // 60
        ss: int = rem_s - mm * 60
        return datetime(y, m, d, hh, mm, ss, us)

    def __sub__(self, delta: timedelta) -> datetime:
        neg: timedelta = timedelta(
            days=-delta.days, seconds=-delta.seconds, microseconds=-delta.microseconds
        )
        return self.__add__(neg)

    def add_delta(self, delta: timedelta) -> datetime:
        return datetime.fromtimestamp(self.timestamp() + delta.total_seconds())

    def diff(self, other: datetime) -> timedelta:
        us_a: int = int(self.timestamp() * 1000000.0)
        us_b: int = int(other.timestamp() * 1000000.0)
        return timedelta(0, 0, us_a - us_b)

    def isoformat(self, sep: str = "T") -> str:
        d_s: str = _pad4(self.year) + "-" + _pad2(self.month) + "-" + _pad2(self.day)
        t_s: str = _pad2(self.hour) + ":" + _pad2(self.minute) + ":" + _pad2(self.second)
        if self.microsecond > 0:
            t_s = t_s + "." + _pad6(self.microsecond)
        return d_s + sep + t_s

    def strftime(self, fmt: str) -> str:
        out: list[str] = []
        i: int = 0
        while i < len(fmt):
            if fmt[i] == "%" and i + 1 < len(fmt):
                code: str = fmt[i + 1]
                if code == "Y":
                    out.append(_pad4(self.year))
                elif code == "y":
                    out.append(_pad2(self.year % 100))
                elif code == "m":
                    out.append(_pad2(self.month))
                elif code == "b":
                    out.append(_month_abbr(self.month))
                elif code == "B":
                    out.append(_month_name(self.month))
                elif code == "d":
                    out.append(_pad2(self.day))
                elif code == "H":
                    out.append(_pad2(self.hour))
                elif code == "M":
                    out.append(_pad2(self.minute))
                elif code == "S":
                    out.append(_pad2(self.second))
                elif code == "f":
                    out.append(_pad6(self.microsecond))
                elif code == "%":
                    out.append("%")
                else:
                    out.append("%" + code)
                i += 2
                continue
            out.append(fmt[i])
            i += 1
        return "".join(out)

    def __str__(self) -> str:
        return self.isoformat(" ")

    @staticmethod
    def combine(d: date, t: time) -> datetime:  # type: ignore[valid-type]
        return datetime(
            d.year, d.month, d.day, t.hour, t.minute, t.second, t.microsecond  # type: ignore[attr-defined]
        )

    @staticmethod
    def strptime(date_string: str, fmt: str) -> datetime:
        y: int = 1900
        mo: int = 1
        d: int = 1
        hh: int = 0
        mm: int = 0
        ss: int = 0
        us: int = 0
        si: int = 0
        fi: int = 0
        sn: int = len(date_string)
        fn: int = len(fmt)
        while fi < fn:
            ch: str = fmt[fi]
            if ch == "%" and fi + 1 < fn:
                code: str = fmt[fi + 1]
                fi += 2
                if code == "%":
                    if si >= sn or date_string[si] != "%":
                        raise ValueError("time data does not match format")
                    si += 1
                    continue
                if code == "Y":
                    if si + 4 > sn:
                        raise ValueError("time data does not match format")
                    y = int(date_string[si : si + 4])
                    si += 4
                elif code in ("m", "d", "H", "M", "S"):
                    if si >= sn:
                        raise ValueError("time data does not match format")
                    c0: int = ord(date_string[si])
                    if c0 < 48 or c0 > 57:
                        raise ValueError("time data does not match format")
                    end_d: int = si + 1
                    if end_d < sn:
                        c1: int = ord(date_string[end_d])
                        if c1 >= 48 and c1 <= 57:
                            end_d += 1
                    val_d: int = int(date_string[si:end_d])
                    si = end_d
                    if code == "m":
                        mo = val_d
                    elif code == "d":
                        d = val_d
                    elif code == "H":
                        hh = val_d
                    elif code == "M":
                        mm = val_d
                    else:
                        ss = val_d
                elif code == "f":
                    end_f: int = si
                    while end_f < sn and end_f - si < 6:
                        cf: int = ord(date_string[end_f])
                        if cf < 48 or cf > 57:
                            break
                        end_f += 1
                    if end_f == si:
                        raise ValueError("time data does not match format")
                    frac_s: str = date_string[si:end_f]
                    while len(frac_s) < 6:
                        frac_s = frac_s + "0"
                    us = int(frac_s)
                    si = end_f
                else:
                    raise ValueError("unsupported strptime directive")
            else:
                if si >= sn or date_string[si] != ch:
                    raise ValueError("time data does not match format")
                si += 1
                fi += 1
        if si != sn:
            raise ValueError("unconverted data remains")
        return datetime(y, mo, d, hh, mm, ss, us)

    @staticmethod
    def fromisoformat(date_string: str) -> datetime:
        s: str = date_string.strip()
        if s.endswith("Z"):
            s = s[: len(s) - 1]
        if len(s) < 10 or s[4] != "-" or s[7] != "-":
            raise ValueError("Invalid isoformat string")
        y: int = int(s[0:4])
        mo: int = int(s[5:7])
        d: int = int(s[8:10])
        hh: int = 0
        mm: int = 0
        ss: int = 0
        us: int = 0
        if len(s) > 10:
            sep: str = s[10]
            if sep != "T" and sep != "t" and sep != " ":
                raise ValueError("Invalid isoformat string")
            tpart: str = s[11:]
            if len(tpart) >= 5 and tpart[2] == ":":
                hh = int(tpart[0:2])
                mm = int(tpart[3:5])
                if len(tpart) >= 8 and tpart[5] == ":":
                    ss = int(tpart[6:8])
                    if len(tpart) > 8 and tpart[8] == ".":
                        frac: str = tpart[9:]
                        clean: str = ""
                        fi: int = 0
                        while fi < len(frac) and fi < 6:
                            ch: str = frac[fi]
                            if "0" <= ch <= "9":
                                clean = clean + ch
                                fi += 1
                            else:
                                break
                        while len(clean) < 6:
                            clean = clean + "0"
                        us = int(clean)
            else:
                raise ValueError("Invalid isoformat string")
        return datetime(y, mo, d, hh, mm, ss, us)

    @staticmethod
    def fromtimestamp(ts: float) -> datetime:
        whole_sec: int = int(ts)
        if ts < 0.0 and float(whole_sec) != ts:
            whole_sec -= 1
        us: int = int((ts - whole_sec) * 1000000.0 + 0.5)
        if us >= 1000000:
            whole_sec += 1
            us -= 1000000
        days: int = whole_sec // 86400
        sod: int = whole_sec - days * 86400
        h: int = sod // 3600
        m: int = (sod % 3600) // 60
        s: int = sod % 60
        y, mo, d = _civil_from_days(days)
        return datetime(y, mo, d, h, m, s, us)

    @staticmethod
    def utcnow() -> datetime:
        return datetime.fromtimestamp(time_wall())

    @staticmethod
    def now(tz: timezone | None = None) -> datetime:
        ts: float = time_wall()
        if tz is not None:
            ts += tz.utcoffset_seconds()
        return datetime.fromtimestamp(ts)


class timezone:
    """Fixed-offset timezone matching `datetime.timezone`."""

    _offset: timedelta
    _name: str

    def __init__(self, offset: timedelta, name: str = "") -> None:
        self._offset = offset
        self._name = name

    def utcoffset(self) -> timedelta:
        return self._offset

    def utcoffset_seconds(self) -> float:
        return self._offset.total_seconds()

    def tzname(self) -> str:
        if len(self._name) > 0:
            return self._name
        total: int = int(self._offset.total_seconds())
        sign: str = "+" if total >= 0 else "-"
        if total < 0:
            total = -total
        hrs: int = total // 3600
        mins: int = (total % 3600) // 60
        return "UTC" + sign + _pad2(hrs) + ":" + _pad2(mins)


UTC: timezone = timezone(timedelta(0), "UTC")
