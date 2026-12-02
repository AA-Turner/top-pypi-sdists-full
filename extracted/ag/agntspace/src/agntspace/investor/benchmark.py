"""Comparing a book to an index, without the comparison being a lie.

Three traps sit between "plot two lines" and a chart that means something. All
three produce plausible pictures, which is why they get a module and tests
rather than a few lines in a route.

**1. The portfolio side must be TIME-WEIGHTED, never the value line.** Value
rises when money is paid in. Plot it beside an index and a year of steady
saving renders as skill — the most flattering chart a personal-finance product
can draw, and the one most of them ship. `growth_series` handles this; what
this module owes it is correctly-signed flows.

**2. The flow SIGN is inverted between the two conventions.**
`ledger.external_flows` returns the INVESTOR's perspective (a deposit is money
they paid out, so negative) because that is what XIRR wants. The TWR
sub-period builder wants the PORTFOLIO's (a deposit increases the portfolio, so
positive, and is subtracted from the ending value). Passing one straight into
the other does not error: it moves the ending value the wrong way by twice the
deposit and returns a number that looks like a return.

**3. A flow in another currency cannot be summed into a base-currency series.**
Each row carries its own `currency` and `fx_rate` precisely so the caller can
decide; a flow with neither is REFUSED rather than being counted at face value,
because adding 20 000 USD to a SEK series as though it were 20 000 SEK is a
silent 9x error in whichever direction it lands.

The benchmark side is rebased at the SAME start date as the portfolio. If the
index has no mark at or before that date the comparison is REFUSED — rebasing
it at its own first available date silently shifts the comparison window and
makes whichever line started later look better.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

__all__ = [
    "BenchmarkComparison",
    "flows_in_base",
    "history_on_total_value",
    "rebase_series",
]


@dataclass(frozen=True, slots=True)
class BenchmarkComparison:
    """A rebased index line, or a refusal that names what is missing."""

    label: str = ""
    points: tuple[tuple[str, float | None], ...] = ()
    reason: str = ""
    #: Flows that could not be expressed in the base currency. Non-zero means
    #: the portfolio's growth line is measured on incomplete flow data, which
    #: the caller must be able to say out loud.
    unconvertible_flows: int = 0
    skipped: tuple[str, ...] = field(default_factory=tuple)

    @property
    def ok(self) -> bool:
        return bool(self.points) and not self.reason


def flows_in_base(
    rows: list[dict], *, base_currency: str
) -> tuple[list[tuple[str, float]], int]:
    """External flows as (date, PORTFOLIO-signed amount) in the base currency.

    Returns the usable flows and a count of the ones that could NOT be
    converted. The count is not a diagnostic — it is part of the answer, since
    a growth line computed from a partial flow list is measuring something
    other than what it claims.
    """
    out: list[tuple[str, float]] = []
    unconvertible = 0
    base = (base_currency or "").upper()

    for row in rows:
        date = str(row.get("date") or row.get("trade_date") or "")
        if not date:
            continue
        try:
            amount = float(row.get("amount") or 0)
        except (TypeError, ValueError):
            unconvertible += 1
            continue
        if not amount:
            continue

        currency = str(row.get("currency") or "").upper()
        if base and currency and currency != base:
            try:
                rate = float(row.get("fx_rate") or 0)
            except (TypeError, ValueError):
                rate = 0.0
            if rate <= 0:
                # Face value would be a silent order-of-magnitude error.
                unconvertible += 1
                continue
            amount *= rate

        # INVERT: the ledger hands back the investor's sign (deposit negative);
        # the TWR sub-period builder subtracts a POSITIVE deposit from the
        # ending value. This single `-` is the whole reason this function
        # exists rather than passing the list through.
        out.append((date, -amount))

    return out, unconvertible


def rebase_series(
    points: list[tuple[str, float | None]],
    *,
    start_date: str,
    base: float = 100.0,
    label: str = "",
) -> BenchmarkComparison:
    """Rebase an index to ``base`` at ``start_date``.

    Refuses when the index has nothing at or before the start date: rebasing at
    its own first mark instead would compare two different windows while
    looking like one chart.
    """
    dated = sorted(
        ((d, v) for d, v in points if d and v is not None and v > 0),
        key=lambda item: item[0],
    )
    if len(dated) < 2:
        return BenchmarkComparison(label=label, reason="too_few_marks")

    anchor = next(
        (v for d, v in reversed(dated) if d <= start_date), None
    ) if start_date else dated[0][1]
    if anchor is None or anchor <= 0:
        return BenchmarkComparison(label=label, reason="no_mark_at_start")

    return BenchmarkComparison(
        label=label,
        points=tuple(
            (d, (v / anchor) * base) for d, v in dated if not start_date or d >= start_date
        ),
    )


async def benchmark_for_book(
    ledger: Any,
    prices: Any,
    *,
    start_date: str,
    base: float = 100.0,
) -> BenchmarkComparison:
    """The first benchmark instrument that HAS a usable series, rebased.

    "First that has a series" rather than "first declared": an instrument
    flagged as a benchmark but never priced is not a benchmark, and rendering
    its empty line beside a real one reads as an enormous outperformance rather
    than as missing data.
    """
    if ledger is None or prices is None:
        return BenchmarkComparison(reason="not_wired")
    try:
        page = await ledger.list_instruments(limit=500)
    except Exception:  # noqa: BLE001
        log.debug("benchmark lookup failed", exc_info=True)
        return BenchmarkComparison(reason="not_wired")

    items = page.get("items", page) if isinstance(page, dict) else page
    skipped: list[str] = []
    for instrument in items or []:
        if not getattr(instrument, "is_benchmark", False):
            continue
        label = getattr(instrument, "symbol", "") or getattr(instrument, "name", "")
        rows = await prices.series(
            instrument_id=getattr(instrument, "instrument_id", "")
        )
        series = [(r["price_date"], float(r["close"])) for r in rows if r.get("close")]
        result = rebase_series(
            series, start_date=start_date, base=base, label=label
        )
        if result.ok:
            return result
        skipped.append(f"{label}:{result.reason}")

    return BenchmarkComparison(
        reason="no_benchmark_with_prices" if skipped else "no_benchmark",
        skipped=tuple(skipped),
    )


async def history_on_total_value(
    history: list[tuple[str, float | None]],
    *,
    ledger,
    fx,
    base: str,
    account_id: str,
    fx_staleness_days: int | None = None,
) -> tuple[list[tuple[str, float | None]], int]:
    """Add cash to each dated holdings total. Returns (series, unconvertible).

    **This is what makes TWR mean anything on a book that buys things.**

    The persisted runs hold POSITIONS only. External flows — the ones TWR is
    given — move CASH. So on a holdings-only series a purchase moves money from
    cash into holdings with no flow to offset it, and the chain reads the whole
    purchase as a gain. Measured on the demo book: TWR 593.9% beside an MWR of
    26.7%, with a divergence note confidently attributing the gap to timing.

    On total value (holdings + cash) a purchase is neutral — cash down,
    holdings up, same total — which is the basis XIRR already ends on, and the
    reason MWR was the believable number all along.

    A date whose cash cannot be converted to ``base`` becomes ``None`` rather
    than silently falling back to holdings-only: mixing bases across the series
    is the very error this fixes, and a gap is visible where a quiet
    substitution is not.

    ``fx_staleness_days`` MUST be the budget the valuation itself ran under.
    Left unset it falls to the store default of 0 — same-day rates only — which
    is STRICTER than the engine's, so the value line resolves a date happily
    while the cash lift refuses it and the growth chain breaks there. Observed
    exactly once and it looked like a data gap rather than a config mismatch:
    the value series had every point, and only the derived line had a hole.
    """
    if ledger is None or not base:
        return history, 0

    from agntspace.infra.money import Money  # noqa: PLC0415

    out: list[tuple[str, float | None]] = []
    unconvertible = 0
    for date, holdings in history:
        if holdings is None:
            out.append((date, None))
            continue
        total = holdings
        failed = False
        try:
            rows = await ledger.cash_balances(account_id=account_id, as_of=date)
        except Exception:  # noqa: BLE001
            rows = []
        for row in rows:
            currency = str(row.get("currency") or "").upper()
            amount = str(row.get("amount") or "0")
            if not currency:
                continue
            if currency == base:
                try:
                    total += float(amount)
                except (TypeError, ValueError):
                    failed = True
                continue
            if fx is None:
                failed = True
                continue
            try:
                converted, _quote = await fx.convert(
                    Money(amount=amount, currency=currency), base, as_of=date,
                    max_staleness_days=fx_staleness_days,
                )
                total += float(converted.amount)
            except Exception:  # noqa: BLE001 — an unconvertible balance makes
                # this date's TOTAL unknowable; it must not silently become
                # the holdings-only figure.
                failed = True
        if failed:
            unconvertible += 1
            out.append((date, None))
        else:
            out.append((date, total))
    return out, unconvertible
