"""Year-over-year spend analytics — trends, forecasts, yearly insights.

ONE aggregation path, shared by every surface that answers "how does this year
compare, where is it heading" (Rule 25, same contract as ``summary.py``):

  - ``GET /api/finance/analytics`` (``api/routes/finance.py``)
  - the ``finance_analytics`` agent tool (``agent/tools.py``)
  - the dashboard's "Year in review" section (``DashboardView.tsx``)

Strategy (forecast method knobs, insight thresholds, window sizes) lives in
``defaults/skills/finance/spend-analytics/config/analytics.yaml`` (Rule 12);
this module is the engine that executes it. ``_DEFAULTS`` mirrors the shipped
YAML so a missing config file degrades to identical behaviour, never to a
different answer.

Honesty rules (the load-bearing part):

  - Currencies are NEVER converted or summed together. Every figure is
    per-currency; the caller picks what to chart and must say what it dropped.
  - A month outside the observed ledger range is ``None`` ("not observed"),
    never ``"0.00"`` — zero is a claim, null is an admission.
  - Undated transactions cannot be placed in a year; they are excluded from
    year math and the exclusion is COUNTED in the payload, never hidden.
  - The forecast refuses (with a machine-readable reason) rather than
    extrapolate from too little history or for a non-current year.
  - The current-month projection uses the SAME formula as the
    ``spending_velocity`` insight (``project_month_end``) so the two surfaces
    can never quote different month-end numbers (Rule 20).

Amounts are canonical decimal strings (never floats); aggregation is Decimal
end to end and stringified only at the boundary.
"""

from __future__ import annotations

import asyncio
import calendar
import logging
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from .ledger import FinanceLedger
from .recurring import detect_recurring_charges
from .types import (
    is_income_type,
    is_outflow_type,
    is_spend_type,
    normalize_spend_kind,
    normalize_txn_type,
)

log = logging.getLogger(__name__)

SKILL_NAME = "spend-analytics"
CONFIG_FILENAME = "analytics.yaml"

# Sentinel labels shared with /aggregations — the UI matches on these exact
# strings, so they are structural identifiers, not translatable copy.
UNATTRIBUTED_PROJECT = "(no project)"
UNCATEGORIZED = "(uncategorized)"

# Mirrors defaults/skills/finance/spend-analytics/config/analytics.yaml —
# behaviour with a missing/unreadable YAML is IDENTICAL to the shipped file,
# never a silently different strategy.
_DEFAULTS: dict[str, Any] = {
    "trend": {"months_back": 12, "rolling_window": 3},
    "forecast": {
        "min_history_months": 2,
        "run_rate_window_months": 3,
        "month_min_elapsed_days": 3,
        "seasonal_adjust": False,
        "seasonal_adjust_clamp": [0.5, 2.0],
    },
    "insights": {
        "max_items": 8,
        "yoy_mover_min_pct": 15,
        "yoy_mover_min_amount": "200.00",
        "concentration_pct": 40,
        "recurring_share_pct": 25,
        "savings_rate_good_pct": 20,
        "price_increase_min_pct": 10,
    },
    "top_n": 8,
    # Rows per pivot (month x category / month x project) before the rest
    # folds into an explicit "Other" — 7 + Other respects the categorical
    # series ceiling (a 9th hue is indistinguishable under CVD).
    "pivot_rows": 7,
}


def load_analytics_config(skills: Any | None) -> dict[str, Any]:
    """Read ``analytics.yaml`` through the skill loader, merged over defaults.

    Section-level merge: a YAML that tunes one ``forecast`` knob keeps the
    other knobs at shipped values instead of dropping them to Python's mercy.
    """
    merged: dict[str, Any] = {
        k: (dict(v) if isinstance(v, dict) else v) for k, v in _DEFAULTS.items()
    }
    if skills is None:
        return merged
    try:
        raw = skills.load_skill_config_file(SKILL_NAME, CONFIG_FILENAME)
    except Exception:
        log.debug("spend-analytics config unreadable; using defaults", exc_info=True)
        return merged
    if not isinstance(raw, dict):
        return merged
    for key, value in raw.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


# ────────────────────────────────────────────────────────────────────
# Shared semantics helpers (imported by routes + insights — one rule,
# one implementation, so surfaces cannot drift)
# ────────────────────────────────────────────────────────────────────
def effective_project(item: Any, txn: Any) -> str:
    """The ONE effective-project rule (split-receipt aware).

    A line item belongs to its own ``project_slug`` when set, else the
    receipt's overall ``project_slug``, else the unattributed bucket. Shared
    with ``/aggregations`` so the two breakdowns can never disagree about
    which project a krona belongs to.
    """
    return (
        getattr(item, "project_slug", None)
        or getattr(txn, "project_slug", "")
        or UNATTRIBUTED_PROJECT
    )


def project_month_end(total: Decimal, elapsed_days: int, days_in_month: int) -> Decimal:
    """Pace projection: month-end spend at the current daily rate.

    THE month-projection formula — ``insights.compute_insights`` (the
    ``spending_velocity`` bullet) and the forecast block both call this, so
    the dashboard can never show two different month-end numbers.
    """
    if elapsed_days <= 0:
        return total.quantize(Decimal("0.01"))
    return (total * Decimal(days_in_month) / Decimal(elapsed_days)).quantize(
        Decimal("0.01")
    )


def _dec(s: Any) -> Decimal:
    try:
        return Decimal(str(s) if s is not None and s != "" else "0.00")
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0.00")


def _fmt(d: Decimal) -> str:
    return f"{d:.2f}"


def _parse_date(s: str) -> date | None:
    if not s:
        return None
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _pct_change(now: Decimal, prior: Decimal) -> float | None:
    """Percent change vs prior, or None when prior is zero (no honest %)."""
    if prior <= 0:
        return None
    return round(float((now - prior) / prior) * 100, 1)


def _same_window_end(prior_year: int, today: date) -> date:
    """Jan 1..today's month/day, clamped for short months (Feb 29 → Feb 28)."""
    last_day = calendar.monthrange(prior_year, today.month)[1]
    return date(prior_year, today.month, min(today.day, last_day))


