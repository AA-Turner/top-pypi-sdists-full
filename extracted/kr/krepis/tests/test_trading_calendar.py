"""Unit tests for krepis.trading_calendar."""
import datetime as datetime_module
import runpy
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from krepis import trading_calendar
from krepis.trading_calendar import (
    NYSE_CALENDAR_COVERS_THROUGH,
    NYSE_EARLY_CLOSES,
    NYSE_HOLIDAYS,
    TradingCalendarExpiredError,
    add_trading_days,
    count_trading_days,
    is_market_hours,
    is_trading_day,
    last_closed_trading_day,
    next_trading_day,
    previous_trading_day,
    session_close_et,
    subtract_trading_days,
)

_ET = ZoneInfo("America/New_York")


class TestIsTradingDay:
    def test_regular_weekday(self):
        assert is_trading_day(date(2026, 4, 16)) is True  # Thursday

    def test_weekend_saturday(self):
        assert is_trading_day(date(2026, 4, 18)) is False

    def test_weekend_sunday(self):
        assert is_trading_day(date(2026, 4, 19)) is False

    def test_new_years_day(self):
        assert is_trading_day(date(2026, 1, 1)) is False

    def test_good_friday_2026(self):
        assert is_trading_day(date(2026, 4, 3)) is False

    def test_independence_day_observed_2026(self):
        """2026 July 4 is a Saturday; observed on Friday July 3."""
        assert is_trading_day(date(2026, 7, 3)) is False
        assert is_trading_day(date(2026, 7, 2)) is True

    def test_national_day_of_mourning_2025_01_09(self):
        """NYSE was closed for President Carter's National Day of Mourning."""
        assert is_trading_day(date(2025, 1, 9)) is False

    def test_raises_past_calendar_coverage(self):
        """The table must fail loud past its verified range, not silently answer
        True for every weekday."""
        past = NYSE_CALENDAR_COVERS_THROUGH + timedelta(days=1)
        with pytest.raises(TradingCalendarExpiredError) as exc_info:
            is_trading_day(past)
        assert NYSE_CALENDAR_COVERS_THROUGH.isoformat() in str(exc_info.value)

    def test_last_covered_date_still_answers(self):
        # The boundary itself is not expired.
        is_trading_day(NYSE_CALENDAR_COVERS_THROUGH)

    def test_today_is_new_yorks_day_when_utc_is_already_tomorrow(
        self, monkeypatch, capsys
    ):
        """A host on UTC must report the exchange's own date as "today".

        At 2026-12-25 01:30 UTC, New York is still 2026-12-24 (Thursday) — an
        open session. Taking ``date.today()`` on that host yields the Christmas
        holiday (and, with ``date.today`` frozen to the UTC date, the wrong day
        for every ``d is None`` default). This freezes both clocks: the UTC
        instant, so ``datetime.now`` keeps real timezone conversion, and the
        naive ``date.today`` at 2026-12-25, so a default that read the host's
        date would fail here rather than pass by accident.
        """
        frozen_utc = datetime(2026, 12, 25, 1, 30, tzinfo=timezone.utc)

        class _FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                if tz is None:
                    return frozen_utc.replace(tzinfo=None)
                return frozen_utc.astimezone(tz)

        class _FrozenDate(date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 25)

        monkeypatch.setattr(trading_calendar, "datetime", _FrozenDateTime)
        monkeypatch.setattr(trading_calendar, "date", _FrozenDate)

        # Defaults read New York's date (2026-12-24), not the UTC host date.
        assert is_trading_day() is True
        assert next_trading_day() == date(2026, 12, 28)
        assert previous_trading_day() == date(2026, 12, 23)

        # Explicit dates keep their own answers, independent of the clock.
        assert is_trading_day(date(2026, 12, 25)) is False
        assert previous_trading_day(date(2026, 12, 25)) == date(2026, 12, 24)

        # The module entry point under the same frozen clock: replacing the
        # datetime module's classes reaches the fresh module runpy executes.
        monkeypatch.setattr(sys, "argv", ["trading_calendar.py"])
        with monkeypatch.context() as patch:
            patch.setattr(datetime_module, "datetime", _FrozenDateTime)
            patch.setattr(datetime_module, "date", _FrozenDate)
            with pytest.raises(SystemExit) as no_arg_exit:
                runpy.run_path(trading_calendar.__file__, run_name="__main__")
        assert no_arg_exit.value.code == 0
        assert (
            capsys.readouterr().out.strip()
            == "2026-12-24 (Thursday): TRADING DAY"
        )

        # An explicit holiday date still prints its own closed-session output.
        monkeypatch.setattr(sys, "argv", ["trading_calendar.py", "2026-12-25"])
        with monkeypatch.context() as patch:
            patch.setattr(datetime_module, "datetime", _FrozenDateTime)
            patch.setattr(datetime_module, "date", _FrozenDate)
            with pytest.raises(SystemExit) as explicit_exit:
                runpy.run_path(trading_calendar.__file__, run_name="__main__")
        assert explicit_exit.value.code == 0
        assert capsys.readouterr().out.strip() == (
            "2026-12-25 (Friday): MARKET_CLOSED (NYSE holiday)"
            " — next trading day: 2026-12-28"
        )


