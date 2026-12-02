"""InvestorLedger — SQLite store for accounts, instruments and transactions.

Design parity with ``finance/ledger.py``, deliberately, because the patterns there
were earned:

* Frozen ``_SCHEMA`` + append-only ``_MIGRATIONS`` applied in their own try/except.
  Never edit ``_SCHEMA`` for an existing column — add an idempotent ``ALTER``.
* A single injected connection; ``db=None`` selects the in-memory fallback that
  tests use, and both backends must produce identical observable behaviour.
* ONE filter builder feeding both the page query and the COUNT query, so a filter
  added to one can never miss the other (Rule 20 — the count and the list must
  describe the same set).
* ``coverage()`` is a DB-side ``MIN/MAX/COUNT``, never ``min()`` over a capped
  list. That is the fix for the class of bug that let the agent claim spending
  "started April 2026" against a ledger reaching back to 2016.
* Never raises on routine I/O — a broken ledger must not break the agent loop.
  Failures land in ``_last_error`` and surface through ``health()``.

Two things this ledger does that finance's does not:

**Quantities are signed and stored that way**, so a position is a genuine
``SUM(quantity) GROUP BY (account, instrument)``. There is deliberately no
positions table: a stored position is a second truth and it drifts, invisibly, the
first time a backdated transaction is inserted or corrected.

**Effects come from ``TXN_EFFECTS``, not from branches here.** The writer looks up
the type's declared effects to normalise the quantity sign, to derive and store
``is_external_flow``, and to require an instrument where one is meaningful. Three
engines read that same table, which is what keeps "what does a `split` do" from
having three answers.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Final

from agntspace.infra.money import MoneyError, fmt, fmt_qty, parse, precision_for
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
    TxnType,
    new_id,
)

if TYPE_CHECKING:
    import aiosqlite

log = logging.getLogger(__name__)

# Fallback quantity precision when the instrument is unknown at write time.
# Generous on purpose: over-precision is harmless, under-precision destroys a
# fractional share irreversibly.
_DEFAULT_QTY_PRECISION: Final[int] = 8


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class LedgerValidationError(ValueError):
    """A row was rejected before it could reach storage.

    Raised, not swallowed. Every case is a caller bug that would otherwise become
    a silently wrong position or an unbalanced ledger — a sell with no instrument,
    a buy with a zero quantity, an unknown transaction type.
    """


class InvestorLedger:
    """Accounts, instruments and the append-only transaction ledger."""

    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_accounts (
            account_id     TEXT PRIMARY KEY,
            slug           TEXT NOT NULL DEFAULT '',
            display_name   TEXT NOT NULL DEFAULT '',
            institution    TEXT NOT NULL DEFAULT '',
            account_type   TEXT NOT NULL DEFAULT '',
            tax_regime_id  TEXT NOT NULL DEFAULT '',
            base_currency  TEXT NOT NULL DEFAULT '',
            basis_method   TEXT NOT NULL DEFAULT '',
            opened_date    TEXT NOT NULL DEFAULT '',
            closed_date    TEXT NOT NULL DEFAULT '',
            external_ref   TEXT NOT NULL DEFAULT '',
            status         TEXT NOT NULL DEFAULT 'active',
            notes          TEXT NOT NULL DEFAULT '',
            created_at     TEXT NOT NULL DEFAULT '',
            updated_at     TEXT NOT NULL DEFAULT ''
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_inv_account_slug
            ON investor_accounts(slug);
        CREATE INDEX IF NOT EXISTS idx_inv_account_status
            ON investor_accounts(status);

        CREATE TABLE IF NOT EXISTS investor_instruments (
            instrument_id      TEXT PRIMARY KEY,
            symbol             TEXT NOT NULL DEFAULT '',
            isin               TEXT NOT NULL DEFAULT '',
            figi               TEXT NOT NULL DEFAULT '',
            name               TEXT NOT NULL DEFAULT '',
            kind               TEXT NOT NULL DEFAULT 'other',
            currency           TEXT NOT NULL DEFAULT '',
            quantity_precision INTEGER NOT NULL DEFAULT 4,
            price_precision    INTEGER NOT NULL DEFAULT 4,
            country            TEXT NOT NULL DEFAULT '',
            exchange_mic       TEXT NOT NULL DEFAULT '',
            issuer_slug        TEXT NOT NULL DEFAULT '',
            is_benchmark       INTEGER NOT NULL DEFAULT 0,
            status             TEXT NOT NULL DEFAULT 'active',
            first_seen         TEXT NOT NULL DEFAULT '',
            last_seen          TEXT NOT NULL DEFAULT '',
            notes              TEXT NOT NULL DEFAULT '',
            created_at         TEXT NOT NULL DEFAULT '',
            updated_at         TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_instr_symbol
            ON investor_instruments(symbol);
        CREATE INDEX IF NOT EXISTS idx_inv_instr_isin
            ON investor_instruments(isin);
        CREATE INDEX IF NOT EXISTS idx_inv_instr_benchmark
            ON investor_instruments(is_benchmark);

        CREATE TABLE IF NOT EXISTS investor_instrument_aliases (
            instrument_id TEXT NOT NULL,
            alias         TEXT NOT NULL,
            source        TEXT NOT NULL DEFAULT '',
            confidence    TEXT NOT NULL DEFAULT '',
            created_at    TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (alias, source)
        );
        CREATE INDEX IF NOT EXISTS idx_inv_alias_instrument
            ON investor_instrument_aliases(instrument_id);

        CREATE TABLE IF NOT EXISTS investor_transactions (
            txn_id              TEXT PRIMARY KEY,
            account_id          TEXT NOT NULL,
            instrument_id       TEXT NOT NULL DEFAULT '',
            txn_type            TEXT NOT NULL,
            trade_date          TEXT NOT NULL DEFAULT '',
            settle_date         TEXT NOT NULL DEFAULT '',
            sequence_no         INTEGER NOT NULL DEFAULT 0,
            quantity            TEXT NOT NULL DEFAULT '0',
            unit_price          TEXT NOT NULL DEFAULT '',
            gross_amount        TEXT NOT NULL DEFAULT '',
            fees                TEXT NOT NULL DEFAULT '0',
            tax_withheld        TEXT NOT NULL DEFAULT '0',
            currency            TEXT NOT NULL DEFAULT '',
            fx_rate             TEXT NOT NULL DEFAULT '',
            fx_date             TEXT NOT NULL DEFAULT '',
            fx_source           TEXT NOT NULL DEFAULT '',
            is_external_flow    INTEGER NOT NULL DEFAULT 0,
            basis_status        TEXT NOT NULL DEFAULT 'known',
            split_ratio         TEXT NOT NULL DEFAULT '',
            corporate_action_id TEXT NOT NULL DEFAULT '',
            finance_txn_id      TEXT NOT NULL DEFAULT '',
            jurisdiction        TEXT NOT NULL DEFAULT '',
            source              TEXT NOT NULL DEFAULT 'manual',
            external_ref        TEXT NOT NULL DEFAULT '',
            note                TEXT NOT NULL DEFAULT '',
            created_at          TEXT NOT NULL DEFAULT '',
            updated_at          TEXT NOT NULL DEFAULT ''
        );
        -- Replay order. lots.py consumes transactions in exactly this order, so a
        -- backdated insert changes every subsequent FIFO match deterministically.
        CREATE INDEX IF NOT EXISTS idx_inv_txn_replay
            ON investor_transactions(account_id, trade_date, sequence_no, txn_id);
        CREATE INDEX IF NOT EXISTS idx_inv_txn_position
            ON investor_transactions(account_id, instrument_id);
        CREATE INDEX IF NOT EXISTS idx_inv_txn_date
            ON investor_transactions(trade_date);
        CREATE INDEX IF NOT EXISTS idx_inv_txn_type
            ON investor_transactions(txn_type);
        CREATE INDEX IF NOT EXISTS idx_inv_txn_external_flow
            ON investor_transactions(is_external_flow);
        CREATE INDEX IF NOT EXISTS idx_inv_txn_finance_link
            ON investor_transactions(finance_txn_id);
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
        self._last_error = ""
        self._last_error_ts = ""
        # In-memory fallback mirrors every table.
        self._mem_accounts: dict[str, dict] = {}
        self._mem_instruments: dict[str, dict] = {}
        self._mem_aliases: dict[tuple[str, str], dict] = {}
        self._mem_txns: dict[str, dict] = {}

    # ── lifecycle ────────────────────────────────────────────────────────

    async def initialize(self) -> None:
        if self._initialized:
            return
        if self._db is not None:
            await self._db.executescript(self._SCHEMA)
            for stmt in self._MIGRATIONS:
                try:
                    await self._db.execute(stmt)
                except Exception:  # noqa: BLE001 — already applied
                    log.debug("investor migration no-op: %s", stmt, exc_info=True)
            await self._db.commit()
        self._initialized = True

    def health(self) -> dict:
        return {
            "backend": "sqlite" if self._db is not None else "memory",
            "initialized": self._initialized,
            "last_error": self._last_error,
            "last_error_ts": self._last_error_ts,
        }

    def _fail(self, where: str, exc: Exception) -> None:
        self._last_error = f"{where}: {type(exc).__name__}: {exc}"
        self._last_error_ts = _now_iso()
        log.exception("InvestorLedger.%s failed", where)

    # ── accounts ─────────────────────────────────────────────────────────

    async def upsert_account(self, account: Account) -> str:
        """Create or replace an account. Returns its id."""
        await self.initialize()
        if not account.base_currency:
            raise LedgerValidationError(
                "an account needs a base_currency — every valuation it feeds is "
                "denominated in it, and defaulting one would silently pick a "
                "currency the user never chose"
            )
        acc_id = account.account_id or new_id("acc_")
        now = _now_iso()
        row = {
            "account_id": acc_id,
            "slug": account.slug or acc_id,
            "display_name": account.display_name,
            "institution": account.institution,
            "account_type": account.account_type,
            "tax_regime_id": account.tax_regime_id,
            "base_currency": account.base_currency.strip().upper(),
            "basis_method": account.basis_method,
            "opened_date": account.opened_date,
            "closed_date": account.closed_date,
            "external_ref": account.external_ref,
            "status": account.status or "active",
            "notes": account.notes,
            "created_at": account.created_at or now,
            "updated_at": now,
        }
        if self._db is None:
            self._mem_accounts[acc_id] = row
            return acc_id
        async with self._lock:
            try:
                cols = ", ".join(row)
                marks = ", ".join("?" for _ in row)
                await self._db.execute(
                    f"INSERT OR REPLACE INTO investor_accounts ({cols}) VALUES ({marks})",
                    tuple(row.values()),
                )
                await self._db.commit()
            except Exception as exc:
                self._fail("upsert_account", exc)
                raise
        return acc_id

    async def get_account(self, account_id: str) -> Account | None:
        await self.initialize()
        if self._db is None:
            row = self._mem_accounts.get(account_id)
            return _to_account(row) if row else None
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                "SELECT * FROM investor_accounts WHERE account_id = ?", (account_id,)
            ) as cur:
                row = await cur.fetchone()
            return _to_account(dict(row)) if row else None
        except Exception as exc:
            self._fail("get_account", exc)
            return None

    async def list_accounts(self, *, include_closed: bool = False) -> list[Account]:
        """Every account. Bounded by domain — a person has a handful of brokers.

        # arch:bounded-by-domain — account count is bounded by the user's real
        # institutions; there is no limit parameter and so no cap to lie about.
        """
        await self.initialize()
        if self._db is None:
            rows = list(self._mem_accounts.values())
        else:
            try:
                async with self._db_read.execute(  # type: ignore[union-attr]
                    "SELECT * FROM investor_accounts ORDER BY slug"
                ) as cur:
                    rows = [dict(r) for r in await cur.fetchall()]
            except Exception as exc:
                self._fail("list_accounts", exc)
                return []
        if not include_closed:
            rows = [r for r in rows if r.get("status") != "closed"]
        return sorted(
            (_to_account(r) for r in rows), key=lambda a: (a.slug, a.account_id)
        )

    # ── instruments ──────────────────────────────────────────────────────

    async def upsert_instrument(self, instrument: Instrument) -> str:
        await self.initialize()
        inst_id = instrument.instrument_id or new_id("ins_")
        now = _now_iso()
        kind = (
            instrument.kind.value
            if isinstance(instrument.kind, InstrumentKind)
            else str(instrument.kind or "other")
        )
        row = {
            "instrument_id": inst_id,
            "symbol": (instrument.symbol or "").strip().upper(),
            "isin": (instrument.isin or "").strip().upper(),
            "figi": instrument.figi,
            "name": instrument.name,
            "kind": kind,
            "currency": (instrument.currency or "").strip().upper(),
            "quantity_precision": int(instrument.quantity_precision),
            "price_precision": int(instrument.price_precision),
            "country": instrument.country,
            "exchange_mic": instrument.exchange_mic,
            "issuer_slug": instrument.issuer_slug,
            "is_benchmark": 1 if instrument.is_benchmark else 0,
            "status": instrument.status or "active",
            "first_seen": instrument.first_seen or now,
            "last_seen": instrument.last_seen or now,
            "notes": instrument.notes,
            "created_at": instrument.created_at or now,
            "updated_at": now,
        }
        if self._db is None:
            self._mem_instruments[inst_id] = row
            return inst_id
        async with self._lock:
            try:
                cols = ", ".join(row)
                marks = ", ".join("?" for _ in row)
                await self._db.execute(
                    f"INSERT OR REPLACE INTO investor_instruments ({cols}) VALUES ({marks})",
                    tuple(row.values()),
                )
                await self._db.commit()
            except Exception as exc:
                self._fail("upsert_instrument", exc)
                raise
        return inst_id

    async def get_instrument(self, instrument_id: str) -> Instrument | None:
        await self.initialize()
        if self._db is None:
            row = self._mem_instruments.get(instrument_id)
            return _to_instrument(row) if row else None
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                "SELECT * FROM investor_instruments WHERE instrument_id = ?",
                (instrument_id,),
            ) as cur:
                row = await cur.fetchone()
            return _to_instrument(dict(row)) if row else None
        except Exception as exc:
            self._fail("get_instrument", exc)
            return None

    async def add_alias(self, alias: InstrumentAlias) -> None:
        """Record a source-specific name. Idempotent on (alias, source)."""
        await self.initialize()
        key = ((alias.alias or "").strip().upper(), alias.source or "")
        if not key[0] or not alias.instrument_id:
            raise LedgerValidationError("an alias needs both a name and an instrument")
        row = {
            "instrument_id": alias.instrument_id,
            "alias": key[0],
            "source": key[1],
            "confidence": alias.confidence,
            "created_at": alias.created_at or _now_iso(),
        }
        if self._db is None:
            self._mem_aliases[key] = row
            return
        async with self._lock:
            try:
                await self._db.execute(
                    """
                    INSERT INTO investor_instrument_aliases
                        (instrument_id, alias, source, confidence, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(alias, source) DO UPDATE SET
                        instrument_id = excluded.instrument_id,
                        confidence = excluded.confidence
                    """,
                    tuple(row.values()),
                )
                await self._db.commit()
            except Exception as exc:
                self._fail("add_alias", exc)
                raise

    async def aliases_for(self, instrument_id: str) -> list[InstrumentAlias]:
        """Every source-specific name recorded for one instrument.

        A price feed and a broker do not share a ticker. The refresh path
        reads this so it can ask each provider in that provider's own symbol
        instead of the book's internal id.
        """
        await self.initialize()
        iid = (instrument_id or "").strip()
        if not iid:
            return []
        if self._db is None:
            rows = [
                row for row in self._mem_aliases.values()
                if row.get("instrument_id") == iid
            ]
        else:
            try:
                async with self._db_read.execute(  # type: ignore[union-attr]
                    """
                    SELECT instrument_id, alias, source, confidence, created_at
                    FROM investor_instrument_aliases
                    WHERE instrument_id = ?
                    """,
                    (iid,),
                ) as cur:
                    fetched = await cur.fetchall()
                rows = [dict(row) for row in fetched]
            except Exception as exc:
                self._fail("aliases_for", exc)
                return []
        return [
            InstrumentAlias(
                instrument_id=str(row.get("instrument_id") or ""),
                alias=str(row.get("alias") or ""),
                source=str(row.get("source") or ""),
                confidence=str(row.get("confidence") or ""),
                created_at=str(row.get("created_at") or ""),
            )
            for row in rows
        ]

    async def resolve_instrument(self, token: str) -> Instrument | None:
        """Find an instrument by ISIN, symbol or a recorded alias.

        Identifier priority is ISIN, then symbol, then alias — most-specific
        first. An ISIN identifies a security globally; a symbol is only unique
        within an exchange (``ABB`` is a different company in Stockholm and
        Zurich); an alias is whatever one source happened to call it.

        Returns ``None`` rather than a best guess. An unresolved token is a
        reviewable gap (Rule 21), not a reason to invent an instrument — quietly
        creating one on a typo'd ticker is how a portfolio grows a phantom holding.
        """
        await self.initialize()
        probe = (token or "").strip().upper()
        if not probe:
            return None

        if self._db is None:
            for row in self._mem_instruments.values():
                if row.get("isin") and row["isin"] == probe:
                    return _to_instrument(row)
            for row in self._mem_instruments.values():
                if row.get("symbol") and row["symbol"] == probe:
                    return _to_instrument(row)
            for (alias, _src), row in self._mem_aliases.items():
                if alias == probe:
                    return await self.get_instrument(row["instrument_id"])
            return None

        try:
            for sql, params in (
                ("SELECT * FROM investor_instruments WHERE isin = ? LIMIT 1", (probe,)),
                ("SELECT * FROM investor_instruments WHERE symbol = ? LIMIT 1", (probe,)),
                (
                    """
                    SELECT i.* FROM investor_instruments i
                    JOIN investor_instrument_aliases a
                      ON a.instrument_id = i.instrument_id
                    WHERE a.alias = ? LIMIT 1
                    """,
                    (probe,),
                ),
            ):
                async with self._db_read.execute(sql, params) as cur:  # type: ignore[union-attr]
                    row = await cur.fetchone()
                if row:
                    return _to_instrument(dict(row))
            return None
        except Exception as exc:
            self._fail("resolve_instrument", exc)
            return None

    async def list_instruments(
        self, *, include_benchmarks: bool = True, limit: int = 200, offset: int = 0
    ) -> dict:
        """Paginated instruments. Returns ``{items, total, has_more}`` (Rule 20).

        ``total`` is a real ``COUNT(*)`` over the SAME filter as the page, not
        ``len(items)`` after slicing — a total derived from a sliced list is the
        silent-cap bug wearing a paginated disguise.
        """
        await self.initialize()
        where = "" if include_benchmarks else "WHERE is_benchmark = 0"
        if self._db is None:
            rows = [
                r
                for r in self._mem_instruments.values()
                if include_benchmarks or not r.get("is_benchmark")
            ]
            rows.sort(key=lambda r: (r.get("symbol", ""), r["instrument_id"]))
            total = len(rows)
            page = rows[offset : offset + limit]
        else:
            try:
                async with self._db_read.execute(  # type: ignore[union-attr]
                    f"SELECT COUNT(*) AS n FROM investor_instruments {where}"
                ) as cur:
                    total = int((await cur.fetchone())["n"])
                async with self._db_read.execute(  # type: ignore[union-attr]
                    f"SELECT * FROM investor_instruments {where} "
                    "ORDER BY symbol, instrument_id LIMIT ? OFFSET ?",
                    (limit, offset),
                ) as cur:
                    page = [dict(r) for r in await cur.fetchall()]
            except Exception as exc:
                self._fail("list_instruments", exc)
                return {"items": [], "total": 0, "has_more": False}
        return {
            "items": [_to_instrument(r) for r in page],
            "total": total,
            "has_more": (offset + len(page)) < total,
        }

    # ── transactions ─────────────────────────────────────────────────────

    async def record_transaction(self, txn: InvestorTransaction) -> str:
        """Validate, normalise and append one event. Returns its id.

        Normalisation is not cosmetic — it is where three invariants are enforced:

        1. **Quantity sign comes from ``TXN_EFFECTS``**, so a caller passing a
           positive quantity for a ``sell`` cannot create a position that grows
           when it should shrink. ``adjustment`` is exempt (``qty_sign is None``)
           because a correction must be able to go either way.
        2. **``is_external_flow`` is derived and stored**, never trusted from the
           caller. Every return calculation keys off it; a caller-supplied value
           would eventually be wrong and every performance figure with it.
        3. **Quantity is stored at the INSTRUMENT's precision**, not a currency's,
           so a fractional share survives.
        """
        await self.initialize()
        try:
            ttype = TxnType(txn.txn_type)
        except ValueError as exc:
            raise LedgerValidationError(
                f"unknown transaction type {txn.txn_type!r} — the taxonomy is "
                f"closed; one of {sorted(t.value for t in TxnType)}"
            ) from exc

        effect = TXN_EFFECTS[ttype]
        if not txn.account_id:
            raise LedgerValidationError("every transaction needs an account_id")
        if not txn.trade_date:
            raise LedgerValidationError("every transaction needs a trade_date")
        if effect.requires_instrument and not txn.instrument_id:
            raise LedgerValidationError(
                f"{ttype.value} requires an instrument_id — {effect.description}"
            )

        instrument = (
            await self.get_instrument(txn.instrument_id) if txn.instrument_id else None
        )
        qty_precision = (
            instrument.quantity_precision if instrument else _DEFAULT_QTY_PRECISION
        )

        raw_qty = parse(txn.quantity or "0", field="quantity")
        if effect.qty_sign == 0:
            qty = "0"
        elif effect.qty_sign is None:
            qty = fmt_qty(raw_qty, precision=qty_precision)
        else:
            magnitude = abs(raw_qty)
            if magnitude == 0:
                raise LedgerValidationError(
                    f"{ttype.value} moves quantity but none was given — a "
                    "zero-quantity trade is always a caller bug, and storing it "
                    "would leave a lot that can never be consumed"
                )
            qty = fmt_qty(magnitude * effect.qty_sign, precision=qty_precision)

        currency = (txn.currency or (instrument.currency if instrument else "")).upper()
        money_precision = precision_for(currency)

        # Derive gross_amount when the caller gave quantity x unit_price instead.
        # Stored rather than recomputed per consumer for the same reason
        # is_external_flow is: cash balances, realisation and reconciliation all
        # read it, and three derivations are three chances to disagree. Absent
        # this, a buy entered as "100 @ 95.50" moved the position but left cash
        # untouched — the ledger looked right and the balance was silently wrong.
        gross_amount = txn.gross_amount
        if not gross_amount and txn.unit_price and effect.qty_sign not in (0, None):
            gross_amount = fmt(
                abs(raw_qty) * parse(txn.unit_price, field="unit_price"),
                precision=money_precision,
            )
        txn_id = txn.txn_id or new_id("txn_")
        now = _now_iso()

        row = {
            "txn_id": txn_id,
            "account_id": txn.account_id,
            "instrument_id": txn.instrument_id,
            "txn_type": ttype.value,
            "trade_date": txn.trade_date,
            "settle_date": txn.settle_date,
            "sequence_no": int(txn.sequence_no or 0),
            "quantity": qty,
            "unit_price": (
                fmt(txn.unit_price, precision=(instrument.price_precision if instrument else 4))
                if txn.unit_price
                else ""
            ),
            "gross_amount": (
                fmt(gross_amount, precision=money_precision) if gross_amount else ""
            ),
            "fees": fmt(txn.fees or "0", precision=money_precision),
            "tax_withheld": fmt(txn.tax_withheld or "0", precision=money_precision),
            "currency": currency,
            "fx_rate": txn.fx_rate,
            "fx_date": txn.fx_date,
            "fx_source": txn.fx_source,
            # Derived, never trusted from the caller (invariant 2 above).
            "is_external_flow": 1 if effect.is_external_flow else 0,
            "basis_status": (
                txn.basis_status.value
                if isinstance(txn.basis_status, BasisStatus)
                else str(txn.basis_status or BasisStatus.KNOWN.value)
            ),
            "split_ratio": txn.split_ratio,
            "corporate_action_id": txn.corporate_action_id,
            "finance_txn_id": txn.finance_txn_id,
            "jurisdiction": txn.jurisdiction,
            "source": (
                txn.source.value
                if isinstance(txn.source, RecordSource)
                else str(txn.source or RecordSource.MANUAL.value)
            ),
            "external_ref": txn.external_ref,
            "note": txn.note,
            "created_at": txn.created_at or now,
            "updated_at": now,
        }

        if self._db is None:
            self._mem_txns[txn_id] = row
            return txn_id
        async with self._lock:
            try:
                cols = ", ".join(row)
                marks = ", ".join("?" for _ in row)
                await self._db.execute(
                    f"INSERT OR REPLACE INTO investor_transactions ({cols}) VALUES ({marks})",
                    tuple(row.values()),
                )
                await self._db.commit()
            except Exception as exc:
                self._fail("record_transaction", exc)
                raise
        return txn_id

    async def get_transaction(self, txn_id: str) -> InvestorTransaction | None:
        await self.initialize()
        if self._db is None:
            row = self._mem_txns.get(txn_id)
            return _to_txn(row) if row else None
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                "SELECT * FROM investor_transactions WHERE txn_id = ?", (txn_id,)
            ) as cur:
                row = await cur.fetchone()
            return _to_txn(dict(row)) if row else None
        except Exception as exc:
            self._fail("get_transaction", exc)
            return None

    async def delete_transaction(self, txn_id: str) -> bool:
        """Hard-delete one row. Returns whether it existed.

        The ledger is append-only by convention, not by constraint: a mistyped
        trade must be removable. Callers MUST trigger a lot replay afterwards —
        deleting a buy changes every subsequent FIFO match, and there is no
        correct incremental repair.
        """
        await self.initialize()
        if self._db is None:
            return self._mem_txns.pop(txn_id, None) is not None
        async with self._lock:
            try:
                cur = await self._db.execute(
                    "DELETE FROM investor_transactions WHERE txn_id = ?", (txn_id,)
                )
                await self._db.commit()
                return bool(cur.rowcount)
            except Exception as exc:
                self._fail("delete_transaction", exc)
                return False

    @staticmethod
    def _build_txn_filter_clauses(
        *,
        account_id: str = "",
        instrument_id: str = "",
        txn_type: str = "",
        since: str = "",
        until: str = "",
        external_flow_only: bool = False,
        currency: str = "",
        linked_to_finance: str = "",
        external_ref: str = "",
    ) -> tuple[list[str], list]:
        """WHERE clauses + params shared by the page query AND the count query.

        One builder, two callers, by construction — this is what keeps a filter
        added to ``list_transactions`` from silently missing
        ``count_transactions`` and producing a total that describes a different
        set than the rows on screen (Rule 20).
        """
        clauses: list[str] = []
        params: list = []
        if account_id:
            clauses.append("account_id = ?")
            params.append(account_id)
        if instrument_id:
            clauses.append("instrument_id = ?")
            params.append(instrument_id)
        if txn_type:
            clauses.append("txn_type = ?")
            params.append(txn_type)
        if since:
            clauses.append("trade_date >= ?")
            params.append(since)
        if until:
            clauses.append("trade_date <= ?")
            params.append(until)
        if external_flow_only:
            clauses.append("is_external_flow = 1")
        if currency:
            clauses.append("currency = ?")
            params.append(currency)
        # The importer's idempotency key. A re-import must find its own prior
        # rows or it doubles the book, and a broker's own row id is the only
        # thing that survives a file being re-downloaded with different
        # ordering or formatting.
        if external_ref:
            clauses.append("external_ref = ?")
            params.append(external_ref)
        if linked_to_finance == "linked":
            clauses.append("finance_txn_id != ''")
        elif linked_to_finance == "unlinked":
            clauses.append("finance_txn_id = ''")
        return clauses, params

    def _matches_in_memory(self, row: dict, clauses_kwargs: dict) -> bool:
        """Same predicate as ``_build_txn_filter_clauses``, for the memory backend.

        Kept adjacent to the SQL builder on purpose: the two must agree, and the
        dual-backend tests exist to prove they do.
        """
        k = clauses_kwargs
        if k.get("account_id") and row["account_id"] != k["account_id"]:
            return False
        if k.get("instrument_id") and row["instrument_id"] != k["instrument_id"]:
            return False
        if k.get("txn_type") and row["txn_type"] != k["txn_type"]:
            return False
        if k.get("since") and row["trade_date"] < k["since"]:
            return False
        if k.get("until") and row["trade_date"] > k["until"]:
            return False
        if k.get("external_flow_only") and not row["is_external_flow"]:
            return False
        if k.get("currency") and row["currency"] != k["currency"]:
            return False
        if k.get("external_ref") and row.get("external_ref") != k["external_ref"]:
            return False
        link = k.get("linked_to_finance", "")
        if link == "linked" and not row["finance_txn_id"]:
            return False
        return not (link == "unlinked" and row["finance_txn_id"])

    async def count_transactions(self, **filters: Any) -> int:
        """True count over the filtered set. A real ``COUNT(*)``."""
        await self.initialize()
        if self._db is None:
            return sum(
                1 for r in self._mem_txns.values() if self._matches_in_memory(r, filters)
            )
        clauses, params = self._build_txn_filter_clauses(**filters)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                f"SELECT COUNT(*) AS n FROM investor_transactions {where}", tuple(params)
            ) as cur:
                return int((await cur.fetchone())["n"])
        except Exception as exc:
            self._fail("count_transactions", exc)
            return 0

    async def list_transactions(
        self, *, limit: int = 100, offset: int = 0, ascending: bool = False, **filters: Any
    ) -> dict:
        """Paginated transactions as ``{items, total, has_more}`` (Rule 20).

        ``ascending`` exists for replay: the lot engine must walk history
        oldest-first in ``(trade_date, sequence_no, txn_id)`` order, while the UI
        wants newest-first.
        """
        await self.initialize()
        total = await self.count_transactions(**filters)
        order_dir = "ASC" if ascending else "DESC"

        if self._db is None:
            rows = [
                r for r in self._mem_txns.values() if self._matches_in_memory(r, filters)
            ]
            rows.sort(
                key=lambda r: (r["trade_date"], r["sequence_no"], r["txn_id"]),
                reverse=not ascending,
            )
            page = rows[offset : offset + limit]
        else:
            clauses, params = self._build_txn_filter_clauses(**filters)
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            try:
                async with self._db_read.execute(  # type: ignore[union-attr]
                    f"SELECT * FROM investor_transactions {where} "
                    f"ORDER BY trade_date {order_dir}, sequence_no {order_dir}, "
                    f"txn_id {order_dir} LIMIT ? OFFSET ?",
                    (*params, limit, offset),
                ) as cur:
                    page = [dict(r) for r in await cur.fetchall()]
            except Exception as exc:
                self._fail("list_transactions", exc)
                return {"items": [], "total": 0, "has_more": False}
        return {
            "items": [_to_txn(r) for r in page],
            "total": total,
            "has_more": (offset + len(page)) < total,
        }

    async def iter_for_replay(self, account_id: str) -> list[InvestorTransaction]:
        """Every transaction for one account in deterministic replay order.

        Unpaginated by design — the lot engine cannot replay a page. Bounded by
        one account's lifetime history, which for a personal portfolio is
        thousands of rows, so a full read is milliseconds.

        # arch:bounded-by-domain — a replay is by definition the whole history;
        # a limit here would silently produce wrong cost basis.
        """
        await self.initialize()
        if self._db is None:
            rows = [
                r for r in self._mem_txns.values() if r["account_id"] == account_id
            ]
            rows.sort(key=lambda r: (r["trade_date"], r["sequence_no"], r["txn_id"]))
            return [_to_txn(r) for r in rows]
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                "SELECT * FROM investor_transactions WHERE account_id = ? "
                "ORDER BY trade_date, sequence_no, txn_id",
                (account_id,),
            ) as cur:
                return [_to_txn(dict(r)) for r in await cur.fetchall()]
        except Exception as exc:
            self._fail("iter_for_replay", exc)
            return []

    # ── derived views ────────────────────────────────────────────────────

    async def positions(
        self, *, account_id: str = "", as_of: str = "", include_zero: bool = False
    ) -> list[Position]:
        """Live positions as ``SUM(quantity) GROUP BY (account, instrument)``.

        Derived, never stored. A persisted positions table would be a second
        truth that drifts silently the first time a backdated transaction is
        inserted or corrected — and the drift is invisible, because both numbers
        look equally plausible.

        Zero-quantity positions (fully exited) are excluded by default but
        counted honestly when asked for: a closed position still has realised
        P&L and a decision history worth reading.
        """
        await self.initialize()
        rows: list[dict]
        if self._db is None:
            agg: dict[tuple[str, str], dict] = {}
            for r in self._mem_txns.values():
                if account_id and r["account_id"] != account_id:
                    continue
                if as_of and r["trade_date"] > as_of:
                    continue
                if not r["instrument_id"]:
                    continue
                key = (r["account_id"], r["instrument_id"])
                slot = agg.setdefault(
                    key,
                    {
                        "account_id": key[0],
                        "instrument_id": key[1],
                        "qty": parse("0"),
                        "n": 0,
                        "first": r["trade_date"],
                        "last": r["trade_date"],
                        "currency": r["currency"],
                    },
                )
                slot["qty"] += parse(r["quantity"] or "0")
                slot["n"] += 1
                slot["first"] = min(slot["first"], r["trade_date"])
                slot["last"] = max(slot["last"], r["trade_date"])
            rows = [
                {
                    "account_id": v["account_id"],
                    "instrument_id": v["instrument_id"],
                    "qty": v["qty"],
                    "n": v["n"],
                    "first_trade_date": v["first"],
                    "last_trade_date": v["last"],
                    "currency": v["currency"],
                }
                for v in agg.values()
            ]
        else:
            clauses = ["instrument_id != ''"]
            params: list = []
            if account_id:
                clauses.append("account_id = ?")
                params.append(account_id)
            if as_of:
                clauses.append("trade_date <= ?")
                params.append(as_of)
            where = f"WHERE {' AND '.join(clauses)}"
            try:
                async with self._db_read.execute(  # type: ignore[union-attr]
                    f"""
                    SELECT account_id, instrument_id,
                           COUNT(*) AS n,
                           MIN(trade_date) AS first_trade_date,
                           MAX(trade_date) AS last_trade_date,
                           MAX(currency) AS currency,
                           GROUP_CONCAT(quantity, '|') AS quantities
                    FROM investor_transactions {where}
                    GROUP BY account_id, instrument_id
                    """,
                    tuple(params),
                ) as cur:
                    raw = [dict(r) for r in await cur.fetchall()]
            except Exception as exc:
                self._fail("positions", exc)
                return []
            # Summed in Decimal rather than SQL SUM(): the column is a decimal
            # STRING, and SQLite's SUM would coerce to float and reintroduce
            # exactly the precision loss the string representation exists to
            # avoid. GROUP_CONCAT keeps the exact values for Python to add.
            rows = []
            for r in raw:
                qty = parse("0")
                for part in (r.pop("quantities") or "").split("|"):
                    if part:
                        qty += parse(part)
                rows.append({**r, "qty": qty})

        out: list[Position] = []
        for r in rows:
            instrument = await self.get_instrument(r["instrument_id"])
            precision = (
                instrument.quantity_precision if instrument else _DEFAULT_QTY_PRECISION
            )
            if not include_zero and r["qty"] == 0:
                continue
            out.append(
                Position(
                    account_id=r["account_id"],
                    instrument_id=r["instrument_id"],
                    quantity=fmt_qty(r["qty"], precision=precision),
                    txn_count=int(r["n"]),
                    first_trade_date=r["first_trade_date"] or "",
                    last_trade_date=r["last_trade_date"] or "",
                    currency=r.get("currency") or "",
                )
            )
        return sorted(out, key=lambda p: (p.account_id, p.instrument_id))

    async def cash_balances(
        self, *, account_id: str = "", as_of: str = ""
    ) -> list[dict]:
        """Cash per (account, currency), derived from the transaction ledger.

        Like positions, this is a SUM rather than a stored balance — a persisted
        cash figure is a second truth that drifts on the first backdated
        correction, and it drifts silently because both numbers look plausible.

        Direction comes from ``TXN_EFFECTS.affects_cash``, so a new transaction
        type declares its cash behaviour once rather than being special-cased
        here. Fees always reduce cash: they add to the outflow on a purchase and
        subtract from the proceeds on a sale.

        # arch:bounded-by-domain — one account's history; a cash balance computed
        # from a PAGE of transactions would simply be wrong.
        """
        await self.initialize()
        rows = (
            list(self._mem_txns.values())
            if self._db is None
            else await self._all_txn_rows(account_id=account_id, as_of=as_of)
        )
        if self._db is None:
            rows = [
                r
                for r in rows
                if (not account_id or r["account_id"] == account_id)
                and (not as_of or r["trade_date"] <= as_of)
            ]

        balances: dict[tuple[str, str], object] = {}
        for row in rows:
            try:
                effect = TXN_EFFECTS[TxnType(row["txn_type"])]
            except ValueError:  # pragma: no cover — closed vocabulary
                continue
            currency = row.get("currency") or ""
            if not currency:
                continue
            gross = parse(row.get("gross_amount") or "0")
            fees = parse(row.get("fees") or "0")
            tax = parse(row.get("tax_withheld") or "0")

            if effect.affects_cash < 0:
                delta = -(gross + fees + tax)
            elif effect.affects_cash > 0:
                delta = gross - fees - tax
            else:
                delta = -(fees + tax)
            if delta == 0:
                continue
            key = (row["account_id"], currency)
            balances[key] = balances.get(key, parse("0")) + delta

        return [
            {
                "account_id": acct,
                "currency": currency,
                "amount": fmt(amount, precision=precision_for(currency)),
            }
            for (acct, currency), amount in sorted(balances.items())
            if amount != 0
        ]

    async def _all_txn_rows(self, *, account_id: str = "", as_of: str = "") -> list[dict]:
        clauses: list[str] = []
        params: list = []
        if account_id:
            clauses.append("account_id = ?")
            params.append(account_id)
        if as_of:
            clauses.append("trade_date <= ?")
            params.append(as_of)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                f"SELECT * FROM investor_transactions {where}", tuple(params)
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]
        except Exception as exc:
            self._fail("cash_balances", exc)
            return []

    async def delete_marked_rows(self, marker: str) -> dict:
        """Delete accounts and instruments carrying ``marker`` in ``notes``.

        The counterpart to `delete_marked_thesis`, and narrow for the same
        reason. There is deliberately no general `delete_account` — an account
        with history is not something to remove by id, and a ledger that offers
        it invites exactly the silent data loss the append-only transaction log
        exists to prevent.

        Seeded example data is the one exception, and membership is decided by
        the MARKER rather than by an id the caller passes. An unmarked account
        is never touched even if it is empty, so a user's own account cannot be
        swept up by a reset.

        Transactions are NOT deleted here — the caller removes those first (by
        the same marker) so lot replay can run against a coherent ledger before
        the accounts disappear underneath it.
        """
        await self.initialize()
        if not marker:
            raise LedgerValidationError(
                "delete_marked_rows requires a marker — an unmarked delete "
                "would be the general account-deletion path this ledger "
                "deliberately does not have"
            )
        removed = {"accounts": 0, "instruments": 0}

        accounts = [
            a for a in await self.list_accounts(include_closed=True)
            if marker in (a.notes or "")
        ]
        instruments: list = []
        offset = 0
        while True:
            page = await self.list_instruments(limit=200, offset=offset)
            rows = page.get("items") or []
            if not rows:
                break
            instruments.extend(i for i in rows if marker in (i.notes or ""))
            if not page.get("has_more"):
                break
            offset += len(rows)

        if self._db is None:
            for account in accounts:
                self._mem_accounts.pop(account.account_id, None)
                removed["accounts"] += 1
            for instrument in instruments:
                self._mem_instruments.pop(instrument.instrument_id, None)
                removed["instruments"] += 1
            return removed

        async with self._lock:
            for account in accounts:
                await self._db.execute(
                    "DELETE FROM investor_accounts WHERE account_id = ?",
                    (account.account_id,),
                )
                removed["accounts"] += 1
            for instrument in instruments:
                await self._db.execute(
                    "DELETE FROM investor_instruments WHERE instrument_id = ?",
                    (instrument.instrument_id,),
                )
                await self._db.execute(
                    "DELETE FROM investor_instrument_aliases WHERE instrument_id = ?",
                    (instrument.instrument_id,),
                )
                removed["instruments"] += 1
            await self._db.commit()
        return removed

    async def external_flows(
        self, *, account_id: str = "", since: str = "", until: str = ""
    ) -> list[dict]:
        """Dated external cash flows, in the SIGN CONVENTION XIRR expects.

        An external flow is money crossing the portfolio boundary — deposits,
        withdrawals, transfers in and out. It is the single fact every
        return calculation keys off, which is why ``is_external_flow`` is
        derived from ``TXN_EFFECTS`` and stored at the write boundary rather
        than being re-derived here.

        **Sign is flipped relative to cash.** ``affects_cash`` is written from
        the PORTFOLIO's point of view (a deposit increases its cash, +1); XIRR
        wants the INVESTOR's (a deposit is money they paid in, so negative,
        against a positive terminal value). Getting this backwards does not
        error — it returns a plausible number with the wrong sign, which is
        why the flip lives here once instead of at each caller.

        Each row keeps its own ``currency`` and ``fx_rate`` rather than being
        pre-converted: whether a flow can be expressed in the base currency is
        a question the CALLER must be able to refuse on, and a pre-converted
        list has already thrown that away.

        # arch:bounded-by-domain — one account's full flow history; a return
        # computed from a PAGE of flows is simply a different number.
        """
        await self.initialize()
        rows = (
            list(self._mem_txns.values())
            if self._db is None
            else await self._all_txn_rows(account_id=account_id, as_of=until)
        )
        out: list[dict] = []
        for row in rows:
            if not row.get("is_external_flow"):
                continue
            if account_id and row.get("account_id") != account_id:
                continue
            trade_date = str(row.get("trade_date") or "")
            if not trade_date:
                continue
            if since and trade_date < since:
                continue
            if until and trade_date > until:
                continue
            try:
                effect = TXN_EFFECTS[TxnType(str(row.get("txn_type")))]
            except (KeyError, ValueError):
                continue
            gross = str(row.get("gross_amount") or "0")
            try:
                magnitude = parse(gross)
            except MoneyError:
                continue
            # Portfolio-perspective sign, then inverted for the investor.
            signed = magnitude * effect.affects_cash * -1
            out.append(
                {
                    "trade_date": trade_date,
                    "amount": str(signed),
                    "currency": str(row.get("currency") or ""),
                    "fx_rate": str(row.get("fx_rate") or ""),
                    "txn_type": str(row.get("txn_type") or ""),
                    "account_id": str(row.get("account_id") or ""),
                }
            )
        out.sort(key=lambda r: (r["trade_date"], r["account_id"]))
        return out

    async def income(
        self, *, account_id: str = "", since: str = "", until: str = ""
    ) -> dict:
        """Dividends, interest and withholding, per currency.

        Income is NOT spend and NOT an external flow: a dividend increases the
        portfolio's cash without the investor putting money in, so counting it
        as a flow would depress every return figure. It has its own block for
        the same reason it has its own transaction types.

        Withholding is reported SEPARATELY rather than netted, because gross
        and net are different questions (a treaty reclaim is computed on the
        gross) and a single net figure cannot answer either one honestly.

        # arch:bounded-by-domain — aggregates one account's full history.
        """
        await self.initialize()
        rows = (
            list(self._mem_txns.values())
            if self._db is None
            else await self._all_txn_rows(account_id=account_id, as_of=until)
        )
        buckets: dict[str, dict] = {}
        for row in rows:
            txn_type = str(row.get("txn_type") or "")
            if txn_type not in ("dividend", "interest", "tax_withheld"):
                continue
            if account_id and row.get("account_id") != account_id:
                continue
            trade_date = str(row.get("trade_date") or "")
            if (since and trade_date < since) or (until and trade_date > until):
                continue
            currency = str(row.get("currency") or "")
            try:
                amount = parse(str(row.get("gross_amount") or "0"))
            except MoneyError:
                continue
            slot = buckets.setdefault(
                currency,
                {
                    "currency": currency,
                    "dividends": parse("0"),
                    "interest": parse("0"),
                    "withheld": parse("0"),
                    "txn_count": 0,
                },
            )
            if txn_type == "dividend":
                slot["dividends"] += amount
            elif txn_type == "interest":
                slot["interest"] += amount
            else:
                slot["withheld"] += amount
            slot["txn_count"] += 1

        by_currency = []
        for currency, slot in sorted(buckets.items()):
            precision = precision_for(currency)
            gross = slot["dividends"] + slot["interest"]
            by_currency.append(
                {
                    "currency": currency,
                    "dividends": fmt(slot["dividends"], precision=precision),
                    "interest": fmt(slot["interest"], precision=precision),
                    "withheld": fmt(slot["withheld"], precision=precision),
                    "gross": fmt(gross, precision=precision),
                    # Net is offered alongside gross, never instead of it.
                    "net": fmt(gross - slot["withheld"], precision=precision),
                    "txn_count": slot["txn_count"],
                }
            )
        return {
            "by_currency": by_currency,
            "txn_count": sum(b["txn_count"] for b in by_currency),
        }

    async def coverage(self, *, account_id: str = "") -> dict:
        """All-time extent of the ledger, DB-side ``MIN/MAX/COUNT``.

        Deliberately NOT ``min(t.trade_date for t in list_transactions())``: that
        list is capped at ``limit`` and ordered newest-first, so its ``min()``
        silently drops the true oldest record and reports a wrong "records since"
        date. That is the exact failure that let the agent claim spending started
        "April 2026" against a ledger reaching back to 2016.
        """
        await self.initialize()
        if self._db is None:
            rows = [
                r
                for r in self._mem_txns.values()
                if not account_id or r["account_id"] == account_id
            ]
            dates = sorted(d for d in (r["trade_date"] for r in rows) if d)
            return {
                "oldest": dates[0] if dates else "",
                "newest": dates[-1] if dates else "",
                "txn_count": len(rows),
                "account_count": len({r["account_id"] for r in rows}),
                "instrument_count": len(
                    {r["instrument_id"] for r in rows if r["instrument_id"]}
                ),
            }
        where, params = ("WHERE account_id = ?", (account_id,)) if account_id else ("", ())
        try:
            async with self._db_read.execute(  # type: ignore[union-attr]
                f"""
                SELECT MIN(NULLIF(trade_date,'')) AS oldest,
                       MAX(NULLIF(trade_date,'')) AS newest,
                       COUNT(*) AS n,
                       COUNT(DISTINCT account_id) AS accounts,
                       COUNT(DISTINCT NULLIF(instrument_id,'')) AS instruments
                FROM investor_transactions {where}
                """,
                params,
            ) as cur:
                row = await cur.fetchone()
        except Exception as exc:
            self._fail("coverage", exc)
            return {
                "oldest": "", "newest": "", "txn_count": 0,
                "account_count": 0, "instrument_count": 0,
            }
        return {
            "oldest": (row["oldest"] if row else "") or "",
            "newest": (row["newest"] if row else "") or "",
            "txn_count": int((row["n"] if row else 0) or 0),
            "account_count": int((row["accounts"] if row else 0) or 0),
            "instrument_count": int((row["instruments"] if row else 0) or 0),
        }


# ── row → dataclass ──────────────────────────────────────────────────────


def _to_account(row: dict) -> Account:
    return Account(
        account_id=row["account_id"],
        slug=row.get("slug", ""),
        display_name=row.get("display_name", ""),
        institution=row.get("institution", ""),
        account_type=row.get("account_type", ""),
        tax_regime_id=row.get("tax_regime_id", ""),
        base_currency=row.get("base_currency", ""),
        basis_method=row.get("basis_method", ""),
        opened_date=row.get("opened_date", ""),
        closed_date=row.get("closed_date", ""),
        external_ref=row.get("external_ref", ""),
        status=row.get("status", "active"),
        notes=row.get("notes", ""),
        created_at=row.get("created_at", ""),
        updated_at=row.get("updated_at", ""),
    )


def _to_instrument(row: dict) -> Instrument:
    try:
        kind = InstrumentKind(row.get("kind") or "other")
    except ValueError:
        kind = InstrumentKind.OTHER
    return Instrument(
        instrument_id=row["instrument_id"],
        symbol=row.get("symbol", ""),
        isin=row.get("isin", ""),
        figi=row.get("figi", ""),
        name=row.get("name", ""),
        kind=kind,
        currency=row.get("currency", ""),
        quantity_precision=int(row.get("quantity_precision", 4)),
        price_precision=int(row.get("price_precision", 4)),
        country=row.get("country", ""),
        exchange_mic=row.get("exchange_mic", ""),
        issuer_slug=row.get("issuer_slug", ""),
        is_benchmark=bool(row.get("is_benchmark", 0)),
        status=row.get("status", "active"),
        first_seen=row.get("first_seen", ""),
        last_seen=row.get("last_seen", ""),
        notes=row.get("notes", ""),
        created_at=row.get("created_at", ""),
        updated_at=row.get("updated_at", ""),
    )


def _to_txn(row: dict) -> InvestorTransaction:
    return InvestorTransaction(
        txn_id=row["txn_id"],
        account_id=row["account_id"],
        txn_type=TxnType(row["txn_type"]),
        trade_date=row.get("trade_date", ""),
        instrument_id=row.get("instrument_id", ""),
        settle_date=row.get("settle_date", ""),
        sequence_no=int(row.get("sequence_no", 0)),
        quantity=row.get("quantity", "0"),
        unit_price=row.get("unit_price", ""),
        gross_amount=row.get("gross_amount", ""),
        fees=row.get("fees", "0"),
        tax_withheld=row.get("tax_withheld", "0"),
        currency=row.get("currency", ""),
        fx_rate=row.get("fx_rate", ""),
        fx_date=row.get("fx_date", ""),
        fx_source=row.get("fx_source", ""),
        is_external_flow=bool(row.get("is_external_flow", 0)),
        basis_status=BasisStatus(row.get("basis_status") or "known"),
        split_ratio=row.get("split_ratio", ""),
        corporate_action_id=row.get("corporate_action_id", ""),
        finance_txn_id=row.get("finance_txn_id", ""),
        jurisdiction=row.get("jurisdiction", ""),
        source=RecordSource(row.get("source") or "manual"),
        external_ref=row.get("external_ref", ""),
        note=row.get("note", ""),
        created_at=row.get("created_at", ""),
        updated_at=row.get("updated_at", ""),
    )