def _shift_ym(ym: str, delta: int) -> str:
    year, month = int(ym[0:4]), int(ym[5:7])
    total = year * 12 + (month - 1) + delta
    new_year, new_month0 = divmod(total, 12)
    return f"{new_year:04d}-{new_month0 + 1:02d}"


@dataclass
class _Index:
    """Everything derived from ONE walk over the dated verified transactions.

    ``month_totals`` is CONSUMPTION SPEND only (the money-flow axis) — it
    feeds every spend series and the forecast. Income and outflow (expense +
    loan payments) get their own month maps for the cash-flow view;
    transfers appear in none of them. The observed window (``oldest_ym``)
    and the primary-currency election span ALL dated rows regardless of
    type — activity is activity.
    """

    # "YYYY-MM" → currency → total (spend / income / outflow respectively)
    month_totals: dict[str, dict[str, Decimal]] = field(default_factory=dict)
    month_income: dict[str, dict[str, Decimal]] = field(default_factory=dict)
    month_outflow: dict[str, dict[str, Decimal]] = field(default_factory=dict)
    # "YYYY-MM" → spend txn count (all currencies)
    month_counts: dict[str, int] = field(default_factory=dict)
    # currency → all-time dated volume, all types (primary-currency election)
    currency_totals: dict[str, Decimal] = field(default_factory=dict)
    undated_count: int = 0
    undated_spend: dict[str, Decimal] = field(default_factory=dict)
    oldest_ym: str = ""
    newest_ym: str = ""


def _build_index(txns: list[Any]) -> _Index:
    ix = _Index()
    for t in txns:
        cur = (getattr(t, "currency", "") or "").upper() or "—"
        total = _dec(getattr(t, "total", "0.00"))
        ttype = normalize_txn_type(getattr(t, "txn_type", None))
        d = _parse_date(getattr(t, "txn_date", "") or "")
        if d is None:
            ix.undated_count += 1
            ix.undated_spend[cur] = ix.undated_spend.get(cur, Decimal("0")) + total
            continue
        ym = f"{d.year:04d}-{d.month:02d}"
        if is_spend_type(ttype):
            ix.month_totals.setdefault(ym, {})
            ix.month_totals[ym][cur] = (
                ix.month_totals[ym].get(cur, Decimal("0")) + total
            )
            ix.month_counts[ym] = ix.month_counts.get(ym, 0) + 1
        if is_income_type(ttype):
            ix.month_income.setdefault(ym, {})
            ix.month_income[ym][cur] = (
                ix.month_income[ym].get(cur, Decimal("0")) + total
            )
        if is_outflow_type(ttype):
            ix.month_outflow.setdefault(ym, {})
            ix.month_outflow[ym][cur] = (
                ix.month_outflow[ym].get(cur, Decimal("0")) + total
            )
        ix.currency_totals[cur] = ix.currency_totals.get(cur, Decimal("0")) + total
        if not ix.oldest_ym or ym < ix.oldest_ym:
            ix.oldest_ym = ym
        if not ix.newest_ym or ym > ix.newest_ym:
            ix.newest_ym = ym
    return ix


def _observed(ix: _Index, ym: str, current_ym: str) -> bool:
    """A month is observed when it sits inside [first dated month, now]."""
    return bool(ix.oldest_ym) and ix.oldest_ym <= ym <= current_ym


def _month_value(ix: _Index, ym: str, currency: str, current_ym: str) -> str | None:
    """Decimal string for observed months (``"0.00"`` is a real claim of no
    spend), ``None`` for months the ledger cannot speak about."""
    if not _observed(ix, ym, current_ym):
        return None
    return _fmt(ix.month_totals.get(ym, {}).get(currency, Decimal("0")))


def _build_pivot(
    *,
    dimension: str,
    matrix: dict[tuple[str, str], list[Decimal]],
    currency: str,
    months: list[str],
    pivot_rows: int,
    ix: _Index,
    current_ym: str,
) -> dict[str, Any] | None:
    """One month x slug pivot block for ``currency``, or None when empty.

    Rows are the top ``pivot_rows`` slugs by year total; everything else
    folds into an explicit ``other`` (its slug count stated — Rule 20).
    Cell semantics match the year series: ``None`` outside the observed
    window, ``"0.00"`` inside it — zero is a claim, null is an admission.
    """
    per_slug = {
        slug: vals for (slug, cur), vals in matrix.items() if cur == currency
    }
    if not per_slug:
        return None

    def _cells(vals: list[Decimal]) -> list[str | None]:
        return [
            _fmt(vals[i]) if _observed(ix, months[i], current_ym) else None
            for i in range(12)
        ]

    ranked = sorted(
        per_slug.items(),
        key=lambda kv: sum(kv[1], Decimal("0")),
        reverse=True,
    )
    top, rest = ranked[:pivot_rows], ranked[pivot_rows:]
    rows = [
        {
            "slug": slug,
            "total": _fmt(sum(vals, Decimal("0"))),
            "values": _cells(vals),
        }
        for slug, vals in top
    ]
    other: dict[str, Any] | None = None
    if rest:
        folded = [
            sum((vals[i] for _, vals in rest), Decimal("0")) for i in range(12)
        ]
        other = {
            "slug_count": len(rest),
            "total": _fmt(sum(folded, Decimal("0"))),
            "values": _cells(folded),
        }
    return {
        "dimension": dimension,
        "currency": currency,
        "months": list(months),
        "rows": rows,
        "other": other,
        "total_slugs": len(ranked),
    }


