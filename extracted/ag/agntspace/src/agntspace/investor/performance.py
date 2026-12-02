"""Return calculations — PURE. No I/O, no clock, no DB.

Three numbers, and the product shows at least two of them side by side because
showing one is a lie by omission:

* **TWR** (time-weighted) removes the effect of *when* you added money. It answers
  "were my choices good?" and is the only figure comparable to a benchmark or a
  fund. It is what GIPS mandates.
* **MWR / XIRR** (money-weighted) includes that effect. It answers "what did my
  money actually earn?" — which is what your net worth did.
* **Modified Dietz** is the practical approximation of TWR when you cannot value
  the portfolio at every flow date. Exact when flows are small relative to the
  portfolio.

They diverge exactly when it matters most. Deposit 500k the week before a 20%
drawdown and TWR says *"down 8%, the index was down 9%, you did fine"* while MWR
says *"you lost 14% of your capital."* **Both are true.** A UI showing only TWR
congratulates you while you lost money; one showing only MWR blames your stock
picks for your deposit timing.

## The honesty gates

Every function here can return ``None``, and each ``None`` is a case where a
number would be arithmetically defensible and journalistically false:

* **XIRR** refuses fewer than two flows, refuses a set with no sign change (no
  root exists), and refuses a span shorter than ``min_days`` — annualising three
  days of data produces headline figures like +4,000%.
* **Modified Dietz** refuses a ~zero denominator. An account that started empty
  and was funded mid-period has no meaningful base, and the classic toy-tracker
  failure is to report +3,400% there.
* **TWR breaks its chain** at any sub-period whose endpoints could not be valued,
  and reports which. This is the one that matters most: a TWR chained across an
  unvalued sub-period is a fabricated number that looks exactly like a real one,
  and — unlike a missing price — nothing downstream can detect it.

Money is Decimal everywhere else in this subsystem; returns are ``float`` here
because a return is dimensionless and Decimal would be theatre. The boundary is
explicit: amounts arrive as decimal strings and are converted once, at the edge.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from math import isfinite
from typing import TYPE_CHECKING, Final

from agntspace.infra.money import parse

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "DietzResult",
    "DrawdownResult",
    "MwrResult",
    "SubPeriod",
    "TwrResult",
    "annualize",
    "drawdown",
    "growth_series",
    "modified_dietz",
    "sub_periods_from_valuations",
    "twr",
    "xirr",
    "xnpv",
]

# Day-count convention. ACT/365 fixed, the standard for XIRR and the one
# spreadsheet implementations use, so a user cross-checking in Excel agrees.
# arch:deterministic — day-count convention, not user strategy
_DAYS_PER_YEAR: Final[float] = 365.0

# Newton escapes into rate < -1 where the discount factor is undefined; the
# bracketed bisection below is the path that actually executes on a few percent
# of real portfolios, not defensive padding.
_NEWTON_MAX_ITER: Final[int] = 100
_BISECT_MAX_ITER: Final[int] = 200
_RATE_FLOOR: Final[float] = -0.9999
_BRACKET_EXPANSIONS: Final[int] = 8


def _to_float(amount: str | float | int) -> float:
    """Money string -> float, once, at the boundary."""
    if isinstance(amount, (int, float)):
        return float(amount)
    return float(parse(amount))


def _ordinal(day: str) -> int | None:
    text = (day or "").strip()[:10]
    try:
        return date.fromisoformat(text).toordinal()
    except ValueError:
        return None


@dataclass(frozen=True, slots=True)
class MwrResult:
    """Money-weighted return, or an honest refusal."""

    value: float | None
    reason: str = ""
    method: str = ""
    converged: bool = False
    fallback_used: bool = False
    flow_count: int = 0
    days: int = 0
    annualized: bool = False

    @property
    def ok(self) -> bool:
        return self.value is not None


@dataclass(frozen=True, slots=True)
class DietzResult:
    value: float | None
    reason: str = ""
    begin_value: float = 0.0
    end_value: float = 0.0
    net_flow: float = 0.0
    weighted_base: float = 0.0


@dataclass(frozen=True, slots=True)
class SubPeriod:
    """One valuation-to-valuation interval, bounded by an external flow.

    ``begin_value`` / ``end_value`` are ``None`` when that endpoint could not be
    valued. That is what breaks the chain — see ``twr``.
    """

    start_date: str
    end_date: str
    begin_value: float | None
    end_value: float | None
    flow_at_end: float = 0.0
    status: str = "priced"

    @property
    def is_valuable(self) -> bool:
        return self.begin_value is not None and self.end_value is not None

    @property
    def growth_factor(self) -> float | None:
        """``1 + r`` for this period, or None when it cannot be computed.

        THE definition of a sub-period's return, so `twr()` and
        `growth_series()` cannot drift into two slightly different ideas of it.
        A flow at the end is removed from the ending value — that is what makes
        the result time-weighted rather than a raw value change.

        None for an unvalued endpoint AND for a zero beginning value: a period
        starting from nothing has no denominator, which is a gap rather than a
        0% period.
        """
        if not self.is_valuable:
            return None
        begin = self.begin_value or 0.0
        if abs(begin) < 1e-9:
            return None
        return 1.0 + (
            ((self.end_value or 0.0) - self.flow_at_end - begin) / begin
        )


@dataclass(frozen=True, slots=True)
class TwrResult:
    value: float | None
    is_partial: bool = False
    covered_days: int = 0
    total_days: int = 0
    sub_period_count: int = 0
    gaps: tuple[tuple[str, str, str], ...] = ()
    annualized: bool = False
    reason: str = ""

    @property
    def coverage_pct(self) -> float:
        return (self.covered_days / self.total_days) if self.total_days else 0.0


def xnpv(rate: float, flows: Sequence[tuple[str, float]]) -> float:
    """Net present value of dated cashflows at ``rate``.

    Sign convention: money OUT of your pocket is negative, money IN is positive,
    and the terminal market value is a final positive flow on the valuation date.
    """
    if not flows:
        return 0.0
    t0 = _ordinal(flows[0][0]) or 0
    base = 1.0 + rate
    if base <= 0.0:
        return float("nan")  # outside the domain — bisection handles the region
    total = 0.0
    for day, amount in flows:
        ordinal = _ordinal(day)
        if ordinal is None:
            continue
        total += amount / base ** ((ordinal - t0) / _DAYS_PER_YEAR)
    return total


def _dxnpv(rate: float, flows: Sequence[tuple[str, float]]) -> float:
    """Analytic derivative of ``xnpv`` with respect to ``rate``."""
    t0 = _ordinal(flows[0][0]) or 0
    base = 1.0 + rate
    if base <= 0.0:
        return float("nan")
    total = 0.0
    for day, amount in flows:
        ordinal = _ordinal(day)
        if ordinal is None:
            continue
        years = (ordinal - t0) / _DAYS_PER_YEAR
        total -= years * amount / base ** (years + 1.0)
    return total


def xirr(
    flows: Sequence[tuple[str, str | float]],
    *,
    guess: float = 0.1,
    tol: float = 1e-9,
    min_days: int = 30,
) -> MwrResult:
    """Annualised money-weighted return, or ``None`` with a reason.

    Newton first, then a bracketed bisection. The fallback is not padding: a large
    late deposit flattens the NPV curve and the Newton iterate runs off past
    ``rate < -1``, where the discount factor is undefined. Bisection on a bracketed
    sign change cannot fail to converge, which is why it is the fallback and not a
    second Newton seed.

    Refusals, each with a distinct reason:

    * ``too_few_flows`` — fewer than two dated amounts.
    * ``no_sign_change`` — every flow has the same sign, so no root exists. All
      money in and none out is not a return, it is a balance.
    * ``period_too_short`` — the flows span less than ``min_days``. Annualising a
      three-day result is arithmetically correct and journalistically false.
    * ``no_bracket`` / ``did_not_converge`` — genuinely unsolvable inputs.
    """
    dated = [
        (day, _to_float(amount))
        for day, amount in flows
        if _ordinal(day) is not None
    ]
    dated.sort(key=lambda f: _ordinal(f[0]) or 0)

    if len(dated) < 2:
        return MwrResult(value=None, reason="too_few_flows", flow_count=len(dated))

    amounts = [a for _, a in dated]
    if not (any(a > 0 for a in amounts) and any(a < 0 for a in amounts)):
        return MwrResult(
            value=None, reason="no_sign_change", flow_count=len(dated)
        )

    span = (_ordinal(dated[-1][0]) or 0) - (_ordinal(dated[0][0]) or 0)
    if span < max(1, int(min_days)):
        return MwrResult(
            value=None, reason="period_too_short", flow_count=len(dated), days=span
        )

    rate = guess
    for _ in range(_NEWTON_MAX_ITER):
        value = xnpv(rate, dated)
        if value != value:  # NaN — escaped the domain
            break
        if abs(value) < tol:
            return MwrResult(
                value=rate, method="newton", converged=True,
                flow_count=len(dated), days=span, annualized=True,
            )
        derivative = _dxnpv(rate, dated)
        if derivative != derivative or derivative == 0.0:
            break
        step = value / derivative
        rate -= step
        if rate <= _RATE_FLOOR or rate > 1e6:
            break

    bisected = _bisect(dated, tol=tol)
    if bisected is None:
        return MwrResult(
            value=None, reason="no_bracket", fallback_used=True,
            flow_count=len(dated), days=span,
        )
    return MwrResult(
        value=bisected, method="bisection", converged=True, fallback_used=True,
        flow_count=len(dated), days=span, annualized=True,
    )


def _bisect(flows: Sequence[tuple[str, float]], *, tol: float) -> float | None:
    """Expand a bracket looking for a sign change, then halve into it."""
    lo, hi = _RATE_FLOOR, 10.0
    f_lo = xnpv(lo, flows)
    f_hi = xnpv(hi, flows)
    expansions = 0
    while (f_lo != f_lo or f_hi != f_hi or f_lo * f_hi > 0) and expansions < _BRACKET_EXPANSIONS:
        hi = hi * 2.0 + 1.0
        f_hi = xnpv(hi, flows)
        expansions += 1
    if f_lo != f_lo or f_hi != f_hi or f_lo * f_hi > 0:
        return None

    for _ in range(_BISECT_MAX_ITER):
        mid = (lo + hi) / 2.0
        f_mid = xnpv(mid, flows)
        if f_mid != f_mid:
            return None
        if abs(f_mid) < tol or (hi - lo) < tol:
            return mid
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2.0


def modified_dietz(
    *,
    begin_value: str | float,
    end_value: str | float,
    flows: Sequence[tuple[str, str | float]],
    start_date: str,
    end_date: str,
) -> DietzResult:
    """``R = (V1 - V0 - F) / (V0 + sum(w_i * F_i))`` with ``w_i = (T - t_i) / T``.

    The practical daily approximation to TWR: no iteration and no per-flow
    valuation, and exact when flows are small relative to the portfolio.

    Returns ``None`` when the weighted base is ~0. An account that started empty
    and was funded mid-period has no meaningful denominator, and reporting
    "+3400%" there is the classic toy-tracker failure.
    """
    start = _ordinal(start_date)
    end = _ordinal(end_date)
    if start is None or end is None or end <= start:
        return DietzResult(value=None, reason="bad_period")

    total_days = float(end - start)
    v0 = _to_float(begin_value)
    v1 = _to_float(end_value)

    net_flow = 0.0
    weighted = 0.0
    for day, amount in flows:
        ordinal = _ordinal(day)
        if ordinal is None or ordinal < start or ordinal > end:
            continue
        value = _to_float(amount)
        net_flow += value
        weighted += value * ((end - ordinal) / total_days)

    base = v0 + weighted
    if abs(base) < 1e-9:
        return DietzResult(
            value=None, reason="zero_base", begin_value=v0, end_value=v1,
            net_flow=net_flow, weighted_base=base,
        )
    return DietzResult(
        value=(v1 - v0 - net_flow) / base,
        begin_value=v0, end_value=v1, net_flow=net_flow, weighted_base=base,
    )


def twr(sub_periods: Sequence[SubPeriod], *, min_annualization_days: int = 365) -> TwrResult:
    """Geometrically chained time-weighted return.

    ``r_i = (V_end - F_end - V_begin) / V_begin``, chained as ``prod(1 + r_i) - 1``.

    **The chain BREAKS at any sub-period that could not be valued at both ends.**
    That is the whole Rule 16 content of this function: a TWR chained across an
    unvalued interval is a fabricated number indistinguishable from a real one,
    and nothing downstream can detect it. The result reports ``is_partial``, the
    days actually covered, and each gap with its reason — so a caller can say
    "8.1% over the 212 days we could value, with a gap in March" instead of
    quietly pretending March did not happen.
    """
    if not sub_periods:
        return TwrResult(value=None, reason="no_sub_periods")

    total_days = 0
    covered_days = 0
    gaps: list[tuple[str, str, str]] = []
    factor = 1.0
    usable = 0

    for period in sub_periods:
        start = _ordinal(period.start_date)
        end = _ordinal(period.end_date)
        days = max(0, (end - start)) if (start is not None and end is not None) else 0
        total_days += days

        if not period.is_valuable:
            gaps.append((period.start_date, period.end_date, "endpoint_not_valued"))
            continue
        growth = period.growth_factor
        if growth is None:
            # A sub-period starting from nothing has no denominator; it is a gap,
            # not a 0% period.
            gaps.append((period.start_date, period.end_date, "zero_begin_value"))
            continue

        factor *= growth
        covered_days += days
        usable += 1

    if usable == 0:
        return TwrResult(
            value=None, is_partial=True, total_days=total_days,
            sub_period_count=len(sub_periods), gaps=tuple(gaps),
            reason="no_valuable_sub_periods",
        )

    return TwrResult(
        value=factor - 1.0,
        is_partial=bool(gaps),
        covered_days=covered_days,
        total_days=total_days,
        sub_period_count=len(sub_periods),
        gaps=tuple(gaps),
    )


def annualize(
    total_return: float, *, days: int, min_days: int = 365
) -> float | None:
    """``(1 + R)^(365/days) - 1``, or ``None`` below ``min_days``.

    Annualising a six-week return is how a tracker reports +180% for a good
    quarter. Below the floor the caller shows the period return, and says the
    period.
    """
    if days < max(1, int(min_days)):
        return None
    if total_return <= -1.0:
        return None
    return (1.0 + total_return) ** (_DAYS_PER_YEAR / float(days)) - 1.0



@dataclass(frozen=True, slots=True)
class DrawdownResult:
    """Peak-to-trough decline, or an honest refusal.

    ``series`` is one entry per input point: the decline from the running peak
    at that date, as a NEGATIVE fraction (-0.12 is 12% below the peak). It is
    the shape a user reads; ``max_drawdown`` is the number they quote.
    """

    max_drawdown: float | None
    reason: str = ""
    peak_date: str = ""
    trough_date: str = ""
    peak_value: float = 0.0
    trough_value: float = 0.0
    recovered: bool = False
    series: tuple[tuple[str, float | None], ...] = ()
    observations: int = 0
    gaps: int = 0

    @property
    def ok(self) -> bool:
        return self.max_drawdown is not None


def drawdown(points: Sequence[tuple[str, float | None]]) -> DrawdownResult:
    """Running decline from the peak, and the worst of them.

    Two refusals, both about not knowing rather than about arithmetic:

    * **Fewer than two observations** — a drawdown needs a peak and something
      after it. One point has no decline, and reporting 0% would read as "you
      have never been down", which is a claim about history this data cannot
      make.
    * **A GAP breaks the running peak.** If a date could not be valued, the
      portfolio may have peaked or troughed inside that hole, and every later
      decline measured against a pre-gap peak is measured against a peak that
      might be wrong. Rather than silently carrying the stale peak — which
      understates the drawdown, the flattering direction — the series marks
      the gap as ``None`` and the peak RESETS after it. The count of gaps rides
      along so the caller can say the figure covers only part of the history.

    Amounts arrive as floats here because they are already aggregated totals
    from persisted valuation runs; this is a ratio of two of them, and the
    decimal-string discipline that governs money has done its work upstream.
    """
    dated = [(d, v) for d, v in points if d]
    if len(dated) < 2:
        return DrawdownResult(
            max_drawdown=None, reason="too_few_observations",
            observations=len(dated),
        )

    series: list[tuple[str, float | None]] = []
    peak = None
    peak_date = ""
    worst = 0.0
    worst_peak_date = ""
    worst_trough_date = ""
    worst_peak = 0.0
    worst_trough = 0.0
    gaps = 0
    observed = 0

    for point_date, value in dated:
        if value is None or not isfinite(value) or value <= 0:
            # Unknown, not zero. A zero here would render as a 100% drawdown.
            series.append((point_date, None))
            gaps += 1
            peak = None  # the peak after a hole is not knowable from before it
            peak_date = ""
            continue
        observed += 1
        if peak is None or value > peak:
            peak, peak_date = value, point_date
        decline = (value - peak) / peak if peak else 0.0
        series.append((point_date, decline))
        if decline < worst:
            worst = decline
            worst_peak_date, worst_peak = peak_date, peak or 0.0
            worst_trough_date, worst_trough = point_date, value

    if observed < 2:
        return DrawdownResult(
            max_drawdown=None, reason="too_few_observations",
            observations=observed, gaps=gaps, series=tuple(series),
        )

    # Recovered when the LAST observation is back at or above the peak that
    # preceded the worst trough — a drawdown still open is a different fact
    # from one survived, and the two read identically as a bare percentage.
    last = next(
        (v for _, v in reversed(series) if v is not None), None
    )
    return DrawdownResult(
        max_drawdown=worst,
        peak_date=worst_peak_date,
        trough_date=worst_trough_date,
        peak_value=worst_peak,
        trough_value=worst_trough,
        recovered=bool(worst < 0 and last is not None and last >= 0),
        series=tuple(series),
        observations=observed,
        gaps=gaps,
    )

def sub_periods_from_valuations(
    valuations: Sequence[tuple[str, float | None]],
    flows: Sequence[tuple[str, str | float]] = (),
) -> list[SubPeriod]:
    """Build TWR sub-periods from dated valuations and the flows between them.

    ``valuations`` is ``[(date, value_or_None)]`` in ascending order — exactly what
    the persisted valuation runs provide. A ``None`` value propagates into an
    unvaluable sub-period rather than being dropped, which is what makes the
    resulting gap visible instead of silently shortening the series.
    """
    ordered = sorted(valuations, key=lambda v: _ordinal(v[0]) or 0)
    by_date: dict[str, float] = {}
    for day, amount in flows:
        if _ordinal(day) is not None:
            by_date[day[:10]] = by_date.get(day[:10], 0.0) + _to_float(amount)

    periods: list[SubPeriod] = []
    for (start_day, start_value), (end_day, end_value) in zip(
        ordered, ordered[1:], strict=False
    ):
        start_ord, end_ord = _ordinal(start_day), _ordinal(end_day)
        flow = 0.0
        for day, amount in by_date.items():
            ordinal = _ordinal(day)
            if ordinal is None or start_ord is None or end_ord is None:
                continue
            if start_ord < ordinal <= end_ord:
                flow += amount
        periods.append(
            SubPeriod(
                start_date=start_day,
                end_date=end_day,
                begin_value=start_value,
                end_value=end_value,
                flow_at_end=flow,
                status="priced" if (start_value is not None and end_value is not None)
                else "unpriced",
            )
        )
    return periods


@dataclass(frozen=True, slots=True)
class PerformanceSummary:
    """TWR and MWR together, with the sentence explaining any divergence.

    Precomputing the note here rather than leaving the agent to compose it is the
    Rule-25 shared-path move: the explanation and the numbers cannot disagree.
    """

    twr: TwrResult
    mwr: MwrResult
    dietz: DietzResult | None = None
    divergence_note: str = ""
    notes: tuple[str, ...] = field(default_factory=tuple)



@dataclass(frozen=True, slots=True)
class GrowthSeries:
    """A rebased series: what 100 invested at the start would be worth.

    ``points`` is ``[(date, index_or_None)]`` starting at 100.0. A ``None``
    entry is a break, not a zero — the same rule the value chart follows.
    """

    points: tuple[tuple[str, float | None], ...] = ()
    reason: str = ""
    breaks: int = 0

    @property
    def ok(self) -> bool:
        return any(v is not None for _, v in self.points)


def growth_series(
    valuations: Sequence[tuple[str, float | None]],
    flows: Sequence[tuple[str, str | float]] = (),
    *,
    base: float = 100.0,
) -> GrowthSeries:
    """Cumulative TIME-WEIGHTED growth, rebased to ``base``.

    This exists so a portfolio can be compared to an index without the
    comparison being a lie, and the reason is worth stating plainly:

    **A portfolio's VALUE line is not comparable to an index.** Deposits push
    it up and withdrawals pull it down, neither of which is performance. Plot
    raw value beside an index and a year of steady saving looks like skill —
    the single most flattering chart a personal-finance product can draw, and
    the one every consumer app ships. Time-weighted growth removes the effect
    of the flows, which is precisely what makes it the benchmark-comparable
    number (the same reason `summarize` quotes TWR alongside MWR).

    Gaps propagate. A sub-period that could not be valued yields ``None`` and
    the chain RESTARTS from the next observation rather than being spliced
    across the hole: a cumulative line joined over an unvalued stretch looks
    exactly like a real one, which is the failure `twr()` already refuses at
    the summary level.
    """
    periods = sub_periods_from_valuations(valuations, flows)
    if not periods:
        return GrowthSeries(reason="too_few_valuations")

    ordered = sorted(valuations, key=lambda v: _ordinal(v[0]) or 0)
    first_date = ordered[0][0] if ordered else ""
    points: list[tuple[str, float | None]] = []
    level: float | None = base
    breaks = 0

    if first_date:
        points.append((first_date, base if ordered[0][1] is not None else None))
        if ordered[0][1] is None:
            level = None

    for period in periods:
        factor = period.growth_factor
        if factor is None or level is None:
            points.append((period.end_date, None))
            breaks += 1
            # Restart from the next real observation rather than splicing.
            level = base
            continue
        level *= factor
        points.append((period.end_date, level))

    return GrowthSeries(points=tuple(points), breaks=breaks)

def summarize(
    twr_result: TwrResult,
    mwr_result: MwrResult,
    *,
    dietz_result: DietzResult | None = None,
    divergence_threshold: float = 0.02,
) -> PerformanceSummary:
    """Pair the two returns and explain them when they disagree materially."""
    note = ""
    if twr_result.value is not None and mwr_result.value is not None:
        gap = twr_result.value - mwr_result.value
        if abs(gap) >= divergence_threshold:
            direction = (
                "your contributions were timed into weaker periods"
                if gap > 0
                else "your contributions were timed into stronger periods"
            )
            note = (
                f"TWR {twr_result.value:.1%} vs MWR {mwr_result.value:.1%} — "
                f"the gap is timing, not stock selection: {direction}."
            )
    notes: list[str] = []
    if twr_result.is_partial:
        notes.append(
            f"TWR covers {twr_result.covered_days} of {twr_result.total_days} days; "
            f"{len(twr_result.gaps)} interval(s) could not be valued."
        )
    if mwr_result.value is None and mwr_result.reason:
        notes.append(f"MWR unavailable: {mwr_result.reason}.")
    return PerformanceSummary(
        twr=twr_result, mwr=mwr_result, dietz=dietz_result,
        divergence_note=note, notes=tuple(notes),
    )
