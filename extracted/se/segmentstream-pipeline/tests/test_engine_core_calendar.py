"""Daily calendars: availability, keys, latest ranges, validation."""

from datetime import UTC, date, datetime

import pytest

from segmentstream.engine.core import DailyCalendar

NOW = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)


def test_keys_cover_available_days_only():
    calendar = DailyCalendar(date(2026, 3, 1))
    assert calendar.last_available(NOW) == date(2026, 3, 9)
    assert calendar.keys(date(2026, 2, 20), date(2026, 3, 31), NOW) == tuple(
        f"2026-03-0{day}" for day in range(1, 10)
    )
    assert calendar.keys(date(2026, 3, 3), date(2026, 3, 3), NOW) == ("2026-03-03",)
    assert calendar.keys(date(2026, 3, 10), date(2026, 3, 12), NOW) == ()


def test_end_is_exclusive_and_offset_admits_today():
    ended = DailyCalendar(date(2026, 3, 1), date(2026, 3, 5))
    assert ended.keys(date(2026, 3, 1), date(2026, 3, 31), NOW) == (
        "2026-03-01",
        "2026-03-02",
        "2026-03-03",
        "2026-03-04",
    )
    today = DailyCalendar(date(2026, 3, 1), end_offset=1)
    assert today.last_available(NOW) == date(2026, 3, 10)


def test_timezone_decides_the_day():
    # 2026-03-10 12:00 UTC is already 2026-03-11 in Auckland, so 2026-03-10 is complete there.
    auckland = DailyCalendar(date(2026, 3, 1), timezone="Pacific/Auckland")
    assert auckland.last_available(NOW) == date(2026, 3, 10)
    honolulu = DailyCalendar(date(2026, 3, 1), timezone="Pacific/Honolulu")
    assert honolulu.last_available(NOW) == date(2026, 3, 9)


def test_latest_and_nothing_available_yet():
    calendar = DailyCalendar(date(2026, 3, 1))
    assert calendar.latest(3, NOW) == (date(2026, 3, 7), date(2026, 3, 9))
    assert calendar.latest(30, NOW) == (date(2026, 3, 1), date(2026, 3, 9))
    future = DailyCalendar(date(2026, 4, 1))
    assert future.last_available(NOW) is None
    assert future.latest(1, NOW) is None
    assert future.keys(date(2026, 1, 1), date(2026, 12, 31), NOW) == ()


def test_coverage_and_grid():
    wide = DailyCalendar(date(2025, 1, 1))
    narrow = DailyCalendar(date(2026, 1, 1), date(2026, 6, 1))
    assert wide.covers(narrow)
    assert not narrow.covers(wide)
    assert DailyCalendar(date(2025, 1, 1), date(2026, 3, 1)).covers(narrow) is False
    assert wide.grid == ("UTC", 0)
    assert DailyCalendar(date(2025, 1, 1), timezone="Europe/London").grid != wide.grid


def test_roundtrip_and_validation():
    calendar = DailyCalendar(date(2026, 1, 1), date(2026, 2, 1), "Europe/London", 1)
    assert DailyCalendar.from_dict(calendar.to_dict()) == calendar
    for bad in (
        {"startDate": "2026-1-1"},
        {"startDate": "2026-01-01", "endDate": "2025-01-01"},
        {"startDate": "2026-01-01", "timezone": "Mars/Olympus"},
        {"startDate": "2026-01-01", "endOffset": "1"},
        {"startDate": 20260101},
    ):
        with pytest.raises(ValueError):
            DailyCalendar.from_dict(bad)
    with pytest.raises(ValueError):
        calendar.keys(date(2026, 1, 1), date(2026, 1, 2), datetime(2026, 1, 5))
    with pytest.raises(ValueError):
        calendar.latest(0, NOW)
