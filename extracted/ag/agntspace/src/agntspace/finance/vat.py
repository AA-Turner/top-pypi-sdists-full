"""VAT / Swedish MOMS helpers — synthesis + aggregation.

Shared by BOTH the ingest build-draft path and the spend-summary aggregation
so a receipt's VAT is derived once, consistently, everywhere. Kept in its own
module (imports only ``types``) so ``ingest`` and ``summary`` can both use it
without a circular import.

Two jobs:

1. ``synthesize_single_rate_breakdown`` — the common Swedish case is a receipt
   that prints ONE ``Moms 25%`` line: a scalar ``tax`` amount + a net
   ``subtotal``, but no explicit per-rate table. The LLM fills ``tax`` but
   leaves ``tax_breakdown`` empty, so the structured MOMS record is missing.
   This derives the single bracket from the numbers already on the draft. The
   rate is COMPUTED (``tax / base × 100``), never looked up from a
   jurisdiction table — so there is no hardcoded-strategy (Rule 12) problem and
   it works for any country's single VAT rate, not just Sweden's 25/12/6.

2. ``aggregate_vat`` — the "how much MOMS did I pay this period?" answer that
   was completely missing. Sums input VAT by currency and by rate, plus the
   reverse-charge base (EU B2B invoices where the buyer self-accounts MOMS).

All amounts are canonical decimal strings (never floats). Never raises — a
malformed amount degrades to skip, never a crash.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import TYPE_CHECKING

from .types import TaxLine

if TYPE_CHECKING:
    from collections.abc import Iterable

    from .types import Transaction

# Snap a computed rate to the nearest whole percent only when it's within this
# many percentage-points. 2-decimal rounding of tax/base moves a true rate by
# well under 0.2pp, so this absorbs rounding noise ("24.98%" → "25") while a
# genuinely odd rate (e.g. 23.7%) is kept precise so the mismatch stays visible.
_RATE_SNAP_TOLERANCE = Decimal("0.2")


def _dec(value: str | None) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def normalize_rate(rate: str) -> str:
    """Clean a VAT rate string to a bare percent number.

    ``"25%"`` / ``"25,00"`` / ``"25.00"`` → ``"25"``; ``"12,5"`` → ``"12.5"``.
    Strips a trailing percent sign, converts a comma decimal to a dot, and
    drops trailing zeros so ``25`` never fragments into four buckets in the
    aggregation. Non-numeric input returns the stripped original so a genuinely
    odd label still survives instead of vanishing.
    """
    text = (rate or "").strip().rstrip("%").strip().replace(",", ".")
    d = _dec(text)
    if d is None:
        return text
    s = f"{d:f}"  # fixed-point, never exponent form
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def _computed_rate(tax: Decimal, base: Decimal) -> str:
    """percent = tax/base×100, snapped to a whole number within tolerance."""
    implied = (tax / base) * Decimal("100")
    nearest = implied.to_integral_value(rounding=ROUND_HALF_UP)
    if abs(implied - nearest) <= _RATE_SNAP_TOLERANCE:
        return str(int(nearest))
    return str(implied.quantize(Decimal("0.1")))


def synthesize_single_rate_breakdown(
    *, tax: str, subtotal: str, total: str,
) -> TaxLine | None:
    """Derive a single VAT bracket from a scalar tax + a base amount.

    Returns ``TaxLine(rate, amount=tax, taxable_base=base)`` when ``tax`` is
    positive and a positive base exists — ``subtotal`` if printed, else
    ``total − tax``. Returns ``None`` when there's no VAT (zero/absent tax) or
    no usable base, so the caller leaves ``tax_breakdown`` empty.

    Caller is responsible for skipping reverse-charge invoices (0% by design).
    """
    tax_d = _dec(tax)
    if tax_d is None or tax_d <= 0:
        return None
    base_d = _dec(subtotal)
    if base_d is None or base_d <= 0:
        total_d = _dec(total)
        base_d = total_d - tax_d if (total_d is not None and total_d > tax_d) else None
    if base_d is None or base_d <= 0:
        return None
    return TaxLine(
        rate=_computed_rate(tax_d, base_d),
        amount=f"{tax_d:.2f}",
        taxable_base=f"{base_d:.2f}",
    )


def aggregate_vat(txns: Iterable[Transaction]) -> dict:
    """Aggregate input VAT across transactions.

    Returns::

        {
          "by_currency": [{"currency", "tax_total", "reverse_charge_base"}],
          "by_rate":     [{"currency", "rate", "amount"}],   # per rate bracket
          "has_reverse_charge": bool,
        }

    ``tax_total`` is the VAT the user PAID (input MOMS) in that currency.
    ``reverse_charge_base`` is the net of EU B2B reverse-charge invoices — the
    amount the buyer must self-account MOMS on (shown, not silently zeroed).
    ``by_rate`` uses each transaction's ``tax_breakdown`` when present, else the
    synthesized single rate, so old rows without a stored breakdown still bucket
    correctly. Never raises.
    """
    tax_by_cur: dict[str, Decimal] = {}
    rc_base_by_cur: dict[str, Decimal] = {}
    by_rate: dict[tuple[str, str], Decimal] = {}
    has_rc = False

    for txn in txns:
        cur = (getattr(txn, "currency", "") or "").upper() or "—"
        reverse_charge = bool(getattr(txn, "reverse_charge", False))
        tax_d = _dec(getattr(txn, "tax", "")) or Decimal("0")

        if reverse_charge:
            has_rc = True
            base = _dec(getattr(txn, "total", "")) or Decimal("0")
            rc_base_by_cur[cur] = rc_base_by_cur.get(cur, Decimal("0")) + base
            continue

        if tax_d > 0:
            tax_by_cur[cur] = tax_by_cur.get(cur, Decimal("0")) + tax_d

        breakdown = tuple(getattr(txn, "tax_breakdown", ()) or ())
        if not breakdown and tax_d > 0:
            synth = synthesize_single_rate_breakdown(
                tax=getattr(txn, "tax", "") or "",
                subtotal=getattr(txn, "subtotal", "") or "",
                total=getattr(txn, "total", "") or "",
            )
            breakdown = (synth,) if synth is not None else ()
        for tl in breakdown:
            amt = _dec(getattr(tl, "amount", "")) or Decimal("0")
            if amt == 0:
                continue
            # Normalize so "25" / "25.00" / "25,00" / "25%" fold into one bucket
            # — even for breakdowns stored before ingest normalized the rate.
            rate = normalize_rate(getattr(tl, "rate", "") or "") or "?"
            by_rate[(cur, rate)] = by_rate.get((cur, rate), Decimal("0")) + amt

    return {
        "by_currency": [
            {
                "currency": cur,
                "tax_total": f"{tax_by_cur.get(cur, Decimal('0')):.2f}",
                "reverse_charge_base": f"{rc_base_by_cur.get(cur, Decimal('0')):.2f}",
            }
            for cur in sorted(set(tax_by_cur) | set(rc_base_by_cur))
        ],
        # Sorted by currency, then rate descending (25 before 12 before 6).
        "by_rate": [
            {"currency": cur, "rate": rate, "amount": f"{amt:.2f}"}
            for (cur, rate), amt in sorted(
                by_rate.items(),
                key=lambda kv: (kv[0][0], -(_dec(kv[0][1]) or Decimal("-1"))),
            )
        ],
        "has_reverse_charge": has_rc,
    }


def _is_zero(value: str) -> bool:
    d = _dec(value)
    return d is None or d == 0


def compute_backfill_patch(existing, candidate, *, currency_precision: float = 0.02) -> dict:
    """NON-DESTRUCTIVE fill-empty VAT patch for a backfill re-extraction.

    ``existing`` (a stored Transaction) and ``candidate`` (a freshly re-read
    TransactionDraft) are duck-typed on vendor_tax_id / buyer_tax_id /
    subtotal / reverse_charge / tax / tax_breakdown. Returns a dict of
    Transaction-field -> new value containing ONLY fields whose stored value
    is currently EMPTY — a present (user-verified) value is never overwritten.
    A breakdown is filled against an already-recorded tax only when it sums to
    that tax within ``currency_precision`` (so we never attach a breakdown that
    contradicts the verified VAT amount). Pure + never raises on bad amounts.
    """
    from decimal import InvalidOperation

    def s(o, name: str) -> str:
        return (getattr(o, name, None) or "").strip()

    patch: dict = {}
    if not s(existing, "vendor_tax_id") and s(candidate, "vendor_tax_id"):
        patch["vendor_tax_id"] = candidate.vendor_tax_id
    if not s(existing, "buyer_tax_id") and s(candidate, "buyer_tax_id"):
        patch["buyer_tax_id"] = candidate.buyer_tax_id
    if not s(existing, "subtotal") and s(candidate, "subtotal"):
        patch["subtotal"] = candidate.subtotal
    if getattr(candidate, "reverse_charge", False) and not getattr(existing, "reverse_charge", False):
        patch["reverse_charge"] = True

    cand_rc = bool(getattr(candidate, "reverse_charge", False)) or patch.get("reverse_charge", False)
    ex_tax = getattr(existing, "tax", None)
    ca_tax = getattr(candidate, "tax", None)
    ex_brk = tuple(getattr(existing, "tax_breakdown", ()) or ())
    ca_brk = tuple(getattr(candidate, "tax_breakdown", ()) or ())

    if _is_zero(ex_tax) and not _is_zero(ca_tax) and not cand_rc:
        # Row had NO VAT recorded — fill the amount + its breakdown.
        patch["tax"] = candidate.tax
        if ca_brk and not ex_brk:
            patch["tax_breakdown"] = candidate.tax_breakdown
    elif not _is_zero(ex_tax) and not ex_brk and ca_brk:
        # VAT amount already recorded but no structured breakdown — fill it
        # ONLY when the candidate breakdown sums to the existing tax.
        try:
            bsum = sum((_dec(tl.amount) or Decimal("0")) for tl in ca_brk)
            if abs(bsum - (_dec(ex_tax) or Decimal("0"))) <= Decimal(str(currency_precision)):
                patch["tax_breakdown"] = candidate.tax_breakdown
        except (InvalidOperation, TypeError):
            pass
    return patch


__all__ = [
    "aggregate_vat",
    "compute_backfill_patch",
    "normalize_rate",
    "synthesize_single_rate_breakdown",
]
