"""Per-instrument price-usability policy — the cadence-aware budget.

The valuation engine's staleness budget answers "how old may a price be and
still enter the total". One global number is wrong for any book that mixes
feed-priced and hand-priced instruments: a 5-day window judges a monthly
hand-priced position by a day-trader's clock, so it spends ~25 days of every
month EXCLUDED from the total — and the gap detector then faithfully nags
about the exclusion (the 2026-08-25 "why am I getting these all the time"
diagnosis). The instrument's own series is the evidence the constant
ignores: a book that records VOLV-B monthly has declared, by doing, that
monthly is its cadence.

ONE helper serves both consumers (Rule 25 shared-path corollary): the
valuation engine uses it to decide usability (what enters the total), and
the market-data-gap detector uses the same number to decide when age is
worth a card — so the screen and the nag can never disagree about what
"too old" means for an instrument.

Strategy — the global budgets, the learning knobs, per-symbol overrides —
lives in ``defaults/skills/investing/portfolio-value/config/valuation.yaml``
(Rule 12). This module is date arithmetic over that config. No LLM, no I/O.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence
from datetime import date

__all__ = [
    "cadence_allowance_days",
    "instrument_price_budget",
    "learn_cadence_days",
]

# arch:deterministic — engine fallbacks when valuation.yaml is absent or
# partial. These mirror the YAML's shipped defaults; the YAML is the knob.
_DEFAULT_MIN_POINTS = 3
_DEFAULT_LOOKBACK_POINTS = 12
_DEFAULT_GRACE = 1.5
_DEFAULT_MAX_BUDGET_DAYS = 92


def _parse_dates(price_dates: Sequence[str]) -> list[date]:
    """Distinct, sorted real dates. Unparseable entries are dropped —
    a date we cannot read must never widen a budget."""
    out: set[date] = set()
    for raw in price_dates or ():
        try:
            out.add(date.fromisoformat(str(raw)[:10]))
        except (TypeError, ValueError):
            continue
    return sorted(out)


def learn_cadence_days(
    price_dates: Sequence[str],
    *,
    min_points: int = _DEFAULT_MIN_POINTS,
    lookback_points: int = _DEFAULT_LOOKBACK_POINTS,
) -> int | None:
    """The instrument's demonstrated recording cadence, in days.

    Median gap between consecutive distinct observation dates over the most
    recent ``lookback_points`` points. Median, not mean: one long holiday gap
    in an otherwise-monthly series must not stretch the learned cadence.
    Returns ``None`` below ``min_points`` distinct dates — two points make a
    single gap, not a pattern.
    """
    dates = _parse_dates(price_dates)
    if len(dates) < max(2, int(min_points)):
        return None
    recent = dates[-max(2, int(lookback_points)):]
    gaps = [
        (b - a).days for a, b in zip(recent, recent[1:], strict=False)
        if (b - a).days > 0
    ]
    if not gaps:
        return None
    return max(1, math.ceil(statistics.median(gaps)))


def cadence_allowance_days(
    cadence_days: int,
    *,
    grace: float = _DEFAULT_GRACE,
    max_budget_days: int = _DEFAULT_MAX_BUDGET_DAYS,
) -> int:
    """How old a price may be before a cadence-``cadence_days`` instrument
    is genuinely overdue: the cadence plus a grace factor, capped.

    The cap is the honesty floor — however sparse the series, past
    ``max_budget_days`` a price is too old to stand in a total whatever the
    book's habits are.
    """
    allowance = math.ceil(max(1, int(cadence_days)) * max(1.0, float(grace)))
    return min(allowance, max(1, int(max_budget_days)))


def instrument_price_budget(
    *,
    global_budget: int,
    symbol: str = "",
    price_dates: Sequence[str] = (),
    policy: dict | None = None,
) -> int:
    """Effective usability budget (days) for one instrument.

    Precedence:

    1. ``instrument_budget_days[symbol]`` in the YAML — an explicit per-symbol
       declaration wins outright, in either direction (a private holding
       priced quarterly can widen; a day-traded line can be pinned strict).
    2. Learned cadence allowance — never NARROWER than the global budget:
       learning exists to admit prices the global constant would refuse, not
       to exclude prices it would accept (a daily-fed instrument's ~1-day
       cadence must not shrink a 5-day budget).
    3. The global budget, unchanged — no policy, learning disabled, or too
       few points to learn from.
    """
    base = max(0, int(global_budget))
    if not policy:
        # No adopted policy means the caller never opted into cadence
        # behavior — the global budget stands exactly as configured.
        return base
    cfg = policy

    overrides = cfg.get("instrument_budget_days") or {}
    if symbol and isinstance(overrides, dict) and symbol in overrides:
        try:
            return max(0, int(overrides[symbol]))
        except (TypeError, ValueError):
            pass  # an unreadable override falls through to learning

    learning = cfg.get("cadence_learning") or {}
    if not bool(learning.get("enabled", True)):
        return base
    cadence = learn_cadence_days(
        price_dates,
        min_points=int(learning.get("min_points", _DEFAULT_MIN_POINTS)),
        lookback_points=int(
            learning.get("lookback_points", _DEFAULT_LOOKBACK_POINTS)
        ),
    )
    if cadence is None:
        return base
    allowance = cadence_allowance_days(
        cadence,
        grace=float(learning.get("grace", _DEFAULT_GRACE)),
        max_budget_days=int(
            learning.get("max_budget_days", _DEFAULT_MAX_BUDGET_DAYS)
        ),
    )
    return max(base, allowance)
