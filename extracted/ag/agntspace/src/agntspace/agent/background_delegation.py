"""Background subagent delegation — detached dispatch with conversational re-entry.

Hermes-borrow (v0.18 shipped background fan-out delegation), re-implemented
from the idea only — no code copied. ``delegate_to_subagent(background=true)``
returns a handle immediately; the dispatch runs as an asyncio task in the
process that owns the chat turn; the result re-enters the conversation as a
new assistant turn on whatever surface owns it (web chat WS push / channel
send). N spawns from one turn share a ``group_id`` (the turn's correlation
id). Completed members consolidate into an immutable notification batch;
spawns arriving after a batch was sealed form another batch.

Durable rows live in ``background_delegations`` on automation.db — this
module owns its DDL (process_registry.py pattern). In-memory asyncio.Task
handles die with the process by design; a boot sweep marks orphaned rows
``interrupted`` and delivers the interrupted note. Never blind re-run — a
retried conversational dispatch duplicates side effects (this is also why
the work queue is deliberately NOT the substrate here: infinite retry,
payload dedup, and LLM-health deferral are all wrong for "the user asked
for this now in chat").

Accountability (Rule 17): every detached span opens its own
``correlation_scope(new_correlation_id("bgtask"))``, records the parent
turn's correlation id on the row, installs a ScopeMutations counter, and
emits matched ``delegation_started`` / ``delegation_completed`` /
``delegation_failed`` activity events — which the existing background-
activity toast poller renders in the UI with zero extra wiring.

Strategy knobs (Rule 12) live in
``defaults/skills/_meta/background-delegation/config/delegation.yaml``.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

from agntspace.activity.decisions import (
    correlation_scope,
    current_correlation_id,
    install_scope_mutations,
    new_correlation_id,
    reset_scope_mutations,
)
from agntspace.channels.destination import destination_from_conversation
from agntspace.channels.outbound import STATELESS_TEXT_CHANNELS
from agntspace.infra.i18n import t

log = logging.getLogger(__name__)

NOTIFICATION_JOB_TYPE = "delegation_notification"

# The historical group_id column is the immutable delivery key. New batches
# get unique keys and retain their actual turn/group in parent_group_id.
_NOTIFICATION_DDL = """
CREATE TABLE IF NOT EXISTS background_delegation_notifications (
    group_id TEXT PRIMARY KEY,
    parent_group_id TEXT NOT NULL DEFAULT '',
    conversation_id TEXT NOT NULL,
    message TEXT NOT NULL,
    provenance TEXT NOT NULL,
    memory_saved INTEGER NOT NULL DEFAULT 0,
    accepted INTEGER NOT NULL DEFAULT 0,
    lease_owner TEXT NOT NULL DEFAULT '',
    lease_until REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
)
"""

# arch:deterministic — safety-net defaults when the skill YAML is missing or
# malformed. The YAML at _meta/background-delegation/config/delegation.yaml
# is the tunable source of truth; these mirror its shipped values.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — safety net when skill YAML unavailable; canonical knobs in _meta/background-delegation/config/delegation.yaml
    "enabled": True,
    "max_concurrent": 3,
    "max_per_turn": 5,
    "task_timeout_seconds": 900,
    "retention_days": 30,
    "consolidate_fanout": True,
    "result_preview_chars": 500,
    "notification_retry_seconds": 30,
}

_CONFIG_TTL_SECONDS = 60.0

_TERMINAL_STATUSES = ("completed", "failed", "cancelled", "interrupted")  # arch:deterministic — status state machine, structural not tunable

_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS background_delegations (
    id                    TEXT PRIMARY KEY,
    group_id              TEXT NOT NULL,
    parent_correlation_id TEXT NOT NULL DEFAULT '',
    correlation_id        TEXT NOT NULL DEFAULT '',
    agent_name            TEXT NOT NULL,
    task                  TEXT NOT NULL,
    context               TEXT NOT NULL DEFAULT '',
    conversation_id       TEXT NOT NULL DEFAULT '',
    surface_kind          TEXT NOT NULL DEFAULT 'web',
    channel               TEXT NOT NULL DEFAULT '',
    chat_id               TEXT NOT NULL DEFAULT '',
    status                TEXT NOT NULL DEFAULT 'pending',
    created_at            TEXT NOT NULL,
    started_at            TEXT NOT NULL DEFAULT '',
    completed_at          TEXT NOT NULL DEFAULT '',
    duration_ms           INTEGER NOT NULL DEFAULT 0,
    input_tokens          INTEGER NOT NULL DEFAULT 0,
    output_tokens         INTEGER NOT NULL DEFAULT 0,
    result_content        TEXT NOT NULL DEFAULT '',
    error                 TEXT NOT NULL DEFAULT '',
    notified              INTEGER NOT NULL DEFAULT 0
)
""".strip()

