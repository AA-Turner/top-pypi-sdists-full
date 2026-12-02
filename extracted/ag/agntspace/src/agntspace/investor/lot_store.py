"""Persistence for tax lots and their consumption trail.

Owns two tables in ``investor.db``, in the same way ``infra/fx.py`` owns
``investor_fx_rates``: the ledger owns the event tables, this owns the derived
lot state, and the replay engine (``investor/replay.py``) is what connects them.

**Lots are DERIVED, and this store treats them that way.** Every write goes
through ``replace_for_account``, which clears and re-inserts atomically. There is
no incremental lot update, because there is no correct incremental fix for a
backdated transaction: inserting a buy into the middle of a history changes every
subsequent FIFO match after it. Personal-scale portfolios are thousands of rows,
so a full replay is milliseconds and correctness is free.

``cost_total`` is genuinely NULLABLE — that is the unknown-basis case carried
through to storage. A NOT NULL column with a zero default would silently convert
"we don't know what this cost" into "this cost nothing", which reports the entire
proceeds of a later sale as gain.

``investor_lot_consumptions`` is the audit trail that makes a realised gain
defensible: exactly which lots, at which basis, at which FX rate. Without it a
realised-gain figure is a number with no provenance, which is precisely what K4
(and any other tax reporting) cannot accept.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from agntspace.investor.lots import LotRow

if TYPE_CHECKING:
    from collections.abc import Sequence

    import aiosqlite

log = logging.getLogger(__name__)


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class StoredLot:
    """A lot as persisted. ``LotRow`` is the shape the pure engine consumes."""

    lot_id: str
    account_id: str
    instrument_id: str
    open_txn_id: str = ""
    open_date: str = ""
    sequence_no: int = 0
    qty_opened: str = "0"
    qty_remaining: str = "0"
    cost_total: str | None = None
    cost_ccy: str = ""
    fx_rate_at_open: str | None = None
    basis_status: str = "known"
    status: str = "open"

    def to_lot_row(self) -> LotRow:
        return LotRow(
            lot_id=self.lot_id,
            qty_remaining=self.qty_remaining,
            cost_total=self.cost_total,
            cost_ccy=self.cost_ccy,
            open_date=self.open_date,
            sequence_no=self.sequence_no,
            fx_rate_at_open=self.fx_rate_at_open,
            basis_status=self.basis_status,
        )


@dataclass(frozen=True, slots=True)
class StoredConsumption:
    consumption_id: str
    sell_txn_id: str
    lot_id: str
    account_id: str
    instrument_id: str
    trade_date: str = ""
    # Order within one disposal. Without it the trail sorts by a random id and a
    # tax report lists the consumed lots in a different order on every read —
    # which makes it unreproducible, and an unreproducible audit trail is not one.
    seq: int = 0
    qty: str = "0"
    cost_local: str | None = None
    proceeds_local: str = "0"
    realized_pnl_local: str | None = None
    realized_pnl_base: str | None = None
    realized_fx_component: str | None = None
    fx_at_open: str | None = None
    fx_at_close: str | None = None
    currency: str = ""
    base_currency: str = ""
    method: str = ""
    gap_reason: str = ""


class LotStore:
    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_lots (
            lot_id          TEXT PRIMARY KEY,
            account_id      TEXT NOT NULL,
            instrument_id   TEXT NOT NULL,
            open_txn_id     TEXT NOT NULL DEFAULT '',
            open_date       TEXT NOT NULL DEFAULT '',
            sequence_no     INTEGER NOT NULL DEFAULT 0,
            qty_opened      TEXT NOT NULL DEFAULT '0',
            qty_remaining   TEXT NOT NULL DEFAULT '0',
            cost_total      TEXT,
            cost_ccy        TEXT NOT NULL DEFAULT '',
            fx_rate_at_open TEXT,
            basis_status    TEXT NOT NULL DEFAULT 'known',
            status          TEXT NOT NULL DEFAULT 'open',
            created_at      TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_lot_position
            ON investor_lots(account_id, instrument_id, status);
        CREATE INDEX IF NOT EXISTS idx_inv_lot_open_date
            ON investor_lots(account_id, open_date, sequence_no);
        CREATE INDEX IF NOT EXISTS idx_inv_lot_basis
            ON investor_lots(basis_status);

        CREATE TABLE IF NOT EXISTS investor_lot_consumptions (
            consumption_id        TEXT PRIMARY KEY,
            sell_txn_id           TEXT NOT NULL,
            lot_id                TEXT NOT NULL,
            account_id            TEXT NOT NULL,
            instrument_id         TEXT NOT NULL,
            trade_date            TEXT NOT NULL DEFAULT '',
            seq                   INTEGER NOT NULL DEFAULT 0,
            qty                   TEXT NOT NULL DEFAULT '0',
            cost_local            TEXT,
            proceeds_local        TEXT NOT NULL DEFAULT '0',
            realized_pnl_local    TEXT,
            realized_pnl_base     TEXT,
            realized_fx_component TEXT,
            fx_at_open            TEXT,
            fx_at_close           TEXT,
            currency              TEXT NOT NULL DEFAULT '',
            base_currency         TEXT NOT NULL DEFAULT '',
            method                TEXT NOT NULL DEFAULT '',
            gap_reason            TEXT NOT NULL DEFAULT '',
            created_at            TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_consumption_sell
            ON investor_lot_consumptions(sell_txn_id);
        CREATE INDEX IF NOT EXISTS idx_inv_consumption_period
            ON investor_lot_consumptions(account_id, trade_date);
    """

    _MIGRATIONS: Final[tuple[str, ...]] = ()

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        *,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read or db
        self._initialized = False
        self._lock = asyncio.Lock()
        self._mem_lots: dict[str, StoredLot] = {}
        self._mem_consumptions: dict[str, StoredConsumption] = {}

    async def initialize(self) -> None:
        if self._initialized:
            return
        if self._db is not None:
            await self._db.executescript(self._SCHEMA)
            for stmt in self._MIGRATIONS:
                try:
                    await self._db.execute(stmt)
                except Exception:  # noqa: BLE001 — already applied
                    log.debug("lot store migration no-op: %s", stmt, exc_info=True)
            await self._db.commit()
        self._initialized = True

    async def replace_for_account(
        self,
        account_id: str,
        lots: Sequence[StoredLot],
        consumptions: Sequence[StoredConsumption],
    ) -> None:
        """Atomically swap this account's derived lot state.

        Clear-then-insert rather than an incremental update: a backdated
        transaction changes every subsequent match, so partial repair is not a
        thing. One transaction, so a crash mid-replay cannot leave half a history.
        """
        await self.initialize()
        now = _now_iso()
        if self._db is None:
            for key in [
                k for k, v in self._mem_lots.items() if v.account_id == account_id
            ]:
                del self._mem_lots[key]
            for key in [
                k
                for k, v in self._mem_consumptions.items()
                if v.account_id == account_id
            ]:
                del self._mem_consumptions[key]
            for lot in lots:
                self._mem_lots[lot.lot_id] = lot
            for con in consumptions:
                self._mem_consumptions[con.consumption_id] = con
            return

        async with self._lock:
            try:
                await self._db.execute(
                    "DELETE FROM investor_lots WHERE account_id = ?", (account_id,)
                )
                await self._db.execute(
                    "DELETE FROM investor_lot_consumptions WHERE account_id = ?",
                    (account_id,),
                )
                await self._db.executemany(
                    """
                    INSERT INTO investor_lots (
                        lot_id, account_id, instrument_id, open_txn_id, open_date,
                        sequence_no, qty_opened, qty_remaining, cost_total, cost_ccy,
                        fx_rate_at_open, basis_status, status, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    [
                        (
                            lot.lot_id, lot.account_id, lot.instrument_id,
                            lot.open_txn_id, lot.open_date, lot.sequence_no,
                            lot.qty_opened, lot.qty_remaining, lot.cost_total,
                            lot.cost_ccy, lot.fx_rate_at_open, lot.basis_status,
                            lot.status, now,
                        )
                        for lot in lots
                    ],
                )
                await self._db.executemany(
                    """
                    INSERT INTO investor_lot_consumptions (
                        consumption_id, sell_txn_id, lot_id, account_id, instrument_id,
                        trade_date, seq, qty, cost_local, proceeds_local,
                        realized_pnl_local, realized_pnl_base, realized_fx_component,
                        fx_at_open, fx_at_close, currency, base_currency, method,
                        gap_reason, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    [
                        (
                            c.consumption_id, c.sell_txn_id, c.lot_id, c.account_id,
                            c.instrument_id, c.trade_date, c.seq, c.qty, c.cost_local,
                            c.proceeds_local, c.realized_pnl_local, c.realized_pnl_base,
                            c.realized_fx_component, c.fx_at_open, c.fx_at_close,
                            c.currency, c.base_currency, c.method, c.gap_reason, now,
                        )
                        for c in consumptions
                    ],
                )
                await self._db.commit()
            except Exception:
                await self._db.rollback()
                log.exception("lot replace failed for account %s", account_id)
                raise

    async def list_open_lots(
        self, *, account_id: str = "", instrument_id: str = ""
    ) -> list[StoredLot]:
        """Open lots, oldest first.

        # arch:bounded-by-domain — open lots are bounded by the user's real
        # holdings and their trade history; the lot engine cannot work on a page.
        """
        await self.initialize()
        if self._db is None:
            rows = [
                lot
                for lot in self._mem_lots.values()
                if lot.status == "open"
                and (not account_id or lot.account_id == account_id)
                and (not instrument_id or lot.instrument_id == instrument_id)
            ]
            return sorted(rows, key=lambda r: (r.open_date, r.sequence_no, r.lot_id))
        clauses = ["status = 'open'"]
        params: list = []
        if account_id:
            clauses.append("account_id = ?")
            params.append(account_id)
        if instrument_id:
            clauses.append("instrument_id = ?")
            params.append(instrument_id)
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT * FROM investor_lots WHERE {' AND '.join(clauses)} "
            "ORDER BY open_date, sequence_no, lot_id",
            tuple(params),
        ) as cur:
            return [_to_lot(dict(r)) for r in await cur.fetchall()]

    async def get_lots(self, lot_ids: list[str]) -> dict[str, StoredLot]:
        """Lots by id, INCLUDING closed ones.

        `list_open_lots` cannot serve a tax report: a lot that was fully sold
        is `status='closed'` and therefore invisible to it, and a fully-sold
        lot is precisely what a realised-gain row describes. Without this the
        holding period would be unknown for exactly the disposals that matter
        most, which in most jurisdictions is the field that decides the rate.

        # arch:bounded-by-domain — called with the id set of one period's
        # consumptions, which is bounded by the user's own trade history.
        """
        await self.initialize()
        wanted = [lid for lid in lot_ids if lid]
        if not wanted:
            return {}
        if self._db is None:
            return {
                lid: lot for lid, lot in self._mem_lots.items() if lid in set(wanted)
            }
        out: dict[str, StoredLot] = {}
        # Chunked so a long period cannot exceed SQLite's variable limit.
        for start in range(0, len(wanted), 500):
            chunk = wanted[start:start + 500]
            marks = ",".join("?" * len(chunk))
            async with self._db_read.execute(  # type: ignore[union-attr]
                f"SELECT * FROM investor_lots WHERE lot_id IN ({marks})",
                tuple(chunk),
            ) as cur:
                for row in await cur.fetchall():
                    lot = _to_lot(dict(row))
                    out[lot.lot_id] = lot
        return out

    async def list_consumptions(
        self, *, account_id: str = "", since: str = "", until: str = ""
    ) -> list[StoredConsumption]:
        """The realised-gain audit trail for a period."""
        await self.initialize()
        if self._db is None:
            rows = [
                c
                for c in self._mem_consumptions.values()
                if (not account_id or c.account_id == account_id)
                and (not since or c.trade_date >= since)
                and (not until or c.trade_date <= until)
            ]
            return sorted(rows, key=lambda c: (c.trade_date, c.sell_txn_id, c.seq))
        clauses: list[str] = []
        params: list = []
        if account_id:
            clauses.append("account_id = ?")
            params.append(account_id)
        if since:
            clauses.append("trade_date >= ?")
            params.append(since)
        if until:
            clauses.append("trade_date <= ?")
            params.append(until)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT * FROM investor_lot_consumptions {where} "
            "ORDER BY trade_date, sell_txn_id, seq",
            tuple(params),
        ) as cur:
            return [_to_consumption(dict(r)) for r in await cur.fetchall()]

    async def unknown_basis_count(self, *, account_id: str = "") -> int:
        """How many open lots have no known cost. A real COUNT(*).

        Surfaced in the portfolio summary's ``review`` block: it is the number
        that turns "your unrealised P&L is partial" from a vague hedge into a
        specific, actionable count.
        """
        await self.initialize()
        if self._db is None:
            return sum(
                1
                for lot in self._mem_lots.values()
                if lot.status == "open"
                and lot.cost_total is None
                and (not account_id or lot.account_id == account_id)
            )
        clause = "AND account_id = ?" if account_id else ""
        params = (account_id,) if account_id else ()
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT COUNT(*) AS n FROM investor_lots "
            f"WHERE status = 'open' AND cost_total IS NULL {clause}",
            params,
        ) as cur:
            return int((await cur.fetchone())["n"])


