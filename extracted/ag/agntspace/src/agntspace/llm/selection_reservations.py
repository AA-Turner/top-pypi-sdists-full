"""Durable SQLite budget reservations for model-selection admission.

The store is additive and can live in AgntSpace's audit database.  A
``BEGIN IMMEDIATE`` transaction serializes admission across web, worker and
scheduler processes.  Reservations expire fail-safe after a bounded lease so a
crashed caller cannot consume budget forever; explicit release is idempotent.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from agntspace.llm.selection_policy import (
    BudgetReservation,
    BudgetScope,
    SelectionRefused,
    _money,
)

if TYPE_CHECKING:
    import aiosqlite

_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_budget_reservations (
    id TEXT PRIMARY KEY,
    amount TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    released_at TEXT,
    actual_amount TEXT,
    settled_at TEXT,
    account_id TEXT NOT NULL DEFAULT '',
    task_id TEXT NOT NULL DEFAULT '',
    project_id TEXT NOT NULL DEFAULT '',
    ownership_relationship TEXT NOT NULL DEFAULT 'independent'
);
CREATE TABLE IF NOT EXISTS llm_budget_reservation_scopes (
    reservation_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    PRIMARY KEY (reservation_id, scope_key),
    FOREIGN KEY (reservation_id) REFERENCES llm_budget_reservations(id)
        ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_llm_budget_reservation_scopes_key
    ON llm_budget_reservation_scopes(scope_key);
CREATE INDEX IF NOT EXISTS idx_llm_budget_reservations_active_expiry
    ON llm_budget_reservations(state, expires_at);
"""


def _now() -> datetime:
    return datetime.now(UTC)


class SqliteBudgetReservationService:
    """Cross-process atomic reservation service backed by one SQLite DB."""

    def __init__(self, db: aiosqlite.Connection, *, lease_seconds: int = 900) -> None:
        if lease_seconds < 1:
            raise ValueError("lease_seconds must be positive")
        self._db = db
        self._lease_seconds = lease_seconds
        self._connection_lock = asyncio.Lock()

    async def init(self) -> None:
        async with self._connection_lock:
            await self._db.executescript(_SCHEMA)
            cursor = await self._db.execute("PRAGMA table_info(llm_budget_reservations)")
            columns = {str(row[1]) for row in await cursor.fetchall()}
            if "actual_amount" not in columns:
                await self._db.execute(
                    "ALTER TABLE llm_budget_reservations ADD COLUMN actual_amount TEXT"
                )
            if "settled_at" not in columns:
                await self._db.execute(
                    "ALTER TABLE llm_budget_reservations ADD COLUMN settled_at TEXT"
                )
            for column, definition in (
                ("account_id", "TEXT NOT NULL DEFAULT ''"),
                ("task_id", "TEXT NOT NULL DEFAULT ''"),
                ("project_id", "TEXT NOT NULL DEFAULT ''"),
                ("ownership_relationship", "TEXT NOT NULL DEFAULT 'independent'"),
            ):
                if column not in columns:
                    await self._db.execute(
                        f"ALTER TABLE llm_budget_reservations ADD COLUMN {column} {definition}"
                    )
            await self._db.commit()

    async def reserve(
        self,
        amount: Decimal | int | float | str,
        scopes: Sequence[BudgetScope],
    ) -> BudgetReservation | None:
        estimate = _money(amount)
        if not scopes or estimate == 0:
            return None
        keys = [scope.key.strip() for scope in scopes]
        if any(not key for key in keys) or len(set(keys)) != len(keys):
            raise SelectionRefused("invalid_budget_scope")

        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                now = _now()
                now_text = now.isoformat()
                await self._db.execute(
                    "UPDATE llm_budget_reservations SET state = 'expired' "
                    "WHERE state = 'active' AND expires_at <= ?",
                    (now_text,),
                )
                for scope in scopes:
                    limit = _money(scope.limit)
                    spent = _money(scope.spent)
                    cursor = await self._db.execute(
                        "SELECT r.amount FROM llm_budget_reservations r "
                        "JOIN llm_budget_reservation_scopes s ON s.reservation_id = r.id "
                        "WHERE s.scope_key = ? AND r.state = 'active' AND r.expires_at > ?",
                        (scope.key, now_text),
                    )
                    rows = await cursor.fetchall()
                    reserved = sum((_money(row[0]) for row in rows), Decimal("0"))
                    if spent + reserved + estimate > limit:
                        raise SelectionRefused("budget_exceeded", scope.key)

                reservation = BudgetReservation(
                    id=uuid.uuid4().hex,
                    amount=estimate,
                    scopes=tuple(keys),
                )
                from agntspace.llm.budget_ownership import current_budget_ownership

                ownership = current_budget_ownership()
                expires = (now + timedelta(seconds=self._lease_seconds)).isoformat()
                await self._db.execute(
                    "INSERT INTO llm_budget_reservations "
                    "(id, amount, state, created_at, expires_at, account_id, task_id, "
                    "project_id, ownership_relationship) "
                    "VALUES (?, ?, 'active', ?, ?, ?, ?, ?, ?)",
                    (
                        reservation.id, str(estimate), now_text, expires,
                        ownership.account_id, ownership.task_id, ownership.project_id,
                        ownership.relationship,
                    ),
                )
                await self._db.executemany(
                    "INSERT INTO llm_budget_reservation_scopes (reservation_id, scope_key) "
                    "VALUES (?, ?)",
                    [(reservation.id, key) for key in keys],
                )
                await self._db.commit()
                return reservation
            except BaseException:
                await self._db.rollback()
                raise

    async def release(self, reservation_id: str) -> bool:
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE llm_budget_reservations SET state = 'released', released_at = ? "
                "WHERE id = ? AND state = 'active'",
                (_now().isoformat(), reservation_id),
            )
            await self._db.commit()
            return cursor.rowcount == 1

    async def settle(
        self,
        reservation_id: str,
        actual_amount: Decimal | int | float | str,
    ) -> bool:
        actual = _money(actual_amount)
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE llm_budget_reservations "
                "SET state = 'settled', actual_amount = ?, settled_at = ? "
                "WHERE id = ? AND state = 'active' AND expires_at > ?",
                (str(actual), _now().isoformat(), reservation_id, _now().isoformat()),
            )
            await self._db.commit()
            return cursor.rowcount == 1

    async def reserved(self, scope_key: str) -> Decimal:
        async with self._connection_lock:
            now_text = _now().isoformat()
            cursor = await self._db.execute(
                "SELECT r.amount FROM llm_budget_reservations r "
                "JOIN llm_budget_reservation_scopes s ON s.reservation_id = r.id "
                "WHERE s.scope_key = ? AND r.state = 'active' AND r.expires_at > ?",
                (scope_key, now_text),
            )
            rows = await cursor.fetchall()
            return sum((_money(row[0]) for row in rows), Decimal("0"))

    async def spent(self, scope_key: str) -> Decimal:
        """Settled spend owned by one task/project scope."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT r.actual_amount FROM llm_budget_reservations r "
                "JOIN llm_budget_reservation_scopes s ON s.reservation_id = r.id "
                "WHERE s.scope_key = ? AND r.state = 'settled' "
                "AND r.actual_amount IS NOT NULL",
                (scope_key,),
            )
            rows = await cursor.fetchall()
            return sum((_money(row[0]) for row in rows), Decimal("0"))