_INDEX_DDLS = (  # arch:deterministic — SQL DDL, structural schema not strategy
    "CREATE INDEX IF NOT EXISTS idx_bg_deleg_group ON background_delegations(group_id)",
    "CREATE INDEX IF NOT EXISTS idx_bg_deleg_status ON background_delegations(status)",
    "CREATE INDEX IF NOT EXISTS idx_bg_deleg_created ON background_delegations(created_at)",
)

_ROW_COLUMNS = (
    "id, group_id, parent_correlation_id, correlation_id, agent_name, task, "
    "context, conversation_id, surface_kind, channel, chat_id, status, "
    "created_at, started_at, completed_at, duration_ms, input_tokens, "
    "output_tokens, result_content, error, notified"
)


def _utcnow() -> str:
    return datetime.now(UTC).isoformat()


def parse_surface(conversation_id: str) -> tuple[str, str, str]:
    """Derive (surface_kind, channel, chat_id) from a conversation id.

    Channel conversations use the ``channel-{channel}-{chat_id}`` id shape
    (main.py handle_channel_message); everything else is web chat. Captured
    AT SPAWN so re-entry targeting never depends on re-parsing later.
    """
    destination = destination_from_conversation(conversation_id)
    if destination:
        return "channel", destination.channel, destination.chat_id
    return "web", "", ""


