"""Risk and period returns — the analytics a serious tool is expected to show.

Volatility, Sharpe, Sortino, beta and a period-returns table. All of it is
computed from the **flow-adjusted growth series**, never the raw value line,
and that single choice is what makes any of it meaningful:

    A deposit raises the value line. On a raw series that reads as a +20%
    return, which then inflates volatility, flatters Sharpe, and corrupts beta.
    The same trap already produced a -18.2% "max drawdown" on this book where
    the true figure was -3.5%, because the peaks landed on contribution dates.

Four refusals, each guarding a number that would otherwise look authoritative:

1. **Too few observations is a refusal, not a small number.** Volatility from
   five points is noise wearing three decimal places. `min_observations` is
   enforced and the reason is returned.

2. **Sharpe needs a risk-free rate the USER supplied.** There is no default.
   Assuming zero is a real assumption that flatters every result in a
   positive-rate world, and inventing "about 4%" is worse. Absent a rate, the
   ratio is not computed and says why.

3. **Annualizing a short window overstates it.** A 3% gain over six weeks is
   not a 26% year. The same `min_annualization_days` gate the existing
   `annualize()` uses applies here.

4. **A period return needs the period to EXIST.** "1-year return" on a book
   with eight months of history is refused rather than silently measured from
   the first observation — which would report an eight-month figure under a
   one-year label.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

log = logging.getLogger(__name__)

__all__ = ["build_risk_view", "period_returns", "risk_metrics"]

# Trading days, not calendar days: the series is daily observations of a market
# that is closed ~40% of the year, and using 365 understates annualized
# volatility by ~25%.
_TRADING_DAYS: float = 252.0  # arch:deterministic — market convention


@dataclass(frozen=True, slots=True)
class RiskResult:
    volatility: float | None = None
    sharpe: float | None = None
    sortino: float | None = None
    beta: float | None = None
    observations: int = 0
    span_days: int = 0
    #: Why a field is None. Empty when everything was computable.
    reasons: dict = field(default_factory=dict)


def _ordinal(day: str) -> int | None:
    try:
        return date.fromisoformat(str(day)[:10]).toordinal()
    except (ValueError, TypeError):
        return None


def _returns(points: Sequence[tuple[str, float | None]]) -> list[tuple[str, float]]:
    """Period-over-period returns, BREAKING across gaps.

    A `None` restarts the chain rather than being spliced over. Joining across
    an unvalued stretch produces a return for a period nobody observed, and it
    looks exactly like a real one.
    """
    out: list[tuple[str, float]] = []
    prev: float | None = None
    for day, value in points:
        if value is None or value <= 0:
            prev = None
            continue
        if prev is not None:
            out.append((day, value / prev - 1.0))
        prev = value
    return out


def risk_metrics(
    growth_points: Sequence[tuple[str, float | None]],
    *,
    benchmark_points: Sequence[tuple[str, float | None]] = (),
    risk_free_rate: float | None = None,
    min_observations: int = 20,
    min_annualization_days: int = 365,
) -> RiskResult:
    """Volatility, Sharpe, Sortino and beta from a FLOW-ADJUSTED series.

    ``risk_free_rate`` is an annual decimal (0.04 for 4%) and has NO default —
    see the module docstring.
    """
    rets = _returns(growth_points)
    reasons: dict[str, str] = {}

    dated = [d for d, _ in growth_points if _ordinal(d) is not None]
    span = 0
    if len(dated) >= 2:
        first, last = _ordinal(dated[0]), _ordinal(dated[-1])
        span = (last - first) if (first and last) else 0

    if len(rets) < min_observations:
        return RiskResult(
            observations=len(rets),
            span_days=span,
            reasons={
                "volatility": (
                    f"only {len(rets)} observation(s); {min_observations} needed. "
                    f"A deviation computed from fewer is noise wearing decimals."
                )
            },
        )

    values = [r for _, r in rets]
    mean = sum(values) / len(values)
    # Sample variance (n-1): these are a SAMPLE of the return process, not the
    # population, and n divides toward an understated risk figure.
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    per_period_vol = math.sqrt(variance)
    volatility = per_period_vol * math.sqrt(_TRADING_DAYS)

    sharpe: float | None = None
    sortino: float | None = None
    if risk_free_rate is None:
        reasons["sharpe"] = (
            "No risk-free rate is set. Assuming zero flatters every result in a "
            "positive-rate world, and guessing one is worse — set it in your "
            "investment policy."
        )
        reasons["sortino"] = reasons["sharpe"]
    elif span < min_annualization_days:
        reasons["sharpe"] = (
            f"Only {span} days of history; annualizing a window shorter than "
            f"{min_annualization_days} days overstates it."
        )
        reasons["sortino"] = reasons["sharpe"]
    else:
        rf_period = risk_free_rate / _TRADING_DAYS
        excess = [v - rf_period for v in values]
        excess_mean = sum(excess) / len(excess)
        if per_period_vol > 0:
            sharpe = (excess_mean / per_period_vol) * math.sqrt(_TRADING_DAYS)
        # Sortino punishes only DOWNSIDE deviation. Upside volatility is not
        # risk to someone holding the asset, and treating it as such is why
        # Sharpe understates a strategy that occasionally jumps.
        downside = [e for e in excess if e < 0]
        if downside:
            dd = math.sqrt(sum(e * e for e in downside) / len(downside))
            if dd > 0:
                sortino = (excess_mean / dd) * math.sqrt(_TRADING_DAYS)
        else:
            reasons["sortino"] = (
                "No period fell below the risk-free rate, so downside deviation "
                "is zero and the ratio is undefined — not infinite."
            )

    beta: float | None = None
    if benchmark_points:
        bench = dict(_returns(benchmark_points))
        # Paired BY DATE. Zipping by index silently compares different days
        # whenever the two series have different observation dates, which they
        # routinely do — and the resulting beta looks perfectly plausible.
        pairs = [(r, bench[d]) for d, r in rets if d in bench]
        if len(pairs) < min_observations:
            reasons["beta"] = (
                f"Only {len(pairs)} date(s) appear in both series; "
                f"{min_observations} needed to pair them honestly."
            )
        else:
            bx = [b for _, b in pairs]
            bmean = sum(bx) / len(bx)
            bvar = sum((b - bmean) ** 2 for b in bx) / (len(bx) - 1)
            if bvar > 0:
                pmean = sum(p for p, _ in pairs) / len(pairs)
                cov = sum(
                    (p - pmean) * (b - bmean) for p, b in pairs
                ) / (len(pairs) - 1)
                beta = cov / bvar
            else:
                reasons["beta"] = "The benchmark did not move; beta is undefined."

    return RiskResult(
        volatility=volatility,
        sharpe=sharpe,
        sortino=sortino,
        beta=beta,
        observations=len(rets),
        span_days=span,
        reasons=reasons,
    )


# Windows a broker shows. Ordered shortest first so the table reads naturally.
_WINDOWS: tuple[tuple[str, int | None], ...] = (  # arch:deterministic — display vocabulary
    ("1M", 30), ("3M", 91), ("6M", 182), ("YTD", None), ("1Y", 365),
    ("3Y", 1095), ("5Y", 1826), ("SI", None),
)


def period_returns(
    growth_points: Sequence[tuple[str, float | None]], *, today: str,
) -> list[dict]:
    """Time-weighted return over each standard window.

    A window longer than the available history is REFUSED, not measured from
    the first observation — reporting an eight-month figure under a "1Y" label
    is the kind of error nobody catches because the number looks fine.
    """
    observed = [(d, v) for d, v in growth_points if v is not None and v > 0]
    if len(observed) < 2:
        return []

    now = _ordinal(today)
    first_ord = _ordinal(observed[0][0])
    last_value = observed[-1][1]
    if now is None or first_ord is None:
        return []

    rows: list[dict] = []
    for label, days in _WINDOWS:
        if label == "SI":
            start_ord = first_ord
        elif label == "YTD":
            start_ord = _ordinal(f"{today[:4]}-01-01")
        else:
            start_ord = now - int(days or 0)
        if start_ord is None:
            continue

        if start_ord < first_ord:
            # YTD and SI are CALENDAR boundaries, not fixed-length windows, so
            # they clamp to inception instead of refusing. A book that opened on
            # 5 January has a perfectly well-defined year-to-date; refusing it
            # was over-strict and, on the real book, hid the one figure the user
            # most expects to see.
            #
            # A FIXED window must still refuse. "1Y" on an eight-month book
            # measured from inception would report eight months under a
            # one-year label — the error nobody catches because the number
            # looks fine.
            if label not in ("YTD", "SI"):
                rows.append({
                    "period": label,
                    "return_pct": None,
                    "reason": (
                        "History starts "
                        f"{observed[0][0]} — the book is younger than this window."
                    ),
                })
                continue
            start_ord = first_ord

        # The last observation AT OR BEFORE the window start. Interpolating to
        # an exact boundary would invent a value for a day nobody valued.
        candidates = [
            (d, v) for d, v in observed
            if (_ordinal(d) or 0) <= start_ord
        ]
        if not candidates:
            rows.append({"period": label, "return_pct": None,
                         "reason": "No observation at or before the window start."})
            continue
        base_value = candidates[-1][1]
        rows.append({
            "period": label,
            "return_pct": round((last_value / base_value - 1.0) * 100, 2),
            "from": candidates[-1][0],
            "reason": "",
        })
    return rows


def build_risk_view(
    growth_points: Sequence[tuple[str, float | None]],
    *,
    benchmark_points: Sequence[tuple[str, float | None]] = (),
    risk_free_rate: float | None = None,
    today: str,
) -> dict:
    """THE shared helper (Rule 25) — route, agent tool and page read this one."""
    metrics = risk_metrics(
        growth_points,
        benchmark_points=benchmark_points,
        risk_free_rate=risk_free_rate,
    )
    return {
        "volatility_pct": (
            round(metrics.volatility * 100, 2) if metrics.volatility is not None else None
        ),
        "sharpe": round(metrics.sharpe, 2) if metrics.sharpe is not None else None,
        "sortino": round(metrics.sortino, 2) if metrics.sortino is not None else None,
        "beta": round(metrics.beta, 2) if metrics.beta is not None else None,
        "observations": metrics.observations,
        "span_days": metrics.span_days,
        # Why each absent figure is absent. A blank cell with no reason reads as
        # "zero risk", which is the most dangerous empty state on this page.
        "reasons": metrics.reasons,
        "periods": period_returns(growth_points, today=today),
        "basis_note": (
            "Computed from the flow-adjusted growth series, not the value line. "
            "Deposits and withdrawals are not performance, and a raw value line "
            "would read a contribution as a return."
        ),
    }
