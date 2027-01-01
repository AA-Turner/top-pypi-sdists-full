"""Month-end forecasts, credit balances and gaps in supplier readings."""

from __future__ import annotations

from datetime import date

from nousergon_lib.costs.ledger import config as cfg
from nousergon_lib.costs.ledger.lines import (
    Line,
    Split,
    credit_split,
    fell_from,
    line_forecast,
    recent_pace,
    trend_daily,
    trend_line,
)

MARCH = date(2026, 3, 1)


def march(day: int) -> date:
    return date(2026, 3, day)


# ----------------------------------------------------------------------------- credit


def test_split_without_daily_readings() -> None:
    assert credit_split({}, cfg.LineSpec(), MARCH, forecast=30.0, mtd=5.0) == Split(0.0, 30.0)
    spec = cfg.LineSpec(credits=[cfg.CreditSpec(amount_usd=10.0, start=MARCH)])
    assert credit_split({}, spec, MARCH, forecast=30.0, mtd=5.0) == Split(None, None)
    assert credit_split({}, spec, MARCH, forecast=30.0, mtd=0.0) == Split(0.0, 30.0)


def test_exhausted_credit_and_missing_forecast() -> None:
    spec = cfg.LineSpec(credits=[cfg.CreditSpec(amount_usd=5.0, start=MARCH)])
    daily = {MARCH: 8.0}
    assert credit_split(daily, spec, MARCH, forecast=30.0, mtd=8.0) == Split(5.0, 25.0)
    assert credit_split(daily, spec, MARCH, forecast=None, mtd=8.0) == Split(5.0, None)


def test_credit_only_covers_the_days_before_it_expires() -> None:
    daily = {march(20): 3.0, march(21): 2.0}

    def split(end: date) -> Split:
        spec = cfg.LineSpec(credits=[cfg.CreditSpec(amount_usd=50.0, start=march(20), end=end)])
        return credit_split(daily, spec, MARCH, forecast=25.0, mtd=5.0)

    assert split(march(20)) == Split(3.0, 22.0)
    assert split(march(21)) == Split(5.0, 20.0)
    assert split(march(26)) == Split(5.0, 10.0)  # five of the ten days left


def test_no_future_credit_on_the_last_day() -> None:
    spec = cfg.LineSpec(credits=[cfg.CreditSpec(amount_usd=50.0, start=march(31))])
    assert credit_split({march(31): 5.0}, spec, MARCH, forecast=7.0, mtd=5.0) == Split(5.0, 2.0)


def test_credits_pay_in_listed_order() -> None:
    short = cfg.CreditSpec(amount_usd=10.0, start=MARCH, end=MARCH)
    long = cfg.CreditSpec(amount_usd=8.0, start=MARCH)
    # Paying today's $6 with the short credit leaves all $8 for the next $10.
    first = cfg.LineSpec(credits=[short, long])
    second = cfg.LineSpec(credits=[long, short])
    assert credit_split({MARCH: 6.0}, first, MARCH, forecast=16.0, mtd=6.0) == Split(6.0, 2.0)
    assert credit_split({MARCH: 6.0}, second, MARCH, forecast=16.0, mtd=6.0) == Split(6.0, 8.0)


def test_credit_opening_balance_depends_on_when_it_started() -> None:
    def split(start: date, remaining: float | None) -> Split:
        spec = cfg.LineSpec(credits=[cfg.CreditSpec(amount_usd=20.0, start=start, remaining_usd=remaining)])
        return credit_split({MARCH: 3.0}, spec, MARCH, forecast=30.0, mtd=3.0)

    assert split(date(2026, 2, 1), 5.0) == Split(3.0, 25.0)
    assert split(date(2026, 2, 1), None) == Split(None, None)
    assert split(MARCH, 5.0) == Split(3.0, 10.0)
    assert split(MARCH, None) == Split(3.0, 10.0)


# ----------------------------------------------------------------------------- forecast


def test_fixed_fees_and_stopped_lines() -> None:
    monthly = cfg.LineSpec(fixed=cfg.Fixed(monthly_usd=25.0))
    daily = cfg.LineSpec(fixed=cfg.Fixed(daily_usd=2.0))
    assert line_forecast({}, MARCH, None, 5.0, monthly) == 25.0
    assert line_forecast({}, MARCH, None, 30.0, monthly) == 30.0
    assert line_forecast({}, MARCH, None, 5.0, daily) == 62.0
    assert line_forecast({}, MARCH, None, 5.0, cfg.LineSpec(stopped=True)) == 5.0


def test_no_forecast_with_last_complete_day_in_another_month() -> None:
    assert line_forecast({MARCH: 5.0}, MARCH, date(2026, 2, 28), 5.0, cfg.LineSpec()) is None


def test_recent_pace_uses_the_last_seven_complete_non_one_off_days() -> None:
    daily: dict[date, float | None] = {march(n): float(n) for n in range(1, 11)}
    spec = cfg.LineSpec(one_off_days=[9])
    daily[MARCH] = None
    assert recent_pace(daily, march(9), spec) == 5.0  # days 2 through 8
    daily[march(2)] = None
    assert recent_pace(daily, march(9), spec) is None


def test_no_recent_pace_for_fixed_fees_or_without_complete_days() -> None:
    fixed = cfg.LineSpec(fixed=cfg.Fixed(monthly_usd=25.0))
    assert recent_pace({MARCH: 5.0}, MARCH, fixed) is None
    assert recent_pace({MARCH: 5.0}, None, cfg.LineSpec()) is None
    assert recent_pace({}, MARCH, cfg.LineSpec()) is None


# ----------------------------------------------------------------------------- readings


def test_fell_from_uses_only_readings_up_to_the_requested_day() -> None:
    trend: dict[date, float | None] = {march(14): 100.0, march(15): 0.0, march(16): 110.0}
    assert fell_from(trend, march(15)) == (march(14), 100.0)
    trend[march(15)] = 98.0  # within the 2% tolerance
    assert fell_from(trend, march(15)) is None
    trend[march(15)] = None
    assert fell_from(trend, march(15)) is None


def test_stopped_line_forecasts_the_last_good_amount_but_keeps_the_reading() -> None:
    line = Line("vendor_a", "vendor_a", "Vendor A", 40.0, 0.0, None, 14)
    out = trend_line(line, {march(14): 35.0}, march(15), cfg.LineSpec(stopped=True))
    assert out.mtd_usd == 0.0
    assert out.forecast_usd == 35.0


def test_daily_spend_recovers_after_two_known_readings() -> None:
    trend = {MARCH: 3.0, march(2): None, march(3): 8.0, march(4): 10.0}
    assert trend_daily(trend) == {MARCH: 3.0, march(2): None, march(3): None, march(4): 2.0}
