"""Investor — portfolio management, valuation and analytics.

Sits beside the finance subsystem rather than inside it: a finance transaction is
one amount in one currency with line items, while an investor transaction is
quantity x price in an instrument currency, converted to an account base currency,
consuming tax lots. Forcing the second through the first would mean either fifteen
nullable columns on the busiest table in the product or a JSON blob holding the
quantity, and both are worse than a sibling store with a declared seam.

The two meet at nullable link columns and one reconciliation surface — Investor
never writes ``finance.db`` and finance never reads ``investor.db``.

See ``~/.claude/plans/could-you-plan-and-unified-flute.md`` for the full design.
"""

from __future__ import annotations

from agntspace.investor.types import (
    TXN_EFFECTS,
    Account,
    BasisStatus,
    Instrument,
    InstrumentAlias,
    InstrumentKind,
    InvestorTransaction,
    Position,
    RecordSource,
    TxnEffect,
    TxnType,
    new_id,
)

__all__ = [
    "TXN_EFFECTS",
    "Account",
    "BasisStatus",
    "Instrument",
    "InstrumentAlias",
    "InstrumentKind",
    "InvestorTransaction",
    "Position",
    "RecordSource",
    "TxnEffect",
    "TxnType",
    "new_id",
]