class TestNextTradingDay:
    def test_skips_weekend(self):
        assert next_trading_day(date(2026, 4, 17)) == date(2026, 4, 20)  # Fri → Mon

    def test_skips_holiday(self):
        assert next_trading_day(date(2026, 4, 2)) == date(2026, 4, 6)

    def test_consecutive_trading_days(self):
        assert next_trading_day(date(2026, 4, 15)) == date(2026, 4, 16)


class TestHolidayCoverage:
    def test_covers_through_2030(self):
        assert {d.year for d in NYSE_HOLIDAYS} >= {2025, 2026, 2027, 2028, 2029, 2030}

    def test_covers_through_2032(self):
        assert {d.year for d in NYSE_HOLIDAYS} >= {2031, 2032}


class TestEarlyCloses:
    def test_day_after_thanksgiving_is_early_close(self):
        assert date(2026, 11, 27) in NYSE_EARLY_CLOSES
        assert session_close_et(date(2026, 11, 27)) == time(13, 0)

    def test_christmas_eve_2026_is_early_close(self):
        assert date(2026, 12, 24) in NYSE_EARLY_CLOSES
        assert session_close_et(date(2026, 12, 24)) == time(13, 0)

    def test_regular_day_uses_regular_close(self):
        assert date(2026, 8, 12) not in NYSE_EARLY_CLOSES
        assert session_close_et(date(2026, 8, 12)) == time(16, 0)

    def test_observed_christmas_holiday_is_not_double_counted_as_early_close(self):
        # 2027-12-25 (Christmas) is a Saturday; observed on Friday 12/24,
        # which is therefore a full closure, not an early close.
        assert date(2027, 12, 24) in NYSE_HOLIDAYS
        assert date(2027, 12, 24) not in NYSE_EARLY_CLOSES

    def test_last_closed_trading_day_on_early_close_afternoon(self):
        """At 14:00 ET on an early-close day (day after Thanksgiving, closes
        13:00) the session has already closed."""
        assert date(2026, 11, 27) in NYSE_EARLY_CLOSES
        at_2pm = datetime(2026, 11, 27, 14, 0, tzinfo=_ET)
        assert last_closed_trading_day(at_2pm) == date(2026, 11, 27)

    def test_last_closed_trading_day_before_early_close(self):
        # 12:00 ET on the same day — session still live (opens 09:30,
        # closes 13:00) — must NOT report today as closed yet.
        at_noon = datetime(2026, 11, 27, 12, 0, tzinfo=_ET)
        assert last_closed_trading_day(at_noon) == date(2026, 11, 25)


class TestPreviousTradingDay:
    def test_skips_weekend(self):
        # Mon 4/20 → Fri 4/17
        assert previous_trading_day(date(2026, 4, 20)) == date(2026, 4, 17)

    def test_skips_good_friday_2026(self):
        # Mon 4/6 → Thu 4/2 (skip Fri 4/3 holiday + weekend)
        assert previous_trading_day(date(2026, 4, 6)) == date(2026, 4, 2)


