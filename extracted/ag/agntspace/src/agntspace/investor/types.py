"""Investor value types — pure, no I/O, no clock, no DB.

Mirrors ``finance/types.py`` in discipline (canonical decimal strings, ISO 4217
currencies, ISO dates, closed enums where the vocabulary is semantic) and departs
from it in three ways that the domain forces:

* **Quantities are not money.** A share count is dimensionless, carries the
  instrument's precision (0 for most equities, 8 for crypto) and is never tagged
  with a currency. Formatting it with a currency's 2 dp silently destroys
  fractional shares — see ``infra/money.py``.

* **``InvestorTransaction``, not ``Transaction``.** ``finance.types.Transaction``
  already exists and is also money-shaped, so the unqualified name at an import
  site would be genuinely ambiguous in a module where getting the wrong one is a
  correctness bug rather than a type error. The verbosity is deliberate.

* **``account_type`` and ``tax_regime_id`` are free strings, not enums.** Their
  vocabulary lives in the tax-regime skill YAML (Rule 12): a Swedish ISK, a US
  Roth IRA and a UK ISA are the same *structure* with different rules, and a
  person in another jurisdiction must be able to add theirs without a code
  change. ``TxnType`` and ``InstrumentKind`` ARE enums, because their members
  carry hardcoded semantics — see ``TXN_EFFECTS``.

The load-bearing object here is ``TXN_EFFECTS``. Every transaction type declares,
in exactly one place, what it does to quantity, to lots, to cash and to realised
P&L. The ledger validates against it, the lot engine dispatches on it and the
valuation run reads it. A second copy of "what does a `split` do" is how the three
drift, so there is one.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Final

__all__ = [
    "TXN_EFFECTS",
    "Account",
    "BasisStatus",
    "Instrument",
    "InstrumentAlias",
    "InstrumentKind",
    "InvestorTransaction",
    "RecordSource",
    "TxnEffect",
    "TxnType",
    "new_id",
]


def new_id(prefix: str = "") -> str:
    """Short, URL-safe identifier. Mirrors ``finance.ledger._new_txn_id``."""
    core = uuid.uuid4().hex[:12]
    return f"{prefix}{core}" if prefix else core


class TxnType(str, Enum):
    """What happened. A CLOSED vocabulary — each member has defined effects.

    Adding a member is a schema change: ``TXN_EFFECTS`` must gain an entry, the
    lot engine must handle it, and existing rows must remain interpretable.
    Deliberately absent for now (see the plan's "defer, leave schema room"):
    spinoff, merger, return_of_capital, rights_issue, options and shorts. Each
    needs its own basis-allocation policy and none can be faked — an
    ``adjustment`` row with a prose note is a better answer than a half-right
    ``spinoff`` that allocates basis wrongly and silently.
    """

    BUY = "buy"
    SELL = "sell"
    DIVIDEND = "dividend"
    INTEREST = "interest"
    FEE = "fee"
    TAX_WITHHELD = "tax_withheld"
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER_IN = "transfer_in"
    TRANSFER_OUT = "transfer_out"
    SPLIT = "split"
    FX_CONVERSION = "fx_conversion"
    ADJUSTMENT = "adjustment"


class InstrumentKind(str, Enum):
    """What sort of thing it is. Drives precision defaults and look-through."""

    EQUITY = "equity"
    ETF = "etf"
    FUND = "fund"
    BOND = "bond"
    CASH = "cash"
    CRYPTO = "crypto"
    OPTION = "option"
    FUTURE = "future"
    OTHER = "other"


class BasisStatus(str, Enum):
    """How much we actually know about a lot's cost.

    ``UNKNOWN`` is the one that matters and it is NOT an error state — it is the
    honest answer for a ``transfer_in`` whose originating broker did not supply a
    cost basis, which is the common case when moving accounts. A lot carrying it
    produces ``realized_pnl = None`` on any sale that touches it, reported as a
    gap. Defaulting such a lot to zero cost manufactures a 100% gain; defaulting
    it to market value manufactures a 0% gain, and that one is worse because it
    looks entirely plausible.
    """

    KNOWN = "known"
    UNKNOWN = "unknown"
    ESTIMATED = "estimated"


class RecordSource(str, Enum):
    """Who put this row here. Feeds provenance and the reconciliation surface."""

    MANUAL = "manual"
    IMPORT = "import"
    AGENT = "agent"
    CORPORATE_ACTION = "corporate_action"


@dataclass(frozen=True, slots=True)
class TxnEffect:
    """What one transaction type does. See ``TXN_EFFECTS``.

    ``qty_sign`` — sign applied to the recorded quantity: ``+1`` increases the
    position, ``-1`` decreases it, ``0`` means the row does not move quantity at
    all (a dividend does not change how many shares you own), and ``None`` means
    the CALLER's sign is authoritative. ``None`` exists solely for ``adjustment``,
    which is an explicit correction and must be able to go either way; forcing a
    sign there would silently invert a user's deliberate negative.

    ``is_external_flow`` — whether money crossed the portfolio boundary. This is
    the single flag every return calculation keys off: TWR chains sub-periods at
    external flows, MWR treats them as cashflows, Modified Dietz weights them.
    Get it wrong on one type and every performance number in the product is
    wrong, which is why it is declared here once rather than inferred at three
    call sites.

    ``affects_cash`` — sign of the effect on the account's cash balance.
    """

    qty_sign: int | None
    opens_lots: bool
    consumes_lots: bool
    is_external_flow: bool
    affects_cash: int
    realises_pnl: bool
    requires_instrument: bool
    description: str


# The taxonomy, in one place. Readers: the ledger (validation + is_external_flow),
# the lot engine (dispatch), the valuation run (cash + quantity roll-up).
TXN_EFFECTS: Final[dict[TxnType, TxnEffect]] = {  # arch:deterministic — double-entry accounting semantics, not user-configurable strategy
    TxnType.BUY: TxnEffect(
        qty_sign=+1, opens_lots=True, consumes_lots=False, is_external_flow=False,
        affects_cash=-1, realises_pnl=False, requires_instrument=True,
        description="Acquire units; opens a lot at price x qty + capitalised fees.",
    ),
    TxnType.SELL: TxnEffect(
        qty_sign=-1, opens_lots=False, consumes_lots=True, is_external_flow=False,
        affects_cash=+1, realises_pnl=True, requires_instrument=True,
        description="Dispose of units; consumes lots by the account's basis method.",
    ),
    TxnType.DIVIDEND: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=+1, realises_pnl=False, requires_instrument=True,
        description="Income from a holding. Does not change quantity.",
    ),
    TxnType.INTEREST: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=+1, realises_pnl=False, requires_instrument=False,
        description="Income on cash or a bond. Does not change quantity.",
    ),
    TxnType.FEE: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=-1, realises_pnl=False, requires_instrument=False,
        description="Account or trade fee not capitalised into a lot.",
    ),
    TxnType.TAX_WITHHELD: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=-1, realises_pnl=False, requires_instrument=False,
        description="Withholding deducted at source; offsets income, jurisdiction-tagged.",
    ),
    TxnType.DEPOSIT: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=True,
        affects_cash=+1, realises_pnl=False, requires_instrument=False,
        description="Cash in from outside the portfolio. EXTERNAL FLOW.",
    ),
    TxnType.WITHDRAWAL: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=True,
        affects_cash=-1, realises_pnl=False, requires_instrument=False,
        description="Cash out of the portfolio. EXTERNAL FLOW.",
    ),
    TxnType.TRANSFER_IN: TxnEffect(
        qty_sign=+1, opens_lots=True, consumes_lots=False, is_external_flow=True,
        affects_cash=0, realises_pnl=False, requires_instrument=True,
        description=(
            "Units in from another institution, carrying basis. EXTERNAL FLOW. "
            "When basis is unsupplied the lot is opened with cost NULL and "
            "basis_status=unknown — never zero, never market value."
        ),
    ),
    TxnType.TRANSFER_OUT: TxnEffect(
        qty_sign=-1, opens_lots=False, consumes_lots=True, is_external_flow=True,
        affects_cash=0, realises_pnl=False, requires_instrument=True,
        description="Units out to another institution; closes lots WITHOUT realising.",
    ),
    TxnType.SPLIT: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=0, realises_pnl=False, requires_instrument=True,
        description=(
            "Rescales every open lot's quantity and unit cost. Total cost and "
            "open dates are preserved — holding period must survive a split."
        ),
    ),
    TxnType.FX_CONVERSION: TxnEffect(
        qty_sign=0, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=0, realises_pnl=True, requires_instrument=False,
        description="Cash moved between currencies; realises FX on the cash leg.",
    ),
    TxnType.ADJUSTMENT: TxnEffect(
        qty_sign=None, opens_lots=False, consumes_lots=False, is_external_flow=False,
        affects_cash=0, realises_pnl=False, requires_instrument=False,
        description=(
            "Explicit user correction. The honest escape hatch for a corporate "
            "action this version cannot model — carries a prose note and is "
            "surfaced for review rather than silently absorbed."
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class Account:
    """A container with a tax regime and a base currency.

    ``tax_regime_id`` keys into the tax-regime YAML rather than an enum, so
    Sweden ships as one profile among several (``sweden-isk`` / ``sweden-af`` /
    ``sweden-kf`` alongside ``generic-taxable``) with zero jurisdiction constants
    in Python.

    ``basis_method`` empty means "inherit from the regime". An explicit value
    overrides it, because a user may hold an account whose broker reports on a
    different convention than the jurisdiction default.
    """

    account_id: str
    slug: str = ""
    display_name: str = ""
    institution: str = ""
    account_type: str = ""
    tax_regime_id: str = ""
    base_currency: str = ""
    basis_method: str = ""
    opened_date: str = ""
    closed_date: str = ""
    external_ref: str = ""
    status: str = "active"
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


@dataclass(frozen=True, slots=True)
class Instrument:
    """The security master row.

    ``quantity_precision`` / ``price_precision`` are per-instrument and not
    per-currency: a share count has nothing to do with the currency it trades in,
    and using the currency's 2 dp is what turns 0.4271 shares into 0.43.

    ``is_benchmark`` makes an index behave identically to a holding in the maths
    layer — OMXS30 and SPY are just instruments with a price series, which is why
    there is no separate Benchmark table.
    """

    instrument_id: str
    symbol: str = ""
    isin: str = ""
    figi: str = ""
    name: str = ""
    kind: InstrumentKind = InstrumentKind.OTHER
    currency: str = ""
    quantity_precision: int = 4
    price_precision: int = 4
    country: str = ""
    exchange_mic: str = ""
    issuer_slug: str = ""
    is_benchmark: bool = False
    status: str = "active"
    first_seen: str = ""
    last_seen: str = ""
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


@dataclass(frozen=True, slots=True)
class InstrumentAlias:
    """One source-specific name for an instrument.

    A single security is ``AAPL`` to one broker, ``AAPL.US`` to a data provider,
    ``US0378331005`` on a statement and an opaque internal id in an export. A
    sibling table rather than columns because the list is open-ended and grows
    every time a new source is connected.
    """

    instrument_id: str
    alias: str
    source: str = ""
    confidence: str = ""
    created_at: str = ""


@dataclass(frozen=True, slots=True)
class InvestorTransaction:
    """One event in the append-only ledger.

    ``quantity`` is SIGNED and stored that way, so a position is a genuine
    ``SUM(quantity)`` — the Rule-20 real aggregate that makes storing a positions
    table unnecessary (and storing one would create a second truth that drifts on
    the first backdated correction).

    ``sequence_no`` disambiguates same-day ordering. Buy-then-sell and
    sell-then-buy on one date consume different lots under FIFO, so replay must
    be deterministic and a date alone is not enough.

    ``is_external_flow`` is derived from ``TXN_EFFECTS`` at write time and then
    stored, because every return calculation filters on it and re-deriving it in
    three engines is how the three come to disagree.

    ``finance_txn_id`` is the seam to the finance ledger. Nullable, and set ONLY
    by explicit reconciliation — never inferred — so the two subsystems stay two
    honest views of overlapping reality rather than one silently netting the
    other.
    """

    txn_id: str
    account_id: str
    txn_type: TxnType
    trade_date: str
    instrument_id: str = ""
    settle_date: str = ""
    sequence_no: int = 0
    quantity: str = "0"
    unit_price: str = ""
    gross_amount: str = ""
    fees: str = "0"
    tax_withheld: str = "0"
    currency: str = ""
    fx_rate: str = ""
    fx_date: str = ""
    fx_source: str = ""
    is_external_flow: bool = False
    basis_status: BasisStatus = BasisStatus.KNOWN
    split_ratio: str = ""
    corporate_action_id: str = ""
    finance_txn_id: str = ""
    jurisdiction: str = ""
    source: RecordSource = RecordSource.MANUAL
    external_ref: str = ""
    note: str = ""
    created_at: str = ""
    updated_at: str = ""

    @property
    def effect(self) -> TxnEffect:
        """The declared effects of this row's type."""
        return TXN_EFFECTS[self.txn_type]


@dataclass(frozen=True, slots=True)
class Position:
    """A derived view, never a stored row.

    Exists as a type so callers have something to hold; the ledger computes it
    with ``SUM(quantity) GROUP BY (account, instrument)``. Deliberately NOT
    persisted: a stored position is a second truth, and it drifts silently the
    first time a backdated transaction is inserted or corrected.
    """

    account_id: str
    instrument_id: str
    quantity: str
    txn_count: int = 0
    first_trade_date: str = ""
    last_trade_date: str = ""
    currency: str = ""
    extra: dict = field(default_factory=dict)