# ────────────────────────────────────────────────────────────────────
# The builder
# ────────────────────────────────────────────────────────────────────
async def build_spend_analytics(
    ledger: FinanceLedger,
    *,
    config: dict[str, Any] | None = None,
    year: int | None = None,
    today: str | None = None,
) -> dict[str, Any]:
    """Aggregate the year-over-year / trend / forecast view of verified spend.

    ``year`` defaults to the current year; a past year returns the same
    comparison shapes with no forecast (``reason: not_current_year``).
    ``today`` is an ISO date override for tests — nothing here reads a clock
    behind the caller's back beyond the local-calendar default.

    Never raises — a broken ledger degrades to the empty shape.
    """
    cfg = config or {k: (dict(v) if isinstance(v, dict) else v) for k, v in _DEFAULTS.items()}
    trend_cfg = cfg.get("trend", {}) if isinstance(cfg.get("trend"), dict) else {}
    fc_cfg = cfg.get("forecast", {}) if isinstance(cfg.get("forecast"), dict) else {}
    ins_cfg = cfg.get("insights", {}) if isinstance(cfg.get("insights"), dict) else {}

    # The user's configured wall clock — "which month are we in" is a
    # calendar question (same rationale as summary.py). Junk `today` input
    # falls back to the SAME configured clock, never the OS zone.
    from agntspace.infra.timezone import local_today

    today_d = _parse_date(today or "") or _parse_date(local_today())
    if today_d is None:  # unreachable — local_today() is always ISO
        today_d = datetime.now(UTC).date()
    today = today_d.isoformat()

    this_year = int(year) if year else today_d.year
    prior_year = this_year - 1
    is_current_year = this_year == today_d.year
    current_ym = f"{today_d.year:04d}-{today_d.month:02d}"

    try:
        coverage = await ledger.coverage(status="verified")
        from agntspace.finance.ledger import load_verified

        all_verified = await load_verified(ledger)
    except Exception:
        log.debug("spend analytics: ledger unreachable", exc_info=True)
        coverage = {"oldest": "", "newest": "", "count": 0}
        all_verified = []

    # Everything below is pure CPU over the whole ledger (~0.7 s on a
    # 6,000-row ledger): it runs in a worker thread so the event loop keeps
    # serving other requests meanwhile.
    def _compute() -> dict[str, Any]:
        ix = _build_index(all_verified)

        currencies = sorted(
            ix.currency_totals, key=lambda c: ix.currency_totals[c], reverse=True
        )
        primary_currency = currencies[0] if currencies else ""

        # ── Year windows ─────────────────────────────────────────────
        # Current year compares Jan 1..today against Jan 1..same-date last year
        # (apples to apples). A past year compares full year to full year.
        if is_current_year:
            this_end = today_d
            prior_end = _same_window_end(prior_year, today_d)
        else:
            this_end = date(this_year, 12, 31)
            prior_end = date(prior_year, 12, 31)
        this_start = date(this_year, 1, 1)
        prior_start = date(prior_year, 1, 1)

        def _in_window(d: date | None, start: date, end: date) -> bool:
            return d is not None and start <= d <= end

        # ── Per-currency year series ─────────────────────────────────
        def _months_for(y: int, cur: str) -> list[str | None]:
            return [
                _month_value(ix, f"{y:04d}-{m:02d}", cur, current_ym)
                for m in range(1, 13)
            ]

        years_out: list[dict[str, Any]] = []
        for cur in currencies:
            this_months = _months_for(this_year, cur)
            prior_months = _months_for(prior_year, cur)

            def _year_total(months: list[str | None]) -> Decimal:
                return sum((_dec(v) for v in months if v is not None), Decimal("0"))

            def _year_txn_count(y: int) -> int:
                return sum(
                    n for ym, n in ix.month_counts.items() if ym.startswith(f"{y:04d}-")
                )

            # YTD windows walk the txn list (day precision, not month precision).
            # Spend rows only — the money-flow axis keeps income/transfers/debt
            # service out of every "you spent X" figure.
            this_ytd = Decimal("0")
            prior_ytd = Decimal("0")
            for t in all_verified:
                if not is_spend_type(getattr(t, "txn_type", None)):
                    continue
                if (getattr(t, "currency", "") or "").upper() != cur:
                    continue
                d = _parse_date(getattr(t, "txn_date", "") or "")
                if _in_window(d, this_start, this_end):
                    this_ytd += _dec(t.total)
                elif _in_window(d, prior_start, prior_end):
                    prior_ytd += _dec(t.total)

            years_out.append({
                "currency": cur,
                "this_year": {
                    "year": this_year,
                    "months": this_months,
                    "total": _fmt(_year_total(this_months)),
                    "txn_count": _year_txn_count(this_year),
                    "partial_month": current_ym if is_current_year else None,
                },
                "prior_year": {
                    "year": prior_year,
                    "months": prior_months,
                    "total": _fmt(_year_total(prior_months)),
                    "txn_count": _year_txn_count(prior_year),
                },
                "ytd": {
                    "through": this_end.isoformat(),
                    "prior_through": prior_end.isoformat(),
                    "this": _fmt(this_ytd),
                    "prior": _fmt(prior_ytd),
                    "delta": _fmt(this_ytd - prior_ytd),
                    "delta_pct": _pct_change(this_ytd, prior_ytd),
                },
            })

        # ── Trailing trend + rolling average ─────────────────────────
        months_back = max(1, min(int(trend_cfg.get("months_back", 12) or 12), 24))
        rolling_window = max(1, int(trend_cfg.get("rolling_window", 3) or 3))
        trend_labels = [
            _shift_ym(current_ym, -(months_back - 1 - i)) for i in range(months_back)
        ]
        trend_series: list[dict[str, Any]] = []
        for cur in currencies:
            totals = [_month_value(ix, ym, cur, current_ym) for ym in trend_labels]
            rolling: list[str | None] = []
            for i in range(len(totals)):
                window = totals[max(0, i - rolling_window + 1): i + 1]
                if len(window) < rolling_window or any(v is None for v in window):
                    rolling.append(None)
                    continue
                avg = sum((_dec(v) for v in window), Decimal("0")) / Decimal(len(window))
                rolling.append(_fmt(avg))
            trend_series.append({
                "currency": cur,
                "totals": totals,
                "rolling_avg": rolling,
                "window": rolling_window,
            })

        # ── Category / project year-over-year (YTD windows) ──────────
        # Categories live on LINE ITEMS (a headless receipt has no category —
        # same semantics as /aggregations and build_spend_summary). Projects use
        # the shared effective_project rule, headless receipts included.
        cat_now: dict[tuple[str, str], Decimal] = {}
        cat_prior: dict[tuple[str, str], Decimal] = {}
        cat_prior_full: dict[tuple[str, str], Decimal] = {}
        proj_now: dict[tuple[str, str], Decimal] = {}
        proj_prior: dict[tuple[str, str], Decimal] = {}
        proj_prior_full: dict[tuple[str, str], Decimal] = {}
        # Month x slug matrices for the focus year (the pivot charts). Same
        # windows and same attribution rules as the YoY rows above — one walk,
        # one truth.
        cat_pivot: dict[tuple[str, str], list[Decimal]] = {}
        proj_pivot: dict[tuple[str, str], list[Decimal]] = {}
        prior_full_start, prior_full_end = prior_start, date(prior_year, 12, 31)

        def _pivot_add(
            matrix: dict[tuple[str, str], list[Decimal]],
            key: tuple[str, str],
            month_idx: int,
            amt: Decimal,
        ) -> None:
            arr = matrix.get(key)
            if arr is None:
                arr = [Decimal("0")] * 12
                matrix[key] = arr
            arr[month_idx] += amt

        for t in all_verified:
            # Consumption breakdowns: spend rows only. A loan payment tagged
            # category "loans" must never appear as a category of SPENDING —
            # that mislabel is the reason this axis exists.
            if not is_spend_type(getattr(t, "txn_type", None)):
                continue
            d = _parse_date(getattr(t, "txn_date", "") or "")
            in_this = _in_window(d, this_start, this_end)
            in_prior = _in_window(d, prior_start, prior_end)
            in_prior_full = _in_window(d, prior_full_start, prior_full_end)
            if not (in_this or in_prior or in_prior_full):
                continue
            month_idx = (d.month - 1) if (in_this and d is not None) else -1
            cur = (getattr(t, "currency", "") or "").upper() or "—"
            items = list(getattr(t, "items", None) or ())
            if not items:
                slug = getattr(t, "project_slug", "") or UNATTRIBUTED_PROJECT
                total = _dec(getattr(t, "total", "0.00"))
                key = (slug, cur)
                if in_this:
                    proj_now[key] = proj_now.get(key, Decimal("0")) + total
                    _pivot_add(proj_pivot, key, month_idx, total)
                if in_prior:
                    proj_prior[key] = proj_prior.get(key, Decimal("0")) + total
                if in_prior_full:
                    proj_prior_full[key] = proj_prior_full.get(key, Decimal("0")) + total
                continue
            for item in items:
                amt = _dec(getattr(item, "amount", "0.00"))
                ckey = (getattr(item, "category_slug", "") or UNCATEGORIZED, cur)
                pkey = (effective_project(item, t), cur)
                if in_this:
                    cat_now[ckey] = cat_now.get(ckey, Decimal("0")) + amt
                    proj_now[pkey] = proj_now.get(pkey, Decimal("0")) + amt
                    _pivot_add(cat_pivot, ckey, month_idx, amt)
                    _pivot_add(proj_pivot, pkey, month_idx, amt)
                if in_prior:
                    cat_prior[ckey] = cat_prior.get(ckey, Decimal("0")) + amt
                    proj_prior[pkey] = proj_prior.get(pkey, Decimal("0")) + amt
                if in_prior_full:
                    cat_prior_full[ckey] = cat_prior_full.get(ckey, Decimal("0")) + amt
                    proj_prior_full[pkey] = proj_prior_full.get(pkey, Decimal("0")) + amt

        top_n = max(1, int(cfg.get("top_n", 8) or 8))

        def _yoy_rows(
            now: dict[tuple[str, str], Decimal],
            prior: dict[tuple[str, str], Decimal],
            prior_full: dict[tuple[str, str], Decimal],
        ) -> tuple[list[dict[str, Any]], int]:
            # One row per slug in its PRIMARY currency (largest this-window
            # figure); slugs only in the prior window still appear (delta down
            # to zero is information). Never sums across currencies.
            slugs: dict[str, list[tuple[str, Decimal]]] = {}
            for (slug, cur), amt in now.items():
                slugs.setdefault(slug, []).append((cur, amt))
            for (slug, cur), amt in prior.items():
                if slug not in slugs:
                    slugs.setdefault(slug, []).append((cur, Decimal("0")))
            per_currency_total: dict[str, Decimal] = {}
            for (_, cur), amt in now.items():
                per_currency_total[cur] = per_currency_total.get(cur, Decimal("0")) + amt
            rows: list[dict[str, Any]] = []
            for slug, buckets in slugs.items():
                cur, this_amt = max(buckets, key=lambda kv: kv[1])
                prior_amt = prior.get((slug, cur), Decimal("0"))
                prior_full_amt = prior_full.get((slug, cur), Decimal("0"))
                cur_total = per_currency_total.get(cur, Decimal("0"))
                rows.append({
                    "slug": slug,
                    "currency": cur,
                    "this_ytd": _fmt(this_amt),
                    "prior_ytd": _fmt(prior_amt),
                    "delta": _fmt(this_amt - prior_amt),
                    "delta_pct": _pct_change(this_amt, prior_amt),
                    "prior_full_year": _fmt(prior_full_amt),
                    "share_pct": (
                        round(float(this_amt / cur_total) * 100, 1)
                        if cur_total > 0 else 0.0
                    ),
                })
            rows.sort(key=lambda r: _dec(r["this_ytd"]), reverse=True)
            return rows[:top_n], len(rows)

        by_category, total_categories = _yoy_rows(cat_now, cat_prior, cat_prior_full)
        by_project, total_projects = _yoy_rows(proj_now, proj_prior, proj_prior_full)

        # ── Pivot blocks (month x slug, per dimension per currency) ──
        pivot_rows_n = max(1, min(int(cfg.get("pivot_rows", 7) or 7), 8))
        pivot_months = [f"{this_year:04d}-{m:02d}" for m in range(1, 13)]
        pivots: list[dict[str, Any]] = []
        for dimension, matrix in (("category", cat_pivot), ("project", proj_pivot)):
            for cur in currencies:
                block = _build_pivot(
                    dimension=dimension,
                    matrix=matrix,
                    currency=cur,
                    months=pivot_months,
                    pivot_rows=pivot_rows_n,
                    ix=ix,
                    current_ym=current_ym,
                )
                if block is not None:
                    pivots.append(block)

        # ── Recurring committed (monthly equivalent, per currency) ───
        # Only named cadences count as commitments — a shop visited every few
        # days is a habit, not a subscription (SUBSCRIPTION_FREQUENCIES).
        from .recurring import SUBSCRIPTION_FREQUENCIES

        recurring_monthly: dict[str, Decimal] = {}
        recurring_charges: list[Any] = []
        try:
            spend_only = [
                t for t in all_verified if is_spend_type(getattr(t, "txn_type", None))
            ]
            recurring_charges = detect_recurring_charges(spend_only, min_occurrences=3)
            for r in recurring_charges:
                if r.frequency not in SUBSCRIPTION_FREQUENCIES:
                    continue
                monthly = _dec(r.estimated_annual_cost) / Decimal("12")
                recurring_monthly[r.currency] = (
                    recurring_monthly.get(r.currency, Decimal("0")) + monthly
                )
        except Exception:
            log.debug("spend analytics: recurring detection failed", exc_info=True)

        # ── Cash flow (income vs outflow vs net, focus year) ─────────
        def _typed_month_value(
            bucket: dict[str, dict[str, Decimal]], ym: str, cur: str,
        ) -> str | None:
            if not _observed(ix, ym, current_ym):
                return None
            return _fmt(bucket.get(ym, {}).get(cur, Decimal("0")))

        cash_flow: list[dict[str, Any]] = []
        cf_currencies = sorted(
            {c for m in ix.month_income.values() for c in m}
            | {c for m in ix.month_outflow.values() for c in m}
        )
        for cur in cf_currencies:
            months_income: list[str | None] = []
            months_outflow: list[str | None] = []
            months_net: list[str | None] = []
            for m in range(1, 13):
                ym = f"{this_year:04d}-{m:02d}"
                inc = _typed_month_value(ix.month_income, ym, cur)
                out = _typed_month_value(ix.month_outflow, ym, cur)
                months_income.append(inc)
                months_outflow.append(out)
                months_net.append(
                    _fmt(_dec(inc) - _dec(out)) if inc is not None else None
                )

            def _window_sums(
                start: date, end: date, cur: str = cur,
            ) -> tuple[Decimal, Decimal]:
                inc_total = Decimal("0")
                out_total = Decimal("0")
                for t in all_verified:
                    if (getattr(t, "currency", "") or "").upper() != cur:
                        continue
                    d = _parse_date(getattr(t, "txn_date", "") or "")
                    if not _in_window(d, start, end):
                        continue
                    ttype = normalize_txn_type(getattr(t, "txn_type", None))
                    if is_income_type(ttype):
                        inc_total += _dec(t.total)
                    if is_outflow_type(ttype):
                        out_total += _dec(t.total)
                return inc_total, out_total

            ytd_income, ytd_outflow = _window_sums(this_start, this_end)
            prior_income, prior_outflow = _window_sums(prior_start, prior_end)
            if ytd_income == 0 and ytd_outflow == 0 and prior_income == 0:
                continue  # nothing to say about this currency's cash flow
            net = ytd_income - ytd_outflow
            cash_flow.append({
                "currency": cur,
                "months": {
                    "income": months_income,
                    "outflow": months_outflow,
                    "net": months_net,
                },
                "ytd": {
                    "income": _fmt(ytd_income),
                    "outflow": _fmt(ytd_outflow),
                    "net": _fmt(net),
                    # A rate over zero income is a fabrication, not a number.
                    "savings_rate_pct": (
                        round(float(net / ytd_income) * 100, 1)
                        if ytd_income > 0 else None
                    ),
                    "prior_income": _fmt(prior_income),
                    "prior_outflow": _fmt(prior_outflow),
                },
            })
        has_income = any(_dec(r["ytd"]["income"]) > 0 for r in cash_flow)

        # ...and the same question WITHOUT the year filter. `has_income` is
        # year-scoped, so a vault that has income rows in earlier years reads
        # exactly like one that has none — and the locked-panel copy then tells
        # the user to go create rows that already exist. Seen live the hour a
        # backfill produced 91 income and 345 loan-payment rows, none of them
        # dated in the focus year.
        nonspend_all_time: dict[str, int] = {"income": 0, "loan_payment": 0}
        latest_nonspend_year = ""
        for t in all_verified:
            ttype = normalize_txn_type(getattr(t, "txn_type", None))
            if ttype not in nonspend_all_time:
                continue
            nonspend_all_time[ttype] += 1
            year = (getattr(t, "txn_date", "") or "")[:4]
            if year > latest_nonspend_year:
                latest_nonspend_year = year

        # ── Capital vs operating, for the focus year ────────────────────
        # The second axis (SPEND_KINDS). Without it a one-off asset purchase
        # sits in the same total as groceries and "what do I spend per year"
        # cannot be answered: on this vault 9.24M of 13.66M SEK of spend is
        # capital. Unknown is reported as its own bucket rather than folded
        # into operating — folding it would be the same lie one level down.
        capital_split: dict[str, dict[str, Decimal]] = {}
        for t in all_verified:
            if not is_spend_type(getattr(t, "txn_type", None)):
                continue
            d = _parse_date(getattr(t, "txn_date", "") or "")
            if d is None or d.year != this_year:
                continue
            cur = (getattr(t, "currency", "") or "").upper()
            if not cur:
                continue
            bucket = capital_split.setdefault(
                cur, {"operating": Decimal("0"), "capital": Decimal("0"),
                      "unknown": Decimal("0")},
            )
            kind = normalize_spend_kind(getattr(t, "spend_kind", None)) or "unknown"
            bucket[kind] += _dec(getattr(t, "total", "0"))

        # ── Tax: deductible spend in the focus year ──────────────────
        tax_by_currency: dict[str, Decimal] = {}
        tax_by_category: dict[tuple[str, str], Decimal] = {}
        tax_item_count = 0
        for t in all_verified:
            if not is_spend_type(getattr(t, "txn_type", None)):
                continue
            d = _parse_date(getattr(t, "txn_date", "") or "")
            if not _in_window(d, this_start, this_end):
                continue
            cur = (getattr(t, "currency", "") or "").upper() or "—"
            for item in (getattr(t, "items", None) or ()):
                if not getattr(item, "tax_deductible", False):
                    continue
                amt = _dec(getattr(item, "amount", "0.00"))
                tax_by_currency[cur] = tax_by_currency.get(cur, Decimal("0")) + amt
                key = (getattr(item, "category_slug", "") or UNCATEGORIZED, cur)
                tax_by_category[key] = tax_by_category.get(key, Decimal("0")) + amt
                tax_item_count += 1
        tax_block = {
            "year": this_year,
            "deductible": [
                {"currency": c, "total": _fmt(v)}
                for c, v in sorted(tax_by_currency.items())
            ],
            "by_category": sorted(
                (
                    {"slug": slug, "currency": c, "total": _fmt(v)}
                    for (slug, c), v in tax_by_category.items()
                ),
                key=lambda r: _dec(r["total"]),
                reverse=True,
            ),
            "item_count": tax_item_count,
        }

        # ── Forecast ─────────────────────────────────────────────────
        forecast = _build_forecast(
            ix,
            currencies=currencies,
            years_out=years_out,
            recurring_monthly=recurring_monthly,
            fc_cfg=fc_cfg,
            today_d=today_d,
            this_year=this_year,
            is_current_year=is_current_year,
            current_ym=current_ym,
        )

        payload: dict[str, Any] = {
            "today": today_d.isoformat(),
            "year": this_year,
            "prior_year": prior_year,
            "is_current_year": is_current_year,
            "currencies": currencies,
            "primary_currency": primary_currency,
            "coverage": coverage,
            # Rule 20: what year math CANNOT see, counted out loud.
            "undated_count": ix.undated_count,
            "undated_spend": [
                {"currency": c, "total": _fmt(v)}
                for c, v in sorted(ix.undated_spend.items())
            ],
            "years": years_out,
            "trend": {"months": trend_labels, "series": trend_series},
            "by_category_yoy": by_category,
            "total_categories": total_categories,
            "by_project_yoy": by_project,
            "total_projects": total_projects,
            # Month x slug matrices for the focus year — the pivot charts
            # (stacked composition / heatmap). Top rows + an explicit "Other"
            # fold, with the true slug count beside the cap (Rule 20).
            "pivots": pivots,
            "recurring_monthly": [
                {"currency": c, "total": _fmt(v)}
                for c, v in sorted(recurring_monthly.items())
            ],
            "forecast": forecast,
            # Cash flow (2026-08-04): the money-flow axis the spend series
            # exclude. Empty until the user types income/transfer rows —
            # has_income gates every savings-rate claim (Rule 16).
            "cash_flow": cash_flow,
            "has_income": has_income,
            # Whether such rows exist AT ALL, so a panel locked purely by the
            # year filter can say so instead of claiming they do not exist.
            "nonspend_all_time": nonspend_all_time,
            # Per-currency capital/operating split of the focus year's spend.
            "capital_split": [
                {"currency": cur, "operating": _fmt(v["operating"]),
                 "capital": _fmt(v["capital"]), "unknown": _fmt(v["unknown"])}
                for cur, v in sorted(capital_split.items())
            ],
            "latest_nonspend_year": latest_nonspend_year,
            # Deductible spend for the focus year (items carry tax_deductible).
            "tax": tax_block,
        }
        payload["insights"] = _compute_yearly_insights(
            payload, ins_cfg, recurring_charges=recurring_charges,
        )
        return payload

    return await asyncio.to_thread(_compute)


