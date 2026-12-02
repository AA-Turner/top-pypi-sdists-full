"""Persistent error logger with state machine + fingerprint grouping.

Production-grade observability: one row per fingerprint (not one per
occurrence), 6-state lifecycle (active / acknowledged / snoozed / resolved
/ verified / wontfix), auto-reopen when a resolved/verified error recurs.

Patterned on Sentry / Bugsnag / Rollbar.

State transitions:
    log_exception → active (fresh fingerprint) OR auto-reopen if matching
                    fingerprint is in resolved/verified state
    acknowledge   → acknowledged (seen, not yet fixed)
    snooze        → snoozed (hidden until snoozed_until)
    resolve       → resolved
    verify        → verified (auto by heartbeat after N quiet hours)
    wontfix       → wontfix (known issue, suppressed)
    snooze expiry → active (auto by heartbeat when snoozed_until passes)
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import traceback
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

from agntspace.infra.pii_redaction import apply_to_logger_row

log = logging.getLogger(__name__)

# arch:deterministic — closed state machine
VALID_STATES: frozenset[str] = frozenset({
    "active", "acknowledged", "snoozed", "resolved", "verified", "wontfix",
})

# arch:deterministic — auto-reopen fires only from these states
_AUTO_REOPEN_STATES: frozenset[str] = frozenset({"resolved", "verified"})

# The only states retention may ever delete. Open states
# (active/acknowledged/snoozed) are structurally non-deletable.
_CLOSED_STATES: frozenset[str] = frozenset({"resolved", "verified", "wontfix"})  # arch:deterministic — closed state machine

# arch:deterministic — message normalization for fingerprint stability
_NORMALIZE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"0x[0-9a-fA-F]+"), "<HEX>"),
    (re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"), "<UUID>"),
    (re.compile(r"\b(http|chat|cron|watcher|ingest|workflow|goal|heartbeat|outreach|skill|memory|channel|wq|daily)-[0-9a-fA-F]+\b"), "<CID>"),
    (re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<TS>"),
    (re.compile(r"\b\d{4,}\b"), "<N>"),
    (re.compile(r"(?:[A-Za-z]:[\\/]|/)[\w./\\-]+"), "<PATH>"),
)


def _normalize_for_fingerprint(text: str) -> str:
    out = text or ""
    for pattern, replacement in _NORMALIZE_PATTERNS:
        out = pattern.sub(replacement, out)
    return out.strip()


def compute_fingerprint(source: str, error_type: str, message: str) -> str:
    """Pure function — 16-char hash for issue-grouping."""
    normalized = _normalize_for_fingerprint(message)
    key = f"{source}|{error_type}|{normalized}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


class ErrorLogger:
    """SQLite-backed error log with state machine + fingerprint grouping."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        db_read: aiosqlite.Connection | None = None,
        activity_logger: object | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read if db_read is not None else db
        self._activity = activity_logger

    async def init_schema(self) -> None:
        await self._db.executescript("""
            CREATE TABLE IF NOT EXISTS error_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'ERROR',
                source TEXT NOT NULL DEFAULT '',
                message TEXT NOT NULL,
                error_type TEXT DEFAULT '',
                traceback TEXT DEFAULT '',
                context TEXT DEFAULT '{}',
                request_method TEXT DEFAULT '',
                request_path TEXT DEFAULT '',
                status_code INTEGER DEFAULT 0,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_error_logs_ts ON error_logs(timestamp DESC);
            CREATE INDEX IF NOT EXISTS idx_error_logs_source ON error_logs(source);
            CREATE INDEX IF NOT EXISTS idx_error_logs_level ON error_logs(level);
        """)

        # arch:deterministic — v2 migration list (idempotent ALTERs)
        migrations: list[str] = [
            "ALTER TABLE error_logs ADD COLUMN state TEXT NOT NULL DEFAULT 'active'",
            "ALTER TABLE error_logs ADD COLUMN fingerprint TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN occurrence_count INTEGER NOT NULL DEFAULT 1",
            "ALTER TABLE error_logs ADD COLUMN first_seen_at TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN last_seen_at TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN acknowledged_at TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN acknowledged_by TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN resolved_at TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN resolved_by TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN verified_at TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN snoozed_until TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN link_url TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN link_type TEXT DEFAULT ''",
            "ALTER TABLE error_logs ADD COLUMN notes TEXT NOT NULL DEFAULT '[]'",
        ]
        for stmt in migrations:
            try:
                await self._db.execute(stmt)
            except Exception:
                pass  # column already exists

        try:
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_error_logs_fingerprint ON error_logs(fingerprint)",
            )
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_error_logs_state ON error_logs(state)",
            )
        except Exception:
            pass

        await self._backfill_v2()
        await self._db.commit()

    async def _backfill_v2(self) -> None:
        """Backfill state + fingerprint on pre-migration rows."""
        try:
            cursor = await self._db.execute(
                "SELECT id, source, error_type, message, resolved, timestamp "
                "FROM error_logs WHERE fingerprint = ''",
            )
            rows = await cursor.fetchall()
            for row in rows:
                rid = row["id"] if hasattr(row, "keys") else row[0]
                source = row["source"] if hasattr(row, "keys") else row[1]
                etype = row["error_type"] if hasattr(row, "keys") else row[2]
                msg = row["message"] if hasattr(row, "keys") else row[3]
                resolved = row["resolved"] if hasattr(row, "keys") else row[4]
                ts = row["timestamp"] if hasattr(row, "keys") else row[5]
                fp = compute_fingerprint(source or "", etype or "", msg or "")
                state = "resolved" if resolved else "active"
                await self._db.execute(
                    "UPDATE error_logs SET fingerprint = ?, state = ?, "
                    "first_seen_at = ?, last_seen_at = ? WHERE id = ?",
                    (fp, state, ts, ts, rid),
                )
        except Exception:
            log.debug("v2 backfill failed", exc_info=True)

    # ─── Logging (insert or bump-by-fingerprint) ────────────────────

    async def log_error(
        self,
        message: str,
        *,
        source: str = "",
        error_type: str = "",
        tb: str = "",
        context: dict[str, Any] | None = None,
        request_method: str = "",
        request_path: str = "",
        status_code: int = 0,
        level: str = "ERROR",
        fingerprint_key: str = "",
        occurrences: int = 1,
    ) -> int:
        """Insert a new issue or bump the one with the same fingerprint.

        ``fingerprint_key`` replaces the message as the grouping text when the
        caller knows a stabler identity than the formatted message — the log
        forwarder passes the record's unformatted template, so ``attempt=1 …
        attempt=6`` stays one issue. ``occurrences`` lets a caller that folded
        a burst write it once and still count every record.
        """
        now = datetime.now(UTC).isoformat()
        occurrences = max(1, int(occurrences))

        # Fingerprint from the RAW message, BEFORE redaction — deliberate.
        # `_normalize_for_fingerprint` masks hex/UUID/CID/TS/N/PATH but NOT
        # emails or tokens, so redacting first would change the hash of every
        # message containing one: existing rows would stop matching, each
        # recurring error would fork into a new issue with occurrence_count
        # reset, and `_emit_new_critical` would re-fire for errors already
        # triaged. The fingerprint is a one-way 16-char hash and is never
        # persisted as text, so deriving it from the raw message leaks nothing.
        fingerprint = compute_fingerprint(source, error_type, fingerprint_key or message)

        # PII redaction at the persistence boundary. Exception messages,
        # tracebacks, and context dicts routinely carry request-body content.
        # (`request_path` / `request_method` are structured + safe.)
        _redacted = apply_to_logger_row(message=message, details=context, traceback=tb)
        message = _redacted.message
        context = _redacted.details
        tb = _redacted.traceback

        ctx_json = json.dumps(context or {}, default=str)

        try:
            cursor = await self._db.execute(
                "SELECT id, state FROM error_logs WHERE fingerprint = ? LIMIT 1",
                (fingerprint,),
            )
            existing = await cursor.fetchone()

            if existing:
                eid = existing["id"] if hasattr(existing, "keys") else existing[0]
                estate = existing["state"] if hasattr(existing, "keys") else existing[1]
                new_state = estate
                reopened = False
                if estate in _AUTO_REOPEN_STATES:
                    new_state = "active"
                    reopened = True
                await self._db.execute(
                    """UPDATE error_logs SET
                       occurrence_count = occurrence_count + ?,
                       last_seen_at = ?,
                       state = ?,
                       traceback = CASE WHEN ? != '' THEN ? ELSE traceback END,
                       context = CASE WHEN ? != '{}' THEN ? ELSE context END,
                       message = ?,
                       timestamp = ?
                       WHERE id = ?""",
                    (occurrences, now, new_state, tb, tb, ctx_json, ctx_json, message, now, eid),
                )
                await self._db.commit()
                if reopened:
                    await self._emit_reopen(eid, fingerprint, source, estate)
                return eid

            cursor = await self._db.execute(
                """INSERT INTO error_logs
                   (timestamp, level, source, message, error_type, traceback,
                    context, request_method, request_path, status_code, created_at,
                    state, fingerprint, occurrence_count, first_seen_at, last_seen_at, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (now, level, source, message, error_type, tb, ctx_json,
                 request_method, request_path, status_code, now,
                 "active", fingerprint, occurrences, now, now, "[]"),
            )
            await self._db.commit()
            new_id = cursor.lastrowid or 0
            # First occurrence of a CRITICAL fingerprint fires a high-importance
            # activity event so the existing background-work toaster surfaces
            # it immediately. ERROR-level new fingerprints are silent to avoid
            # spamming the toast stream (60+ active errors is normal).
            if new_id and level.upper() == "CRITICAL":
                await self._emit_new_critical(new_id, fingerprint, source, message)
            return new_id
        except Exception:
            log.debug("log_error failed", exc_info=True)
            return 0

    async def _emit_new_critical(self, eid: int, fp: str, source: str, message: str) -> None:
        if self._activity is None:
            return
        try:
            log_fn = getattr(self._activity, "log", None)
            if log_fn is None:
                return
            preview = (message or "")[:120]
            res = log_fn(
                category="system",
                action="error_log_new_critical",
                summary=f"NEW critical error in {source}: {preview}",
                details={"error_id": eid, "fingerprint": fp, "source": source, "level": "CRITICAL"},
                importance="high",
            )
            if hasattr(res, "__await__"):
                await res
        except Exception:
            log.debug("emit_new_critical failed", exc_info=True)

    async def _emit_reopen(self, eid: int, fp: str, source: str, prior: str) -> None:
        if self._activity is None:
            return
        try:
            log_fn = getattr(self._activity, "log", None)
            if log_fn is None:
                return
            res = log_fn(
                category="system",
                action="error_log_reopened",
                summary=f"Error auto-reopened: {source} (was {prior})",
                details={"error_id": eid, "fingerprint": fp, "source": source, "prior_state": prior},
                importance="high",
            )
            if hasattr(res, "__await__"):
                await res
        except Exception:
            log.debug("emit_reopen failed", exc_info=True)

    async def log_exception(
        self,
        exc: Exception,
        *,
        source: str = "",
        context: dict[str, Any] | None = None,
        request_method: str = "",
        request_path: str = "",
        status_code: int = 500,
    ) -> int:
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        return await self.log_error(
            message=str(exc),
            source=source,
            error_type=type(exc).__name__,
            tb=tb,
            context=context,
            request_method=request_method,
            request_path=request_path,
            status_code=status_code,
        )

    # ─── Query ──────────────────────────────────────────────────────

    def _error_filter(
        self,
        *,
        level: str = "",
        source: str = "",
        resolved: bool | None = None,
        state: str = "",
        since: str = "",
        fingerprint: str = "",
        error_type: str = "",
        request_path: str = "",
    ) -> tuple[str, list[Any]] | None:
        """WHERE clause shared by the page query and its COUNT.

        Returns None when ``state`` is not a known state, so both callers
        answer with an empty result instead of scanning the table.
        """
        clauses: list[str] = []
        params: list[Any] = []
        if level:
            clauses.append("level = ?")
            params.append(level.upper())
        if source:
            clauses.append("source LIKE ?")
            params.append(f"%{source}%")
        if state:
            if state not in VALID_STATES:
                return None
            clauses.append("state = ?")
            params.append(state)
        elif resolved is not None:
            if resolved:
                clauses.append("state IN ('resolved', 'verified', 'wontfix')")
            else:
                clauses.append("state IN ('active', 'acknowledged', 'snoozed')")
        if since:
            clauses.append("timestamp >= ?")
            params.append(since)
        if fingerprint:
            # Exact match — fingerprints are deterministic sha256[:16].
            clauses.append("fingerprint = ?")
            params.append(fingerprint)
        if error_type:
            # Exact match — error_type is a class name from type(exc).__name__.
            clauses.append("error_type = ?")
            params.append(error_type)
        if request_path:
            # Substring match for partial paths ("/api/career" matches
            # "/api/career/listings/from-url" and "/api/career/applications").
            clauses.append("request_path LIKE ?")
            params.append(f"%{request_path}%")
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return where, params

    async def count_errors(
        self,
        *,
        level: str = "",
        source: str = "",
        resolved: bool | None = None,
        state: str = "",
        since: str = "",
        fingerprint: str = "",
        error_type: str = "",
        request_path: str = "",
    ) -> int:
        """True total for the same filter ``get_errors`` pages over."""
        filtered = self._error_filter(
            level=level, source=source, resolved=resolved, state=state,
            since=since, fingerprint=fingerprint, error_type=error_type,
            request_path=request_path,
        )
        if filtered is None:
            return 0
        where, params = filtered
        rows = await self._db_read.execute_fetchall(
            f"SELECT COUNT(*) AS n FROM error_logs{where}", params,
        )
        if not rows:
            return 0
        first = rows[0]
        raw = first["n"] if hasattr(first, "keys") else first[0]
        return int(raw or 0)

    async def get_errors(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        level: str = "",
        source: str = "",
        resolved: bool | None = None,
        state: str = "",
        since: str = "",
        fingerprint: str = "",
        error_type: str = "",
        request_path: str = "",
    ) -> list[dict]:
        filtered = self._error_filter(
            level=level, source=source, resolved=resolved, state=state,
            since=since, fingerprint=fingerprint, error_type=error_type,
            request_path=request_path,
        )
        if filtered is None:
            return []
        where, params = filtered
        query = f"SELECT * FROM error_logs{where} ORDER BY last_seen_at DESC, timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        rows = await self._db_read.execute_fetchall(query, params)
        return [self._row_to_dict(row) for row in rows]

    async def get_error(self, error_id: int) -> dict | None:
        cursor = await self._db_read.execute(
            "SELECT * FROM error_logs WHERE id = ?", (error_id,),
        )
        row = await cursor.fetchone()
        return self._row_to_dict(row) if row else None

    def _row_to_dict(self, row: Any) -> dict:
        d = dict(row)
        try:
            d["notes"] = json.loads(d.get("notes") or "[]")
        except Exception:
            d["notes"] = []
        return d

    # ─── State transitions ──────────────────────────────────────────

    async def acknowledge_error(self, error_id: int, *, by: str = "user", note: str = "") -> bool:
        return await self._transition(
            error_id, "acknowledged",
            extra={"acknowledged_at": datetime.now(UTC).isoformat(), "acknowledged_by": by},
            note_text=note, note_kind="acknowledged", actor=by,
        )

    async def snooze_error(self, error_id: int, *, hours: float, by: str = "user", note: str = "") -> bool:
        if hours <= 0:
            return False
        until = (datetime.now(UTC) + timedelta(hours=hours)).isoformat()
        return await self._transition(
            error_id, "snoozed",
            extra={"snoozed_until": until},
            note_text=note or f"Snoozed for {hours}h",
            note_kind="snoozed", actor=by,
        )

    async def resolve_error(self, error_id: int, *, by: str = "user", note: str = "") -> bool:
        return await self._transition(
            error_id, "resolved",
            extra={"resolved_at": datetime.now(UTC).isoformat(), "resolved_by": by, "resolved": 1},
            note_text=note, note_kind="resolved", actor=by,
        )

    async def verify_error(self, error_id: int) -> bool:
        return await self._transition(
            error_id, "verified",
            extra={"verified_at": datetime.now(UTC).isoformat()},
            note_text="Auto-promoted to verified (no recurrence)",
            note_kind="verified", actor="system",
        )

    async def wontfix_error(self, error_id: int, *, reason: str, by: str = "user") -> bool:
        if not reason or not reason.strip():
            return False
        return await self._transition(
            error_id, "wontfix",
            extra={"resolved": 1},
            note_text=reason, note_kind="wontfix", actor=by,
        )

    async def unsnooze_error(self, error_id: int) -> bool:
        # Honest contract — only snoozed rows can be unsnoozed.
        # Without this gate the route's "not snoozed" 404 contract is a lie
        # because _transition's bare WHERE id = ? UPDATE returns rowcount=1
        # regardless of current state. The route docstring promises a 404;
        # the workflow test locks the promise; engine enforces it here.
        try:
            cursor = await self._db.execute(
                "SELECT state FROM error_logs WHERE id = ?", (error_id,),
            )
            row = await cursor.fetchone()
            if not row:
                return False
            current = row["state"] if hasattr(row, "keys") else row[0]
            if current != "snoozed":
                return False
        except Exception:
            log.debug("unsnooze state-check failed", exc_info=True)
            return False
        return await self._transition(
            error_id, "active",
            extra={"snoozed_until": ""},
            note_text="Snooze expired", note_kind="unsnoozed", actor="system",
        )

    async def add_note(self, error_id: int, *, text: str, by: str = "user") -> bool:
        if not text or not text.strip():
            return False
        return await self._append_note(error_id, text=text, kind="note", actor=by)

    async def link_fix(self, error_id: int, *, link_type: str, link_url: str, by: str = "user") -> bool:
        if not link_url or not link_url.strip():
            return False
        if link_type not in {"commit", "decision", "pr", "url"}:
            link_type = "url"
        try:
            cursor = await self._db.execute(
                "UPDATE error_logs SET link_url = ?, link_type = ? WHERE id = ?",
                (link_url, link_type, error_id),
            )
            await self._db.commit()
            # Honest contract — return False when the id didn't match,
            # so the route can 404. Without this, link_fix silently
            # claimed success on nonexistent rows.
            if (cursor.rowcount or 0) == 0:
                return False
            await self._append_note(error_id, text=f"Linked {link_type}: {link_url}", kind="link", actor=by)
            return True
        except Exception:
            log.debug("link_fix failed", exc_info=True)
            return False

    async def _transition(
        self,
        error_id: int,
        new_state: str,
        *,
        extra: dict[str, Any] | None = None,
        note_text: str = "",
        note_kind: str = "",
        actor: str = "user",
    ) -> bool:
        if new_state not in VALID_STATES:
            return False
        try:
            sets = ["state = ?"]
            values: list[Any] = [new_state]
            for k, v in (extra or {}).items():
                sets.append(f"{k} = ?")
                values.append(v)
            values.append(error_id)
            cursor = await self._db.execute(
                f"UPDATE error_logs SET {', '.join(sets)} WHERE id = ?",
                values,
            )
            await self._db.commit()
            ok = (cursor.rowcount or 0) > 0
            if ok and (note_text or note_kind):
                await self._append_note(error_id, text=note_text, kind=note_kind or "transition", actor=actor)
            return ok
        except Exception:
            log.debug("transition failed", exc_info=True)
            return False

    async def _append_note(self, error_id: int, *, text: str, kind: str, actor: str) -> bool:
        try:
            cursor = await self._db.execute(
                "SELECT notes FROM error_logs WHERE id = ?", (error_id,),
            )
            row = await cursor.fetchone()
            if not row:
                return False
            raw = row["notes"] if hasattr(row, "keys") else row[0]
            try:
                notes = json.loads(raw or "[]")
                if not isinstance(notes, list):
                    notes = []
            except Exception:
                notes = []
            notes.append({
                "at": datetime.now(UTC).isoformat(),
                "by": actor,
                "kind": kind,
                "text": text,
            })
            await self._db.execute(
                "UPDATE error_logs SET notes = ? WHERE id = ?",
                (json.dumps(notes), error_id),
            )
            await self._db.commit()
            return True
        except Exception:
            log.debug("append_note failed", exc_info=True)
            return False

    # ─── Bulk + maintenance ─────────────────────────────────────────

    async def resolve_all(self) -> int:
        now = datetime.now(UTC).isoformat()
        cursor = await self._db.execute(
            """UPDATE error_logs
               SET state = 'resolved', resolved = 1, resolved_at = ?, resolved_by = 'user'
               WHERE state IN ('active', 'acknowledged')""",
            (now,),
        )
        await self._db.commit()
        return cursor.rowcount or 0

    async def resolve_by_fingerprint(
        self,
        fingerprint: str,
        *,
        by: str = "user",
        note: str = "",
        link_url: str = "",
        link_type: str = "",
    ) -> dict:
        """Bulk-resolve every active/acknowledged row matching a fingerprint.

        Closes the recurring housekeeping gap: when an architectural fix
        ships (e.g. ``_async_delegate_to_subagent`` 2026-05-27), every
        ``error_logs`` row hashed by that fingerprint is stale. The user
        had only two options before this method: click each row's
        ``/resolve`` button one-at-a-time, OR call ``/resolve-all``
        which nukes EVERY active row (including unrelated fresh ones).

        Returns ``{count, fingerprint, ids: [...]}`` where ``count`` is
        the number of rows transitioned. Snoozed rows are NOT touched
        (the user explicitly deferred them); wontfix and already-resolved
        rows are similarly skipped (idempotent).

        When ``link_url`` is non-empty, the link is attached to every
        affected row so the user can trace the fix (commit hash, PR
        URL, decision doc) per-row later. ``note`` text is appended to
        each row's note log via the standard ``_append_note`` path.
        """
        if not fingerprint or not fingerprint.strip():
            return {"count": 0, "fingerprint": "", "ids": []}

        # Find candidate rows first so we can attach link/note per-row
        # AND return the affected ids (UI can highlight what changed).
        cursor = await self._db_read.execute(
            """SELECT id FROM error_logs
               WHERE fingerprint = ? AND state IN ('active', 'acknowledged')""",
            (fingerprint,),
        )
        rows = await cursor.fetchall()
        ids = [r["id"] if hasattr(r, "keys") else r[0] for r in rows]
        if not ids:
            return {"count": 0, "fingerprint": fingerprint, "ids": []}

        # Single UPDATE — atomic state transition for every matching row.
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            """UPDATE error_logs
               SET state = 'resolved', resolved = 1,
                   resolved_at = ?, resolved_by = ?
               WHERE fingerprint = ? AND state IN ('active', 'acknowledged')""",
            (now, by, fingerprint),
        )

        # Optional fix link + per-row note. Failures swallowed at debug
        # (the resolve transition is the load-bearing action; auxiliary
        # link/note enrichment is best-effort).
        if link_url and link_url.strip():
            safe_link_type = link_type if link_type in {"commit", "decision", "pr", "url"} else "url"
            try:
                await self._db.execute(
                    """UPDATE error_logs
                       SET link_url = ?, link_type = ?
                       WHERE fingerprint = ? AND id IN (""" + ",".join("?" * len(ids)) + ")",
                    (link_url, safe_link_type, fingerprint, *ids),
                )
            except Exception:
                log.debug("bulk link attach failed for fingerprint=%s", fingerprint, exc_info=True)

        if note and note.strip():
            for rid in ids:
                try:
                    await self._append_note(rid, text=note, kind="resolution", actor=by)
                except Exception:
                    log.debug("bulk note append failed for id=%s", rid, exc_info=True)

        await self._db.commit()
        return {"count": len(ids), "fingerprint": fingerprint, "ids": ids}

    async def expire_snoozes(self) -> int:
        now = datetime.now(UTC).isoformat()
        cursor = await self._db.execute(
            "SELECT id FROM error_logs WHERE state = 'snoozed' AND snoozed_until != '' AND snoozed_until <= ?",
            (now,),
        )
        rows = await cursor.fetchall()
        count = 0
        for row in rows:
            rid = row["id"] if hasattr(row, "keys") else row[0]
            if await self.unsnooze_error(rid):
                count += 1
        return count

    async def promote_to_verified(self, *, after_hours: float = 24.0) -> int:
        cutoff = (datetime.now(UTC) - timedelta(hours=after_hours)).isoformat()
        cursor = await self._db.execute(
            """SELECT id FROM error_logs
               WHERE state = 'resolved'
                 AND resolved_at != ''
                 AND resolved_at <= ?
                 AND last_seen_at <= resolved_at""",
            (cutoff,),
        )
        rows = await cursor.fetchall()
        count = 0
        for row in rows:
            rid = row["id"] if hasattr(row, "keys") else row[0]
            if await self.verify_error(rid):
                count += 1
        return count

    async def delete_old(
        self,
        older_than_days: int = 30,
        states: tuple[str, ...] | list[str] | None = None,
    ) -> int:
        """Delete closed rows whose ``last_seen_at`` predates the window.

        ``states`` narrows WHICH closed states are deletable — the recurring
        heartbeat sweep passes ``(resolved, verified)`` so it never deletes
        ``wontfix`` rows, which carry a standing user suppression that would
        be silently undone on the error's next recurrence. Open states
        (active/acknowledged/snoozed) are never deletable regardless of what
        the caller passes: deleting open work is not retention, it is data
        loss. Default (``None``) keeps the manual endpoint's original
        behavior: all three closed states.
        """
        requested = states if states is not None else _CLOSED_STATES
        allowed = [s for s in requested if s in _CLOSED_STATES]
        if not allowed:
            return 0
        placeholders = ", ".join("?" for _ in allowed)
        cursor = await self._db.execute(
            f"""DELETE FROM error_logs
               WHERE state IN ({placeholders})
                 AND last_seen_at < datetime('now', ? || ' days')""",
            (*allowed, f"-{older_than_days}"),
        )
        await self._db.commit()
        return cursor.rowcount or 0

    # ─── Stats ──────────────────────────────────────────────────────

    async def get_stats(self) -> dict:
        rows = await self._db_read.execute_fetchall(
            """SELECT
                 COUNT(*) AS total,
                 SUM(CASE WHEN state IN ('active', 'acknowledged', 'snoozed') THEN 1 ELSE 0 END) AS unresolved,
                 SUM(CASE WHEN state = 'active'       THEN 1 ELSE 0 END) AS active,
                 SUM(CASE WHEN state = 'acknowledged' THEN 1 ELSE 0 END) AS acknowledged,
                 SUM(CASE WHEN state = 'snoozed'      THEN 1 ELSE 0 END) AS snoozed,
                 SUM(CASE WHEN state = 'resolved'     THEN 1 ELSE 0 END) AS resolved,
                 SUM(CASE WHEN state = 'verified'     THEN 1 ELSE 0 END) AS verified,
                 SUM(CASE WHEN state = 'wontfix'      THEN 1 ELSE 0 END) AS wontfix,
                 SUM(CASE WHEN level = 'ERROR'    THEN 1 ELSE 0 END) AS errors,
                 SUM(CASE WHEN level = 'WARNING'  THEN 1 ELSE 0 END) AS warnings,
                 SUM(CASE WHEN level = 'CRITICAL' THEN 1 ELSE 0 END) AS critical
               FROM error_logs""",
        )
        row = rows[0] if rows else None
        base = {
            "total": 0, "unresolved": 0, "active": 0, "acknowledged": 0,
            "snoozed": 0, "resolved": 0, "verified": 0, "wontfix": 0,
            "errors": 0, "warnings": 0, "critical": 0,
        }
        if not row:
            return {**base, "top_sources": [], "hourly_rate": 0}

        source_rows = await self._db_read.execute_fetchall(
            """SELECT source, COUNT(*) AS count
               FROM error_logs
               WHERE state IN ('active', 'acknowledged')
               GROUP BY source ORDER BY count DESC LIMIT 10""",
        )
        top_sources = [{"source": r["source"], "count": r["count"]} for r in source_rows]

        rate_rows = await self._db_read.execute_fetchall(
            "SELECT COUNT(*) AS count FROM error_logs WHERE last_seen_at >= datetime('now', '-1 hour')",
        )
        hourly_rate = rate_rows[0]["count"] if rate_rows else 0

        return {
            **{k: (row[k] or 0) for k in base},
            "top_sources": top_sources,
            "hourly_rate": hourly_rate,
        }