def _to_lot(row: dict) -> StoredLot:
    return StoredLot(
        lot_id=row["lot_id"],
        account_id=row["account_id"],
        instrument_id=row["instrument_id"],
        open_txn_id=row.get("open_txn_id", ""),
        open_date=row.get("open_date", ""),
        sequence_no=int(row.get("sequence_no", 0)),
        qty_opened=row.get("qty_opened", "0"),
        qty_remaining=row.get("qty_remaining", "0"),
        cost_total=row.get("cost_total"),
        cost_ccy=row.get("cost_ccy", ""),
        fx_rate_at_open=row.get("fx_rate_at_open"),
        basis_status=row.get("basis_status", "known"),
        status=row.get("status", "open"),
    )


def _to_consumption(row: dict) -> StoredConsumption:
    return StoredConsumption(
        consumption_id=row["consumption_id"],
        sell_txn_id=row["sell_txn_id"],
        lot_id=row["lot_id"],
        account_id=row["account_id"],
        instrument_id=row["instrument_id"],
        trade_date=row.get("trade_date", ""),
        seq=int(row.get("seq", 0)),
        qty=row.get("qty", "0"),
        cost_local=row.get("cost_local"),
        proceeds_local=row.get("proceeds_local", "0"),
        realized_pnl_local=row.get("realized_pnl_local"),
        realized_pnl_base=row.get("realized_pnl_base"),
        realized_fx_component=row.get("realized_fx_component"),
        fx_at_open=row.get("fx_at_open"),
        fx_at_close=row.get("fx_at_close"),
        currency=row.get("currency", ""),
        base_currency=row.get("base_currency", ""),
        method=row.get("method", ""),
        gap_reason=row.get("gap_reason", ""),
    )