def _run_rate(
    ix: _Index, currency: str, before_ym: str, window_months: int, current_ym: str,
) -> Decimal | None:
    """Mean of the last ``window_months`` OBSERVED full months before
    ``before_ym``. None when fewer observed months exist than the window —
    an average of less data than promised is a quiet lie."""
    values: list[Decimal] = []
    ym = _shift_ym(before_ym, -1)
    for _ in range(48):  # bounded walk; 4 years is more history than needed
        if len(values) >= window_months:
            break
        if not ix.oldest_ym or ym < ix.oldest_ym:
            break
        if _observed(ix, ym, current_ym):
            values.append(ix.month_totals.get(ym, {}).get(currency, Decimal("0")))
        ym = _shift_ym(ym, -1)
    if len(values) < window_months:
        return None
    return sum(values, Decimal("0")) / Decimal(len(values))


def _build_forecast(
    ix: _Index,
    *,
    currencies: list[str],
    years_out: list[dict[str, Any]],
    recurring_monthly: dict[str, Decimal],
    fc_cfg: dict[str, Any],
    today_d: date,
    this_year: int,
    is_current_year: bool,
    current_ym: str,
) -> dict[str, Any]:
    if not is_current_year:
        return {"available": False, "reason": "not_current_year", "per_currency": []}
    if not ix.month_totals:
        return {"available": False, "reason": "no_dated_transactions", "per_currency": []}

    min_history = int(fc_cfg.get("min_history_months", 2) or 2)
    run_window = max(1, int(fc_cfg.get("run_rate_window_months", 3) or 3))
    min_elapsed = int(fc_cfg.get("month_min_elapsed_days", 3) or 3)
    seasonal_adjust = bool(fc_cfg.get("seasonal_adjust", False))
    clamp = fc_cfg.get("seasonal_adjust_clamp") or [0.5, 2.0]
    try:
        clamp_lo, clamp_hi = Decimal(str(clamp[0])), Decimal(str(clamp[1]))
    except (InvalidOperation, ValueError, TypeError, IndexError):
        clamp_lo, clamp_hi = Decimal("0.5"), Decimal("2.0")

    days_in_month = calendar.monthrange(today_d.year, today_d.month)[1]
    per_currency: list[dict[str, Any]] = []

    for cur in currencies:
        history_months = sum(
            1 for ym, buckets in ix.month_totals.items()
            if cur in buckets and ym <= current_ym
        )
        if history_months < min_history:
            continue

        year_row = next((y for y in years_out if y["currency"] == cur), None)
        if year_row is None:
            continue
        this_months: list[str | None] = year_row["this_year"]["months"]
        prior_months: list[str | None] = year_row["prior_year"]["months"]

        # Seasonal growth ratio from the SAME-WINDOW YTD comparison.
        ratio = Decimal("1")
        basis_suffix = ""
        if seasonal_adjust:
            ytd_this = _dec(year_row["ytd"]["this"])
            ytd_prior = _dec(year_row["ytd"]["prior"])
            if ytd_this > 0 and ytd_prior > 0:
                ratio = min(max(ytd_this / ytd_prior, clamp_lo), clamp_hi)
                basis_suffix = "_adjusted"

        # Current month: pace when enough of it has elapsed, else run rate.
        month_actual = ix.month_totals.get(current_ym, {}).get(cur, Decimal("0"))
        if today_d.day >= min_elapsed:
            month_projected = project_month_end(month_actual, today_d.day, days_in_month)
            month_basis = "pace"
        else:
            rate = _run_rate(ix, cur, current_ym, run_window, current_ym)
            month_projected = (
                max(rate, month_actual).quantize(Decimal("0.01"))
                if rate is not None else month_actual.quantize(Decimal("0.01"))
            )
            month_basis = "run_rate" if rate is not None else "actual_only"

        # Remaining months: prior-year seasonal when that month was observed,
        # else the recent run rate, else refuse the month (None estimate).
        remaining: list[dict[str, Any]] = []
        bases_used: set[str] = set()
        remaining_total = Decimal("0")
        for m in range(today_d.month + 1, 13):
            ym = f"{this_year:04d}-{m:02d}"
            seasonal = prior_months[m - 1]
            if seasonal is not None:
                estimate = (_dec(seasonal) * ratio).quantize(Decimal("0.01"))
                basis = f"seasonal{basis_suffix}"
            else:
                rate = _run_rate(ix, cur, current_ym, run_window, current_ym)
                if rate is None:
                    remaining.append({"month": ym, "estimate": None, "basis": "unknown"})
                    continue
                estimate = rate.quantize(Decimal("0.01"))
                basis = "run_rate"
            bases_used.add(basis)
            remaining_total += estimate
            remaining.append({"month": ym, "estimate": _fmt(estimate), "basis": basis})

        # Full-months actual = observed months of this year before the
        # current one (None months contribute nothing — they are unknowns,
        # and the payload already says so via the null).
        full_months_actual = sum(
            (_dec(v) for v in this_months[: today_d.month - 1] if v is not None),
            Decimal("0"),
        )
        projected_total = full_months_actual + month_projected + remaining_total
        prior_total = _dec(year_row["prior_year"]["total"])
        has_prior = any(v is not None for v in prior_months)

        if not bases_used:
            overall_basis = month_basis
        elif bases_used <= {"seasonal", "seasonal_adjusted"}:
            overall_basis = f"seasonal{basis_suffix}"
        elif bases_used == {"run_rate"}:
            overall_basis = "run_rate"
        else:
            overall_basis = "blended"

        per_currency.append({
            "currency": cur,
            "history_months": history_months,
            "month": {
                "ym": current_ym,
                "actual": _fmt(month_actual),
                "projected": _fmt(month_projected),
                "basis": month_basis,
                "elapsed_days": today_d.day,
                "days_in_month": days_in_month,
            },
            "year_end": {
                "actual_ytd": _fmt(full_months_actual + month_actual),
                "projected_total": _fmt(projected_total),
                "projected_remaining": _fmt(
                    (month_projected - month_actual) + remaining_total
                ),
                "basis": overall_basis,
                "vs_prior_year_total": _fmt(prior_total) if has_prior else None,
                "vs_prior_year_pct": (
                    _pct_change(projected_total, prior_total) if has_prior else None
                ),
                "remaining_months": remaining,
            },
            "recurring_monthly": (
                _fmt(recurring_monthly[cur]) if cur in recurring_monthly else None
            ),
        })

    if not per_currency:
        return {
            "available": False,
            "reason": "insufficient_history",
            "min_history_months": min_history,
            "per_currency": [],
        }
    return {"available": True, "reason": "", "per_currency": per_currency}


