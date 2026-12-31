"""Durable side of the confirmation gate (A2, 2026-09-02).

Two tables in ``agntspace.db``:

* ``pending_confirmations`` — one row per (conversation, contract action)
  awaiting or holding the user's approval. This is what lets an approval
  pressed on the phone (Telegram poller process) reach the chat turn that
  re-issues the tool (web process), and what lets a restart keep an ask the
  user has not answered yet instead of silently dropping it.
* ``confirmation_declines`` — every Deny, with the user's optional reason.
  Rule 27: a decline is training data. The gate reads the recent ones back
  into the next turn's system note so the model proposes something else
  instead of asking the same thing again.

The gate itself stays synchronous (it is called from inside tool loops);
this store is async and the gate schedules its writes on the running loop.
Restart semantics, stated once: rows survive a restart, but every read
RE-VALIDATES — an expired ``expires_at`` purges the row, a consumed
approval never revives, and an armed row is honoured only inside its
conversation. Nothing is ever executed from a hydrated row without the
LLM re-issuing the call in a live turn.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import aiosqlite

log = logging.getLogger(__name__)

PENDING_DDL = (
    "CREATE TABLE IF NOT EXISTS pending_confirmations ("
    "  conversation_id TEXT NOT NULL,"
    "  contract_action TEXT NOT NULL,"
    "  tool_name TEXT NOT NULL DEFAULT '',"
    "  agent_key TEXT NOT NULL DEFAULT '',"
    "  payload_digest TEXT NOT NULL DEFAULT '',"
    "  summary TEXT NOT NULL DEFAULT '',"
    "  reason TEXT NOT NULL DEFAULT '',"
    "  reason_text TEXT NOT NULL DEFAULT '',"
    "  created_at TEXT NOT NULL,"
    "  expires_at TEXT NOT NULL,"
    "  armed INTEGER NOT NULL DEFAULT 0,"
    "  consumed_turn TEXT NOT NULL DEFAULT '',"
    "  updated_at TEXT NOT NULL,"
    "  PRIMARY KEY (conversation_id, contract_action)"
    ")"
)

DECLINES_DDL = (
    "CREATE TABLE IF NOT EXISTS confirmation_declines ("
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
    "  conversation_id TEXT NOT NULL,"
    "  contract_action TEXT NOT NULL,"
    "  tool_name TEXT NOT NULL DEFAULT '',"
    "  summary TEXT NOT NULL DEFAULT '',"
    "  reason_text TEXT NOT NULL DEFAULT '',"
    "  via TEXT NOT NULL DEFAULT '',"
    "  created_at TEXT NOT NULL"
    ")"
)

_DECLINES_KEPT = 200  # arch:deterministic — storage bound for a training corpus, not tunable policy


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class ConfirmationStore:
    """Async persistence for pending confirmations + declines. Never raises
    into a caller: a broken store must not break the turn it serves."""

    def __init__(self, db: aiosqlite.Connection) -> None:
        self._db = db
        self._ready = False

    async def ensure_schema(self) -> None:
        if self._ready:
            return
        try:
            await self._db.execute(PENDING_DDL)
            await self._db.execute(DECLINES_DDL)
            await self._db.commit()
            # Old rows lack a fingerprint. They cannot authorize a bound call.
            async with self._db.execute("PRAGMA table_info(pending_confirmations)") as cur:
                columns = {row[1] for row in await cur.fetchall()}
            for name in ("agent_key", "payload_digest"):
                if name not in columns:
                    try:
                        await self._db.execute(
                            f"ALTER TABLE pending_confirmations ADD COLUMN {name} TEXT NOT NULL DEFAULT ''"
                        )
                        await self._db.commit()
                    except aiosqlite.OperationalError as exc:
                        if "duplicate column" not in str(exc).lower():  # Another process migrated first.
                            raise
            self._ready = True
        except Exception:
            log.debug("confirmation store schema unavailable", exc_info=True)

    # ── pending rows ────────────────────────────────────────────────────

    async def upsert(self, row: dict[str, Any]) -> None:
        await self.ensure_schema()
        try:
            await self._db.execute(
                "INSERT INTO pending_confirmations "
                "(conversation_id, contract_action, tool_name, agent_key, summary, reason, reason_text, "
                " created_at, expires_at, armed, consumed_turn, updated_at, payload_digest) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(conversation_id, contract_action) DO UPDATE SET "
                " tool_name=excluded.tool_name, agent_key=excluded.agent_key, summary=excluded.summary, reason=excluded.reason, "
                " reason_text=excluded.reason_text, created_at=excluded.created_at, "
                " expires_at=excluded.expires_at, armed=excluded.armed, "
                " consumed_turn=excluded.consumed_turn, updated_at=excluded.updated_at, "
                " payload_digest=excluded.payload_digest "
                "WHERE excluded.created_at >= pending_confirmations.created_at",
                (
                    row["conversation_id"], row["contract_action"], row.get("tool_name", ""),
                    row.get("agent_key", ""), row.get("summary", ""), row.get("reason", ""), row.get("reason_text", ""),
                    row["created_at"], row["expires_at"], 1 if row.get("armed") else 0,
                    row.get("consumed_turn", ""), _now_iso(), row.get("payload_digest", ""),
                ),
            )
            await self._db.commit()
        except Exception:
            log.debug("confirmation store upsert failed", exc_info=True)

    async def delete(self, conversation_id: str, contract_action: str) -> None:
        await self.ensure_schema()
        try:
            await self._db.execute(
                "DELETE FROM pending_confirmations WHERE conversation_id = ? AND contract_action = ?",
                (conversation_id, contract_action),
            )
            await self._db.commit()
        except Exception:
            log.debug("confirmation store delete failed", exc_info=True)

    async def load(self, conversation_id: str) -> list[dict[str, Any]]:
        """Rows for one conversation, re-validated: expired rows are deleted
        here and reported with ``expired=True`` so the gate can log them."""
        await self.ensure_schema()
        try:
            async with self._db.execute(
                "SELECT conversation_id, contract_action, tool_name, summary, reason, reason_text, "
                "created_at, expires_at, armed, consumed_turn, agent_key, payload_digest FROM pending_confirmations "
                "WHERE conversation_id = ?",
                (conversation_id,),
            ) as cur:
                rows = await cur.fetchall()
        except Exception:
            log.debug("confirmation store load failed", exc_info=True)
            return []
        now = _now_iso()
        out: list[dict[str, Any]] = []
        expired: list[str] = []
        for r in rows:
            d = {
                "conversation_id": r[0], "contract_action": r[1], "tool_name": r[2] or "",
                "summary": r[3] or "", "reason": r[4] or "", "reason_text": r[5] or "",
                "created_at": r[6], "expires_at": r[7], "armed": bool(r[8]),
                "consumed_turn": r[9] or "",
                "agent_key": (r[10] or "") if len(r) > 10 else "",
                "payload_digest": r[11] or "",
            }
            if d["expires_at"] <= now or d["consumed_turn"]:
                expired.append(d["contract_action"])
                d["expired"] = True
            out.append(d)
        for action in expired:
            await self.delete(conversation_id, action)
        return out

    async def count_all(self) -> int:
        """True count of live rows across conversations (Rule 20)."""
        await self.ensure_schema()
        try:
            async with self._db.execute(
                "SELECT COUNT(*) FROM pending_confirmations WHERE expires_at > ? AND consumed_turn = ''",
                (_now_iso(),),
            ) as cur:
                row = await cur.fetchone()
            return int(row[0]) if row else 0
        except Exception:
            return 0

    # ── declines (Rule 27 corpus) ───────────────────────────────────────

    async def record_decline(self, row: dict[str, Any]) -> None:
        await self.ensure_schema()
        try:
            await self._db.execute(
                "INSERT INTO confirmation_declines "
                "(conversation_id, contract_action, tool_name, summary, reason_text, via, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    row["conversation_id"], row["contract_action"], row.get("tool_name", ""),
                    row.get("summary", ""), row.get("reason_text", ""), row.get("via", ""), _now_iso(),
                ),
            )
            await self._db.execute(
                "DELETE FROM confirmation_declines WHERE id NOT IN "
                "(SELECT id FROM confirmation_declines ORDER BY id DESC LIMIT ?)",
                (_DECLINES_KEPT,),
            )
            await self._db.commit()
        except Exception:
            log.debug("confirmation decline capture failed", exc_info=True)

    async def recent_declines(self, conversation_id: str, *, limit: int, max_age_days: int) -> list[dict[str, Any]]:
        """Newest-first declines for a conversation inside the age window."""
        await self.ensure_schema()
        if limit <= 0:
            return []
        try:
            async with self._db.execute(
                "SELECT contract_action, tool_name, summary, reason_text, created_at "
                "FROM confirmation_declines WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
                (conversation_id, limit * 4),
            ) as cur:
                rows = await cur.fetchall()
        except Exception:
            return []
        out: list[dict[str, Any]] = []
        now = datetime.now(UTC)
        for r in rows:
            try:
                age = (now - datetime.fromisoformat(r[4])).days
            except Exception:
                age = 0
            if age > max_age_days:
                continue
            out.append({"contract_action": r[0], "tool_name": r[1], "summary": r[2],
                        "reason_text": r[3], "created_at": r[4]})
            if len(out) >= limit:
                break
        return out
