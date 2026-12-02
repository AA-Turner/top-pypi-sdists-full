"""Realised gains for a tax year, in a shape you can hand to an accountant.

The numbers already exist — the lot engine writes a consumption row for every
disposal, with the lot it came from, the proceeds, the cost and the realised
P&L. What did not exist was any way to get them out. So this is deliberately a
READER, not a second calculation: it joins consumptions to their lots and
formats them. Recomputing realised gains here would create a second answer to
a question the ledger has already answered, and the two would diverge on the
first backdated correction — which is the whole reason lot replay is total.

Three refusals, and they are the difference between a report and a liability:

* **A disposal whose cost basis is unknown is NAMED, never zeroed.** A missing
  basis renders as an empty cell and the row is counted in `unknown_basis`.
  Emitting 0.00 would report the entire proceeds as gain — the single most
  expensive silent error this file could make, and it looks like a completed
  row.
* **Holding period is omitted when the lot's open date is unknown**, rather
  than assumed short. In most jurisdictions that field decides the rate.
* **The totals describe exactly the rows above them.** Rows whose basis is
  unknown are excluded from the gain total AND counted separately, so the
  total is never a sum over a set the reader cannot see (Rule 20).

This is not tax advice and the module says so in the export itself: it reports
what the ledger recorded, under the basis method the account is configured
for, and every jurisdiction has rules — wash sales, averaging, exemptions —
that no ledger can infer.
"""

from __future__ import annotations

import csv
import io
import logging
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["DisposalRow", "TaxYearReport", "build_tax_report", "to_csv"]


def _dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _days_held(open_date: str, close_date: str) -> int | None:
    try:
        return (
            date.fromisoformat(str(close_date)[:10])
            - date.fromisoformat(str(open_date)[:10])
        ).days
    except (TypeError, ValueError):
        return None


@dataclass
class DisposalRow:
    """One lot consumed by one disposal — the unit a tax return wants."""

    close_date: str
    instrument: str
    quantity: str
    proceeds: str
    cost: str | None
    gain: str | None
    currency: str
    open_date: str = ""
    days_held: int | None = None
    method: str = ""
    sell_txn_id: str = ""
    lot_id: str = ""
    basis_status: str = "known"

    @property
    def basis_known(self) -> bool:
        return self.cost is not None and self.basis_status != "unknown"


@dataclass
class TaxYearReport:
    """Disposals for a period, with totals that describe the rows shown."""

    year: str
    since: str
    until: str
    account_id: str = ""
    rows: list[DisposalRow] = field(default_factory=list)
    totals_by_currency: dict = field(default_factory=dict)
    unknown_basis: int = 0
    note: str = ""

    def as_dict(self) -> dict:
        return {
            "year": self.year,
            "since": self.since,
            "until": self.until,
            "account_id": self.account_id,
            "disposals": len(self.rows),
            # Counted, and EXCLUDED from the totals above — a gain total that
            # silently included rows with no cost would report the whole
            # proceeds as profit.
            "unknown_basis": self.unknown_basis,
            "totals_by_currency": {
                ccy: {k: str(v) for k, v in vals.items()}
                for ccy, vals in self.totals_by_currency.items()
            },
            "note": self.note,
            "rows": [
                {
                    "close_date": r.close_date,
                    "instrument": r.instrument,
                    "quantity": r.quantity,
                    "proceeds": r.proceeds,
                    "cost": r.cost,
                    "gain": r.gain,
                    "currency": r.currency,
                    "open_date": r.open_date,
                    "days_held": r.days_held,
                    "method": r.method,
                    "basis_status": r.basis_status,
                    "sell_txn_id": r.sell_txn_id,
                    "lot_id": r.lot_id,
                }
                for r in self.rows
            ],
        }


_NOTE = (
    "Reports what the ledger recorded, under each account's configured basis "
    "method. It is not tax advice: wash-sale rules, averaging regimes, "
    "exemptions and residency all sit outside what a ledger can infer. Rows "
    "with no cost basis are listed with an empty cost and EXCLUDED from the "
    "totals — they are not zero-cost disposals, they are disposals whose cost "
    "this book does not know."
)