class TestAddTradingDays:
    def test_zero_returns_start(self):
        assert add_trading_days(date(2026, 4, 17), 0) == date(2026, 4, 17)
        # Even when start is itself not a trading day, n=0 is a no-op.
        assert add_trading_days(date(2026, 4, 18), 0) == date(2026, 4, 18)

    def test_skips_weekend(self):
        assert add_trading_days(date(2026, 4, 17), 1) == date(2026, 4, 20)

    def test_skips_good_friday_2026(self):
        # Thu 4/2 + 5 trading days = Fri 4/10 (skip Fri 4/3 Good Friday).
        # Calendar BD would have wrongly returned 4/9.
        assert add_trading_days(date(2026, 4, 2), 5) == date(2026, 4, 10)

    def test_skips_thanksgiving_2025(self):
        assert add_trading_days(date(2025, 11, 26), 1) == date(2025, 11, 28)

    def test_negative_n_raises(self):
        with pytest.raises(ValueError):
            add_trading_days(date(2026, 4, 17), -1)


class TestSubtractTradingDays:
    def test_zero_returns_start(self):
        assert subtract_trading_days(date(2026, 4, 17), 0) == date(2026, 4, 17)

    def test_skips_weekend(self):
        # Mon 4/20 - 1 = Fri 4/17
        assert subtract_trading_days(date(2026, 4, 20), 1) == date(2026, 4, 17)

    def test_skips_good_friday_2026(self):
        # Mon 4/6 - 1 = Thu 4/2 (skip Fri 4/3 holiday)
        assert subtract_trading_days(date(2026, 4, 6), 1) == date(2026, 4, 2)

    def test_round_trip_inverse_of_add(self):
        d = date(2026, 4, 2)  # Thu before Good Friday
        for n in range(0, 30):
            assert subtract_trading_days(add_trading_days(d, n), n) == d

    def test_negative_n_raises(self):
        with pytest.raises(ValueError):
            subtract_trading_days(date(2026, 4, 17), -1)


class TestCountTradingDays:
    def test_end_le_start_returns_zero(self):
        d = date(2026, 4, 17)
        assert count_trading_days(d, d) == 0
        assert count_trading_days(d, date(2026, 4, 16)) == 0

    def test_skips_weekend(self):
        # Fri 4/17 → Mon 4/20: 1 trading day (just 4/20)
        assert count_trading_days(date(2026, 4, 17), date(2026, 4, 20)) == 1

    def test_skips_good_friday_2026(self):
        # Thu 4/2 → Mon 4/6: 1 trading day (just 4/6, skip Fri 4/3 holiday)
        assert count_trading_days(date(2026, 4, 2), date(2026, 4, 6)) == 1

    def test_inverse_of_add(self):
        # count(start, add(start, n)) == n for any non-trading-day start.
        for start in [date(2026, 4, 17), date(2026, 4, 18), date(2026, 4, 3)]:
            for n in [0, 1, 5, 10, 30]:
                assert count_trading_days(start, add_trading_days(start, n)) == n


@pytest.mark.parametrize(
    "eval_date,horizon,expected",
    [
        # Good Friday 2026 window
        (date(2026, 4, 2), 1, date(2026, 4, 6)),
        (date(2026, 4, 2), 5, date(2026, 4, 10)),
        # Thanksgiving 2025
        (date(2025, 11, 25), 5, date(2025, 12, 3)),
        # New Year 2026
        (date(2025, 12, 31), 1, date(2026, 1, 2)),
    ],
)
def test_add_trading_days_table(eval_date, horizon, expected):
    assert add_trading_days(eval_date, horizon) == expected


