"""Lot replay — rebuild an account's tax lots from its transaction history.

The orchestration layer between three pieces that each do one thing: the ledger
holds the events, ``lots.py`` does the arithmetic (pure), and ``lot_store.py``
persists the result. This module is the only place that knows the ORDER things
happen in.

**Replay is always total, never incremental.** Inserting or correcting a
backdated transaction changes every subsequent lot match after it — a buy dropped
into the middle of a FIFO history re-parents every later sale. There is no correct
incremental repair, so the honest design is to replay the whole account and accept
that it costs milliseconds at personal scale.

Two things this engine deliberately does NOT do:

* **It does not fabricate to keep going.** An oversell (selling more than the
  history shows you held) is recorded as a discrepancy and the disposal proceeds
  with the lots that genuinely exist. It never invents a zero-basis lot to cover
  the gap, because that reports the missing quantity's entire proceeds as profit.
* **It does not resolve FX.** Rates are read off the transaction rows as recorded.
  Wiring the ``FxStore`` in here would make replay depend on rate availability and
  make a re-run produce different numbers as rates arrive — the audit trail must
  be reproducible from the ledger alone.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from agntspace.infra.money import add, fmt, fmt_qty, mul, parse, precision_for
from agntspace.investor.lot_store import LotStore, StoredConsumption, StoredLot
from agntspace.investor.lots import (
    BasisMethod,
    LotRow,
    apply_split,
    realise,
    select_lots,
)
from agntspace.investor.types import TXN_EFFECTS, TxnType, new_id

if TYPE_CHECKING:
    from agntspace.investor.ledger import InvestorLedger
    from agntspace.investor.types import InvestorTransaction

log = logging.getLogger(__name__)

_DEFAULT_QTY_PRECISION = 8


@dataclass
class ReplayResult:
    """What a rebuild did, and everything it could not do cleanly.

    The discrepancy lists are the point. A replay that "succeeded" while quietly
    dropping three oversells and two unknown-basis lots is worse than one that
    reports them, because the resulting P&L looks complete.
    """

    account_id: str
    txns_replayed: int = 0
    lots_opened: int = 0
    lots_closed: int = 0
    consumptions: int = 0
    oversells: list[dict] = field(default_factory=list)
    unknown_basis_lots: int = 0
    pnl_gaps: list[str] = field(default_factory=list)
    split_residuals: list[dict] = field(default_factory=list)
    unsupported: list[dict] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return not (
            self.oversells
            or self.pnl_gaps
            or self.split_residuals
            or self.unsupported
        )


class LotReplayEngine:
    """Rebuilds derived lot state for one account from its ledger history."""

    def __init__(
        self,
        ledger: InvestorLedger,
        store: LotStore,
        *,
        default_method: BasisMethod | str = BasisMethod.FIFO,
    ) -> None:
        self._ledger = ledger
        self._store = store
        # The real default comes from the account's tax regime YAML (Rule 12) —
        # genomsnittsmetoden for a Swedish AF, FIFO for a US account. Until that
        # substrate lands the caller passes it, and the account's own
        # basis_method still overrides.
        self._default_method = BasisMethod(default_method)

    async def rebuild_account(self, account_id: str) -> ReplayResult:
        await self._store.initialize()
        result = ReplayResult(account_id=account_id)

        account = await self._ledger.get_account(account_id)
        base_ccy = account.base_currency if account else ""
        method = BasisMethod(
            (account.basis_method if account and account.basis_method else "")
            or self._default_method
        )

        txns = await self._ledger.iter_for_replay(account_id)
        result.txns_replayed = len(txns)

        # instrument_id -> open lots, in replay order.
        open_lots: dict[str, list[LotRow]] = {}
        lot_meta: dict[str, dict] = {}
        consumptions: list[StoredConsumption] = []

        for txn in txns:
            effect = TXN_EFFECTS[txn.txn_type]
            instrument = (
                await self._ledger.get_instrument(txn.instrument_id)
                if txn.instrument_id
                else None
            )
            qty_precision = (
                instrument.quantity_precision if instrument else _DEFAULT_QTY_PRECISION
            )
            money_precision = precision_for(txn.currency or base_ccy)

            if effect.opens_lots:
                self._open_lot(
                    txn, open_lots, lot_meta, result,
                    qty_precision=qty_precision,
                    money_precision=money_precision,
                )
            elif effect.consumes_lots:
                self._consume(
                    txn, open_lots, lot_meta, consumptions, result,
                    method=method, base_ccy=base_ccy,
                    qty_precision=qty_precision, money_precision=money_precision,
                )
            elif txn.txn_type is TxnType.SPLIT:
                self._split(txn, open_lots, result, qty_precision=qty_precision)

        stored_lots: list[StoredLot] = []
        for instrument_id, lots in open_lots.items():
            for lot in lots:
                meta = lot_meta.get(lot.lot_id, {})
                remaining = parse(lot.qty_remaining)
                stored_lots.append(
                    StoredLot(
                        lot_id=lot.lot_id,
                        account_id=account_id,
                        instrument_id=instrument_id,
                        open_txn_id=meta.get("open_txn_id", ""),
                        open_date=lot.open_date,
                        sequence_no=lot.sequence_no,
                        qty_opened=meta.get("qty_opened", lot.qty_remaining),
                        qty_remaining=lot.qty_remaining,
                        cost_total=lot.cost_total,
                        cost_ccy=lot.cost_ccy,
                        fx_rate_at_open=lot.fx_rate_at_open,
                        basis_status=lot.basis_status,
                        status="open" if remaining > 0 else "closed",
                    )
                )
                if remaining <= 0:
                    result.lots_closed += 1
                elif lot.cost_total is None:
                    result.unknown_basis_lots += 1

        result.consumptions = len(consumptions)
        await self._store.replace_for_account(account_id, stored_lots, consumptions)
        return result

    # ── per-type handlers ────────────────────────────────────────────────

    def _open_lot(
        self,
        txn: InvestorTransaction,
        open_lots: dict[str, list[LotRow]],
        lot_meta: dict[str, dict],
        result: ReplayResult,
        *,
        qty_precision: int,
        money_precision: int,
    ) -> None:
        """A buy or a carried-in transfer opens a lot.

        Cost is ``gross_amount`` when the row carries one, else quantity x unit
        price, plus fees capitalised into the basis (the common convention; the
        alternative is a policy the tax-regime YAML will own).

        A ``transfer_in`` with no cost information opens the lot with
        ``cost_total = None`` — NOT zero, NOT market value. See lots.py invariant 2.
        """
        qty = abs(parse(txn.quantity or "0"))
        cost: str | None
        if txn.basis_status.value == "unknown" or (
            not txn.gross_amount and not txn.unit_price
        ):
            cost = None
        else:
            gross = (
                txn.gross_amount
                if txn.gross_amount
                else mul(
                    fmt(qty, precision=12), txn.unit_price, precision=money_precision
                )
            )
            cost = add(gross, txn.fees or "0", precision=money_precision)

        lot_id = new_id("lot_")
        lot = LotRow(
            lot_id=lot_id,
            qty_remaining=fmt_qty(qty, precision=qty_precision),
            cost_total=cost,
            cost_ccy=txn.currency,
            open_date=txn.trade_date,
            sequence_no=txn.sequence_no,
            fx_rate_at_open=txn.fx_rate or None,
            basis_status="unknown" if cost is None else "known",
        )
        open_lots.setdefault(txn.instrument_id, []).append(lot)
        lot_meta[lot_id] = {
            "open_txn_id": txn.txn_id,
            "qty_opened": lot.qty_remaining,
        }
        result.lots_opened += 1

    def _consume(
        self,
        txn: InvestorTransaction,
        open_lots: dict[str, list[LotRow]],
        lot_meta: dict[str, dict],
        consumptions: list[StoredConsumption],
        result: ReplayResult,
        *,
        method: BasisMethod,
        base_ccy: str,
        qty_precision: int,
        money_precision: int,
    ) -> None:
        """A sell realises P&L; a transfer_out closes lots without realising."""
        lots = open_lots.get(txn.instrument_id, [])
        qty = abs(parse(txn.quantity or "0"))

        selection = select_lots(
            lots,
            qty_to_close=fmt(qty, precision=qty_precision),
            method=method,
            qty_precision=qty_precision,
            money_precision=money_precision,
        )

        if selection.is_oversell:
            # Recorded, never covered by an invented lot.
            result.oversells.append(
                {
                    "txn_id": txn.txn_id,
                    "instrument_id": txn.instrument_id,
                    "trade_date": txn.trade_date,
                    "unmatched_qty": selection.unmatched_qty,
                }
            )

        realises = txn.txn_type is TxnType.SELL
        if realises:
            gross = txn.gross_amount or mul(
                fmt(qty, precision=12), txn.unit_price or "0", precision=money_precision
            )
            realisation = realise(
                selection.slices,
                proceeds_gross=gross,
                proceeds_ccy=txn.currency,
                fees=txn.fees or "0",
                fx_at_close=txn.fx_rate or None,
                base_ccy=base_ccy,
                money_precision=money_precision,
            )
            result.pnl_gaps.extend(f"{txn.txn_id}: {g}" for g in realisation.gaps)
            for seq, (sl, real) in enumerate(
                zip(selection.slices, realisation.slices, strict=True)
            ):
                consumptions.append(
                    StoredConsumption(
                        consumption_id=new_id("con_"),
                        sell_txn_id=txn.txn_id,
                        lot_id=sl.lot_id,
                        account_id=txn.account_id,
                        instrument_id=txn.instrument_id,
                        trade_date=txn.trade_date,
                        seq=seq,
                        qty=sl.qty,
                        cost_local=sl.cost_total,
                        proceeds_local=real.proceeds_local,
                        realized_pnl_local=real.pnl_local,
                        realized_pnl_base=real.pnl_base,
                        realized_fx_component=real.fx_component,
                        fx_at_open=sl.fx_at_open,
                        fx_at_close=txn.fx_rate or None,
                        currency=txn.currency,
                        base_currency=base_ccy,
                        method=method.value,
                        gap_reason=real.gap_reason,
                    )
                )
        else:
            # transfer_out: the units leave, no gain is realised, and the basis
            # goes with them to the receiving institution.
            for seq, sl in enumerate(selection.slices):
                consumptions.append(
                    StoredConsumption(
                        consumption_id=new_id("con_"),
                        sell_txn_id=txn.txn_id,
                        lot_id=sl.lot_id,
                        account_id=txn.account_id,
                        instrument_id=txn.instrument_id,
                        trade_date=txn.trade_date,
                        seq=seq,
                        qty=sl.qty,
                        cost_local=sl.cost_total,
                        proceeds_local="0",
                        realized_pnl_local=None,
                        realized_pnl_base=None,
                        method=method.value,
                        gap_reason="transfer_out_no_realisation",
                        currency=txn.currency,
                        base_currency=base_ccy,
                    )
                )

        self._apply_slices(txn.instrument_id, open_lots, selection, qty_precision)

    @staticmethod
    def _apply_slices(
        instrument_id: str,
        open_lots: dict[str, list[LotRow]],
        selection,  # SelectionResult
        qty_precision: int,
    ) -> None:
        """Write the consumption back onto the in-flight lots."""
        by_id = {sl.lot_id: sl for sl in selection.slices}
        updated: list[LotRow] = []
        for lot in open_lots.get(instrument_id, []):
            sl = by_id.get(lot.lot_id)
            if sl is None:
                updated.append(lot)
                continue
            new_qty = parse(lot.qty_remaining) - parse(sl.qty)
            updated.append(
                replace(
                    lot,
                    qty_remaining=fmt(max(new_qty, parse("0")), precision=qty_precision),
                    cost_total=(
                        sl.lot_cost_remaining
                        if sl.lot_cost_remaining is not None
                        else lot.cost_total
                    ),
                )
            )
        open_lots[instrument_id] = updated

    @staticmethod
    def _split(
        txn: InvestorTransaction,
        open_lots: dict[str, list[LotRow]],
        result: ReplayResult,
        *,
        qty_precision: int,
    ) -> None:
        """Rescale every open lot. Total cost and open dates are preserved."""
        lots = open_lots.get(txn.instrument_id, [])
        if not lots:
            return
        ratio = txn.split_ratio or "1"
        split = apply_split(lots, ratio=ratio, qty_precision=qty_precision)
        open_lots[txn.instrument_id] = list(split.lots)
        if parse(split.residual_qty) != 0:
            # Brokers settle this as cash-in-lieu; dropping it silently is a real
            # position error.
            result.split_residuals.append(
                {
                    "txn_id": txn.txn_id,
                    "instrument_id": txn.instrument_id,
                    "residual_qty": split.residual_qty,
                    "ratio": ratio,
                }
            )