# ────────────────────────────────────────────────────────────────────
# Yearly insights — deterministic, thresholds from YAML
# ────────────────────────────────────────────────────────────────────
def _compute_yearly_insights(
    payload: dict[str, Any],
    ins_cfg: dict[str, Any],
    *,
    recurring_charges: list[Any] | None = None,
) -> list[dict[str, Any]]:
    """Narrative bullets derived from the assembled analytics — YoY pace,
    projection vs last year, category movers, concentration, recurring share.

    Same shape as ``insights.Insight.to_dict()`` (kind/tone/headline/detail)
    plus a structured ``data`` dict so surfaces can localize by kind instead
    of re-deriving the numbers. English prose matches the v1 insights
    engine's stable-wording contract.
    """
    max_items = int(ins_cfg.get("max_items", 8) or 8)
    mover_min_pct = float(ins_cfg.get("yoy_mover_min_pct", 15) or 15)
    mover_min_amount = _dec(ins_cfg.get("yoy_mover_min_amount", "200.00"))
    concentration_pct = float(ins_cfg.get("concentration_pct", 40) or 40)
    recurring_share_pct = float(ins_cfg.get("recurring_share_pct", 25) or 25)

    out: list[dict[str, Any]] = []
    primary = payload.get("primary_currency") or ""
    year = payload.get("year")
    prior_year = payload.get("prior_year")
    year_row = next(
        (y for y in payload.get("years", []) if y.get("currency") == primary), None,
    )

    def _tone_for(pct: float | None) -> str:
        if pct is None:
            return "info"
        if pct >= mover_min_pct:
            return "warn"
        if pct <= -mover_min_pct:
            return "good"
        return "info"

    # 1. Year-over-year pace (same-window YTD).
    if year_row is not None:
        ytd = year_row["ytd"]
        pct = ytd.get("delta_pct")
        if pct is not None and _dec(ytd["prior"]) > 0:
            direction = "more" if pct >= 0 else "less"
            out.append({
                "kind": "yoy_pace",
                "tone": _tone_for(pct),
                "headline": (
                    f"Through {ytd['through']}: {ytd['this']} {primary} — "
                    f"{abs(pct):.0f}% {direction} than the same point in {prior_year} "
                    f"({ytd['prior']} {primary})."
                ),
                "detail": "",
                "data": {"currency": primary, **ytd},
            })

    # 2. Year-end projection vs last year's actual total.
    fc = payload.get("forecast") or {}
    if fc.get("available"):
        row = next(
            (r for r in fc.get("per_currency", []) if r.get("currency") == primary),
            None,
        )
        if row is not None:
            ye = row["year_end"]
            pct = ye.get("vs_prior_year_pct")
            if ye.get("vs_prior_year_total") is not None and pct is not None:
                direction = "more" if pct >= 0 else "less"
                out.append({
                    "kind": "year_end_projection",
                    "tone": _tone_for(pct),
                    "headline": (
                        f"On pace for ~{ye['projected_total']} {primary} in {year} — "
                        f"{abs(pct):.0f}% {direction} than {prior_year} "
                        f"({ye['vs_prior_year_total']} {primary})."
                    ),
                    "detail": f"Estimate basis: {ye['basis'].replace('_', ' ')}.",
                    "data": {"currency": primary, **ye},
                })

    # 3. Category YoY movers — biggest absolute deltas passing BOTH gates.
    movers = [
        r for r in payload.get("by_category_yoy", [])
        if r.get("delta_pct") is not None
        and abs(r["delta_pct"]) >= mover_min_pct
        and abs(_dec(r["delta"])) >= mover_min_amount
        and r.get("slug") != UNCATEGORIZED
    ]
    movers.sort(key=lambda r: abs(_dec(r["delta"])), reverse=True)
    for r in movers[:2]:
        up = _dec(r["delta"]) > 0
        out.append({
            "kind": "category_yoy_mover",
            "tone": "warn" if up else "good",
            "headline": (
                f"'{r['slug']}' is {'up' if up else 'down'} "
                f"{abs(r['delta_pct']):.0f}% vs {prior_year} "
                f"({r['this_ytd']} vs {r['prior_ytd']} {r['currency']})."
            ),
            "detail": "",
            "data": dict(r),
        })

    # 4. Concentration — one category dominating the year.
    top_cat = next(
        (r for r in payload.get("by_category_yoy", []) if r.get("slug") != UNCATEGORIZED),
        None,
    )
    if top_cat is not None and top_cat.get("share_pct", 0) >= concentration_pct:
        out.append({
            "kind": "category_concentration",
            "tone": "info",
            "headline": (
                f"'{top_cat['slug']}' is {top_cat['share_pct']:.0f}% of your "
                f"{year} spend ({top_cat['this_ytd']} {top_cat['currency']})."
            ),
            "detail": "",
            "data": dict(top_cat),
        })

    # 5. Recurring share of the average month.
    rec = next(
        (r for r in payload.get("recurring_monthly", []) if r["currency"] == primary),
        None,
    )
    if rec is not None and fc.get("available"):
        row = next(
            (r for r in fc.get("per_currency", []) if r.get("currency") == primary),
            None,
        )
        if row is not None:
            projected = _dec(row["month"]["projected"])
            rec_monthly = _dec(rec["total"])
            if projected > 0:
                share = float(rec_monthly / projected) * 100
                if share >= recurring_share_pct:
                    out.append({
                        "kind": "recurring_share",
                        "tone": "info",
                        "headline": (
                            f"Recurring charges are ~{share:.0f}% of a typical "
                            f"month (~{rec['total']} {primary}/month committed)."
                        ),
                        "detail": "",
                        "data": {"currency": primary, "monthly": rec["total"],
                                 "share_pct": round(share, 1)},
                    })

    # 6. Savings rate — only when income is actually recorded (Rule 16:
    # a rate over zero income is a fabrication, and most receipt-driven
    # ledgers have none until statements/income rows arrive).
    savings_good = float(ins_cfg.get("savings_rate_good_pct", 20) or 20)
    if payload.get("has_income"):
        cf = next(
            (r for r in payload.get("cash_flow", []) if r.get("currency") == primary),
            None,
        )
        rate = (cf or {}).get("ytd", {}).get("savings_rate_pct")
        if cf is not None and rate is not None:
            tone = "warn" if rate < 0 else ("good" if rate >= savings_good else "info")
            kept = "kept" if rate >= 0 else "overspent by"
            out.append({
                "kind": "savings_rate",
                "tone": tone,
                "headline": (
                    f"So far in {year} you've {kept} {abs(rate):.0f}% of your "
                    f"income ({cf['ytd']['net']} {primary} net of "
                    f"{cf['ytd']['income']} {primary} in)."
                ),
                "detail": "",
                "data": {"currency": primary, **cf["ytd"]},
            })

    # 7. Subscription price increases — newest charge vs its own baseline.
    increase_min = float(ins_cfg.get("price_increase_min_pct", 10) or 10)
    from .recurring import SUBSCRIPTION_FREQUENCIES

    for r in recurring_charges or []:
        if getattr(r, "frequency", "") not in SUBSCRIPTION_FREQUENCIES:
            continue
        prev = _dec(getattr(r, "previous_avg_amount", "") or "0")
        last = _dec(getattr(r, "last_amount", "") or "0")
        if prev <= 0 or last <= prev:
            continue
        pct = float((last - prev) / prev) * 100
        if pct < increase_min:
            continue
        out.append({
            "kind": "subscription_price_increase",
            "tone": "warn",
            "headline": (
                f"'{r.merchant_slug}' went up ~{pct:.0f}%: latest charge "
                f"{r.last_amount} {r.currency} vs ~{r.previous_avg_amount} "
                f"{r.currency} before."
            ),
            "detail": "",
            "data": {
                "merchant_slug": r.merchant_slug,
                "currency": r.currency,
                "last_amount": r.last_amount,
                "previous_avg_amount": r.previous_avg_amount,
                "increase_pct": round(pct, 1),
            },
        })

    tone_rank = {"warn": 0, "good": 1, "info": 2}
    out.sort(key=lambda i: tone_rank.get(i.get("tone", "info"), 3))
    return out[:max_items]


__all__ = [
    "CONFIG_FILENAME",
    "SKILL_NAME",
    "UNATTRIBUTED_PROJECT",
    "UNCATEGORIZED",
    "build_spend_analytics",
    "effective_project",
    "load_analytics_config",
    "project_month_end",
]
