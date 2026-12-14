"""Request-independent finance spend aggregation.

ONE aggregation path, shared by every surface that quotes a spend figure:

  - ``GET /api/finance/summary`` (``api/routes/finance.py:_build_finance_summary``)
  - the ``finance_summary`` agent tool (``agent/tools.py``)
  - the per-turn ``# Finances`` system-prompt block (``agent/agent.py``)

Keeping a single helper means the number the agent quotes in chat is the SAME
number the dashboard shows — no drift between surfaces (Rule 20: numbers never
lie). Before this module the aggregation lived only inside the route handler, so
the chat agent had no way to reach it and fell back to guessing spend from
activity-log breadcrumbs.

Amounts are canonical decimal strings throughout (never floats — see
``finance/types.py``); aggregation is done with ``Decimal`` and only stringified
at the boundary.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal

from .ledger import FinanceLedger, _period_includes_date, load_verified
from .types import (
    PaymentStatus,
    is_income_type,
    is_outflow_type,
    is_overdue,
    is_spend_type,
    normalize_txn_type,
)
from .vat import aggregate_vat


def aggregate_flows(txns) -> dict:
    """Cash-flow rollup over ``txns`` (already period-filtered). Pure.

    The money-flow axis (``txn_type``): income in, outflow out (expense +
    loan_payment), transfers neither. ``savings_rate_pct`` is
    (income − outflow) / income per currency — None when that currency has
    no income, because a rate over zero income is not a number, it's a
    fabrication (Rule 16).

    Returns::

        {
          "income":  [{"currency", "total", "txn_count"}, ...],
          "outflow": [{"currency", "total", "txn_count"}, ...],
          "loan_payments": [{"currency", "total", "txn_count"}, ...],
          "transfers_count": int,
          "net": [{"currency", "total", "savings_rate_pct"}, ...],
          "has_income": bool,
        }
    """
    income: dict[str, Decimal] = {}
    income_n: dict[str, int] = {}
    outflow: dict[str, Decimal] = {}
    outflow_n: dict[str, int] = {}
    loans: dict[str, Decimal] = {}
    loans_n: dict[str, int] = {}
    transfers = 0

    for txn in txns:
        ttype = normalize_txn_type(getattr(txn, "txn_type", None))
        cur = (getattr(txn, "currency", "") or "").upper() or "—"
        try:
            total = Decimal(txn.total or "0.00")
        except Exception:
            total = Decimal("0.00")
        if ttype == "transfer":
            transfers += 1
            continue
        if is_income_type(ttype):
            income[cur] = income.get(cur, Decimal("0")) + total
            income_n[cur] = income_n.get(cur, 0) + 1
        if is_outflow_type(ttype):
            outflow[cur] = outflow.get(cur, Decimal("0")) + total
            outflow_n[cur] = outflow_n.get(cur, 0) + 1
        if ttype == "loan_payment":
            loans[cur] = loans.get(cur, Decimal("0")) + total
            loans_n[cur] = loans_n.get(cur, 0) + 1

    def _rows(bucket: dict[str, Decimal], counts: dict[str, int]) -> list[dict]:
        return [
            {"currency": cur, "total": f"{amount:.2f}", "txn_count": counts.get(cur, 0)}
            for cur, amount in sorted(bucket.items())
        ]

    net_rows: list[dict] = []
    for cur in sorted(set(income) | set(outflow)):
        inc = income.get(cur, Decimal("0"))
        out = outflow.get(cur, Decimal("0"))
        net = inc - out
        rate = (
            round(float((inc - out) / inc) * 100, 1) if inc > 0 else None
        )
        net_rows.append({
            "currency": cur,
            "total": f"{net:.2f}",
            "savings_rate_pct": rate,
        })

    return {
        "income": _rows(income, income_n),
        "outflow": _rows(outflow, outflow_n),
        "loan_payments": _rows(loans, loans_n),
        "transfers_count": transfers,
        "net": net_rows,
        "has_income": bool(income),
    }


def aggregate_outstanding(txns, *, today: str) -> dict:
    """What is still OWED across ``txns``. Pure — no I/O, no clock read.

    ``today`` is passed in rather than read here for the same reason
    ``is_overdue`` takes it: nothing should compute a date-sensitive answer
    behind its caller's back, and a test that cannot pin "now" cannot test the
    boundary.

    Rows with ``payment_status`` UNKNOWN are counted separately and NEVER as
    debt. We never asked the user whether those were paid, and rolling them
    into an amount-owed figure would turn "we don't know" into a demand — the
    exact fabrication Rule 16 forbids. `unrecorded` exists so the agent can say
    honestly "3 400 SEK owed across 2 bills, and 812 receipts I have never
    asked you about" instead of implying the ledger is complete.

    Returns::

        {
          "unpaid_count": int, "partially_paid_count": int, "overdue_count": int,
          "unreconciled_count": int, "awaiting_reimbursement_count": int,
          "unrecorded_count": int,
          "owed": [{"currency", "total"}, ...],      # per-currency, sorted
          "overdue_owed": [{"currency", "total"}, ...],
        }
    """
    owed: dict[str, Decimal] = {}
    overdue_owed: dict[str, Decimal] = {}
    unpaid = partial = overdue_n = unreconciled = awaiting = unrecorded = 0

    for txn in txns:
        status = getattr(txn, "payment_status", PaymentStatus.UNKNOWN)
        status_value = status.value if isinstance(status, PaymentStatus) else str(status or "")
        if not status_value:
            unrecorded += 1
            continue
        if status_value == PaymentStatus.UNPAID.value:
            unpaid += 1
        elif status_value == PaymentStatus.PARTIALLY_PAID.value:
            partial += 1
        if status_value == PaymentStatus.PAID.value and not getattr(txn, "reconciled", False):
            unreconciled += 1
        if getattr(txn, "reimbursable", False) and not getattr(txn, "reimbursed", False):
            awaiting += 1

        # `outstanding_amount()` is the ONE place the partial-payment
        # arithmetic lives; re-deriving it here is how two surfaces start
        # disagreeing about the same bill.
        try:
            rest = Decimal(txn.outstanding_amount())
        except Exception:
            rest = Decimal("0.00")
        if rest <= 0:
            continue
        cur = (getattr(txn, "currency", "") or "").upper() or "—"
        owed[cur] = owed.get(cur, Decimal("0")) + rest
        if is_overdue(status_value, getattr(txn, "due_date", ""), today=today):
            overdue_n += 1
            overdue_owed[cur] = overdue_owed.get(cur, Decimal("0")) + rest

    def _rows(bucket: dict[str, Decimal]) -> list[dict]:
        return [
            {"currency": cur, "total": f"{amount:.2f}"}
            for cur, amount in sorted(bucket.items())
        ]

    return {
        "unpaid_count": unpaid,
        "partially_paid_count": partial,
        "overdue_count": overdue_n,
        "unreconciled_count": unreconciled,
        "awaiting_reimbursement_count": awaiting,
        "unrecorded_count": unrecorded,
        "owed": _rows(owed),
        "overdue_owed": _rows(overdue_owed),
    }


async def build_spend_summary(
    ledger: FinanceLedger,
    *,
    period: str = "all",
    top_n: int = 5,
    today: str | None = None,
) -> dict:
    """Aggregate verified spend for ``period`` plus all-time ledger coverage.

    ``period`` recognized forms (see ``_period_includes_date``):
      ``"all"`` / ``""`` (full history), ``"YYYY-MM"`` (a month),
      ``"YYYY-Qn"`` (a quarter), ``"YYYY"`` (a year). Case is preserved so the
      uppercase ``Q`` in a quarter form still matches.

    Returns::

        {
          "period": str,
          "spend": [{"currency", "total", "txn_count"}, ...],   # per-currency
          "txn_count": int,                                      # in-period
          "top_categories": [{"slug", "total"}, ...],
          "top_merchants": [{"slug", "total"}, ...],
          "coverage": {"oldest": "YYYY-MM-DD"|"", "newest": ..., "count": int},
          "review": {"pending_drafts", "annotated_items", "annotated_receipts"},
        }

    ``coverage`` is ALL-TIME and limit-independent (DB-side MIN/MAX/COUNT) so the
    "records since" date is always the true oldest, regardless of ``period`` or
    any list cap. Never raises — a broken ledger degrades to empty aggregates.
    """
    period = (period or "").strip() or "all"
    if not today:
        # The user's configured wall clock, not UTC and not the OS zone:
        # "is this bill overdue" is a calendar question, a UTC slice flips the
        # answer hours early every evening in Europe, and the OS zone ignores
        # [schedule] timezone entirely.
        from agntspace.infra.timezone import local_today

        today = local_today()

    # All-time coverage — the load-bearing "since when" answer. Computed by a
    # dedicated MIN/MAX/COUNT query, NOT min() over a capped list (Rule 20).
    coverage = await ledger.coverage(status="verified")

    # "What's waiting on the user" (Rule 25 agent parity) — pending drafts +
    # the stronger unresolved-annotation signal. Same shared summary so the
    # agent's "N receipts waiting" matches the dashboard's pending count.
    review = await ledger.count_pending_review()

    # In-period verified transactions feed spend + categories + merchants.
    # Mirrors the dashboard's proven aggregation exactly so the tool, the prompt
    # block, and the dashboard card can never disagree on a total. The whole
    # verified ledger, shared per ledger revision with every other aggregate
    # reader (one load per dashboard visit, none when nothing changed).
    all_verified = await load_verified(ledger)

    # The walk below is pure CPU over the whole ledger: a worker thread keeps
    # the event loop free while it runs (this helper also feeds the chat
    # prompt block on every turn).
    def _compute() -> dict:
        if period == "all":
            # "all" means ALL verified spend, including undated rows (bulk imports
            # often leave txn_date blank). _period_includes_date returns False for a
            # blank date, so filtering here would silently drop those txns and make
            # the spend count disagree with coverage.count (Rule 20). Include them.
            txns = list(all_verified)
        else:
            txns = [t for t in all_verified if _period_includes_date(period, t.txn_date)]

        # Money-flow axis (2026-08-04): "spend" means CONSUMPTION — income,
        # transfers between own accounts, and loan payments are excluded from
        # every spend/category/merchant figure. They surface in `flows` instead,
        # so "you spent 22M SEK" can never again mean "your mortgage exists".
        spend_txns = [t for t in txns if is_spend_type(getattr(t, "txn_type", None))]

        by_currency: dict[str, Decimal] = {}
        by_category: dict[str, Decimal] = {}
        by_merchant: dict[str, Decimal] = {}
        for txn in spend_txns:
            cur = (txn.currency or "").upper() or "—"
            try:
                total = Decimal(txn.total or "0.00")
            except Exception:
                total = Decimal("0.00")
            by_currency[cur] = by_currency.get(cur, Decimal("0")) + total
            if txn.merchant_slug:
                by_merchant[txn.merchant_slug] = (
                    by_merchant.get(txn.merchant_slug, Decimal("0")) + total
                )
            for item in (txn.items or ()):
                cat = item.category_slug or "(uncategorized)"
                try:
                    amt = Decimal(item.amount or "0.00")
                except Exception:
                    amt = Decimal("0.00")
                by_category[cat] = by_category.get(cat, Decimal("0")) + amt

        return {
            "period": period,
            "spend": [
                {
                    "currency": cur,
                    "total": f"{total:.2f}",
                    "txn_count": sum(
                        1 for t in spend_txns if (t.currency or "").upper() == cur
                    ),
                }
                for cur, total in sorted(by_currency.items())
            ],
            "txn_count": len(spend_txns),
            "top_categories": [
                {"slug": cat, "total": f"{amt:.2f}"}
                for cat, amt in sorted(by_category.items(), key=lambda kv: -kv[1])[:top_n]
            ],
            "top_merchants": [
                {"slug": m, "total": f"{amt:.2f}"}
                for m, amt in sorted(by_merchant.items(), key=lambda kv: -kv[1])[:top_n]
            ],
            "coverage": coverage,
            "review": review,
            # What is still OWED (2026-07-28). Computed from the SAME verified set,
            # so the agent's "you owe 3 400 SEK", the prompt block's nudge and the
            # dashboard can never quote different numbers (Rule 20 corollary).
            # All-time, NOT period-filtered: a bill from March is still owed in
            # July, and scoping it to the reporting window would silently under-
            # report the debt — the one direction that must never happen.
            "outstanding": aggregate_outstanding(all_verified, today=today),
            # VAT / Swedish MOMS: the input VAT paid this period, by currency and by
            # rate, plus the reverse-charge base (EU B2B invoices the buyer
            # self-accounts). Shared helper so /summary, the finance_summary agent
            # tool, and the # Finances prompt block all quote the SAME MOMS figure
            # the dashboard shows (Rule 20 / Rule 25). Zero-noise when there's no VAT.
            # Input VAT is a PURCHASE concept — spend rows only.
            "vat": aggregate_vat(spend_txns),
            # Cash flow (2026-08-04): income vs outflow vs net for the SAME period
            # window, from the same txn set — the money-flow axis the spend figures
            # deliberately exclude. Empty ledger → all-empty rows, has_income False.
            "flows": aggregate_flows(txns),
        }

    return await asyncio.to_thread(_compute)