class BackgroundDelegationService:
    """Owns the background_delegations table + in-flight asyncio handles."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        *,
        orchestrator: Any = None,
        conversations: Any = None,
        channels: Any = None,
        activity: Any = None,
        decisions: Any = None,
        skill_loader: Any = None,
        ws_push: Any = None,
        report_queue: Any = None,
        text_delivery: Any = None,
        owns_channels: bool = True,
    ) -> None:
        self._db = db
        self._orchestrator = orchestrator
        self._conversations = conversations
        self._channels = channels
        self._activity = activity
        self._decisions = decisions
        self._skill_loader = skill_loader
        # async callable (conversation_id: str, payload: dict) -> None;
        # injected by main.py from the chat-socket registry to avoid an
        # import cycle between agent/ and api/websocket/.
        self._ws_push = ws_push
        self._report_queue = report_queue
        self._text_delivery = text_delivery
        self._owns_channels = owns_channels
        self._channel_relay_task: asyncio.Task | None = None
        self._batch_lock = asyncio.Lock()
        self._handles: dict[str, asyncio.Task] = {}
        self._config_cache: dict[str, Any] | None = None
        self._config_loaded_at = 0.0

    # ── schema ────────────────────────────────────────────────────────

    async def init_schema(self) -> None:
        """Idempotently create the table + indexes. Safe on every boot."""
        await self._db.execute(_TABLE_DDL)
        await self._db.execute(_NOTIFICATION_DDL)
        # Additive migration: pre-outbox delegation rows have no batch, while
        # old outbox keys and queued {group_id: ...} payloads remain valid.
        for table, columns in (
            ("background_delegations", {"notification_id": "TEXT NOT NULL DEFAULT ''"}),
            ("background_delegation_notifications", {
                "parent_group_id": "TEXT NOT NULL DEFAULT ''",
                "lease_owner": "TEXT NOT NULL DEFAULT ''", "lease_until": "REAL NOT NULL DEFAULT 0",
            }),
        ):
            cursor = await self._db.execute(f"PRAGMA table_info({table})")
            present = {row[1] for row in await cursor.fetchall()}
            for column, declaration in columns.items():
                if column not in present:
                    try:
                        await self._db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")
                    except Exception:
                        # Another process can apply the same additive boot migration.
                        cursor = await self._db.execute(f"PRAGMA table_info({table})")
                        if column not in {row[1] for row in await cursor.fetchall()}:
                            raise
        for ddl in _INDEX_DDLS:
            await self._db.execute(ddl)
        # Before batch IDs existed, the outbox's group_id was also its turn
        # key. Associate only the task IDs actually captured in that payload.
        await self._db.execute(
            "UPDATE background_delegations SET notification_id = "
            "(SELECT n.group_id FROM background_delegation_notifications n "
            "JOIN json_each(n.provenance, '$.task_ids') task ON task.value = background_delegations.id "
            "WHERE n.parent_group_id = '' LIMIT 1) "
            "WHERE notification_id = '' AND EXISTS "
            "(SELECT 1 FROM background_delegation_notifications n "
            "JOIN json_each(n.provenance, '$.task_ids') task ON task.value = background_delegations.id "
            "WHERE n.parent_group_id = '')",
        )
        await self._db.commit()

    # ── config (Rule 12: strategy in skill YAML) ──────────────────────

    def config(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._config_cache is not None and now - self._config_loaded_at < _CONFIG_TTL_SECONDS:
            return self._config_cache
        merged = dict(_FALLBACK_CONFIG)
        try:
            if self._skill_loader is not None:
                raw = self._skill_loader.load_skill_config_file(
                    "background-delegation", "delegation.yaml"
                )
                if isinstance(raw, dict):
                    block = raw.get("delegation", raw)
                    if isinstance(block, dict):
                        merged.update({k: v for k, v in block.items() if k in _FALLBACK_CONFIG})
        except Exception:
            log.debug("background-delegation config load failed; using fallback", exc_info=True)
        self._config_cache = merged
        self._config_loaded_at = now
        return merged

    # ── spawn ─────────────────────────────────────────────────────────

    def running_count(self) -> int:
        return sum(1 for h in self._handles.values() if not h.done())

    async def spawn(
        self,
        *,
        agent_name: str,
        task: str,
        context: str = "",
        conversation_id: str = "",
    ) -> dict:
        """Validate + insert row + detach the dispatch. Returns a handle dict.

        Validation (agent exists/active, caps) happens HERE, synchronously in
        the calling turn, so a bad delegation errors in the chat — never in
        the void. The contract gate for ``delegate_task`` already ran at the
        tool boundary (Agent._execute_tool pre-check) and runs again inside
        Orchestrator.dispatch; the detached span adds no new bypass.
        """
        cfg = self.config()
        if not cfg.get("enabled", True):
            return {"error": "Background delegation is disabled (background-delegation skill config)."}
        if self._orchestrator is None:
            return {"error": "Orchestrator not available."}

        agent_def = self._orchestrator.agents.get(agent_name)
        if agent_def is None:
            return {"error": f"Unknown subagent: {agent_name}. Call list_subagents to discover names."}
        if getattr(agent_def, "status", "active") != "active":
            return {"error": f"Subagent '{agent_name}' is not active."}

        max_concurrent = int(cfg.get("max_concurrent", 3))
        if self.running_count() >= max_concurrent:
            return {
                "error": (
                    f"Too many background delegations running ({self.running_count()}/"
                    f"{max_concurrent}). Wait for one to finish (list_delegations) or "
                    "run this one synchronously (background=false)."
                )
            }

        parent_corr = current_correlation_id() or ""
        # Every spawn from the same turn shares this cap/consolidation key,
        # including spawns arriving after an earlier notification was sealed.
        group_id = parent_corr or new_correlation_id("bggroup")

        cursor = await self._db.execute(
            "SELECT COUNT(*) FROM background_delegations WHERE group_id = ?", (group_id,)
        )
        row = await cursor.fetchone()
        group_size = int(row[0]) if row else 0
        max_per_turn = int(cfg.get("max_per_turn", 5))
        if group_size >= max_per_turn:
            return {
                "error": (
                    f"Fan-out cap reached: {group_size}/{max_per_turn} background "
                    "delegations already spawned from this turn."
                )
            }

        task_id = f"bg-{uuid.uuid4().hex[:10]}"
        from agntspace.llm.budget_ownership import current_budget_ownership

        project_id = current_budget_ownership().project_id
        surface_kind, channel, chat_id = parse_surface(conversation_id)
        now = _utcnow()
        await self._db.execute(
            "INSERT INTO background_delegations "
            "(id, group_id, parent_correlation_id, agent_name, task, context, "
            " conversation_id, surface_kind, channel, chat_id, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
            (task_id, group_id, parent_corr, agent_name, task, context,
             conversation_id, surface_kind, channel, chat_id, now),
        )
        await self._db.commit()

        if self._decisions is not None:
            with contextlib.suppress(Exception):
                await self._decisions.record(
                    actor="main",
                    action_type="dispatch_background",
                    action_target=agent_name,
                    contract_action="delegate_task",
                    triggered_by="chat_tool",
                    rationale=f"Background delegation spawned: {task[:160]}",
                    details={"task_id": task_id, "group_id": group_id,
                             "conversation_id": conversation_id},
                )

        handle = asyncio.create_task(
            self._run_task(task_id=task_id, group_id=group_id, agent_name=agent_name,
                           task=task, context=context, project_id=project_id),
            name=f"bg-delegation-{task_id}",
        )
        self._handles[task_id] = handle
        handle.add_done_callback(lambda _t, tid=task_id: self._handles.pop(tid, None))

        return {
            "task_id": task_id,
            "group_id": group_id,
            "status": "running",
            "agent_name": agent_name,
            "note": (
                "Delegation dispatched in the background. The result will re-enter "
                "this conversation as a new message when it finishes — do NOT wait "
                "for it or poll; carry on with the user's request. Use "
                "list_delegations to check status if the user asks."
            ),
        }

    # ── detached execution ────────────────────────────────────────────

    async def _run_task(
        self, *, task_id: str, group_id: str, agent_name: str, task: str, context: str,
        project_id: str = "",
    ) -> None:
        cfg = self.config()
        timeout = float(cfg.get("task_timeout_seconds", 900))
        corr_id = new_correlation_id("bgtask")
        started = time.monotonic()
        with correlation_scope(corr_id):
            from agntspace.llm.budget_ownership import BudgetOwnership, budget_ownership_scope

            muts, mut_token = install_scope_mutations()
            try:
                await self._update_row(
                    task_id, status="running", started_at=_utcnow(), correlation_id=corr_id
                )
                self._log_activity(
                    "delegation_started",
                    f"Background delegation started: {agent_name}",
                    {"task_id": task_id, "group_id": group_id, "agent": agent_name,
                     "task": task[:200]},
                    importance="low",
                )
                # Shown live on /agent-runs: each tool the subagent calls is a step.
                from agntspace.agent_runs.recorder import track_run  # noqa: PLC0415
                async with track_run(
                    title=task.splitlines()[0][:120] if task.strip() else f"Background task for {agent_name}",
                    agent=agent_name, started_by="background delegation", kind="delegation",
                ):
                    with budget_ownership_scope(BudgetOwnership(
                        account_id="owner",
                        task_id=task_id,
                        project_id=project_id,
                        relationship="independent",
                    )):
                        result = await asyncio.wait_for(
                            self._orchestrator.dispatch(
                                agent_name=agent_name, task=task, context=context,
                                project_id=project_id,
                            ),
                            timeout=timeout,
                        )
                duration_ms = int((time.monotonic() - started) * 1000)
                await asyncio.shield(self._update_row(
                    task_id, status="completed", completed_at=_utcnow(),
                    duration_ms=duration_ms,
                    result_content=result.content or "",
                    input_tokens=int(getattr(result, "input_tokens", 0) or 0),
                    output_tokens=int(getattr(result, "output_tokens", 0) or 0),
                    guard_statuses=("pending", "running"),
                ))
                self._log_activity(
                    "delegation_completed",
                    f"Background delegation completed: {agent_name} ({duration_ms} ms)",
                    {"task_id": task_id, "group_id": group_id, "agent": agent_name,
                     "duration_ms": duration_ms, "mutations": muts.summary()},
                    importance="medium",
                )
            except asyncio.CancelledError:
                # cancel() already persisted the cancelled status (shielded);
                # this is the guard for direct task.cancel() callers.
                await asyncio.shield(self._update_row(
                    task_id, status="cancelled", completed_at=_utcnow(),
                    duration_ms=int((time.monotonic() - started) * 1000),
                    guard_statuses=("pending", "running"),
                ))
                raise
            except TimeoutError:
                await asyncio.shield(self._fail_row(
                    task_id, started, f"Timed out after {int(timeout)}s"
                ))
                self._log_activity(
                    "delegation_failed",
                    f"Background delegation timed out: {agent_name}",
                    {"task_id": task_id, "group_id": group_id, "agent": agent_name,
                     "timeout_seconds": timeout},
                    importance="high",
                )
            except Exception as e:  # noqa: BLE001 — never let a delegation crash escape
                await asyncio.shield(self._fail_row(task_id, started, f"{type(e).__name__}: {e}"))
                self._log_activity(
                    "delegation_failed",
                    f"Background delegation failed: {agent_name} — {type(e).__name__}",
                    {"task_id": task_id, "group_id": group_id, "agent": agent_name,
                     "error": str(e)[:500]},
                    importance="high",
                )
            finally:
                reset_scope_mutations(mut_token)
        # Delivery runs OUTSIDE the bgtask scope so the conversation write
        # is a plain internal persist (ConversationMemory is not vault-
        # writer-guarded), and outside the try so a cancelled task still
        # unblocks its group.
        with contextlib.suppress(Exception):
            await self._maybe_deliver_group(group_id)

    async def _fail_row(self, task_id: str, started: float, error: str) -> None:
        await self._update_row(
            task_id, status="failed", completed_at=_utcnow(),
            duration_ms=int((time.monotonic() - started) * 1000),
            error=error, guard_statuses=("pending", "running"),
        )

    async def _update_row(
        self, task_id: str, *, guard_statuses: tuple[str, ...] | None = None, **fields: Any
    ) -> bool:
        cols = ", ".join(f"{k} = ?" for k in fields)
        params: list[Any] = list(fields.values())
        sql = f"UPDATE background_delegations SET {cols} WHERE id = ?"
        params.append(task_id)
        if guard_statuses:
            sql += f" AND status IN ({', '.join('?' for _ in guard_statuses)})"
            params.extend(guard_statuses)
        cursor = await self._db.execute(sql, params)
        await self._db.commit()
        return (cursor.rowcount or 0) > 0

    # ── cancel ────────────────────────────────────────────────────────

    async def cancel(self, task_id: str) -> dict:
        row = await self.get(task_id)
        if row is None:
            return {"error": f"Unknown delegation: {task_id}"}
        if row["status"] in _TERMINAL_STATUSES:
            return {"task_id": task_id, "status": row["status"],
                    "note": "Already terminal — nothing to cancel."}
        changed = await self._update_row(
            task_id, status="cancelled", completed_at=_utcnow(),
            guard_statuses=("pending", "running"),
        )
        handle = self._handles.pop(task_id, None)
        if handle is not None and not handle.done():
            handle.cancel()
        if changed:
            self._log_activity(
                "delegation_cancelled",
                f"Background delegation cancelled: {row['agent_name']}",
                {"task_id": task_id, "group_id": row["group_id"]},
                importance="medium",
            )
            with contextlib.suppress(Exception):
                await self._maybe_deliver_group(row["group_id"])
        return {"task_id": task_id, "status": "cancelled"}

    # ── group delivery (persist-first re-entry) ──────────────────────

    async def _maybe_deliver_group(self, group_id: str) -> bool:
        """Capture immutable terminal membership; late spawns form a new batch.

        The single UPDATE seals exactly the rows visible when it runs. A
        later insert can neither enter that payload nor be marked notified
        by it. Reservations survive a crash before outbox creation.
        """
        async with self._batch_lock:
            return await self._capture_group(group_id)

    async def _capture_group(self, group_id: str) -> bool:
        notification_id = uuid.uuid4().hex
        await self._db.execute(
            "UPDATE background_delegations SET notification_id = ? "
            "WHERE group_id = ? AND notified = 0 AND notification_id = '' "
            "AND NOT EXISTS (SELECT 1 FROM background_delegations active "
            "WHERE active.group_id = ? AND active.status NOT IN "
            "('completed', 'failed', 'cancelled', 'interrupted'))",
            (notification_id, group_id, group_id),
        )
        await self._db.commit()
        cursor = await self._db.execute(
            "SELECT DISTINCT notification_id FROM background_delegations "
            "WHERE group_id = ? AND notified = 0 AND notification_id != ''",
            (group_id,),
        )
        batches = [row[0] for row in await cursor.fetchall()]
        delivered = False
        for batch_id in batches:
            delivered = await self._record_notification(batch_id, group_id) or delivered
        return delivered

    async def _record_notification(self, notification_id: str, group_id: str) -> bool:
        cursor = await self._db.execute(
            f"SELECT {_ROW_COLUMNS} FROM background_delegations WHERE notification_id = ? ORDER BY created_at",
            (notification_id,),
        )
        rows = [self._row_to_dict(r) for r in await cursor.fetchall()]
        if not rows:
            return False
        message = self._compose_message(rows)
        conversation_id = rows[0]["conversation_id"]
        provenance = {
            "kind": "background_delegation", "group_id": group_id,
            "task_ids": [r["id"] for r in rows], "agents": [r["agent_name"] for r in rows],
        }
        await self._db.execute(
            "INSERT OR IGNORE INTO background_delegation_notifications "
            "(group_id, parent_group_id, conversation_id, message, provenance, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (notification_id, group_id, conversation_id, message, json.dumps(provenance, sort_keys=True), _utcnow()),
        )
        await self._db.commit()
        destination = destination_from_conversation(conversation_id)
        owner_delivery = destination and destination.channel not in STATELESS_TEXT_CHANNELS
        if owner_delivery and self._report_queue is not None:
            # The outbox itself is this adapter's durable queue. Scheduling
            # a worker job would retry at a process that cannot ever send it.
            self._log_activity(
                "delegation_delivery_queued", "Background delegation result awaits its channel owner",
                {"group_id": group_id, "conversation_id": conversation_id}, importance="medium",
            )
            if self._owns_channels:
                with contextlib.suppress(Exception):
                    await self.deliver_notification({"notification_id": notification_id})
        elif self._report_queue is not None:
            await self._report_queue.enqueue(NOTIFICATION_JOB_TYPE, {"notification_id": notification_id})
            self._log_activity(
                "delegation_delivery_queued", "Background delegation result queued for delivery",
                {"group_id": group_id, "conversation_id": conversation_id}, importance="medium",
            )
        else:
            # Standalone callers keep immediate delivery, but failure never
            # consumes the intent; boot reconciliation can attempt it again.
            try:
                await self.deliver_notification({"notification_id": notification_id})
            except Exception:
                self._log_activity(
                    "delegation_delivery_failed", "Background delegation result awaits delivery",
                    {"group_id": group_id, "conversation_id": conversation_id}, importance="high",
                )
                return False
        # notified now means a durable delivery intent was recorded, not that
        # the provider accepted it. Accepted/failed state belongs to its job.
        await self._db.execute(
            "UPDATE background_delegations SET notified = 1 WHERE notification_id = ?", (notification_id,),
        )
        await self._db.commit()
        return True

    async def deliver_notification(self, payload: dict) -> dict:
        """Retry only persistence/transport; never rerun a completed specialist."""
        # group_id remains the physical outbox primary key for old queue
        # payloads; new payloads name it notification_id to distinguish batches.
        notification_id = payload.get("notification_id") or payload["group_id"]
        cursor = await self._db.execute(
            "SELECT conversation_id, message, provenance, memory_saved, accepted, parent_group_id "
            "FROM background_delegation_notifications WHERE group_id = ?", (notification_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise ValueError("Delegation delivery intent is missing")
        conversation_id, message, provenance, memory_saved, accepted, parent_group_id = row
        group_id = parent_group_id or notification_id
        if accepted:
            return {"ok": True, "group_id": group_id}
        destination = destination_from_conversation(conversation_id)
        if destination and destination.channel not in STATELESS_TEXT_CHANNELS and not self._owns_channels:
            # Compatibility for old jobs already routed to the worker: this
            # completes only the durable handoff, never remote acceptance.
            return {"ok": False, "delivery_status": "pending_channel_owner", "group_id": group_id}
        if not conversation_id or self._conversations is None:
            raise RuntimeError("Delegation conversation is unavailable; result retained")
        owner = uuid.uuid4().hex
        # Bound each provider operation below this crash-recovery lease.
        lease_seconds = 300  # arch:deterministic — delivery ownership fence
        cursor = await self._db.execute(
            "UPDATE background_delegation_notifications SET lease_owner = ?, lease_until = ? "
            "WHERE group_id = ? AND accepted = 0 AND lease_until < ?",
            (owner, time.time() + lease_seconds, notification_id, time.time()),
        )
        await self._db.commit()
        if cursor.rowcount != 1:
            raise RuntimeError("Delegation notification is already active")
        try:
            await self._deliver_claimed_notification(
                notification_id, owner, group_id, conversation_id, message, provenance, memory_saved,
            )
        finally:
            await self._db.execute(
                "UPDATE background_delegation_notifications SET lease_owner = '', lease_until = 0 "
                "WHERE group_id = ? AND lease_owner = ?", (notification_id, owner),
            )
            await self._db.commit()
        return {"ok": True, "group_id": group_id}

    async def _deliver_claimed_notification(
        self, notification_id: str, owner: str, group_id: str, conversation_id: str,
        message: str, provenance: str, memory_saved: int,
    ) -> None:
        if not memory_saved:
            message_id = uuid.uuid5(uuid.NAMESPACE_URL, f"delegation:{notification_id}").hex
            await self._conversations.add_message(
                conversation_id, "assistant", message, provenance=json.loads(provenance), message_id=message_id,
            )
            await self._db.execute(
                "UPDATE background_delegation_notifications SET memory_saved = 1 WHERE group_id = ?", (notification_id,),
            )
            await self._db.commit()
        # A sender suspended while persisting cannot resume using an expired
        # lease and send alongside its replacement.
        cursor = await self._db.execute(
            "UPDATE background_delegation_notifications SET lease_until = ? "
            "WHERE group_id = ? AND lease_owner = ? AND lease_until > ?",
            (time.time() + 300, notification_id, owner, time.time()),
        )
        await self._db.commit()
        if cursor.rowcount != 1:
            raise RuntimeError("Delegation notification ownership was lost")
        destination = destination_from_conversation(conversation_id)
        if destination:
            if self._text_delivery is not None and destination.channel in STATELESS_TEXT_CHANNELS:
                await self._text_delivery.send(f"delegation:{notification_id}", destination, message)
            else:
                if not self._owns_channels:
                    raise RuntimeError("Delegation awaits its connected channel owner; result retained")
                await asyncio.wait_for(
                    self._send_channel(destination.channel, destination.chat_id, message, thread_id=destination.thread_id),
                    timeout=240,  # arch:deterministic — bounded by the 300-second ownership lease
                )
        else:
            provenance_data = json.loads(provenance)
            await self._push_ws(conversation_id, group_id, [{"id": task_id} for task_id in provenance_data["task_ids"]])
        signal = getattr(self._conversations, "signal_ws_push", None)
        if callable(signal):
            with contextlib.suppress(Exception):
                await signal(conversation_id)
        cursor = await self._db.execute(
            "UPDATE background_delegation_notifications SET accepted = 1 "
            "WHERE group_id = ? AND lease_owner = ? AND lease_until > ?", (notification_id, owner, time.time()),
        )
        await self._db.commit()
        if cursor.rowcount != 1:
            raise RuntimeError("Delegation acknowledgement lost ownership; acceptance is uncertain")
        self._log_activity(
            "delegation_delivered", "Background delegation result delivered",
            {"group_id": group_id, "conversation_id": conversation_id,
             "surface": "channel" if destination else "web"}, importance="medium",
        )

    async def drain_channel_notifications(self) -> int:
        """Retry only saved connected-adapter notifications at their owner.

        This does not dispatch WorkQueue jobs or rerun background tasks.
        Worker jobs observe accepted state on their next normal retry.
        """
        if not self._owns_channels:
            return 0
        cursor = await self._db.execute(
            "SELECT group_id, conversation_id FROM background_delegation_notifications "
            "WHERE accepted = 0 AND lease_until < ? ORDER BY created_at", (time.time(),),
        )
        accepted = 0
        for notification_id, conversation_id in await cursor.fetchall():
            destination = destination_from_conversation(conversation_id)
            if not destination or destination.channel in STATELESS_TEXT_CHANNELS:
                continue
            try:
                await self.deliver_notification({"notification_id": notification_id})
                accepted += 1
            except Exception:
                log.warning("Background notification awaits connected channel %s", destination.channel)
        return accepted

    def start_channel_relay(self) -> None:
        if self._owns_channels and (self._channel_relay_task is None or self._channel_relay_task.done()):
            self._channel_relay_task = asyncio.create_task(self._channel_relay_loop())

    async def stop_channel_relay(self) -> None:
        if self._channel_relay_task is not None:
            self._channel_relay_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._channel_relay_task
            self._channel_relay_task = None

    async def _channel_relay_loop(self) -> None:
        while True:
            try:
                await self.drain_channel_notifications()
            except Exception:
                log.warning("Background channel notification relay failed; intents retained")
            await asyncio.sleep(max(1, float(self.config()["notification_retry_seconds"])))

    async def _push_ws(self, conversation_id: str, group_id: str, rows: list[dict]) -> None:
        if self._ws_push is None or not conversation_id:
            return
        try:
            await self._ws_push(conversation_id, {
                "type": "background_result",
                "group_id": group_id,
                "task_ids": [r["id"] for r in rows],
            })
        except Exception:
            log.debug("Background delegation WS push failed (no open socket?)", exc_info=True)

    async def _send_channel(self, channel_name: str, chat_id: str, message: str, *, thread_id: str = "") -> None:
        if self._channels is None or not channel_name or not chat_id:
            raise RuntimeError("Delegation channel is unavailable")
        channel = self._channels.get_channel(channel_name)
        if channel is None or not getattr(channel, "is_connected", False):
            raise RuntimeError("Delegation channel is disconnected")
        if thread_id:
            await channel.send_message(chat_id, message, thread_ts=thread_id)
        elif channel_name == "telegram":
            await channel.send_message(chat_id, message, raise_on_error=True)
        else:
            await channel.send_message(chat_id, message)

    def _compose_message(self, rows: list[dict]) -> str:
        def section(r: dict) -> str:
            task_preview = r["task"][:120] + ("…" if len(r["task"]) > 120 else "")
            if r["status"] == "completed":
                return t("delegation.section_ok", agent=r["agent_name"], task=task_preview) \
                    + "\n\n" + (r["result_content"] or "")
            if r["status"] == "interrupted":
                return t("delegation.section_interrupted", agent=r["agent_name"], task=task_preview)
            if r["status"] == "cancelled":
                return t("delegation.section_cancelled", agent=r["agent_name"], task=task_preview)
            return t("delegation.section_failed", agent=r["agent_name"], task=task_preview,
                     error=r["error"] or "unknown error")

        if len(rows) == 1:
            r = rows[0]
            if r["status"] == "completed":
                header = t("delegation.header_single", agent=r["agent_name"])
                return f"{header}\n\n{r['result_content'] or ''}"
            return section(rows[0])
        header = t("delegation.header_group", count=str(len(rows)))
        return header + "\n\n" + "\n\n---\n\n".join(section(r) for r in rows)

    # ── reads (Rule 20 + Rule 25 axis A) ─────────────────────────────

    async def get(self, task_id: str) -> dict | None:
        cursor = await self._db.execute(
            f"SELECT {_ROW_COLUMNS} FROM background_delegations WHERE id = ?", (task_id,)
        )
        row = await cursor.fetchone()
        return self._row_to_dict(row) if row else None

    async def list_delegations(
        self, *, status: str | None = None, limit: int = 50, offset: int = 0,
        preview: bool = True,
    ) -> dict:
        where = ""
        params: list[Any] = []
        if status:
            where = "WHERE status = ?"
            params.append(status)
        # Rule 20: total is a true COUNT over the filtered set, never a
        # sliced-list length.
        cursor = await self._db.execute(
            f"SELECT COUNT(*) FROM background_delegations {where}", params
        )
        total = int((await cursor.fetchone())[0])
        cursor = await self._db.execute(
            f"SELECT {_ROW_COLUMNS} FROM background_delegations {where} "
            "ORDER BY created_at DESC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        )
        items = [self._row_to_dict(r, preview=preview) for r in await cursor.fetchall()]
        cursor = await self._db.execute(
            "SELECT status, COUNT(*) FROM background_delegations GROUP BY status"
        )
        counts = {r[0]: int(r[1]) for r in await cursor.fetchall()}
        return {
            "items": items,
            "total": total,
            "has_more": offset + len(items) < total,
            "counts": counts,
            "running_now": self.running_count(),
        }

    def _row_to_dict(self, row: Any, *, preview: bool = False) -> dict:
        d = dict(zip(_ROW_COLUMNS.replace(" ", "").split(","), row, strict=True))
        d["notified"] = bool(d.get("notified"))
        if preview:
            cfg = self.config()
            cap = int(cfg.get("result_preview_chars", 500))
            content = d.get("result_content") or ""
            if len(content) > cap:
                d["result_content"] = content[:cap] + "…"
                d["result_truncated"] = True
        return d

    # ── boot sweep + retention ────────────────────────────────────────

    async def boot_sweep(self) -> int:
        """Mark rows orphaned by a restart as interrupted, deliver their
        interrupted notes, and prune old terminal rows. Call once at boot."""
        cursor = await self._db.execute(
            "SELECT DISTINCT group_id FROM background_delegations "
            "WHERE status IN ('pending', 'running')"
        )
        groups = [r[0] for r in await cursor.fetchall()]
        cursor = await self._db.execute(
            "UPDATE background_delegations SET status = 'interrupted', "
            "completed_at = ?, error = 'server restarted mid-dispatch' "
            "WHERE status IN ('pending', 'running')",
            (_utcnow(),),
        )
        swept = cursor.rowcount or 0
        await self._db.commit()
        if swept:
            self._log_activity(
                "delegation_interrupted",
                f"{swept} background delegation(s) interrupted by server restart",
                {"count": swept, "groups": groups},
                importance="medium",
            )
            for group_id in groups:
                with contextlib.suppress(Exception):
                    await self._maybe_deliver_group(group_id)
        # Recover a crash between terminal computation and recording/enqueueing
        # its notification. Already-notified legacy history is never selected.
        cursor = await self._db.execute(
            "SELECT DISTINCT group_id FROM background_delegations "
            "WHERE notified = 0 AND status IN ('completed', 'failed', 'cancelled', 'interrupted')",
        )
        for (group_id,) in await cursor.fetchall():
            with contextlib.suppress(Exception):
                await self._maybe_deliver_group(group_id)
        cursor = await self._db.execute(
            "SELECT group_id, parent_group_id, conversation_id FROM background_delegation_notifications WHERE accepted = 0",
        )
        for notification_id, parent_group_id, conversation_id in await cursor.fetchall():
            payload = {"notification_id" if parent_group_id else "group_id": notification_id}
            destination = destination_from_conversation(conversation_id)
            if self._report_queue is not None and destination and destination.channel not in STATELESS_TEXT_CHANNELS:
                continue  # scheduler-owned relay, never the worker queue
            elif self._report_queue is not None:
                await self._report_queue.enqueue(NOTIFICATION_JOB_TYPE, payload)
            else:
                with contextlib.suppress(Exception):
                    await self.deliver_notification(payload)
        retention_days = int(self.config().get("retention_days", 30))
        # Cutoff computed in Python so it compares apples-to-apples with the
        # isoformat timestamps we store (sqlite datetime('now') uses a
        # space separator, which mis-compares on the boundary day).
        cutoff = (datetime.now(UTC) - timedelta(days=retention_days)).isoformat()
        with contextlib.suppress(Exception):
            await self._db.execute(
                "DELETE FROM background_delegations WHERE status IN "
                f"({', '.join('?' for _ in _TERMINAL_STATUSES)}) "
                "AND created_at < ? AND notified = 1 AND notification_id NOT IN "
                "(SELECT group_id FROM background_delegation_notifications WHERE accepted = 0)",
                (*_TERMINAL_STATUSES, cutoff),
            )
            # Keep the acknowledgement identity so a stale duplicate job
            # cannot resend, but discard its redundant content at retention.
            # Pending intents must retain their complete retry payload.
            await self._db.execute(
                "UPDATE background_delegation_notifications SET message = '', provenance = '{}' "
                "WHERE accepted = 1 AND created_at < ?",
                (cutoff,),
            )
            await self._db.commit()
        return swept

    # ── helpers ───────────────────────────────────────────────────────

    def _log_activity(
        self, action: str, summary: str, details: dict, *, importance: str
    ) -> None:
        if self._activity is None:
            return
        with contextlib.suppress(Exception):
            # Category "dispatch" lands these in the Subagent Activity
            # section; the *_started/_completed/_failed suffixes are what
            # the UI's background-activity toast poller keys on.
            self._activity.log(
                category="dispatch", action=action, summary=summary,
                details=details, importance=importance,
            )