async def build_tax_report(
    *,
    lots: Any,
    ledger: Any,
    year: str = "",
    since: str = "",
    until: str = "",
    account_id: str = "",
) -> TaxYearReport:
    """Join consumptions to their lots for a period. Reads only."""
    if year and not (since or until):
        since, until = f"{year}-01-01", f"{year}-12-31"
    report = TaxYearReport(
        year=year or f"{since}..{until}", since=since, until=until,
        account_id=account_id, note=_NOTE,
    )

    consumptions = await lots.list_consumptions(
        account_id=account_id, since=since, until=until,
    )
    if not consumptions:
        return report

    # The matched lots, INCLUDING closed ones — a fully-sold lot is exactly
    # what most of these rows describe.
    lot_index = await lots.get_lots([c.lot_id for c in consumptions])
    labels = await _instrument_labels(ledger)

    totals: dict[str, dict[str, Decimal]] = {}
    for c in consumptions:
        lot = lot_index.get(c.lot_id)
        cost = _dec(c.cost_local)
        proceeds = _dec(c.proceeds_local) or Decimal(0)
        gain = _dec(c.realized_pnl_local)
        basis_status = getattr(lot, "basis_status", "known") if lot else "unknown"
        if cost is None:
            basis_status = "unknown"

        open_date = getattr(lot, "open_date", "") if lot else ""
        row = DisposalRow(
            close_date=c.trade_date,
            instrument=labels.get(c.instrument_id, c.instrument_id),
            quantity=str(c.qty),
            proceeds=str(proceeds),
            cost=str(cost) if cost is not None else None,
            gain=str(gain) if gain is not None else None,
            currency=c.currency or c.base_currency or "",
            open_date=open_date,
            days_held=_days_held(open_date, c.trade_date) if open_date else None,
            method=c.method,
            sell_txn_id=c.sell_txn_id,
            lot_id=c.lot_id,
            basis_status=basis_status,
        )
        report.rows.append(row)

        if not row.basis_known or gain is None:
            report.unknown_basis += 1
            continue
        bucket = totals.setdefault(
            row.currency,
            {"proceeds": Decimal(0), "cost": Decimal(0), "gain": Decimal(0)},
        )
        bucket["proceeds"] += proceeds
        bucket["cost"] += cost or Decimal(0)
        bucket["gain"] += gain

    report.totals_by_currency = totals
    return report


# arch:deterministic — the export's SCHEMA, not a display preference: these
# are the keys a spreadsheet formula or an accountant's import tool binds
# to, so renaming one breaks every consumer downstream. Same category as a
# frontmatter field name or a JSON key. The user-facing labels are the UI's
# job and are translated there.
_CSV_HEADER = [  # arch:deterministic — export schema keys, not user text
    "close_date", "instrument", "quantity", "proceeds", "cost", "gain",
    "currency", "open_date", "days_held", "method", "basis_status",
    "sell_txn_id", "lot_id",
]


def to_csv(report: TaxYearReport) -> str:
    """CSV a spreadsheet or an accountant can open.

    An unknown cost is an EMPTY cell, never 0. A spreadsheet sums empty cells
    as nothing and shows 0 as a number, which is the difference between "this
    is missing" and "this cost nothing".
    """
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(_CSV_HEADER)
    for r in report.rows:
        writer.writerow([
            r.close_date, r.instrument, r.quantity, r.proceeds,
            r.cost if r.cost is not None else "",
            r.gain if r.gain is not None else "",
            r.currency, r.open_date,
            r.days_held if r.days_held is not None else "",
            r.method, r.basis_status, r.sell_txn_id, r.lot_id,
        ])
    # Totals are written as comment lines rather than as a data row: a totals
    # row inside the data is the classic way a spreadsheet ends up
    # double-counting when someone sorts or sums the column.
    writer.writerow([])
    for ccy, vals in sorted(report.totals_by_currency.items()):
        writer.writerow([
            f"# total {ccy}", "", "", str(vals["proceeds"]), str(vals["cost"]),
            str(vals["gain"]),
        ])
    if report.unknown_basis:
        writer.writerow([
            f"# {report.unknown_basis} disposal(s) have no known cost basis and "
            f"are EXCLUDED from the totals above",
        ])
    writer.writerow([f"# {report.note}"])
    return buf.getvalue()


async def _instrument_labels(ledger: Any) -> dict:
    """instrument_id -> the symbol a person recognises."""
    try:
        from agntspace.investor.summary import _instrument_labels as shared

        return await shared(ledger)
    except Exception:  # noqa: BLE001 — an id is a worse label, not a failure
        log.debug("tax export: instrument labels unavailable", exc_info=True)
        return {}