class TestIsMarketHours:
    """The session predicate. The boundary cases are the point: a caller can be
    *triggered at* 16:00:0x ET.
    """

    # 2026-08-12 is a Wednesday and not an NYSE holiday.
    _WED = date(2026, 8, 12)

    def test_midsession_is_open(self):
        assert is_market_hours(datetime(2026, 8, 12, 12, 0, tzinfo=_ET)) is True

    def test_open_instant_is_inclusive(self):
        assert is_market_hours(datetime(2026, 8, 12, 9, 30, 0, tzinfo=_ET)) is True

    def test_one_second_before_open_is_closed(self):
        assert is_market_hours(datetime(2026, 8, 12, 9, 29, 59, tzinfo=_ET)) is False

    def test_close_instant_is_exclusive(self):
        # Load-bearing: ne-postclose-trading-pipeline's daemon-shutdown
        # trigger lands at 16:00:0x ET. A close-INCLUSIVE boundary would
        # refuse the settlement run that carries NAV continuity.
        assert is_market_hours(datetime(2026, 8, 12, 16, 0, 0, tzinfo=_ET)) is False

    def test_one_second_before_close_is_open(self):
        assert is_market_hours(datetime(2026, 8, 12, 15, 59, 59, tzinfo=_ET)) is True

    def test_preopen_is_closed(self):
        # ne-preopen-trading-pipeline's 05:15 PT cron == 08:15 ET.
        assert is_market_hours(datetime(2026, 8, 12, 8, 15, tzinfo=_ET)) is False

    def test_postclose_settlement_window_is_closed(self):
        # A job triggered at the close starts a few seconds after it.
        assert is_market_hours(datetime(2026, 8, 12, 16, 0, 4, tzinfo=_ET)) is False
        assert is_market_hours(datetime(2026, 8, 12, 16, 0, 56, tzinfo=_ET)) is False

    def test_weekend_midsession_clock_is_closed(self):
        assert is_market_hours(datetime(2026, 8, 15, 12, 0, tzinfo=_ET)) is False  # Sat
        assert is_market_hours(datetime(2026, 8, 16, 12, 0, tzinfo=_ET)) is False  # Sun

    def test_holiday_midsession_clock_is_closed(self):
        # Good Friday 2026 — a weekday whose wall clock is inside the window.
        assert date(2026, 4, 3) in NYSE_HOLIDAYS
        assert is_market_hours(datetime(2026, 4, 3, 12, 0, tzinfo=_ET)) is False

    def test_naive_datetime_is_read_as_eastern(self):
        assert is_market_hours(datetime(2026, 8, 12, 12, 0)) is True
        assert is_market_hours(datetime(2026, 8, 12, 8, 0)) is False

    def test_utc_input_is_converted_not_compared_raw(self):
        # 16:00 UTC on 2026-08-12 (EDT) == 12:00 ET -> open. Comparing the
        # raw UTC clock against 09:30-16:00 would call it closed.
        assert is_market_hours(datetime(2026, 8, 12, 16, 0, tzinfo=timezone.utc)) is True
        # 13:00 UTC == 09:00 ET -> still pre-open.
        assert is_market_hours(datetime(2026, 8, 12, 13, 0, tzinfo=timezone.utc)) is False

    def test_dst_is_handled_by_the_zone_not_a_fixed_offset(self):
        # January (EST, UTC-5): 14:30 UTC == 09:30 ET -> open at the bell.
        assert is_market_hours(datetime(2027, 1, 5, 14, 30, tzinfo=timezone.utc)) is True
        assert is_market_hours(datetime(2027, 1, 5, 14, 29, tzinfo=timezone.utc)) is False
        # July (EDT, UTC-4): 14:30 UTC == 10:30 ET -> open; 13:30 == 09:30.
        assert is_market_hours(datetime(2027, 7, 6, 13, 30, tzinfo=timezone.utc)) is True
        assert is_market_hours(datetime(2027, 7, 6, 13, 29, tzinfo=timezone.utc)) is False

    def test_close_override_is_read_per_call(self):
        at_1545 = datetime(2026, 8, 12, 15, 45, tzinfo=_ET)
        assert is_market_hours(at_1545) is True
        assert is_market_hours(at_1545, close_et=time(15, 30)) is False

    def test_open_override_is_read_per_call(self):
        at_0900 = datetime(2026, 8, 12, 9, 0, tzinfo=_ET)
        assert is_market_hours(at_0900) is False
        assert is_market_hours(at_0900, open_et=time(8, 0)) is True

    def test_no_argument_call_reads_the_eastern_clock(self):
        # Guards the default branch (``now is None``), where a regression
        # that skipped the tz attach would compare a naive UTC clock
        # against the ET window and be wrong by 4-5 hours.
        assert is_market_hours() is is_market_hours(datetime.now(_ET))

    def test_unused_holiday_import_is_the_single_table(self):
        # This asserts that the table is the one this module owns.
        assert date(2026, 11, 26) in NYSE_HOLIDAYS  # Thanksgiving
        assert is_market_hours(datetime(2026, 11, 26, 12, 0, tzinfo=_ET)) is False


