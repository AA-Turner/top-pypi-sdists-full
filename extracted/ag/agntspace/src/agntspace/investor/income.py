"""Dividend income: what was actually received, and what is scheduled next.

Two questions that look like one and are not, which is why they are computed
separately and labelled differently on every surface:

* **Received** — dividends already in the ledger. A fact, summed per currency.
* **Upcoming** — announced ex-dates the user's current holding would entitle
  them to. A PROJECTION, and one built only from dividends a provider has
  actually declared.

**Nothing here is extrapolated.** No "annual yield" derived by multiplying the
last quarterly payment by four, no forward estimate from a historical average.
A company that cut its dividend last week would still be projected at the old
rate by any of those, and the number would look exactly as authoritative as a
real one. If a payment has not been announced, it is not here.

**Entitlement is decided on the EX-DATE**, so an upcoming payment counts the
quantity held on that date — which for a future ex-date is today's quantity,
stated as an assumption rather than smuggled in. A position sold before the
ex-date earns nothing, and the projection says so by carrying `assumes_holding`.

Per currency, never summed across them: a book paying USD and SEK dividends has
two income streams, and adding them without an FX rate the user supplied would
be inventing one.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

log = logging.getLogger(__name__)

__all__ = ["build_income_view"]


def _dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, ArithmeticError):
        return None


def build_income_view(
    *,
    dividend_txns: Sequence[Any],
    positions: Sequence[Any],
    announced: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    labels: Mapping[str, str] | None = None,
    today: str,
    horizon_days: int = 180,
) -> dict:
    """Received income and announced upcoming payments.

    ``announced`` maps instrument_id -> the provider's dividend rows, each with
    ``date`` (the EX-date) and ``amount`` PER SHARE. Absent instruments simply
    have no upcoming rows — never a projected one.
    """
    labels = dict(labels or {})

    # ── Received: a fact, from the ledger ────────────────────────────────
    received: dict[str, Decimal] = defaultdict(Decimal)
    by_instrument: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: defaultdict(Decimal)
    )
    for txn in dividend_txns:
        amount = _dec(getattr(txn, "gross_amount", ""))
        ccy = (getattr(txn, "currency", "") or "").upper()
        if amount is None or not ccy:
            continue
        received[ccy] += amount
        by_instrument[getattr(txn, "instrument_id", "")][ccy] += amount

    # ── Upcoming: only what a provider has ANNOUNCED ─────────────────────
    held: dict[str, Decimal] = defaultdict(Decimal)
    for pos in positions:
        qty = _dec(getattr(pos, "quantity", ""))
        if qty and qty > 0:
            held[getattr(pos, "instrument_id", "")] += qty

    upcoming: list[dict] = []
    for instrument_id, rows in (announced or {}).items():
        qty = held.get(instrument_id)
        if not qty:
            # Not held: no entitlement, so nothing to project. A watchlist name
            # with a declared dividend is not income.
            continue
        for row in rows:
            ex_date = str(row.get("date") or row.get("as_of") or "")[:10]
            per_share = _dec(row.get("amount"))
            if not ex_date or per_share is None or ex_date <= today:
                continue
            if _days_between(today, ex_date) > horizon_days:
                continue
            upcoming.append({
                "instrument_id": instrument_id,
                "instrument": labels.get(instrument_id, instrument_id),
                "ex_date": ex_date,
                "payment_date": str(row.get("payment_date") or "")[:10],
                "per_share": str(per_share),
                "quantity": str(qty),
                "amount": str(per_share * qty),
                "currency": (row.get("currency") or "").upper(),
                # The assumption, carried rather than hidden: entitlement is
                # decided on the ex-date, and selling before it earns nothing.
                "assumes_holding": (
                    f"Assumes you still hold {qty} on {ex_date} — entitlement is "
                    f"decided on the ex-date."
                ),
            })

    upcoming.sort(key=lambda r: r["ex_date"])

    # Per currency. Adding USD to SEK without a rate the user supplied would be
    # inventing one, and a single total is exactly the number someone would
    # quote onward.
    upcoming_by_ccy: dict[str, Decimal] = defaultdict(Decimal)
    for row in upcoming:
        amount = _dec(row["amount"])
        if amount is not None and row["currency"]:
            upcoming_by_ccy[row["currency"]] += amount

    return {
        "received": [
            {"currency": ccy, "amount": str(total)}
            for ccy, total in sorted(received.items())
        ],
        "received_by_instrument": [
            {
                "instrument_id": iid,
                "instrument": labels.get(iid, iid),
                "amounts": [
                    {"currency": c, "amount": str(v)} for c, v in sorted(per.items())
                ],
            }
            for iid, per in sorted(by_instrument.items())
        ],
        "upcoming": upcoming,
        "upcoming_totals": [
            {"currency": ccy, "amount": str(total)}
            for ccy, total in sorted(upcoming_by_ccy.items())
        ],
        "horizon_days": horizon_days,
        # Stated on the surface so nobody reads an empty list as "this book pays
        # nothing". With no provider answering `dividends`, there is nothing to
        # announce and that is a configuration fact, not a fact about the book.
        "note": (
            "Upcoming shows only dividends a provider has ANNOUNCED. Nothing "
            "here is extrapolated from past payments — a company that cut its "
            "dividend would otherwise still be projected at the old rate."
        ),
        "has_announced_source": bool(announced),
    }


def _days_between(a: str, b: str) -> int:
    from datetime import date  # noqa: PLC0415

    try:
        return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days
    except (ValueError, TypeError):
        return 10**6  # unparseable → beyond any horizon, so it is excluded
