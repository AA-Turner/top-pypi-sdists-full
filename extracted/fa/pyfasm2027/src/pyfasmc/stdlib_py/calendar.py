"""Pure-FASM compiled `calendar` stdlib module (Gregorian calendar helpers)."""

from __future__ import annotations

MONDAY: int = 0
TUESDAY: int = 1
WEDNESDAY: int = 2
THURSDAY: int = 3
FRIDAY: int = 4
SATURDAY: int = 5
SUNDAY: int = 6

JANUARY: int = 1
FEBRUARY: int = 2
MARCH: int = 3
APRIL: int = 4
MAY: int = 5
JUNE: int = 6
JULY: int = 7
AUGUST: int = 8
SEPTEMBER: int = 9
OCTOBER: int = 10
NOVEMBER: int = 11
DECEMBER: int = 12


def isleap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def leapdays(y1: int, y2: int) -> int:
    a: int = y1 - 1
    b: int = y2 - 1
    return (b // 4 - a // 4) - (b // 100 - a // 100) + (b // 400 - a // 400)


def _days_in_month(year: int, month: int) -> int:
    if month < 1 or month > 12:
        raise ValueError("calendar: bad month number")
    if month == 2:
        return 29 if isleap(year) else 28
    if month == 4 or month == 6 or month == 9 or month == 11:
        return 30
    return 31


def weekday(year: int, month: int, day: int) -> int:
    """Return weekday (0=Monday .. 6=Sunday) using Hinnant's civil-to-days formula."""
    y: int = year - (1 if month <= 2 else 0)
    era: int = (y if y >= 0 else y - 399) // 400
    yoe: int = y - era * 400
    mp: int = month + (-3 if month > 2 else 9)
    doy: int = (153 * mp + 2) // 5 + day - 1
    doe: int = yoe * 365 + yoe // 4 - yoe // 100 + doy
    z: int = era * 146097 + doe - 719468  # 1970-01-01 = 0 (Thursday = 3)
    return (z + 3) % 7


def monthrange(year: int, month: int) -> tuple[int, int]:
    """Return (first_weekday, number_of_days) for the given month."""
    return weekday(year, month, 1), _days_in_month(year, month)