class TestCalendarLowerBound:
    """`is_trading_day` must raise before the table's START as well as past its
    END: outside the table every weekday would read as a session, holidays
    included.
    """

    def test_labor_day_2024_is_not_a_trading_day(self):
        assert trading_calendar.is_trading_day(date(2024, 9, 2)) is False

    def test_christmas_2024_is_not_a_trading_day(self):
        assert trading_calendar.is_trading_day(date(2024, 12, 25)) is False

    def test_independence_day_2024_is_not_a_trading_day(self):
        assert trading_calendar.is_trading_day(date(2024, 7, 4)) is False

    def test_national_day_of_mourning_2018_12_05(self):
        assert trading_calendar.is_trading_day(date(2018, 12, 5)) is False

    def test_ordinary_2024_weekday_is_a_trading_day(self):
        assert trading_calendar.is_trading_day(date(2024, 9, 3)) is True

    def test_july_3_2024_is_an_early_close(self):
        assert trading_calendar.session_close_et(date(2024, 7, 3)) == time(13, 0)

    def test_raises_before_calendar_coverage(self):
        with pytest.raises(trading_calendar.TradingCalendarPrecedesCoverageError):
            trading_calendar.is_trading_day(
                trading_calendar.NYSE_CALENDAR_COVERS_FROM - timedelta(days=1)
            )

    def test_first_covered_date_still_answers(self):
        # 2016-01-01 is itself a holiday; the point is that it ANSWERS.
        assert (
            trading_calendar.is_trading_day(trading_calendar.NYSE_CALENDAR_COVERS_FROM)
            is False
        )

    def test_both_edge_errors_share_one_catchable_base(self):
        before = trading_calendar.NYSE_CALENDAR_COVERS_FROM - timedelta(days=1)
        after = trading_calendar.NYSE_CALENDAR_COVERS_THROUGH + timedelta(days=1)
        for d in (before, after):
            with pytest.raises(trading_calendar.TradingCalendarRangeError):
                trading_calendar.is_trading_day(d)

    def test_expired_error_does_not_absorb_a_below_range_date(self):
        # Different remediation (extend backwards, not forwards), so a caller
        # paging for a forward refresh must not catch this one.
        with pytest.raises(trading_calendar.TradingCalendarPrecedesCoverageError):
            try:
                trading_calendar.is_trading_day(
                    trading_calendar.NYSE_CALENDAR_COVERS_FROM - timedelta(days=1)
                )
            except trading_calendar.TradingCalendarExpiredError as error:  # pragma: no cover
                raise AssertionError("below-range date raised the EXPIRED error") from error


def test_expected_last_close_requires_canonical_iso_day():
    """Only canonical ``YYYY-MM-DD`` strings and date objects resolve a close.

    ``date.fromisoformat`` also accepts basic (``20260524``) and ISO week
    (``2026-W21-7``) forms, and ``datetime.strptime`` accepted an unpadded
    ``2026-5-24``; the canonical round-trip check must refuse all of them
    instead of silently resolving the wrong day.
    """
    from krepis.dates import expected_last_close

    assert expected_last_close("2026-05-24") == date(2026, 5, 22)
    assert expected_last_close(date(2026, 5, 24)) == date(2026, 5, 22)

    for bad in (
        "20260524",
        "2026-W21-7",
        "2026-5-24",
        "2026-05-24T00:00:00Z",
        "2026-02-30",
        " 2026-05-24",
        "2026-05-24 ",
        "2026-05-24\n",
    ):
        with pytest.raises(ValueError):
            expected_last_close(bad)
