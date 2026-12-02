"""Activity Logger — centralized event collector for deep agent awareness.

Every service in AgntSpace emits structured events here. The logger:
1. Writes important events to agent observations (markdown)
2. Buffers all events in memory for daily summaries
3. Provides get_daily_summary() for the memory/reflection pipeline
4. Tracks feedback signals (approval, rejection, correction, silence)
5. Maintains mechanical counters for user behavior analysis
6. Detects silence/absence patterns
7. Tracks agent predictions vs outcomes

This closes the observability gap: tool calls, subagent dispatches,
LLM errors, knowledge changes, contract enforcement, and user patterns
all become visible to the agent's reflection and memory consolidation.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from agntspace.infra.pii_redaction import apply_to_logger_row
from agntspace.infra.timezone import local_today, now_local

if TYPE_CHECKING:
    from agntspace.journal.service import JournalService
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)

# Fallback values used when the activity-logging skill config is unavailable.
_FALLBACK_SECTION_MAP: dict[str, str] = {  # arch:deterministic — fallback when activity-logging skill config/activity.yaml is unavailable; primary source is the YAML
    "chat": "Observations",
    "tool": "Tool Activity",
    "dispatch": "Subagent Activity",
    "llm": "System Health",
    "contract": "System Health",
    "queue": "System Health",
    "knowledge": "Knowledge Changes",
    "trust": "Observations",
    "memory": "Observations",
    "system": "Observations",
    "user": "User Patterns",
    "user_override": "User Patterns",
    "feedback": "Observations",
    "prediction": "Observations",
    "career": "User Patterns",  # career-coach + facts edits surface as user activity
}

_FALLBACK_SILENCE_THRESHOLDS: dict[str, int] = {  # arch:deterministic — fallback when activity-logging skill config/activity.yaml is unavailable
    "no_chat": 48,
    "no_journal": 72,
    "no_activity": 72,
}

_FALLBACK_CATEGORY_ORDER: list[str] = [  # arch:deterministic — fallback when activity-logging skill config/activity.yaml is unavailable
    "chat", "tool", "dispatch", "knowledge", "feedback",
    "user_override",
    "llm", "contract", "queue", "trust", "memory",
    "prediction", "user", "system",
]


def _load_activity_config(skill_loader: SkillLoader | None) -> dict | None:
    """Load activity.yaml from the activity-logging skill."""
    if not skill_loader:
        return None
    try:
        return skill_loader.load_skill_config_file("activity-logging", "activity.yaml")
    except Exception:
        return None


@dataclass
class ActivityEvent:
    """A structured event from any service."""

    category: str  # chat, tool, dispatch, llm, knowledge, contract, trust, memory, queue, system, user, feedback, prediction
    action: str  # verb: invoked, failed, blocked, dispatched, extracted, etc.
    summary: str  # human-readable one-liner
    details: dict = field(default_factory=dict)
    timestamp: str = ""
    importance: str = "medium"  # low, medium, high
    correlation_id: str = ""  # shared across every event in a causal chain

    def __post_init__(self) -> None:
        if not self.timestamp:
            from agntspace.infra.timezone import format_iso_local
            self.timestamp = format_iso_local(datetime.now(UTC))


@dataclass
class Prediction:
    """A tracked prediction the agent made about the user."""

    id: str
    prediction: str  # what the agent predicted
    context: str  # why it predicted this
    made_at: str  # ISO date
    outcome: str = ""  # what actually happened
    resolved_at: str = ""  # when outcome was observed
    correct: bool | None = None  # True/False/None(pending)


class ActivityLogger:
    """Centralized event collector that bridges all services to the observation pipeline.

    Beyond event logging, provides:
    - Feedback signal tracking (approval/rejection/correction rates)
    - Mechanical counters for behavior analysis (no LLM needed)
    - Silence/absence detection
    - Agent prediction tracking (predict → observe → learn)
    """

    # Recall Floor GAP 4 — the activity_events table. Low-importance events
    # never reach the indexed observations markdown (only medium/high do), so
    # without this they evaporate from the buffer at midnight and are never
    # recallable. This persists EVERY event (structured, queryable — like the
    # decision_log) so the retrieval floor can surface recent low events.
    _EVENTS_SCHEMA = (
        "CREATE TABLE IF NOT EXISTS activity_events ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  ts TEXT NOT NULL,"
        "  category TEXT NOT NULL,"
        "  action TEXT NOT NULL,"
        "  summary TEXT NOT NULL,"
        "  importance TEXT NOT NULL,"
        "  correlation_id TEXT,"
        "  details TEXT"
        ");"
        "CREATE INDEX IF NOT EXISTS idx_activity_ts ON activity_events(ts);"
        "CREATE INDEX IF NOT EXISTS idx_activity_importance ON activity_events(importance);"
        # Per-file provenance joins activity_events by correlation scope
        # (vault/file_provenance.py) — without this index every provenance
        # lookup table-scans 100k+ rows.
        "CREATE INDEX IF NOT EXISTS idx_activity_correlation"
        "  ON activity_events(correlation_id);"
        # D2 — cross-process last-activity timestamps. The multiplexed
        # deployment runs web/worker/scheduler as separate processes; the
        # in-memory silence timestamps set in the web process are invisible to
        # the scheduler that runs outreach. This tiny KV table is the shared
        # source of truth so silence detection works across the process split.
        "CREATE TABLE IF NOT EXISTS activity_state ("
        "  key TEXT PRIMARY KEY,"
        "  value TEXT NOT NULL,"
        "  updated_at TEXT NOT NULL"
        ");"
    )

    def __init__(
        self,
        journal: JournalService | None = None,
        skill_loader: SkillLoader | None = None,
        db: object | None = None,
    ) -> None:
        self._journal = journal
        # Recall Floor GAP 4 — optional aiosqlite connection for activity_events.
        # None (tests, minimal installs) → buffer/markdown only, as before.
        self._db = db
        self._events_initialized = False
        self._buffer: list[ActivityEvent] = []
        self._buffer_date: str = ""
        self._counts: dict[str, int] = {}  # category → count for current day

        # Load config from skill YAML, fall back to hardcoded defaults
        cfg = _load_activity_config(skill_loader)
        self._section_map: dict[str, str] = (
            cfg.get("section_map") if cfg and isinstance(cfg.get("section_map"), dict) else None
        ) or _FALLBACK_SECTION_MAP
        self._silence_thresholds: dict[str, int] = (
            cfg.get("silence_thresholds") if cfg and isinstance(cfg.get("silence_thresholds"), dict) else None
        ) or _FALLBACK_SILENCE_THRESHOLDS
        self._category_order: list[str] = (
            cfg.get("category_order") if cfg and isinstance(cfg.get("category_order"), list) else None
        ) or _FALLBACK_CATEGORY_ORDER

        # ── Feedback tracking ──
        self._feedback: dict[str, list[dict]] = {
            "approvals": [],
            "rejections": [],
            "corrections": [],
        }
        self._feedback_date: str = ""

        # ── Mechanical counters (no LLM needed) ──
        self._counters: dict[str, int | float] = {
            "chat_messages_today": 0,
            "tool_calls_today": 0,
            "dispatches_today": 0,
            "memory_approved": 0,
            "memory_rejected": 0,
            "contract_blocks": 0,
            "llm_errors": 0,
            "triples_extracted": 0,
            "user_words_today": 0,  # rough engagement measure
        }

        # ── Silence detection ──
        self._last_user_chat: str = ""  # ISO datetime of last user message
        self._last_journal_write: str = ""  # ISO datetime of last journal entry
        self._last_user_activity: str = ""  # ISO datetime of any user action

        # ── Prediction tracking ──
        self._predictions: list[Prediction] = []

    # ── Core event logging ──

    def log(
        self,
        category: str,
        action: str,
        summary: str,
        details: dict | None = None,
        importance: str = "medium",
        correlation_id: str | None = None,
    ) -> None:
        """Log a structured activity event.

        correlation_id is inherited from the current async context if not
        passed explicitly, so events inside a causal chain (chat turn,
        channel message, cron) automatically carry the same ID.
        """
        event = self._make_event(category, action, summary, details, importance, correlation_id)
        self._persist_event(event)
        self._publish_event(event)

    async def log_durable(
        self,
        category: str,
        action: str,
        summary: str,
        details: dict | None = None,
        importance: str = "medium",
        correlation_id: str | None = None,
    ) -> None:
        """Commit an audit event before admitting an action that depends on it."""
        if self._db is None:
            raise RuntimeError("Activity audit database unavailable")
        event = self._make_event(category, action, summary, details, importance, correlation_id)
        await self._insert_event(event)
        self._publish_event(event)

    def _make_event(
        self,
        category: str,
        action: str,
        summary: str,
        details: dict | None = None,
        importance: str = "medium",
        correlation_id: str | None = None,
    ) -> ActivityEvent:
        # Pick up the context-var correlation ID unless caller passed one
        if correlation_id is None:
            try:
                from agntspace.activity.decisions import current_correlation_id
                correlation_id = current_correlation_id()
            except Exception:
                correlation_id = ""

        # When an event is emitted inside a provider/runtime attempt, attach
        # the same identifier-only call graph used by costs and Agent Runs.
        # This deliberately excludes prompts, outputs, credentials and raw
        # provider payloads.  A dedicated namespace avoids collisions with
        # existing event details supplied by callers.
        try:
            from agntspace.llm.attribution import current_inference_attribution_details

            inference = current_inference_attribution_details()
        except Exception:
            inference = {}
        if inference:
            details = {**(details or {}), "inference": inference}

        # PII redaction at the persistence boundary. `summary` + `details`
        # are free-form and flow into BOTH the agent observations file and
        # the in-memory buffer behind /api/activity/recent.
        _redacted = apply_to_logger_row(message=summary, details=details)
        summary = _redacted.message
        details = _redacted.details

        return ActivityEvent(
            category=category,
            action=action,
            summary=summary,
            details=details or {},
            importance=importance,
            correlation_id=correlation_id or "",
        )

    def _publish_event(self, event: ActivityEvent) -> None:
        category, importance, summary = event.category, event.importance, event.summary
        # Buffer management — reset on date change (local time boundary)
        today = local_today()
        if today != self._buffer_date:
            self._buffer.clear()
            self._counts.clear()
            self._reset_daily_counters()
            self._buffer_date = today

        self._buffer.append(event)
        self._counts[category] = self._counts.get(category, 0) + 1

        # Update mechanical counters
        self._update_counters(event)

        # Write to agent observations file for medium/high importance
        if importance in ("medium", "high") and self._journal:
            section = self._section_map.get(category, "Observations")
            ts = now_local().strftime("%H:%M")
            tag = f"[{category}]"
            marker = " **!!**" if importance == "high" else ""
            line = f"- {ts} {tag} — {summary}{marker}"
            from agntspace.activity.decisions import uncounted_mutations

            try:
                # A record of the work, not the work: it must not make a run
                # that did nothing look like it changed something.
                with uncounted_mutations():
                    self._journal._append_to_agent_section(section, line)
            except Exception:
                log.debug("Failed to write activity to observations", exc_info=True)

    # ── Recall Floor GAP 4 — activity_events persistence + recall ──────────

    async def initialize_events(self) -> None:
        """Create the activity_events table. Safe to call repeatedly. No-op
        when no db is wired (tests / minimal installs)."""
        if self._events_initialized or self._db is None:
            self._events_initialized = True
            return
        try:
            await self._db.executescript(self._EVENTS_SCHEMA)  # type: ignore[attr-defined]
            await self._db.commit()  # type: ignore[attr-defined]
            self._events_initialized = True
        except Exception:
            log.debug("activity_events: table init failed", exc_info=True)

    def _persist_event(self, event: ActivityEvent) -> None:
        """Schedule an async insert of one event (fire-and-forget). Mirrors the
        DecisionLogger.record_sync pattern — log() is sync, so the write rides
        an event-loop task and never blocks the caller. No-op without a db or a
        running loop. Never raises."""
        if self._db is None:
            return
        try:
            import asyncio  # noqa: PLC0415
            asyncio.get_running_loop().create_task(self._insert_event_async(event))
        except RuntimeError:
            pass  # no running loop (sync construction) — buffer/markdown still hold it

    async def _insert_event_async(self, event: ActivityEvent) -> None:
        try:
            await self._insert_event(event)
        except Exception:
            log.debug("activity_events: insert failed", exc_info=True)

    async def _insert_event(self, event: ActivityEvent) -> None:
        import json as _json

        if not self._events_initialized:
            await self.initialize_events()
        await self._db.execute(  # type: ignore[attr-defined]
            "INSERT INTO activity_events "
            "(ts, category, action, summary, importance, correlation_id, details) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                now_local().isoformat(),
                event.category, event.action, event.summary, event.importance,
                event.correlation_id or "",
                _json.dumps(event.details) if event.details else None,
            ),
        )
        await self._db.commit()  # type: ignore[attr-defined]

    # ── D2 (2026-07-09): cross-process activity state ──────────────────────
    #
    # The multiplexed deployment runs web/worker/scheduler as SEPARATE
    # processes, each with its OWN in-memory ActivityLogger. record_user_activity
    # fires in the WEB process (user chats) while get_silence_status runs in the
    # SCHEDULER process (heartbeat → outreach), whose in-memory timestamps stay
    # empty → silence detection never fired. Persist to the shared audit.db so
    # the scheduler can load the web process's activity.

    _STATE_KEYS = ("last_user_chat", "last_journal_write", "last_user_activity")  # arch:deterministic — structural activity_state row keys (DB identifiers), not tunable strategy

    def _persist_activity_state(self, key: str, value: str) -> None:
        """Fire-and-forget upsert of one activity-state key (mirrors
        _persist_event). No-op without a db or a running loop; never raises."""
        if self._db is None:
            return
        try:
            import asyncio  # noqa: PLC0415
            asyncio.get_running_loop().create_task(self._upsert_state_async(key, value))
        except RuntimeError:
            pass  # no running loop (sync construction) — in-memory still holds it

    async def _upsert_state_async(self, key: str, value: str) -> None:
        try:
            if not self._events_initialized:
                await self.initialize_events()
            await self._db.execute(  # type: ignore[attr-defined]
                "INSERT INTO activity_state (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (key, value, now_local().isoformat()),
            )
            await self._db.commit()  # type: ignore[attr-defined]
        except Exception:
            log.debug("activity_state: upsert failed", exc_info=True)

    async def native_failover_cooldowns(
        self, failed_target: str, authorized_targets: tuple[str, ...], seconds: int,
    ) -> tuple[str, ...]:
        """Remember the failed target and read recent failures across server processes."""
        import json

        if self._db is None:
            raise RuntimeError("Activity audit database unavailable")
        if not self._events_initialized:
            await self.initialize_events()
        prefix = "native_failover_failure:"
        await self._db.execute(
            "INSERT INTO activity_state(key, value, updated_at) VALUES (?, '', strftime('%Y-%m-%d %H:%M:%f', 'now')) "
            "ON CONFLICT(key) DO UPDATE SET updated_at = excluded.updated_at",
            (prefix + failed_target,),
        )
        await self._db.commit()
        async with self._db.execute(
            "SELECT candidate.value FROM json_each(?) AS candidate "
            "JOIN activity_state AS state ON state.key = ? || candidate.value "
            "WHERE state.updated_at > strftime('%Y-%m-%d %H:%M:%f', 'now', ?)",
            (json.dumps(authorized_targets), prefix, f"-{seconds} seconds"),
        ) as cursor:
            return tuple(row[0] for row in await cursor.fetchall())

    async def load_activity_state(self) -> None:
        """Refresh the in-memory last-activity timestamps from the shared store.
        The SCHEDULER process calls this before get_silence_status so silence
        detection sees the WEB process's activity. Keeps whichever value is
        LATER (an empty in-memory string sorts before any ISO timestamp), so a
        process with fresher local state never regresses. Never raises."""
        if self._db is None:
            return
        try:
            if not self._events_initialized:
                await self.initialize_events()
            cur = await self._db.execute(  # type: ignore[attr-defined]
                "SELECT key, value FROM activity_state WHERE key IN (?, ?, ?)",
                self._STATE_KEYS,
            )
            rows = await cur.fetchall()
            stored = {r[0]: r[1] for r in rows}
            self._last_user_chat = max(self._last_user_chat, stored.get("last_user_chat", ""))
            self._last_journal_write = max(self._last_journal_write, stored.get("last_journal_write", ""))
            self._last_user_activity = max(self._last_user_activity, stored.get("last_user_activity", ""))
        except Exception:
            log.debug("activity_state: load failed", exc_info=True)

    async def get_high_importance_events_stored(
        self, limit: int = 10, *, since_ts: str = "",
    ) -> list[ActivityEvent]:
        """Today's high-importance events from the SHARED activity_events store
        (cross-process). The sync get_high_importance_events reads only THIS
        process's in-memory buffer, so the scheduler's outreach never saw
        web-process events (LLM failures, contract blocks). Falls back to the
        in-memory buffer when no db is wired; returns [] on query error.

        ``since_ts`` (ISO timestamp) narrows the window further: only events
        AFTER that instant, still bounded to today. The outreach heads-up
        passes its last-delivered watermark here so the same events are never
        re-announced every cooldown window (2026-08-13). ISO-8601 strings
        compare lexicographically, so ``max(day, since_ts)`` picks the later
        bound without parsing."""
        if self._db is None:
            events = self.get_high_importance_events()
            if since_ts:
                events = [e for e in events if e.timestamp > since_ts]
            return events
        try:
            if not self._events_initialized:
                await self.initialize_events()
            day = local_today()
            since = max(day, since_ts) if since_ts else day
            cur = await self._db.execute(  # type: ignore[attr-defined]
                "SELECT category, action, summary, importance, correlation_id, ts "
                "FROM activity_events WHERE importance='high' AND ts > ? "
                "ORDER BY id DESC LIMIT ?",
                (since, limit),
            )
            rows = await cur.fetchall()
            return [
                ActivityEvent(
                    category=r[0], action=r[1], summary=r[2],
                    importance=r[3], correlation_id=r[4] or "", timestamp=r[5],
                )
                for r in rows
            ]
        except Exception:
            log.debug("activity_events: high-importance query failed", exc_info=True)
            return []

    async def prune_events(self, *, max_age_days: int = 90, max_rows: int = 100_000) -> int:
        """Bound activity_events growth — it's append-only and HIGHER-volume than
        decision_log (every event, incl. routine low ones), so unlike the
        decision_log it would grow without limit. Deletes rows older than
        max_age_days, then trims to the most-recent max_rows. Returns rows
        deleted. Fail-soft; no-op without a db. Mirrors DecisionLogger.prune."""
        if self._db is None:
            return 0
        from datetime import timedelta  # noqa: PLC0415
        deleted = 0
        try:
            cutoff = (now_local() - timedelta(days=max(1, max_age_days))).isoformat()
            cur = await self._db.execute(  # type: ignore[attr-defined]
                "DELETE FROM activity_events WHERE ts < ?", (cutoff,),
            )
            deleted += cur.rowcount or 0
            cur = await self._db.execute(  # type: ignore[attr-defined]
                "DELETE FROM activity_events WHERE id NOT IN ("
                "SELECT id FROM activity_events ORDER BY id DESC LIMIT ?)",
                (max(1, max_rows),),
            )
            deleted += cur.rowcount or 0
            await self._db.commit()  # type: ignore[attr-defined]
        except Exception:
            log.debug("activity_events: prune failed", exc_info=True)
        return deleted

    async def query_events(
        self,
        *,
        since_iso: str,
        actions: list[str],
        categories: tuple[str, ...] = ("user",),
        limit: int = 5000,
    ) -> list[dict]:
        """Stored events of the given ``actions`` and ``categories`` since
        ``since_iso``, oldest first, each ``{ts, action, details}``. The
        routine suggester's read: every importance, across days. The store
        keeps only the newest rows, so how far back this reaches depends on
        the vault's volume. Returns [] when the store cannot be read."""
        if self._db is None or not actions or not categories:
            return []
        import json as _json  # noqa: PLC0415

        a_marks = ",".join("?" for _ in actions)
        c_marks = ",".join("?" for _ in categories)
        try:
            cur = await self._db.execute(  # type: ignore[attr-defined]
                f"SELECT ts, action, details FROM activity_events WHERE ts >= ? AND action IN ({a_marks}) "
                f"AND category IN ({c_marks}) ORDER BY ts ASC LIMIT ?",
                (since_iso, *actions, *categories, max(1, limit)),
            )
            rows = await cur.fetchall()
        except Exception:
            log.debug("activity_events: query_events failed", exc_info=True)
            return []
        out: list[dict] = []
        for ts, action, details in rows:
            try:
                parsed = _json.loads(details) if details else {}
            except ValueError:
                parsed = {}
            out.append({"ts": ts, "action": action, "details": parsed if isinstance(parsed, dict) else {}})
        return out

    async def query_recent_events(
        self,
        *,
        hours: int = 168,
        importance: str = "low",
        limit: int = 5,
        query: str = "",
    ) -> list[dict]:
        """Recent activity events for the recall floor (GAP 4). Returns rows
        whose summary/category/action match any query token (>3 chars), most
        recent first, each tagged with a ``_recency`` signal in [0,1]. ``query``
        empty → recent events regardless of content. Fail-soft → [] on any error.
        """
        if self._db is None:
            return []
        from datetime import timedelta  # noqa: PLC0415
        since = (now_local() - timedelta(hours=max(1, hours))).isoformat()
        try:
            cur = await self._db.execute(  # type: ignore[attr-defined]
                "SELECT ts, category, action, summary, importance, correlation_id, details "
                "FROM activity_events WHERE importance = ? AND ts >= ? "
                "ORDER BY ts DESC LIMIT 500",
                (importance, since),
            )
            rows = await cur.fetchall()
        except Exception:
            log.debug("activity_events: query failed", exc_info=True)
            return []
        tokens = [t for t in re.findall(r"\w+", (query or "").lower()) if len(t) > 3]
        out: list[dict] = []
        newest = rows[0][0] if rows else since
        for ts, category, action, summary, imp, corr, details in rows:
            hay = f"{category} {action} {summary}".lower()
            if tokens and not any(t in hay for t in tokens):
                continue
            # Recency in [0,1]: 1.0 for the newest row, decaying over the window.
            try:
                age_h = (datetime.fromisoformat(newest) - datetime.fromisoformat(ts)).total_seconds() / 3600.0
                recency = max(0.0, 1.0 - age_h / max(1, hours))
            except Exception:
                recency = 0.7
            # H3 (2026-07-20): surface the stored details JSON — consumers
            # like the briefing's news-keepers line need the counts the
            # summary prose doesn't carry. Fail-open to {} on junk.
            import json as _json  # noqa: PLC0415
            try:
                details_obj = _json.loads(details) if details else {}
                if not isinstance(details_obj, dict):
                    details_obj = {}
            except (ValueError, TypeError):
                details_obj = {}
            out.append({
                "ts": ts, "category": category, "action": action, "summary": summary,
                "importance": imp, "correlation_id": corr, "_recency": recency,
                "details": details_obj,
            })
            if len(out) >= max(1, limit):
                break
        return out

    def _update_counters(self, event: ActivityEvent) -> None:
        """Update mechanical counters from an event (no LLM needed)."""
        cat = event.category
        action = event.action

        if cat == "chat":
            self._counters["chat_messages_today"] += 1
            # Track word count for engagement measurement
            word_count = event.details.get("user_words", 0)
            if word_count:
                self._counters["user_words_today"] += word_count
        elif cat == "tool":
            self._counters["tool_calls_today"] += 1
        elif cat == "dispatch":
            self._counters["dispatches_today"] += 1
        elif cat == "llm" and action == "error":
            self._counters["llm_errors"] += 1
        elif cat == "contract" and action == "blocked":
            self._counters["contract_blocks"] += 1
        elif cat == "knowledge" and action == "extracted":
            count = event.details.get("count", 1)
            self._counters["triples_extracted"] += count

    def _reset_daily_counters(self) -> None:
        """Reset counters that are per-day."""
        for key in ("chat_messages_today", "tool_calls_today", "dispatches_today",
                     "llm_errors", "contract_blocks", "triples_extracted",
                     "user_words_today"):
            self._counters[key] = 0

    # ── Feedback tracking ──

    def record_feedback(
        self,
        feedback_type: str,
        context: str,
        details: dict | None = None,
    ) -> None:
        """Record explicit user feedback.

        Args:
            feedback_type: "approval", "rejection", or "correction"
            context: What was approved/rejected/corrected (e.g., "memory entry about health")
            details: Additional structured data
        """
        today = local_today()
        if today != self._feedback_date:
            # Archive yesterday's feedback to counters before clearing
            self._feedback = {"approvals": [], "rejections": [], "corrections": []}
            self._feedback_date = today

        entry = {
            "context": context,
            "details": details or {},
            "timestamp": now_local().strftime("%H:%M"),
        }

        if feedback_type == "approval":
            self._feedback["approvals"].append(entry)
            self._counters["memory_approved"] += 1
            self.log("feedback", "approved", context, details, importance="low")
        elif feedback_type == "rejection":
            self._feedback["rejections"].append(entry)
            self._counters["memory_rejected"] += 1
            self.log("feedback", "rejected", context, details, importance="medium")
        elif feedback_type == "correction":
            self._feedback["corrections"].append(entry)
            self.log("feedback", "corrected", context, details, importance="high")

    def get_feedback_summary(self) -> dict:
        """Get today's feedback summary for behavior analysis."""
        approved = len(self._feedback.get("approvals", []))
        rejected = len(self._feedback.get("rejections", []))
        corrected = len(self._feedback.get("corrections", []))
        total = approved + rejected + corrected
        return {
            "approved": approved,
            "rejected": rejected,
            "corrected": corrected,
            "total": total,
            "approval_rate": approved / total if total > 0 else None,
            "corrections": [c["context"] for c in self._feedback.get("corrections", [])],
            "rejections": [r["context"] for r in self._feedback.get("rejections", [])],
        }

    # ── Silence / absence detection ──

    def record_user_activity(self, activity_type: str = "chat") -> None:
        """Record that the user did something (updates silence tracking)."""
        now = datetime.now(UTC).isoformat()
        self._last_user_activity = now
        self._persist_activity_state("last_user_activity", now)  # D2: cross-process
        if activity_type == "chat":
            self._last_user_chat = now
            self._persist_activity_state("last_user_chat", now)
        elif activity_type == "journal":
            self._last_journal_write = now
            self._persist_activity_state("last_journal_write", now)

    def get_silence_status(self) -> dict:
        """Check for user silence/absence patterns.

        Returns hours since last activity and silence flags.
        """
        now = datetime.now(UTC)
        result: dict = {"flags": []}

        def _hours_since(iso_str: str) -> float | None:
            if not iso_str:
                return None
            try:
                last = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
                if last.tzinfo is None:
                    last = last.replace(tzinfo=UTC)
                return (now - last).total_seconds() / 3600
            except Exception:
                return None

        chat_hours = _hours_since(self._last_user_chat)
        journal_hours = _hours_since(self._last_journal_write)
        activity_hours = _hours_since(self._last_user_activity)

        result["hours_since_chat"] = chat_hours
        result["hours_since_journal"] = journal_hours
        result["hours_since_activity"] = activity_hours

        # Silence flags (thresholds from activity-logging skill config)
        chat_thresh = self._silence_thresholds.get("no_chat", 48)
        journal_thresh = self._silence_thresholds.get("no_journal", 72)
        activity_thresh = self._silence_thresholds.get("no_activity", 72)
        if chat_hours and chat_hours > chat_thresh:
            result["flags"].append(f"no_chat_{chat_thresh}h")
        if journal_hours and journal_hours > journal_thresh:
            result["flags"].append(f"no_journal_{journal_thresh}h")
        if activity_hours and activity_hours > activity_thresh:
            result["flags"].append(f"no_activity_{activity_thresh}h")

        return result

    # ── Prediction tracking ──

    def record_prediction(self, prediction_id: str, prediction: str, context: str = "") -> None:
        """Record an agent prediction for later validation.

        Args:
            prediction_id: Unique ID (e.g., "briefing_format_2026-04-10")
            prediction: What the agent predicts (e.g., "User will prefer shorter briefing")
            context: Why (e.g., "User skipped last 3 detailed briefings")
        """
        self._predictions.append(Prediction(
            id=prediction_id,
            prediction=prediction,
            context=context,
            made_at=local_today(),
        ))
        self.log("prediction", "made", f"{prediction}", {"id": prediction_id}, importance="low")

    def resolve_prediction(self, prediction_id: str, outcome: str, correct: bool) -> None:
        """Record the outcome of a prediction.

        Args:
            prediction_id: The prediction to resolve
            outcome: What actually happened
            correct: Whether the prediction was right
        """
        for p in self._predictions:
            if p.id == prediction_id and p.correct is None:
                p.outcome = outcome
                p.correct = correct
                p.resolved_at = local_today()
                importance = "low" if correct else "medium"
                self.log("prediction", "resolved",
                         f"{'Correct' if correct else 'Wrong'}: {p.prediction} → {outcome}",
                         {"id": prediction_id, "correct": correct},
                         importance=importance)
                return

    def get_prediction_accuracy(self) -> dict:
        """Get prediction accuracy stats."""
        resolved = [p for p in self._predictions if p.correct is not None]
        correct = sum(1 for p in resolved if p.correct)
        pending = sum(1 for p in self._predictions if p.correct is None)
        total = len(resolved)
        return {
            "total_resolved": total,
            "correct": correct,
            "wrong": total - correct,
            "pending": pending,
            "accuracy": correct / total if total > 0 else None,
            "recent_wrong": [
                {"prediction": p.prediction, "outcome": p.outcome, "date": p.made_at}
                for p in reversed(resolved)
                if not p.correct
            ][:5],
        }

    # ── Counters access ──

    def get_counters(self) -> dict[str, int | float]:
        """Get current mechanical counter values."""
        return dict(self._counters)

    # ── Daily summary for memory pipeline ──

    def get_daily_summary(self, date: str | None = None) -> str:
        """Structured activity summary for memory engine consumption.

        Returns organized text by category with counts, highlights,
        feedback signals, and silence status.
        """
        today = local_today()
        if not date:
            date = today

        # For today: use the rich in-memory buffer
        if date == today and self._buffer:
            return self._summarize_buffer()

        # For past dates: read from the observations file
        if self._journal:
            obs = self._journal.get_agent_observations(date)
            if obs:
                return obs.content

        return ""

    def _summarize_buffer(self) -> str:
        """Build a structured summary from the in-memory event buffer."""
        if not self._buffer:
            return ""

        # Group events by category
        by_category: dict[str, list[ActivityEvent]] = {}
        for event in self._buffer:
            by_category.setdefault(event.category, []).append(event)

        parts: list[str] = []

        # Stats header
        total = len(self._buffer)
        high_count = sum(1 for e in self._buffer if e.importance == "high")
        stats = f"**Activity: {total} events"
        if high_count:
            stats += f" ({high_count} high-importance)"
        stats += "**\n"
        parts.append(stats)

        # Category ordering (from activity-logging skill config)
        for cat in self._category_order:
            events = by_category.get(cat)
            if not events:
                continue

            section = self._section_map.get(cat, "Other")
            parts.append(f"\n### {section} ({len(events)} events)")

            high = [e for e in events if e.importance == "high"]
            medium = [e for e in events if e.importance == "medium"]
            low_count = sum(1 for e in events if e.importance == "low")

            for e in high:
                parts.append(f"- **{e.action}**: {e.summary}")
                if e.details:
                    key_details = ", ".join(f"{k}={v}" for k, v in list(e.details.items())[:5])
                    parts.append(f"  ({key_details})")

            for e in medium:
                parts.append(f"- {e.action}: {e.summary}")

            if low_count:
                parts.append(f"- ({low_count} routine events)")

        # Append feedback summary
        fb = self.get_feedback_summary()
        if fb["total"] > 0:
            parts.append("\n### Feedback Signals")
            parts.append(f"- Approved: {fb['approved']}, Rejected: {fb['rejected']}, Corrections: {fb['corrected']}")
            if fb["approval_rate"] is not None:
                parts.append(f"- Approval rate: {fb['approval_rate']:.0%}")
            for c in fb["corrections"]:
                parts.append(f"- Correction: {c}")
            for r in fb["rejections"]:
                parts.append(f"- Rejection: {r}")

        # Append silence status
        silence = self.get_silence_status()
        if silence["flags"]:
            parts.append("\n### Silence Flags")
            for flag in silence["flags"]:
                parts.append(f"- {flag}")

        # Append prediction accuracy
        pred = self.get_prediction_accuracy()
        if pred["total_resolved"] > 0:
            parts.append("\n### Prediction Accuracy")
            parts.append(f"- {pred['correct']}/{pred['total_resolved']} correct ({pred['accuracy']:.0%})")
            for w in pred["recent_wrong"]:
                parts.append(f"- Wrong: predicted '{w['prediction']}', actual '{w['outcome']}'")

        return "\n".join(parts)

    def get_event_counts(self, date: str | None = None) -> dict[str, int]:
        """Quick stats: {category: count} for a date."""
        today = local_today()
        if not date or date == today:
            return dict(self._counts)
        return {}

    def get_high_importance_events(self, date: str | None = None) -> list[ActivityEvent]:
        """Get only high-importance events for a date (for reflection pipeline)."""
        today = local_today()
        if not date or date == today:
            return [e for e in self._buffer if e.importance == "high"]
        return []

    def get_recent_events(
        self,
        since_iso: str | None = None,
        categories: list[str] | None = None,
        min_importance: str = "medium",
        limit: int = 50,
    ) -> list[ActivityEvent]:
        """Return events from today's buffer matching the filters.

        Used by the UI's background-work toast poller. Defaults to medium+
        importance so the user only sees events worth surfacing.
        """
        importance_rank = {"low": 0, "medium": 1, "high": 2}
        min_rank = importance_rank.get(min_importance, 1)
        cat_set = set(categories) if categories else None
        out: list[ActivityEvent] = []
        for ev in self._buffer:
            if importance_rank.get(ev.importance, 1) < min_rank:
                continue
            if cat_set and ev.category not in cat_set:
                continue
            if since_iso and ev.timestamp <= since_iso:
                continue
            out.append(ev)
        # Newest last so the UI can iterate in chronological order
        return out[-limit:]

    def get_relationship_context(self) -> str:
        """Get a compact context string for injection into the agent's system prompt.

        Includes: today's counters, feedback summary, silence flags, prediction accuracy.
        Updated every prompt rebuild (5s mtime check).
        """
        lines = []

        # Counters
        c = self._counters
        if c.get("chat_messages_today", 0):
            lines.append(f"Today: {c['chat_messages_today']} chats, {c['tool_calls_today']} tools, {c['dispatches_today']} dispatches")

        # Feedback
        fb = self.get_feedback_summary()
        if fb["total"] > 0:
            lines.append(f"Feedback: {fb['approved']} approved, {fb['rejected']} rejected, {fb['corrected']} corrections")

        # Silence
        silence = self.get_silence_status()
        if silence["flags"]:
            lines.append(f"Silence: {', '.join(silence['flags'])}")

        # Prediction accuracy
        pred = self.get_prediction_accuracy()
        if pred["total_resolved"] > 0:
            lines.append(f"Predictions: {pred['accuracy']:.0%} accuracy ({pred['total_resolved']} resolved)")

        # User overrides today (signals where the user corrected agent decisions)
        overrides = [e for e in self._buffer if e.category == "user_override"]
        if overrides:
            lines.append(f"User overrides today: {len(overrides)} (last: {overrides[-1].summary})")

        return "\n".join(lines) if lines else ""
