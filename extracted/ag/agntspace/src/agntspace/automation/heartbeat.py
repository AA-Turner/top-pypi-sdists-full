"""Heartbeat: periodic background loop that checks state and logs observations.

Every pulse is recorded to SQLite for the cardiogram time series.
Deviations (blocked tasks, overdue items, errors) are flagged.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import aiosqlite

from agntspace.automation.heartbeat_pacing import PacingDecision, compute_sleep

if TYPE_CHECKING:
    from agntspace.agent.orchestrator import Orchestrator
    from agntspace.journal.service import JournalService
    from agntspace.tasks.service import TaskService

log = logging.getLogger(__name__)


class Heartbeat:
    """15-minute background loop that monitors state and logs to journal.

    Every pulse is persisted to SQLite so the UI can render a cardiogram.
    """

    def __init__(
        self,
        journal: JournalService,
        task_service: TaskService,
        db: aiosqlite.Connection | None = None,
        interval_seconds: int = 900,
        llm: object | None = None,
        goal_pursuit_seconds: int | None = None,
    ) -> None:
        self._journal = journal
        self._task_service = task_service
        self._db = db
        self._interval = interval_seconds
        # Goal pursuit cadence is independent of heartbeat cadence so the
        # heartbeat can run fast (responsiveness) while goal pursuit stays
        # deliberate. ``None`` means "match the heartbeat interval" — same
        # behavior as before the split.
        self._goal_pursuit_interval = (
            goal_pursuit_seconds if goal_pursuit_seconds is not None else interval_seconds
        )
        self._last_goal_pursuit_at: datetime | None = None
        self._llm = llm  # LLM provider for connectivity checks
        self._work_queue: object | None = None  # Set post-init by main.py
        self._orchestrator: Orchestrator | None = None  # Set post-init by main.py
        self._skill_loader: object | None = None  # Set post-init; owns pacing config
        self._settings: object | None = None  # Set post-init; owns timezone
        self._coach: object | None = None  # Set post-init; for active-goal count signal
        self._last_pacing: PacingDecision | None = None  # For get_status()
        self._task: asyncio.Task | None = None  # type: ignore[type-arg]
        self._running = False
        # Memory monitor — chunk 4 of the 2026-05-05 reliability session.
        # Lazy-constructed on first tick so heartbeat can be instantiated
        # in tests without setup overhead. Set to a real MemoryMonitor
        # the first time _do_run_once runs; subsequent ticks reuse.
        self._memory_monitor: object | None = None
        self._last_memory_snapshot: object | None = None  # For get_status()

    async def init_schema(self) -> None:
        """Create heartbeat tables if they don't exist."""
        if not self._db:
            return
        await self._db.executescript("""
            CREATE TABLE IF NOT EXISTS heartbeat_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                pulse_type TEXT NOT NULL DEFAULT 'heartbeat',
                status TEXT NOT NULL DEFAULT 'normal',
                observations INTEGER NOT NULL DEFAULT 0,
                active_tasks INTEGER NOT NULL DEFAULT 0,
                blocked_tasks INTEGER NOT NULL DEFAULT 0,
                overdue_tasks INTEGER NOT NULL DEFAULT 0,
                details TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_heartbeat_ts ON heartbeat_log(ts);
        """)
        # Add pulse_type column if upgrading from older schema
        try:
            await self._db.execute("SELECT pulse_type FROM heartbeat_log LIMIT 1")
        except Exception:
            await self._db.execute("ALTER TABLE heartbeat_log ADD COLUMN pulse_type TEXT NOT NULL DEFAULT 'heartbeat'")
        await self._db.commit()

    def start(self) -> None:
        """Start the heartbeat background loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        log.debug("Heartbeat started (interval: %ds)", self._interval)

    def stop(self) -> None:
        """Stop the heartbeat background loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        log.debug("Heartbeat stopped")

    async def record_pulse(
        self,
        pulse_type: str,
        details: str | None = None,
        status: str | None = None,
    ) -> None:
        """Record any agent activity as a pulse on the cardiogram.

        Pulse types:
        - heartbeat: regular 15-min check (automatic)
        - chat: agent responded to a message
        - tool_use: agent used a tool (email, vault, task, etc.)
        - automation: briefing, EOD, reflection, memory generation
        - channel: handled a channel message
        - cron: cron job executed
        - error: LLM failure, integration error, etc. (auto-deviation)
        - startup: server startup pulse
        """
        if not self._db:
            return
        # Error pulses are always deviations
        if status is None:
            status = "deviation" if pulse_type == "error" else "normal"
        now = datetime.now(UTC).isoformat()
        try:
            await self._db.execute(
                "INSERT INTO heartbeat_log (ts, pulse_type, status, observations, active_tasks, blocked_tasks, overdue_tasks, details) "
                "VALUES (?, ?, ?, 0, 0, 0, 0, ?)",
                (now, pulse_type, status, details),
            )
            await self._db.commit()
        except Exception:
            log.debug("Failed to record %s pulse", pulse_type, exc_info=True)

    @property
    def is_running(self) -> bool:
        return self._running

    async def run_once(self) -> list[str]:
        """Run a single heartbeat cycle. Returns list of observations logged.

        Opens a ``heartbeat-*`` correlation scope so every observation,
        LLM health check, and outreach dispatched from this cycle
        shares one causal chain id in /decisions (Rule #17 Tier B).
        """
        from agntspace.activity.decisions import (
            correlation_scope,
            new_correlation_id,
        )

        with correlation_scope(new_correlation_id("heartbeat")):
            return await self._do_run_once()

    async def _keep_warm_and_publish_health(self) -> None:
        """H2 — pin every assigned LOCAL model (so a secondary doesn't cold-start)
        and publish the per-provider health map to the work queue (so a
        provider-tagged job drains when ITS provider recovers).

        Best-effort + fully guarded: a no-op when the registry/router aren't
        wired or no local models are assigned, leaving today's single-provider
        behavior byte-identical. Never raises into the heartbeat loop.
        """
        registry = getattr(self, "_provider_registry", None)
        if registry is None:
            registry = getattr(self._llm, "registry", None)  # RoutingProvider facade
        if registry is None or not hasattr(registry, "keep_warm_all"):
            return
        try:
            router = getattr(self, "_model_router", None)
            referenced: set[str] = set()
            if router is not None and hasattr(router, "referenced_local_models"):
                referenced = router.referenced_local_models()
            if referenced:
                await registry.keep_warm_all(referenced)
            if (
                self._work_queue
                and hasattr(self._work_queue, "set_provider_health_map")
                and hasattr(registry, "health")
            ):
                self._work_queue.set_provider_health_map(registry.health())
        except Exception:
            log.debug("Heartbeat: H2 keep-warm/health publish failed", exc_info=True)

    async def _do_run_once(self) -> list[str]:
        """Internal heartbeat body — caller owns the correlation scope."""
        # Pre-authorize contract actions that internal heartbeat paths need
        # when they write to the vault. The heartbeat runs as a background
        # worker (Tier B), so no API route or agent tool has already gated
        # these checks for us — we declare them upfront so
        # CoachService.record_block / set_pursuit_status (which write with
        # contract_action="create_task") pass the VaultWriter runtime guard.
        # Before this, every goal-block write under the heartbeat scope
        # raised ContractBypassError because only proactive_outreach was
        # authorized. `create_task` covers goal/task file writes; the
        # others cover goal pursuit bookkeeping + milestone updates.
        try:
            from agntspace.activity.decisions import mark_actions_authorized
            mark_actions_authorized([
                "create_task",
                "modify_project",
                "proactive_outreach",
                "write_vault",
            ])
        except Exception:  # noqa: BLE001 — auth pre-stamp is opportunistic
            log.debug("heartbeat pre-authorize failed", exc_info=True)

        observations: list[str] = []
        now = datetime.now(UTC)
        now_str = now.strftime("%H:%M")

        # Memory snapshot — log RSS at every tick. Threshold crossings
        # produce visible log lines AND (for the ceiling case) trigger
        # graceful shutdown via record_shutdown_reason + SIGINT. Failure
        # is fully isolated — broken monitor must NEVER break heartbeat.
        try:
            mem_obs = self._check_memory()
            if mem_obs:
                observations.append(mem_obs)
        except Exception:  # noqa: BLE001
            log.debug("memory_monitor: heartbeat check failed", exc_info=True)

        active_count = 0
        blocked_count = 0
        overdue_count = 0

        # Check tasks
        try:
            tasks = self._task_service.list_tasks()
            blocked = [t for t in tasks if t.get("status") == "blocked"]
            in_review = [t for t in tasks if t.get("status") == "review"]
            active = [t for t in tasks if t.get("status") == "in_progress"]

            active_count = len(active)
            blocked_count = len(blocked)

            if blocked:
                names = ", ".join(t.get("title", "?") for t in blocked)
                observations.append(f"Heartbeat: {len(blocked)} blocked task(s): {names}")

            if in_review:
                names = ", ".join(t.get("title", "?") for t in in_review)
                observations.append(f"Heartbeat: {len(in_review)} task(s) awaiting review: {names}")

            if active:
                observations.append(f"Heartbeat: {len(active)} task(s) in progress")

        except Exception:
            log.debug("Heartbeat: task check failed", exc_info=True)

        # Check for overdue tasks
        try:
            from agntspace.infra.timezone import local_today

            tasks = self._task_service.list_tasks()
            # NOT `now` (UTC) — `due` is a user-authored LOCAL date, so a UTC
            # boundary declares tasks overdue hours before the day is out.
            from agntspace.tasks.recurrence import recurrence_label

            today = local_today()
            for t in tasks:
                due = t.get("due", "")
                if due and due < today and t.get("status") not in ("done", "cancelled"):
                    overdue_count += 1
                    label = recurrence_label(str(t.get("recurrence") or ""))
                    repeat = f", repeats {label}" if label else ""
                    observations.append(
                        f"Heartbeat: task '{t.get('title', '?')}' is overdue (due: {due}{repeat})"
                    )
        except Exception:
            pass

        # Check LLM connectivity and update work queue health
        llm_error = None
        if self._llm:
            try:
                from agntspace.llm.base import Message as LLMMessage

                await self._llm.complete(
                    messages=[LLMMessage(role="user", content="ping")],
                    system="Reply with exactly: pong",
                    max_tokens=10,
                    temperature=0,
                )
                # LLM is healthy — notify work queue to drain pending jobs
                if self._work_queue and hasattr(self._work_queue, "set_llm_health"):
                    model_name = getattr(self._llm, "model_name", getattr(self._llm, "_model", ""))
                    self._work_queue.set_llm_health(True, model=model_name)
            except Exception as exc:
                llm_error = str(exc)
                log.info("Heartbeat: LLM check failed: %s", llm_error)

                # If local/Ollama mode, try to auto-start Ollama before giving up
                _model = getattr(self._llm, "_model", "") or ""
                if _model.startswith("ollama/") or _model.startswith("ollama_chat/"):
                    from agntspace.llm.ollama_discovery import ensure_ollama_running
                    if ensure_ollama_running():
                        # Ollama is back — retry the health check once
                        try:
                            await self._llm.complete(
                                messages=[LLMMessage(role="user", content="ping")],
                                system="Reply with exactly: pong",
                                max_tokens=10,
                                temperature=0,
                            )
                            llm_error = None  # recovered
                            if self._work_queue and hasattr(self._work_queue, "set_llm_health"):
                                model_name = getattr(self._llm, "model_name", getattr(self._llm, "_model", ""))
                                self._work_queue.set_llm_health(True, model=model_name)
                            observations.append("Heartbeat: Ollama auto-started and recovered")
                        except Exception:
                            pass  # still failing — fall through to unhealthy

                if llm_error:
                    observations.append(f"Heartbeat: LLM unreachable — {llm_error}")
                    # Mark LLM unhealthy — work queue will defer jobs
                    if self._work_queue and hasattr(self._work_queue, "set_llm_health"):
                        self._work_queue.set_llm_health(False)

        # H2 — keep-warm every assigned LOCAL model (not just the active one) +
        # publish the per-provider health map. Best-effort + a no-op when no
        # assignments are set (today's single-provider behavior).
        await self._keep_warm_and_publish_health()

        # Determine status
        if llm_error or overdue_count > 0 or blocked_count > 0:
            status = "deviation"
        else:
            status = "normal"

        # Log observations to agent file
        for obs in observations:
            try:
                self._journal.append_observation(obs)
            except Exception:
                log.debug("Heartbeat: failed to log observation", exc_info=True)

        # Record pulse to SQLite
        if self._db:
            details = "; ".join(observations) if observations else None
            try:
                await self._db.execute(
                    "INSERT INTO heartbeat_log (ts, pulse_type, status, observations, active_tasks, blocked_tasks, overdue_tasks, details) "
                    "VALUES (?, 'heartbeat', ?, ?, ?, ?, ?, ?)",
                    (now.isoformat(), status, len(observations), active_count, blocked_count, overdue_count, details),
                )
                await self._db.commit()
            except Exception:
                log.debug("Heartbeat: failed to record pulse", exc_info=True)

        if observations:
            log.info("Heartbeat: %d observations logged (%s)", len(observations), status)
        else:
            log.debug("Heartbeat: pulse at %s — normal", now_str)

        # ── Rule #17 learning loop: SkillSchool zero-effect analysis ──
        # On every heartbeat cycle, check the decision log for skills
        # that produced zero-effect outcomes and surface them as action
        # plan proposals. This is the feedback channel between the
        # zero-effect detector (Agent.invoke_skill) and the tuner.
        if hasattr(self, "_skillschool") and self._skillschool:
            try:
                proposals = await self._skillschool.analyze_zero_effects()
                if proposals:
                    log.info("SkillSchool: %d zero-effect proposals from heartbeat", len(proposals))
                    # Write proposals to the persistent action plan so they
                    # appear in the Simulate/Agents page UI alongside health
                    # check issues. The user sees "Skill 'kb-ingest' had N
                    # zero-effect failures — upgrade tier or add examples."
                    try:
                        from agntspace.agent.action_plan import (
                            append_action_plan_items,
                            skillschool_proposals_to_plan_items,
                        )
                        plan_items = skillschool_proposals_to_plan_items(proposals)
                        vault_dir = getattr(self, "_vault_dir", None)
                        if vault_dir and plan_items:
                            added = await append_action_plan_items(vault_dir, plan_items)
                            if added:
                                log.info("SkillSchool: %d item(s) added to action plan", added)
                    except Exception:
                        log.debug("SkillSchool: action plan write failed", exc_info=True)
                    # Also emit as activity events for the agent's world model
                    if hasattr(self, "_activity") and self._activity:
                        for p in proposals[:5]:
                            self._activity.log(
                                "system", "skill_tune_proposal",
                                p.get("what", "zero-effect skill detected"),
                                p,
                                importance="high" if p.get("severity") == "high" else "medium",
                            )
            except Exception:
                log.debug("SkillSchool analyze_zero_effects failed", exc_info=True)

            # ── Reply-signal analysis — capability hallucinations ──
            # Same flow as zero-effect: SkillSchool reads decision log
            # rows written by reply_guardrails.py, groups by capability,
            # proposes skill tunings. Handlers never mutate replies;
            # this is the learning loop that closes the gap.
            try:
                reply_proposals = await self._skillschool.analyze_reply_signals()
                if reply_proposals:
                    log.info(
                        "SkillSchool: %d reply-signal proposals from heartbeat",
                        len(reply_proposals),
                    )
                    try:
                        from agntspace.agent.action_plan import (
                            append_action_plan_items,
                            skillschool_proposals_to_plan_items,
                        )
                        plan_items = skillschool_proposals_to_plan_items(reply_proposals)
                        vault_dir = getattr(self, "_vault_dir", None)
                        if vault_dir and plan_items:
                            added = await append_action_plan_items(vault_dir, plan_items)
                            if added:
                                log.info(
                                    "SkillSchool: %d reply-signal item(s) added to action plan",
                                    added,
                                )
                    except Exception:
                        log.debug("SkillSchool: reply-signal action plan write failed", exc_info=True)
                    if hasattr(self, "_activity") and self._activity:
                        for p in reply_proposals[:5]:
                            self._activity.log(
                                "system", "skill_tune_proposal",
                                p.get("what", "capability hallucination detected"),
                                p,
                                importance="high" if p.get("severity") == "high" else "medium",
                            )
            except Exception:
                log.debug("SkillSchool analyze_reply_signals failed", exc_info=True)

        # ── Evolution mining (Phase 2 pattern extractor) ──
        # Enqueue a daily mining job that scans accumulated runs, clusters
        # them by (skill, caller, agent, tier), and proposes Reflex /
        # AntiReflex candidates. Deduplicate=True means the work queue
        # collapses bursty enqueues into a single pending job. Throttled
        # by mtime on `_last_evolution_mine` so we don't enqueue every
        # heartbeat — once per configured schedule_interval_hours.
        evolution = getattr(self, "_evolution", None)
        if evolution is not None and self._work_queue is not None:
            try:
                import time as _t
                cfg = evolution.config or {}
                mining_cfg = cfg.get("mining", {}) if isinstance(cfg, dict) else {}
                if bool(mining_cfg.get("enabled", True)):
                    interval_hours = float(mining_cfg.get("schedule_interval_hours", 24))
                    last_ts = getattr(self, "_last_evolution_mine", 0.0)
                    now_t = _t.time()
                    if now_t - last_ts >= interval_hours * 3600:
                        await self._work_queue.enqueue(
                            "evolution_mine_reflexes",
                            {"source": "heartbeat"},
                            deduplicate=True,
                        )
                        self._last_evolution_mine = now_t
                        log.info(
                            "Enqueued evolution_mine_reflexes (interval=%.1fh)",
                            interval_hours,
                        )
            except Exception:
                log.debug("Evolution mining enqueue failed", exc_info=True)

        # ── Anomaly detection (daily sweep) ──
        # Walks verified txns in the YAML-configured window, evaluates
        # the 5 default rules, fires activity events on flags. Throttled
        # to once per ``cooldown_hours`` via _last_anomaly_scan to keep
        # 15-min ticks cheap. Per-(txn_id, rule_name) cooldown lives
        # inside the detector itself.
        anomaly_detector = getattr(self, "_anomaly_detector", None)
        if anomaly_detector is not None:
            try:
                import time as _t
                # Read cadence from the same YAML the detector uses;
                # default 24h matches "daily" per the skill design.
                # Reading via the detector's own config helper keeps
                # the heartbeat from duplicating YAML knowledge.
                cfg = anomaly_detector._load_config()  # noqa: SLF001
                hb_cfg = cfg.get("heartbeat") or {}
                if bool(hb_cfg.get("enabled", True)):
                    cadence_hours = float(hb_cfg.get("cadence_hours", 24))
                    last_ts = getattr(self, "_last_anomaly_scan", 0.0)
                    now_t = _t.time()
                    # Back off when busy. Anomaly detection walks the
                    # cost_log for the configured window and applies the
                    # deterministic predicates per transaction. Cheap
                    # per-call, but it competes with foreground request
                    # handlers for SQLite read time during heavy ingest
                    # cycles. Defer one tick — the cadence check is
                    # re-evaluated on the next heartbeat, so a deferred
                    # scan is not skipped, only postponed.
                    load_gate = getattr(self, "_load_gate", None)
                    if load_gate is not None and await load_gate.is_busy():
                        log.debug("Anomaly detector: deferring (load gate busy)")
                    elif now_t - last_ts >= cadence_hours * 3600:
                        result = await anomaly_detector.scan()
                        self._last_anomaly_scan = now_t
                        if result.get("flags"):
                            log.info(
                                "Anomaly detector: flagged %d transaction(s) (window=%dd)",
                                result["flags"], result.get("window_days", 30),
                            )
            except Exception:
                log.debug("Anomaly detector scan failed", exc_info=True)

        # ── Budget threshold alerts ──
        # Closes the "user has to open /finance/budgets to see they hit
        # 95%" gap. Engine substrate at finance/budget_alerts.py reads
        # budget-track/config/thresholds.yaml and fires activity events
        # on transitions UP a band (on_track → near_cap → at_cap →
        # over_cap). First scan baselines silently; cooldown is per-
        # budget. No throttle here — scan is cheap (constant time per
        # budget) and the per-budget cooldown is the real rate-limit.
        budget_alerter = getattr(self, "_budget_alerter", None)
        if budget_alerter is not None:
            try:
                result = await budget_alerter.scan()
                if result.get("alerts"):
                    log.info(
                        "Budget alerter: fired %d threshold alert(s)",
                        result["alerts"],
                    )
            except Exception:
                log.debug("Budget alerter scan failed", exc_info=True)

        # ── Graph curator — entity-dedup auto-apply (Tier-B) ──
        # Closes the "100+ comma-prefix duplicates piling up in the
        # review queue" gap. Strategy lives in
        # _meta/graph-curator/config/curator.yaml; the engine reads
        # cadence_hours and throttles via _last_graph_curator_run.
        # Default cadence is 24h so a heartbeat tick every 15 min stays
        # cheap. Disabled in YAML → service short-circuits.
        graph_curator = getattr(self, "_graph_curator", None)
        if graph_curator is not None:
            try:
                import time as _t
                cfg = graph_curator.config()
                if bool(cfg.get("enabled", False)):
                    cadence_hours = float(cfg.get("cadence_hours", 24))
                    last_ts = getattr(self, "_last_graph_curator_run", 0.0)
                    now_t = _t.time()
                    # Back off when busy. Auto-applying entity merges
                    # walks the registry and mutates triples — cheap per
                    # merge, but it holds the KnowledgeGraph lock for the
                    # duration of the sweep, blocking foreground
                    # graph-read handlers. Defer one tick.
                    load_gate = getattr(self, "_load_gate", None)
                    if load_gate is not None and await load_gate.is_busy():
                        log.debug("Graph curator: deferring (load gate busy)")
                    elif now_t - last_ts >= cadence_hours * 3600:
                        result = await graph_curator.auto_apply(
                            caller="heartbeat",
                            source="agent_curator",
                        )
                        self._last_graph_curator_run = now_t
                        applied = result.get("applied", 0)
                        if applied:
                            log.info(
                                "Graph curator: auto-applied %d duplicate "
                                "merges (rules=%s)",
                                applied,
                                ",".join(result.get("rules", [])),
                            )
                        else:
                            log.debug(
                                "Graph curator: nothing to apply (%s)",
                                result.get("reason", "ok"),
                            )
            except Exception:
                log.debug("Graph curator auto-apply failed", exc_info=True)

        # Completed outbound files only; cadence and batch bounds live in the
        # deliverable skill. tick() contains failures so delivery never reruns.
        deliverable_cleanup = getattr(self, "_deliverable_file_cleanup", None)
        if deliverable_cleanup is not None:
            await deliverable_cleanup.tick()

        # ── Chat-graph retention — expired chat-derived rows (2026-06-11) ──
        # Second half of the chat-mention structural fix. Hard-deletes
        # chat-derived triples the epistemics machinery already gave up
        # on (decayed/superseded/retracted) once they age past the
        # retention window. Strategy in _meta/chat-graph-retention/
        # config/retention.yaml; cadence-throttled like the curator.
        # run() does sync file I/O in its save path → MUST go via
        # to_thread (2026-06-06 lesson).
        chat_retention = getattr(self, "_chat_graph_retention", None)
        if chat_retention is not None:
            try:
                import asyncio as _aio
                import time as _t
                cfg = chat_retention.config()
                if bool(cfg.get("enabled", False)):
                    cadence_hours = float(cfg.get("cadence_hours", 24))
                    last_ts = getattr(self, "_last_chat_retention_run", 0.0)
                    now_t = _t.time()
                    if now_t - last_ts >= cadence_hours * 3600:
                        result = await _aio.to_thread(chat_retention.run)
                        self._last_chat_retention_run = now_t
                        if result.get("deleted"):
                            log.info(
                                "Chat-graph retention: hard-deleted %d expired "
                                "chat-derived triple(s)%s",
                                result["deleted"],
                                " (capped run)" if result.get("capped") else "",
                            )
                        else:
                            log.debug(
                                "Chat-graph retention: nothing to delete (%s)",
                                result.get("reason", "ok"),
                            )
            except Exception:
                log.debug("Chat-graph retention failed", exc_info=True)

        # ── Entity pages (graph-known people → wiki stub pages) ──
        # Closes the journal→wiki gap (2026-06-11 Anders Björk case):
        # people with personal-source graph evidence get deterministic
        # stub pages. Strategy in _meta/entity-pages/config/pages.yaml;
        # cadence-throttled like the curator. create_missing_pages is
        # SYNC file I/O → MUST run via to_thread (2026-06-06 lesson).
        entity_pages = getattr(self, "_entity_page_service", None)
        if entity_pages is not None:
            try:
                import asyncio as _aio
                import time as _t
                cfg = entity_pages.config()
                if bool(cfg.get("enabled", True)):
                    cadence_hours = float(cfg.get("cadence_hours", 24))
                    last_ts = getattr(self, "_last_entity_pages_run", 0.0)
                    now_t = _t.time()
                    if now_t - last_ts >= cadence_hours * 3600:
                        result = await _aio.to_thread(
                            entity_pages.create_missing_pages,
                            dry_run=False, caller="heartbeat",
                        )
                        self._last_entity_pages_run = now_t
                        created = len(result.get("created", []) or [])
                        if created:
                            log.info(
                                "Entity pages: created %d wiki page(s) "
                                "(%d candidate(s) total)",
                                created, result.get("candidates_total", created),
                            )
                        else:
                            log.debug(
                                "Entity pages: nothing to create (%s)",
                                result.get("status", "ok"),
                            )
            except Exception:
                log.debug("Entity-page sweep failed", exc_info=True)

        # ── Entity identity (split-brain merge proposals) ──
        # Fold-equal name variants (granng-rden/granngarden) + LLM-verified
        # first-name containment (johanna → johanna-sipola-ij) surface as
        # user-reviewable merge proposals in /proposals (Rule 21 — never
        # auto-merged; session-107 lesson). scan() is async-native (its LLM
        # tier awaits); cadence-throttled like the sibling detectors.
        # Strategy in _meta/entity-identity/config/identity.yaml.
        entity_identity = getattr(self, "_entity_identity_service", None)
        if entity_identity is not None:
            try:
                import time as _t
                ei_cfg = entity_identity.config()
                if bool(ei_cfg.get("enabled", True)):
                    ei_cadence = float(ei_cfg.get("cadence_hours", 24))
                    ei_last = getattr(self, "_last_entity_identity_run", 0.0)
                    ei_now = _t.time()
                    if ei_now - ei_last >= ei_cadence * 3600:
                        ei_result = await entity_identity.scan(
                            dry_run=False, caller="heartbeat",
                        )
                        self._last_entity_identity_run = ei_now
                        ei_written = int(ei_result.get("proposals_written", 0) or 0)
                        if ei_written:
                            log.info(
                                "Entity identity: %d merge proposal(s) written",
                                ei_written,
                            )
                        else:
                            log.debug(
                                "Entity identity: no new proposals (%s)",
                                ei_result.get("status", "ok"),
                            )
            except Exception:
                log.debug("Entity-identity scan failed", exc_info=True)

        # Entity type-plausibility scan (audit Phase 1b) — LLM-judges
        # `person`-typed entities for compile person-default mistypes, writes
        # retype proposals to /proposals. Cadence-throttled; strategy in
        # _meta/entity-type-plausibility/config/plausibility.yaml.
        entity_retype = getattr(self, "_entity_retype_detector", None)
        if entity_retype is not None:
            try:
                import time as _t
                er_cfg = entity_retype.config()
                if bool(er_cfg.get("enabled", True)):
                    er_cadence = float(er_cfg.get("cadence_hours", 24))
                    er_last = getattr(self, "_last_entity_retype_run", 0.0)
                    er_now = _t.time()
                    if er_now - er_last >= er_cadence * 3600:
                        er_result = await entity_retype.scan(dry_run=False, caller="heartbeat")
                        self._last_entity_retype_run = er_now
                        er_written = int(er_result.get("proposals_written", 0) or 0)
                        if er_written:
                            log.info("Entity retype: %d proposal(s) written", er_written)
                        else:
                            log.debug("Entity retype: no new proposals (%s)", er_result.get("status", "ok"))
            except Exception:
                log.debug("Entity-retype scan failed", exc_info=True)

        # ── Error log maintenance (Sentry-style state machine) ──
        # Closes the "snoozed forever / resolved-but-never-verified" gap.
        # expire_snoozes() flips snoozed → active when snoozed_until elapses.
        # promote_to_verified() flips resolved → verified after N hours of
        # silence (default 24h, configurable via YAML). Per Rule 12 the
        # threshold lives in _meta/error-observability/config/limits.yaml.
        # Both methods are total — broken rows or missing tables degrade
        # to 0 and never raise into the heartbeat loop.
        error_logger = getattr(self, "_error_logger", None)
        if error_logger is not None:
            try:
                el_cfg: dict = {}
                verify_after_hours = 24.0
                el_skill_loader = getattr(self, "_skill_loader", None)
                if el_skill_loader is not None:
                    try:
                        el_cfg = el_skill_loader.load_skill_config_file(
                            "error-observability", "limits.yaml",
                        ) or {}
                        verify_after_hours = float(
                            el_cfg.get("verified_promotion_hours", 24.0)
                        )
                    except Exception:
                        el_cfg = {}
                expired = await error_logger.expire_snoozes()
                if expired > 0:
                    log.info("Error log: expired %d snoozed entries", expired)
                promoted = await error_logger.promote_to_verified(
                    after_hours=verify_after_hours,
                )
                if promoted > 0:
                    log.info(
                        "Error log: promoted %d resolved entries to verified",
                        promoted,
                    )

                # Retention sweep (2026-08-25) — the recurring counterpart
                # of DELETE /api/logs/cleanup. Deletes resolved/verified
                # rows whose last_seen_at predates the window; `wontfix` is
                # deliberately NOT swept (it carries a standing user
                # suppression — auto-deleting it would un-suppress the
                # error on its next recurrence; delete_old also refuses
                # open states regardless of config). Knobs in
                # _meta/error-observability/config/limits.yaml (Rule 12);
                # throttled like the editor pass so the DELETE runs daily,
                # not per-tick.
                if bool(el_cfg.get("cleanup_enabled", True)):
                    cleanup_cadence_h = max(
                        1.0, float(el_cfg.get("cleanup_cadence_hours", 24.0))
                    )
                    import time as _t_el

                    last_cleanup = getattr(self, "_last_error_log_cleanup", 0.0)
                    now_el = _t_el.time()
                    if now_el - last_cleanup >= cleanup_cadence_h * 3600:
                        self._last_error_log_cleanup = now_el
                        cleanup_days = max(
                            1, int(el_cfg.get("cleanup_after_days", 30))
                        )
                        raw_states = el_cfg.get(
                            "cleanup_states", ["resolved", "verified"]
                        )
                        cleanup_states = tuple(
                            str(s) for s in raw_states
                        ) if isinstance(raw_states, list) else (
                            "resolved", "verified",
                        )
                        deleted = await error_logger.delete_old(
                            cleanup_days, states=cleanup_states,
                        )
                        if deleted > 0:
                            log.info(
                                "Error log: retention deleted %d closed "
                                "row(s) older than %dd (states=%s)",
                                deleted, cleanup_days,
                                ",".join(cleanup_states),
                            )
            except Exception:
                log.debug("Error log maintenance failed", exc_info=True)

        # ── Editor quality pass — full lint + reflect + consolidate (Option B) ──
        # Closes the "editor not in the loop" gap from 2026-04-28.
        # Watcher's structural-only auto-lint (Option A) catches the
        # deterministic 95% on every compile. The remaining 5% — semantic
        # merge candidates, contradictions between articles, decision
        # records, append-only-drift consolidation — needs an LLM and
        # belongs on a throttled cadence (default 24h) so we don't spend
        # tokens on every single-file ingest.
        # Strategy in _meta/editor-quality-pass/config/schedule.yaml.
        kb_service_for_quality = getattr(self, "_kb_service", None)
        skill_loader = getattr(kb_service_for_quality, "_skill_loader", None) if kb_service_for_quality else None
        if kb_service_for_quality is not None and skill_loader is not None:
            try:
                cfg = skill_loader.load_skill_config_file(
                    "editor-quality-pass", "schedule.yaml",
                ) or {}
                if bool(cfg.get("enabled", True)):
                    cadence_hours = max(1.0, float(cfg.get("cadence_hours", 24)))
                    last_ts = getattr(self, "_last_editor_quality_run", 0.0)
                    import time as _t_eq
                    now_t = _t_eq.time()
                    # Phase 0.5 (2026-05-04) — back off if the work
                    # queue is busy. The editor pass is the most
                    # expensive heartbeat-driven sweep (lint + reflect +
                    # consolidate + repair_classifications, each up to
                    # 180 s). Running it concurrently with an in-flight
                    # compile would starve foreground request-handling.
                    # Defer one tick — cadence resets on the next
                    # heartbeat cycle.
                    load_gate = getattr(self, "_load_gate", None)
                    if load_gate is not None and await load_gate.is_busy():
                        log.debug(
                            "Editor quality pass: deferring (load gate busy)",
                        )
                    elif now_t - last_ts >= cadence_hours * 3600:
                        max_kbs = int(cfg.get("max_kbs_per_pass", 5))
                        per_kb_timeout = float(cfg.get("per_kb_timeout_seconds", 180))
                        include_reflect = bool(cfg.get("include_reflect", True))
                        include_consolidate = bool(cfg.get("include_consolidate", True))
                        try:
                            kbs = kb_service_for_quality.list_kbs()
                        except Exception:
                            kbs = []
                        # Bound the work — multi-KB vaults catch up over
                        # subsequent ticks rather than burning a 30-min
                        # heartbeat on a single cycle.
                        for kb_info in (kbs or [])[:max_kbs]:
                            kb_slug = kb_info.get("slug") if isinstance(kb_info, dict) else getattr(kb_info, "slug", "")
                            if not kb_slug:
                                continue
                            # Each phase is independent — one failure
                            # doesn't abort the other phases for this KB
                            # or block subsequent KBs.
                            try:
                                await asyncio.wait_for(
                                    kb_service_for_quality.lint(kb_slug),  # full pass
                                    timeout=per_kb_timeout,
                                )
                            except TimeoutError:
                                log.warning(
                                    "Editor quality pass: lint timed out for KB %s after %ds",
                                    kb_slug, int(per_kb_timeout),
                                )
                            except Exception:
                                log.debug("Editor quality pass: lint failed for KB %s", kb_slug, exc_info=True)
                            if include_reflect:
                                try:
                                    await asyncio.wait_for(
                                        kb_service_for_quality.reflect(kb_slug),
                                        timeout=per_kb_timeout,
                                    )
                                except TimeoutError:
                                    log.warning(
                                        "Editor quality pass: reflect timed out for KB %s",
                                        kb_slug,
                                    )
                                except Exception:
                                    log.debug("Editor quality pass: reflect failed for KB %s", kb_slug, exc_info=True)
                            if include_consolidate and hasattr(kb_service_for_quality, "consolidate_articles"):
                                try:
                                    await asyncio.wait_for(
                                        kb_service_for_quality.consolidate_articles(kb_slug),
                                        timeout=per_kb_timeout,
                                    )
                                except TimeoutError:
                                    log.warning(
                                        "Editor quality pass: consolidate timed out for KB %s",
                                        kb_slug,
                                    )
                                except Exception:
                                    log.debug(
                                        "Editor quality pass: consolidate failed for KB %s",
                                        kb_slug, exc_info=True,
                                    )
                            # Phase 7b (2026-04-30) — repair_classifications.
                            # Fixes the "Renewcell tagged as entity_type=person"
                            # class. Owned semantically by the philosopher
                            # (epistemic auditing) but invoked here because
                            # editor-quality-pass already has the per-KB
                            # throttle + cadence + timeout machinery. Idempotent
                            # — re-running on a clean KB is a no-op.
                            if (
                                bool(cfg.get("include_repair_classifications", True))
                                and hasattr(kb_service_for_quality, "repair_classifications")
                            ):
                                rc_limit = int(
                                    cfg.get("repair_classifications_limit", 200),
                                )
                                try:
                                    await asyncio.wait_for(
                                        kb_service_for_quality.repair_classifications(
                                            slug=kb_slug, dry_run=False, limit=rc_limit,
                                        ),
                                        timeout=per_kb_timeout,
                                    )
                                except TimeoutError:
                                    log.warning(
                                        "Editor quality pass: repair_classifications "
                                        "timed out for KB %s after %ds",
                                        kb_slug, int(per_kb_timeout),
                                    )
                                except Exception:
                                    log.debug(
                                        "Editor quality pass: repair_classifications "
                                        "failed for KB %s",
                                        kb_slug, exc_info=True,
                                    )
                        self._last_editor_quality_run = now_t
                        log.info(
                            "Editor quality pass: completed for %d KB(s)",
                            min(len(kbs or []), max_kbs),
                        )
            except Exception:
                log.debug("Editor quality pass scheduling failed", exc_info=True)

        # ── Taxonomy orphan detector — propose missing L2/L3 nodes ──
        # Closes the eyes-mouth gap in the taxonomy evolution loop:
        # when articles cluster on `taxonomy_path` values the YAML tree
        # doesn't know about, automatically propose those nodes via the
        # existing taxonomy_proposals approval queue. Pure frontmatter
        # scan + path math — no LLM. Cadence + threshold from
        # _meta/taxonomy-orphan-detect/config/orphan.yaml (Rule 12).
        orphan_detector = getattr(self, "_taxonomy_orphan_detector", None)
        if orphan_detector is not None:
            try:
                import time as _t2
                if orphan_detector.enabled:
                    cadence_hours = float(orphan_detector.cadence_hours or 24)
                    last_ts = getattr(self, "_last_orphan_detector_run", 0.0)
                    now_t = _t2.time()
                    # Phase 0.5 (2026-05-04) — back off when busy.
                    # The detector is cheap (no LLM) but its FS walk
                    # competes with foreground request handlers for
                    # I/O during heavy ingest cycles. Defer.
                    load_gate = getattr(self, "_load_gate", None)
                    if load_gate is not None and await load_gate.is_busy():
                        log.debug("Taxonomy orphan detector: deferring (load gate busy)")
                    elif now_t - last_ts >= cadence_hours * 3600:
                        result = await orphan_detector.detect_and_propose()
                        self._last_orphan_detector_run = now_t
                        proposals = result.get("proposals_written", 0)
                        if proposals:
                            log.info(
                                "Taxonomy orphan detector: %d new proposal(s) "
                                "from %d cluster(s) — review at /api/wiki/taxonomy/proposals",
                                proposals,
                                result.get("clusters_found", 0),
                            )
                        else:
                            log.debug(
                                "Taxonomy orphan detector: %d cluster(s), "
                                "%d skipped (already pending)",
                                result.get("clusters_found", 0),
                                result.get("skipped_dedup", 0),
                            )
            except Exception:
                log.debug("Taxonomy orphan detector failed", exc_info=True)

        # ── Retrieval-quality eval monitor (tightening C6) ──
        # Periodic eval of the memory retriever against the user's eval
        # cases (or auto name-recall fallback) with the LIVE injection
        # abstention floor. Emits a low-importance report event; escalates
        # to high-importance `retrieval_quality_degraded` when hit_rate
        # drops below the YAML floor. Cadence + floors from
        # memory-recall/config/eval-cases.yaml `monitor:` (Rule 12).
        eval_monitor = getattr(self, "_retrieval_eval_monitor", None)
        if eval_monitor is not None:
            try:
                import time as _t3
                if eval_monitor.enabled:
                    cadence_hours = float(eval_monitor.cadence_hours or 24)
                    last_ts = getattr(self, "_last_retrieval_eval_run", 0.0)
                    now_t = _t3.time()
                    load_gate = getattr(self, "_load_gate", None)
                    if load_gate is not None and await load_gate.is_busy():
                        log.debug("Retrieval eval monitor: deferring (load gate busy)")
                    elif now_t - last_ts >= cadence_hours * 3600:
                        result = await eval_monitor.run()
                        self._last_retrieval_eval_run = now_t
                        if result.get("ran"):
                            log.info(
                                "Retrieval eval: hit_rate=%.2f mrr=%.2f over %s case(s) (%s)%s",
                                result.get("hit_rate", 0.0),
                                result.get("mrr", 0.0),
                                result.get("total", 0),
                                result.get("case_source", "?"),
                                " — DEGRADED" if result.get("degraded") else "",
                            )
            except Exception:
                log.debug("Retrieval eval monitor failed", exc_info=True)

        # ── Entity-embedding backfill (tightening F1) ──
        # Cadence-driven bounded fill of the registry's embedding cache,
        # PERSISTED to graph.db per batch — what turns the merge-proposal
        # cosine tier from "whatever the last few resolves warmed" into
        # full-registry coverage that survives restarts and crosses
        # processes (web's find_merge_proposals preloads persisted rows).
        # Strategy from graph-curator/config/curator.yaml
        # `embedding_backfill:` (Rule 12). Runs via to_thread — the fill is
        # blocking Ollama HTTP + sqlite writes.
        emb_registry = getattr(self, "_entity_registry", None)
        if emb_registry is not None:
            try:
                import time as _t4
                _cfg = {}
                _loader = getattr(self, "_skill_loader", None)
                if _loader is not None and hasattr(_loader, "load_skill_config_file"):
                    try:
                        _raw = _loader.load_skill_config_file("graph-curator", "curator.yaml")
                        _blk = _raw.get("embedding_backfill") if isinstance(_raw, dict) else None
                        _cfg = _blk if isinstance(_blk, dict) else {}
                    except Exception:
                        _cfg = {}
                if _cfg.get("enabled", False):
                    cadence_hours = float(_cfg.get("cadence_hours", 6) or 6)
                    last_ts = getattr(self, "_last_embedding_backfill_run", 0.0)
                    now_t = _t4.time()
                    load_gate = getattr(self, "_load_gate", None)
                    if load_gate is not None and await load_gate.is_busy():
                        log.debug("Embedding backfill: deferring (load gate busy)")
                    elif now_t - last_ts >= cadence_hours * 3600:
                        result = await asyncio.to_thread(
                            emb_registry.backfill_embeddings_blocking,
                            batch_size=int(_cfg.get("batch_size", 50) or 50),
                            max_entities=int(_cfg.get("max_per_run", 1000) or 1000),
                        )
                        self._last_embedding_backfill_run = now_t
                        if result.get("embedded") or result.get("failed"):
                            log.info(
                                "Embedding backfill: embedded=%d persisted=%d failed=%d "
                                "(cache %d / %d entities)",
                                result.get("embedded", 0), result.get("persisted", 0),
                                result.get("failed", 0), result.get("cached_after", 0),
                                result.get("total_entities", 0),
                            )
            except Exception:
                log.debug("Embedding backfill failed", exc_info=True)

        # ── Capability-gap detectors (Rule 21 follow-throughs) ──
        # Three sibling detectors close the eyes-mouth-inbox loop for
        # the three gaps Rule 21 names: missing tools, missing agent
        # ownership, missing contract-action mappings. Each is pure
        # registry + skill + YAML scan — no LLM, no log analysis.
        # Cadence + thresholds from each detector's
        # _meta/missing-*-detect/config/detect.yaml (Rule 12).
        #
        # Back off when busy — evaluated ONCE here, not per detector.
        # Each detector is read-only registry/skill/YAML walking (no LLM,
        # no DB writes), so any one is cheap; the whole batch in rapid
        # succession still competes with foreground request handlers for
        # I/O during a busy period. Deferring is not skipping: each
        # detector's own cadence check is re-evaluated on the next
        # heartbeat tick, so a deferred sweep runs then.
        _load_gate = getattr(self, "_load_gate", None)
        _detectors_deferred = _load_gate is not None and await _load_gate.is_busy()
        if _detectors_deferred:
            log.debug("Capability-gap detectors: deferring (load gate busy)")
        for attr_name, label in (
            ("_missing_contract_action_detector", "Missing-contract-action"),
            # Chip task_38b41814 (2026-07-20) — template contract actions a
            # pre-existing vault never received (default-deny = feature
            # silently refused). Daily cadence from its detect.yaml.
            ("_contract_drift_detector", "Contract-drift"),
            ("_category_orphan_detector", "Category-orphan"),
            # Email drafts that learn, A4 (2026-11-21) — the same edit in
            # several drafts → a style-rule proposal. Cadence in email-learning.
            ("_email_style_rule_detector", "Email-style-rule"),
            # VID1-05 — the same video correction in two projects → a
            # style-rule proposal. Cadence in the video-edit YAML.
            ("_video_style_rule_detector", "Video-style-rule"),
            # Rule 21 duplicate audit (2026-09-01) — unresolved duplicate
            # transaction groups → one summary card; self-retires at zero.
            ("_finance_duplicate_detector", "Finance-duplicate"),
            # Rule 21, people v2 (2026-08-27) — person entities with real
            # graph evidence but no contact card. Approve creates the card
            # via PeopleService (non-destructive). Daily cadence; thresholds
            # in _meta/contact-candidate-detect/config/detect.yaml.
            ("_contact_candidate_detector", "Contact-candidate"),
            # Rule 21 (2026-08-06) — a line the classifier could not place.
            # Distinct from the uncategorized-draft SWEEP beside it: the sweep
            # retries the classifier, this reports the lines retrying will never
            # fix. min_age_hours is what separates the two.
            ("_uncategorized_line_detector", "Uncategorized-line"),
            # Rule 21 (2026-08-04) — investor positions with no price, an
            # actionably old price, or no FX rate. Daily cadence; the
            # thresholds (deliberately NOT the valuation's own staleness
            # rule) live in investing/market-data-gaps/config/detect.yaml.
            ("_market_data_gap_detector", "Market-data-gap"),
            # Rule 21 (2026-08-04) — splits + dividends the ledger cannot learn
            # about on its own. Needs a provider answering corporate_actions /
            # dividends; without one it reports `unsupported` and proposes
            # nothing rather than duplicating the data-sources complaint.
            ("_corporate_action_detector", "Corporate-action"),
            # Rule 21 (2026-07-29) — one subject compiled into several wiki
            # pages under different taxonomy buckets. Daily cadence; the
            # ignore rules that keep date-titled digests out of the queue live
            # in _meta/duplicate-article-detect/config/detect.yaml.
            ("_duplicate_article_detector", "Duplicate-article"),
            # Rule 21 (2026-11-23) — two subject articles in one base under
            # one slug. Same module and detect.yaml as the scan above.
            ("_shared_slug_detector", "Shared-slug"),
            # Rule 21 (2026-11-24): a base's library holds a file twice.
            ("_library_duplicate_detector", "Library-duplicates"),
            # Rule 21 (2026-07-29) — wiki stubs whose TITLE describes something
            # instead of naming it, so nothing can ever fill them. Daily
            # cadence; the age threshold and the per-language title patterns
            # live in _meta/pseudo-entity-detect/config/detect.yaml.
            ("_pseudo_entity_detector", "Pseudo-entity-stub"),
            # Rule 21 slice 2 (2026-07-25) — predicates the extractor keeps
            # producing that the ontology can't express (each degraded to
            # `related_to`). Daily cadence; min_count threshold in
            # _meta/ontology-gap-detect/config/detect.yaml.
            ("_ontology_gap_detector", "Ontology-gap"),
            ("_missing_tool_detector", "Missing-tool"),
            ("_missing_agent_detector", "Missing-agent"),
            ("_skill_completeness_detector", "Skill-completeness"),
            # Hermes-borrow #3 (2026-05-16 night) — long-untouched skills.
            # Weekly cadence (vs daily for the gap-class detectors above)
            # because staleness changes slowly. detect.yaml owns the
            # cadence_hours value; the property is the heartbeat's read.
            ("_stale_skill_detector", "Stale-skill"),
            # P5.2 Phase 1 (2026-05-20 night) — operational anomaly
            # detector. Hourly cadence (vs daily) because error storms
            # are time-sensitive; rules.yaml owns the cadence_hours
            # value. Reads decision_log v1.4+ result_status + error_type.
            ("_agent_anomaly_detector", "Agent-anomaly"),
            # Rule 21 (2026-07-02) — model-catalog freshness. Daily
            # cadence; proposes a catalog refresh when the
            # catalog.refreshed stamp in models.yaml goes stale.
            ("_model_catalog_detector", "Model-catalog-staleness"),
            # Rule 21 (2026-08-12) — model health. Judges the shared
            # per-model failure aggregate against YAML thresholds,
            # restricted to models the current routing resolves to.
            # Informs only — NEVER changes routing (the user's choice).
            ("_model_health_detector", "Model-health"),
            # Rule 21 (2026-08-12) — local model updates. One registry
            # HEAD per installed model, circuit-broken; offline = skip.
            # Approval acknowledges; the pull stays manual (Rule 16).
            ("_ollama_update_detector", "Ollama-model-update"),
            # Rule 21 (2026-09-11) — the model MARKET: local models the
            # registry offers that the capability table has never heard of.
            # Daily; one HTTP GET. Offline or an unparseable page is a SKIP,
            # never a finding (Rule 16).
            ("_model_market_detector", "Model-market"),
            # Rule 21 (2026-10-02) — cloud model RELEASES: each provider's own
            # model list against the model-routing catalog. Daily; no key,
            # offline or an unexpected response is a per-provider SKIP.
            ("_model_release_detector", "Model-release"),
            # Rule 21 (2026-07-15) — feature liveness. Read-only SQL over
            # the live DBs asking whether shipped subsystems actually
            # produce. Daily cadence; the per-subsystem windows live in
            # _meta/feature-liveness-detect/config/detect.yaml.
            ("_feature_liveness_detector", "Feature-liveness"),
            # D3 (2026-07-20) — process health: wedged-but-alive siblings
            # (registry row present, heartbeat long stale) + stalled
            # eligible work-queue jobs (Rule 10's drain guarantee). Per-tick
            # cadence (0.25h) — health is time-sensitive; thresholds in
            # _meta/process-health-detect/config/detect.yaml.
            ("_process_health_detector", "Process-health"),
            # Rule 21 (Calendar v2, 2026-07-27) — date-bound requests stranded
            # in the dateless open-loop store (the 2026-07-18 birthday). Daily
            # cadence; the classifier prompt + caps live in
            # _meta/calendar-promotion-detect/config/detect.yaml.
            ("_calendar_promotion_detector", "Calendar-promotion"),
            # Rule 21 (Calendar v2 P5, 2026-07-27) — calendar entries that
            # overlap in time. Deterministic (interval arithmetic, no LLM);
            # proposes a real free slot to move one to, and NEVER moves
            # anything itself — a person is allowed to double-book.
            ("_overbooking_detector", "Over-booking"),
            # Rule 21 + Rule 26 (2026-07-27) — recurring ingest failures whose
            # only real remedy is a code change (no .docx parser, no OCR for
            # scanned PDFs). Replays failures through the same remediation
            # catalog the /pipeline cards render, so the inbox says exactly
            # what the user was shown. Daily cadence + flood cap in
            # _meta/failure-remediation/config/limits.yaml.
            # Bots A2 (2026-09-02) — integrations the agent needed and
            # could not use (structured not_connected refusals over the
            # YAML threshold). Approve acknowledges; connecting is the user's.
            ("_integration_gap_detector", "Integration-gap"),
            # ARMS Phase 4 (2026-10-31) — a manual action the agent could do,
            # repeated daily or weekly at a steady time → a routine draft.
            ("_routine_suggestion_detector", "Routine-suggestion"),
            # ARMS Phase 6 (2026-11-04) — a connected outside app the agent
            # never called in the window while its tools took prompt space.
            # Approve acknowledges; disconnecting is the user's.
            ("_unused_app_detector", "Unused-app"),
            # Bots B2 (2026-09-03) — a signed-in site in the agent browser
            # whose session is old or expired. Proposes sign-out; never
            # expires anything itself (Rule 30).
            ("_site_session_stale_detector", "Site-session-stale"),
            # Bots B6 (2026-09-07) — routines the cron engine had to BLOCK
            # after a gap (this computer asleep or off past the catch-up
            # window). Approve acknowledges; the remedies are the user's.
            ("_blocked_offline_detector", "Routine-blocked-offline"),
            ("_remediation_gap_detector", "Remediation-gap"),
        ):
            if _detectors_deferred:
                break
            detector = getattr(self, attr_name, None)
            if detector is None:
                continue
            try:
                import time as _t3
                if not detector.enabled:
                    continue
                cadence_hours = float(detector.cadence_hours or 24)
                last_ts_attr = f"_last_{attr_name}_run"
                last_ts = getattr(self, last_ts_attr, 0.0)
                now_t = _t3.time()
                if now_t - last_ts < cadence_hours * 3600:
                    continue
                result = await detector.detect_and_propose()
                setattr(self, last_ts_attr, now_t)
                proposals = result.get("proposals_written", 0)
                if proposals:
                    log.info(
                        "%s detector: %d new proposal(s) — review at /proposals",
                        label, proposals,
                    )
                else:
                    log.debug(
                        "%s detector: 0 written, %d skipped",
                        label, result.get("skipped_dedup", 0),
                    )
            except Exception:
                log.debug("%s detector failed", label, exc_info=True)

        # ── Uncategorized-draft sweep (Rule 10, 2026-08-05) ──────────
        #
        # DELIBERATELY not in the detector list above: that loop calls
        # `detect_and_propose()` and logs `proposals_written`, and this
        # proposes nothing. It re-queues work the system already committed to
        # doing at ingest but never finished — the queue guarantees a job RUNS,
        # not that it achieved anything, so a draft ingested while the
        # classifier was broken keeps blank categories forever with an empty
        # queue and no sign of trouble.
        sweep = getattr(self, "_categorize_sweep", None)
        if sweep is not None and not _detectors_deferred:
            try:
                import time as _t4
                if sweep.enabled:
                    last = getattr(self, "_last_categorize_sweep_run", 0.0)
                    now_s = _t4.time()
                    if now_s - last >= float(sweep.cadence_hours or 6) * 3600:
                        result = await sweep.sweep()
                        self._last_categorize_sweep_run = now_s
                        if result.get("requeued"):
                            log.info(
                                "Categorize sweep: re-queued %d draft(s) whose "
                                "categorization never landed",
                                result["requeued"],
                            )
                        # Exhausted drafts are NAMED at info level, not buried:
                        # they are the ones a person has to look at, because
                        # nothing automatic will place them.
                        for row in result.get("exhausted_drafts") or []:
                            log.info(
                                "Categorize sweep: draft %s still has %s "
                                "unplaced line(s) after %s attempts — needs a "
                                "human",
                                row.get("txn_id"), row.get("outstanding"),
                                row.get("attempts"),
                            )
            except Exception:
                log.debug("Categorize sweep failed", exc_info=True)

        # ── Career coach — continuous screening (2026-08-16) ──────────
        #
        # Same shape as the sweep, same reason it is not a "detector": it
        # proposes nothing. It finds listings that have never been screened
        # and queues ONE `career_screen_listing` job each (the work queue
        # owns retries — Rule 10), so the user's "is this worth my time?"
        # is answered without them pressing anything. Cadence + per-cycle
        # cap + the pipeline statuses it touches live in the
        # `career-screener` skill YAML.
        screener = getattr(self, "_career_screener_runner", None)
        if screener is not None and not _detectors_deferred:
            try:
                import time as _t5
                if screener.enabled:
                    last = getattr(self, "_last_career_screener_run", 0.0)
                    now_c = _t5.time()
                    if now_c - last >= float(screener.cadence_hours or 1) * 3600:
                        result = await screener.run_cycle()
                        self._last_career_screener_run = now_c
                        if result.get("queued"):
                            log.info(
                                "Career screener: queued %d listing(s) for screening "
                                "(%d unscreened in total)",
                                result["queued"], result.get("total_unscreened", 0),
                            )
            except Exception:
                log.debug("Career screener runner failed", exc_info=True)

        # ── Email drafts that learn (Rule 27, 2026-11-21) ──
        # Pairs each draft the agent saved with the message the user sent
        # from their Sent folder; an edited one becomes a correction the
        # drafter reads through email_style. Cadence in the email-learning
        # skill YAML.
        matcher = getattr(self, "_email_draft_matcher", None)
        if matcher is not None and not _detectors_deferred:
            try:
                import time as _t6
                if matcher.enabled:
                    last = getattr(self, "_last_email_draft_match", 0.0)
                    now_m = _t6.time()
                    if now_m - last >= float(matcher.cadence_hours or 2) * 3600:
                        result = await matcher.run_cycle()
                        self._last_email_draft_match = now_m
                        if result.get("sent_edited") or result.get("sent_as_is"):
                            log.info(
                                "Email learning: %d draft(s) edited by the user, %d sent as written",
                                result.get("sent_edited", 0), result.get("sent_as_is", 0),
                            )
            except Exception:
                log.warning("Email draft matcher failed", exc_info=True)

        # ── Stale-claim re-research (P3.7 smart add #8) ──
        # Heartbeat picks ONE stale ``(as of YYYY-MM)`` marker per day,
        # fires `research_topic` against it, and lands a Rule 21
        # ``research_update`` proposal so the user can review the
        # fresh dossier. Master switch off by default — the manual
        # `GET /api/research/stale-claims` scanner ships first; users
        # opt in to the autonomous loop once they trust the picks.
        # Strategy in ``_meta/research-perplexity/config/perplexity.yaml``
        # under the ``stale_claim:`` block; engine reads it via
        # ``StaleClaimResearcher.config()``.
        stale_researcher = getattr(self, "_stale_claim_researcher", None)
        if stale_researcher is not None:
            try:
                # Throttle is enforced inside ``run_once_if_due`` via
                # cadence_hours + the instance's own ``_last_run_ts``.
                # We still consult the load gate here so the loop
                # defers when foreground work is heavy — the
                # `_exec_research_topic` call hits Perplexity over the
                # network so it's I/O-bound + not GIL-blocking, but
                # the dossier write + mention indexer DO compete with
                # active ingest cycles for the writer lock.
                load_gate = getattr(self, "_load_gate", None)
                if load_gate is not None and await load_gate.is_busy():
                    log.debug("Stale-claim researcher: deferring (load gate busy)")
                else:
                    result = await stale_researcher.run_once_if_due()
                    status = result.get("status", "unknown") if isinstance(result, dict) else "unknown"
                    if status == "ok":
                        log.info(
                            "Stale-claim researcher: re-researched %s "
                            "(marker %s, age %dmo, cost $%.4f, proposal %s)",
                            result.get("article_path", "?"),
                            result.get("marker_label", "?"),
                            int(result.get("age_months", 0) or 0)
                            if isinstance(result.get("age_months"), int | float)
                            else 0,
                            float(result.get("cost_usd", 0.0)),
                            result.get("proposal_id", ""),
                        )
                    elif status not in ("disabled", "deferred", "no_candidates"):
                        log.debug(
                            "Stale-claim researcher: status=%s details=%s",
                            status, result,
                        )
            except Exception:
                log.debug("Stale-claim researcher failed", exc_info=True)

        # ── Version update check (uses 6h cache — no PyPI spam) ──
        try:
            from agntspace.api.routes.health import (
                _check_pypi_latest,
                _get_version,
                _parse_version,
            )
            current = _get_version()
            if current != "dev":
                latest = await _check_pypi_latest()
                if latest and _parse_version(latest) > _parse_version(current):
                    if hasattr(self, "_activity") and self._activity:
                        self._activity.log(
                            "system", "update_available",
                            f"AgntSpace v{latest} is available (running v{current})",
                            {"current": current, "latest": latest},
                            importance="medium",
                        )
        except Exception:
            pass

        # ── Open week (once per asked weekday; the event is what outreach can deliver) ──
        time_service = getattr(self, "_time_service", None)
        if time_service is not None:
            try:
                await time_service.remind_open_week()
            except Exception:
                log.exception("Open-week reminder failed")

        # ── Proactive outreach (silence check, important event alerts) ──
        if hasattr(self, "_outreach") and self._outreach:
            try:
                _agent = getattr(self, "_agent", None)
                await self._outreach.check_and_reach_out(agent=_agent)
            except Exception:
                log.debug("Proactive outreach failed", exc_info=True)

        # ── Agent insights generation (proactive awareness) ──
        insights_engine = getattr(self, "_insights_engine", None)
        if insights_engine:
            try:
                snapshot = await insights_engine.generate()
                warning_count = len([i for i in snapshot.insights if i.severity == "warning"])
                if warning_count:
                    observations.append(
                        f"Agent insights: {warning_count} warning(s), "
                        f"{len(snapshot.insights) - warning_count} suggestion(s)"
                    )
            except Exception:
                log.debug("Insights generation failed", exc_info=True)

        # ── Autonomous pipeline triggers (agent-first KB health) ──
        try:
            pipeline_obs = await self._check_autonomous_pipelines()
            observations.extend(pipeline_obs)
        except Exception:
            log.debug("Autonomous pipeline check failed", exc_info=True)

        # ── Dormant-KB auto-recovery probe (dispatch state machine) ──
        # The `dormant → probe every 6h → active` transition. Runs after the
        # pipeline triggers above: those enqueue plain ingest jobs that the
        # dormant gate correctly refuses, so a dormant KB only ever heals
        # through this probe (or an explicit user reset).
        try:
            probe_obs = await self._probe_dormant_dispatch_states()
            observations.extend(probe_obs)
        except Exception:
            log.debug("Dormant dispatch-state probe failed", exc_info=True)

        # ── Phase 2 (2026-04-30) — work-queue zombie reclaim ──
        # Sweep ``state='running'`` rows whose worker died (heartbeat went
        # stale). Without this, ``counts.running`` lies forever on the
        # dashboard AND per-KB asyncio locks held by dead workers stay
        # locked. Best-effort — failures NEVER block other heartbeat work.
        if self._work_queue and hasattr(self._work_queue, "reclaim_zombies"):
            try:
                summary = await self._work_queue.reclaim_zombies()  # type: ignore[attr-defined]
                if summary.get("scanned", 0) > 0:
                    observations.append(
                        f"Reclaimed {summary['scanned']} zombie work-queue row(s) "
                        f"({summary['reclaimed']} retried, "
                        f"{summary['dead_lettered']} dead-lettered)"
                    )
            except Exception:
                log.debug("Work queue zombie reclaim failed", exc_info=True)

        # ── Autonomous goal pursuit (staggered 30s after other checks) ──
        # Throttled independently of the heartbeat cadence: the heartbeat
        # can tick every 5 min for responsiveness while pursuit keeps its
        # deliberate 15-min spacing (configurable via
        # ``schedule.goal_pursuit_seconds``). Skipping without consuming
        # the 30s stagger keeps fast-tick heartbeats cheap.
        coach = getattr(self, "_coach", None)
        if coach:
            should_run = True
            if self._last_goal_pursuit_at is not None:
                elapsed = (now - self._last_goal_pursuit_at).total_seconds()
                should_run = elapsed >= self._goal_pursuit_interval
            if should_run:
                try:
                    import asyncio as _aio
                    await _aio.sleep(30)  # stagger to avoid LLM contention with outreach

                    # Sprint α-bis (2026-05-09): defer goal pursuit when the
                    # user is actively interacting. Goal pursuit dispatches
                    # subagents that make heavy LLM calls (~6 min on local
                    # qwen2.5:14b for the loudest goals); without the gate,
                    # a chat turn arriving mid-dispatch queues behind it on
                    # Ollama. With the gate, pursuit defers to the next
                    # heartbeat tick — the user gets the local LLM,
                    # pursuit runs at night.
                    deferred = False
                    monitor = getattr(self, "_user_activity_monitor", None)
                    activity = getattr(self, "_activity", None)

                    # Sprint α-bis-2: emit started event so the frontend
                    # toaster can show a sticky progress toast while pursuit
                    # runs. Skipped when deferred (no work happened).
                    started_emitted = False

                    async def _pursue_with_progress() -> list[str]:
                        """Wrap pursuit with started/completed/failed events
                        so the front-end progress toast lights up."""
                        nonlocal started_emitted
                        if activity is not None:
                            try:
                                activity.log(
                                    category="performance",
                                    action="heartbeat_goal_pursuit_started",
                                    summary="Pursuing active goals",
                                    details={},
                                    importance="low",
                                )
                                started_emitted = True
                            except Exception:
                                log.debug(
                                    "heartbeat: started event failed",
                                    exc_info=True,
                                )
                        try:
                            obs = await self._pursue_active_goals()
                        except Exception as exc:
                            if activity is not None and started_emitted:
                                try:
                                    activity.log(
                                        category="performance",
                                        action="heartbeat_goal_pursuit_failed",
                                        summary="Goal pursuit failed",
                                        details={"error": str(exc)[:240]},
                                        importance="low",
                                    )
                                except Exception:
                                    log.debug(
                                        "heartbeat: failed event failed",
                                        exc_info=True,
                                    )
                            raise
                        if activity is not None and started_emitted:
                            try:
                                activity.log(
                                    category="performance",
                                    action="heartbeat_goal_pursuit_completed",
                                    summary="Goal pursuit completed",
                                    details={
                                        "observations_count": len(obs or []),
                                    },
                                    importance="low",
                                )
                            except Exception:
                                log.debug(
                                    "heartbeat: completed event failed",
                                    exc_info=True,
                                )
                        return obs

                    if monitor is not None:
                        try:
                            from agntspace.infra.scheduling import defer_if_active
                            goal_obs = await defer_if_active(
                                "heartbeat_goal_pursuit",
                                _pursue_with_progress,
                                monitor=monitor,
                                activity_logger=activity,
                            )
                            # defer_if_active returns None when work was
                            # deferred. Mark deferred so we DON'T advance
                            # _last_goal_pursuit_at — the next tick should
                            # re-consider as soon as user becomes idle.
                            if goal_obs is None:
                                deferred = True
                                goal_obs = []
                        except Exception:
                            log.debug("Goal pursuit gate failed", exc_info=True)
                            goal_obs = await _pursue_with_progress()
                    else:
                        goal_obs = await _pursue_with_progress()

                    observations.extend(goal_obs or [])
                    # Only advance the timestamp when pursuit actually
                    # ran. Deferred ticks intentionally leave the
                    # timestamp untouched so the next heartbeat tick
                    # re-evaluates immediately once the user goes idle,
                    # rather than waiting another full goal_pursuit
                    # interval.
                    if not deferred:
                        self._last_goal_pursuit_at = datetime.now(UTC)
                except Exception:
                    log.debug("Goal pursuit check failed", exc_info=True)

        return observations

    async def _check_autonomous_pipelines(self) -> list[str]:
        """Auto-trigger KB ingest/compile when the agent notices pending work.

        This is a key agent-first behavior: the agent doesn't wait for
        the user to click "Run Pipeline" — it notices files in the inbox
        and acts on them autonomously.
        """
        observations: list[str] = []
        kb_service = getattr(self, "_kb_service", None)
        wq = getattr(self, "_work_queue", None)
        if not kb_service or not wq:
            return observations

        # Check each KB for pending inbox files
        try:
            kbs = kb_service.list_knowledge_bases()
        except Exception:
            return observations

        for kb in kbs:
            slug = kb.get("slug", "")
            if not slug:
                continue

            # Check inbox for files that the watcher might have missed
            # (e.g., files added while server was down)
            try:
                inbox_files = kb_service._reader.list_files(
                    f"knowledge/{slug}/inbox", "*"
                )
                # Exclude both legacy ``.quarantine`` and visible ``quarantine``
                # subdirs from the pending count — ingest never re-tries those
                # automatically; user must restore via /pipeline.
                _norm = lambda p: str(p).replace("\\", "/")  # noqa: E731
                pending = [
                    f for f in inbox_files
                    if "/.quarantine/" not in _norm(f)
                    and "/quarantine/" not in _norm(f)
                    and not f.name.startswith(".")
                    and f.stat().st_size > 0
                ]
                if len(pending) > 0:
                    # Enqueue ingest job — deduplicate so we don't spam
                    job_id = await wq.enqueue(
                        "ingest",
                        {"slug": slug, "source": "heartbeat_auto"},
                        deduplicate=True,
                    )
                    if job_id:
                        observations.append(
                            f"Auto-triggered ingest for KB '{slug}' "
                            f"({len(pending)} file(s) pending)"
                        )
                        if hasattr(self, "_activity") and self._activity:
                            self._activity.log(
                                "knowledge", "auto_ingest_triggered",
                                f"Agent auto-triggered ingest for '{slug}' — {len(pending)} files pending",
                                {"kb_slug": slug, "file_count": len(pending)},
                                importance="medium",
                            )
            except Exception:
                pass

        return observations

    def _kb_pending_inbox_count(self, slug: str) -> int:
        """Count ingestable files in a KB inbox. 0 on any read failure.

        Mirrors the exclusion rules used by ``_check_autonomous_pipelines``
        and the work-queue handler's inbox short-circuit: quarantine subdirs
        (legacy ``.quarantine`` and visible ``quarantine``), dot-files, and
        zero-byte files are never counted.
        """
        kb_service = getattr(self, "_kb_service", None)
        if not kb_service:
            return 0
        try:
            inbox_files = kb_service._reader.list_files(  # noqa: SLF001
                f"knowledge/{slug}/inbox", "*",
            )
            _norm = lambda p: str(p).replace("\\", "/")  # noqa: E731
            return sum(
                1 for f in inbox_files
                if "/.quarantine/" not in _norm(f)
                and "/quarantine/" not in _norm(f)
                and not f.name.startswith(".")
                and f.stat().st_size > 0
            )
        except Exception:
            log.debug("dormant probe: inbox count failed for %s", slug, exc_info=True)
            return 0

    async def _probe_dormant_dispatch_states(self) -> list[str]:
        """Auto-recovery probe for dormant KBs (dispatch state machine).

        The state machine's documented last transition —
        ``dormant → auto-probe every 6h → success → active`` — lives here.
        Without it a dormant KB NEVER heals on its own: it stays gated until
        a human POSTs ``/api/pipeline/dispatch-state/{slug}/reset``, so a KB
        driven dormant by a since-fixed bug strands its inbox indefinitely
        (observed 2026-07-15: KB 'main' dormant 9h past the fix, one file
        un-ingested, ~1300 "dispatch state is dormant" watcher log lines).

        The LLM-recovery reset in main.py does NOT cover this: it only fires
        when work-queue LLM health flips unhealthy→healthy, and a bug that
        breaks only tool-bearing calls (the reasoning_effort 400) leaves the
        plain-completion health probe green the whole time. This probe is the
        independent recovery path for "the LLM was fine, our request wasn't".

        Deliberately probes ONLY KBs with pending inbox files: dormancy is
        harmless when there is nothing to ingest, and a probe costs a
        reasoning-tier dispatch. An empty-inbox KB is left un-stamped so it
        probes on the first cycle after real work arrives, rather than
        burning its 6h window on nothing.
        """
        observations: list[str] = []
        svc = getattr(self, "_dispatch_state", None)
        wq = getattr(self, "_work_queue", None)
        if svc is None or wq is None:
            return observations

        try:
            due = await svc.list_probe_due(scope=svc.DEFAULT_SCOPE)
        except Exception:
            log.debug("dormant probe: list_probe_due failed", exc_info=True)
            return observations
        if not due:
            return observations

        try:
            tier = svc.config.get("dormant_probe_tier", "reasoning")
        except Exception:
            tier = "reasoning"  # arch:deterministic — engine fallback per Rule 12

        for row in due:
            slug = row.slug
            pending = self._kb_pending_inbox_count(slug)
            if pending <= 0:
                continue

            # Stamp BEFORE dispatch — see mark_probe_attempted's docstring.
            # A failed/hung/crashed probe must cost one 6h window, not spin.
            try:
                if not await svc.mark_probe_attempted(slug, scope=row.scope):
                    continue  # row healed between read and stamp
            except Exception:
                log.debug("dormant probe: stamp failed for %s", slug, exc_info=True)
                continue

            try:
                # ``_dormant_probe`` bypasses the handler's dormant gate;
                # ``escalate_tier`` is the handler's existing tier hint.
                # max_attempts=1 is load-bearing: the queue's default (0)
                # means retry-forever, which would turn ONE probe into an
                # unbounded reasoning-tier retry loop that re-bypasses the
                # gate on every attempt. A probe is one shot; the next one
                # is the heartbeat's job, 6h out.
                job_id = await wq.enqueue(
                    "ingest",
                    {
                        "slug": slug,
                        "source": "dormant_probe",
                        "_dormant_probe": True,
                        "escalate_tier": tier,
                    },
                    max_attempts=1,
                    deduplicate=True,
                )
            except Exception:
                log.debug("dormant probe: enqueue failed for %s", slug, exc_info=True)
                continue

            if not job_id:
                continue
            log.info(
                "Dormant probe: KB '%s' — attempting auto-recovery at %s tier "
                "(%d file(s) pending, job=%s)",
                slug, tier, pending, job_id,
            )
            observations.append(
                f"Probing dormant KB '{slug}' for auto-recovery "
                f"({pending} file(s) pending)"
            )
            # Rule 13 — the probe is an autonomous agent action the user
            # must be able to see. The dormant→active transition emits its
            # own event from record_outcome; this covers the attempt itself,
            # which is what explains the token spend if the probe fails.
            activity = getattr(self, "_activity", None)
            if activity:
                try:
                    activity.log(
                        "knowledge", "dispatch_dormant_probe",
                        f"Auto-probing dormant KB '{slug}' — {pending} file(s) "
                        f"pending, retrying at {tier} tier",
                        {
                            "kb_slug": slug, "scope": row.scope,
                            "tier": tier, "pending_files": pending,
                            "job_id": job_id,
                            "last_error_preview": row.last_error_preview,
                        },
                        importance="medium",
                    )
                except Exception:
                    log.debug("dormant probe: activity emit failed", exc_info=True)

        return observations

    def _is_local_mode(self) -> bool:
        """True when running against a local LLM (Ollama). Used for budget
        gating — local mode has zero dollar cost so only the dispatch cap
        and futility gate are meaningful."""
        from agntspace.infra.config import get_settings
        try:
            return get_settings().llm.mode == "local"
        except Exception:
            return False

    async def _pursue_active_goals(self) -> list[str]:
        """Iterate pursuable goals and dispatch the first one that passes all gates.

        A single blocked goal (e.g. trust too low) no longer starves the rest
        of the queue — we record the block reason on the goal (so the UI can
        explain it) and try the next one. Still max 1 dispatch per tick to
        prevent parallel budget drain.

        Budget gating is mode-aware:
        - **Dispatch cap** (``max_dispatches``) — always enforced.
        - **Dollar budget** — cloud mode only (local models cost $0).
        - **Futility gate** (``max_attempts``) — always enforced by
          ``get_pursuable_goals``.
        - **Trust gate** — bypassable per goal via ``trust_override: true``.
        """
        observations: list[str] = []
        coach = getattr(self, "_coach", None)
        wq = getattr(self, "_work_queue", None)
        if not coach or not wq:
            return observations
        # Pursuing a goal sends the goal, its tasks and its projects to the
        # model. Nothing is queued while goals are gated for a cloud model.
        from agntspace.security.gated_sources import may_send  # noqa: PLC0415
        if not may_send(getattr(self, "_contract", None), "goals"):
            return observations

        try:
            pursuable = coach.get_pursuable_goals()
        except Exception:
            log.debug("Failed to get pursuable goals", exc_info=True)
            return observations

        if not pursuable:
            return observations

        for goal in pursuable:
            outcome, obs = await self._try_pursue_goal(goal)
            if obs:
                observations.append(obs)
            if outcome == "dispatched":
                break
        return observations

    async def _try_pursue_goal(self, goal: dict) -> tuple[str, str | None]:
        """Run gate checks for one goal and enqueue it when all pass.

        Returns ``(outcome, observation)`` where outcome is one of
        ``"dispatched" | "blocked" | "error"``. Blocked goals have their
        last-block reason recorded on the goal file so the UI can explain
        the halt; dispatched goals clear that marker.
        """
        coach = getattr(self, "_coach", None)
        wq = getattr(self, "_work_queue", None)
        cost = getattr(self, "_cost_tracker", None)
        activity = getattr(self, "_activity", None)
        trust_svc = getattr(self, "_trust_service", None)
        contract = getattr(self, "_contract", None)
        if not coach or not wq:
            return "error", None

        slug = goal["slug"]
        title = goal.get("title", slug)
        budget = goal["budget"]
        consumed = goal["budget_consumed"]
        dispatches = goal.get("dispatches", 0)
        max_dispatches = goal.get("max_dispatches", 50)
        trust_override = bool(goal.get("trust_override", False))
        goal_domain = goal.get("domain", "general")
        local_mode = self._is_local_mode()

        def _record_block(reason: str, details: dict, *, importance: str = "medium", event_action: str = "goal_pursuit_blocked", event_category: str = "trust") -> None:
            try:
                coach.record_block(slug, reason, details)
            except Exception:
                log.debug("record_block failed for %s", slug, exc_info=True)
            if activity:
                try:
                    activity.log(
                        event_category, event_action,
                        f"Goal '{slug}' pursuit blocked: {reason}",
                        {"goal_slug": slug, **details},
                        importance=importance,
                    )
                except Exception:
                    log.debug("activity.log failed", exc_info=True)

        # Gate 0: trust level (bypassable per goal via trust_override).
        # Uses check_goal_trust so the goal's own domain drives the gate
        # (not a derived action domain), and the slug carries per-goal
        # evidence so feedback on goal A doesn't shift goal B in the same
        # domain. New goals with no direct signals fall back to the domain
        # aggregate — identical behavior to the pre-per-goal world until
        # goal-specific evidence accumulates.
        if trust_svc and not trust_override:
            proactivity = contract.rules.proactivity if contract else "advisor"
            # Autopilot feeds the same Rule-18 gate — see automation/autopilot.py.
            # This checkpoint matters most for autopilot: goal pursuit is the
            # autonomous work the user turns it on FOR.
            from agntspace.automation.autopilot import (
                effective_proactivity as _eff_pro,
            )
            proactivity = await _eff_pro(getattr(self, "_autopilot", None), proactivity)
            trust_check = trust_svc.check_goal_trust(
                goal_domain, proactivity, is_autonomous=True, goal_key=slug,
            )
            from agntspace.trust.service import _TRUST_LEVEL_INDEX
            effective_idx = _TRUST_LEVEL_INDEX.get(trust_check.effective_level, 0)
            if effective_idx < 2:  # Below Assistant
                _record_block(
                    "trust_too_low",
                    {
                        "domain": goal_domain,
                        "effective_level": trust_check.effective_level,
                        "domain_trust": trust_check.domain_trust,
                        "proactivity": proactivity,
                        "effective_score": getattr(trust_check, "effective_score", None),
                        "goal_key": slug,
                    },
                )
                return "blocked", (
                    f"Goal '{title}' halted: trust too low in '{goal_domain}' "
                    f"(have {trust_check.effective_level}, need Assistant)"
                )

        # Gate 1: dispatch cap (universal — works in ALL modes)
        if dispatches >= max_dispatches:
            reason = f"Dispatch limit reached ({dispatches}/{max_dispatches})"
            _record_block(
                "dispatch_limit",
                {"dispatches": dispatches, "max_dispatches": max_dispatches},
                importance="high",
                event_action="goal_pursuit_paused",
                event_category="system",
            )
            try:
                coach.set_pursuit_status(slug, "paused", reason=reason)
            except Exception:
                log.debug("set_pursuit_status failed for %s", slug, exc_info=True)
            return "blocked", f"Goal '{title}' paused: {reason}"

        # Gate 2: dollar budget (cloud mode only — local is free).
        # Gap 7 fix: budget == 0 means "no cap set" (the default for goals
        # created without a budget). Skip the check entirely — the
        # dispatch cap is the real gate in that case. Users who want a
        # dollar cap set budget > 0 explicitly.
        if not local_mode and cost and budget > 0:
            try:
                check = await cost.check_goal_budget(slug, budget)
                if not check["allowed"]:
                    _record_block(
                        "budget_exhausted",
                        {"spent": check.get("spent"), "budget": budget},
                        importance="high",
                        event_action="goal_pursuit_paused",
                        event_category="system",
                    )
                    try:
                        coach.set_pursuit_status(slug, "paused", reason="Budget exhausted")
                    except Exception:
                        log.debug("set_pursuit_status failed", exc_info=True)
                    return "blocked", (
                        f"Goal '{title}' budget exhausted "
                        f"(${check['spent']:.2f} / ${budget:.2f})"
                    )
            except Exception:
                log.debug("Goal budget check failed for %s", slug, exc_info=True)

        if local_mode:
            budget_remaining_str = f"local mode (free), dispatch {dispatches + 1}/{max_dispatches}"
        else:
            budget_remaining_str = f"${budget - consumed:.2f} remaining, dispatch {dispatches + 1}/{max_dispatches}"

        # Enqueue pursuit job
        try:
            job_id = await wq.enqueue(
                "pursue_goal",
                {
                    "goal_slug": slug,
                    "goal_title": title,
                    "goal_metric": goal.get("success_metric", ""),
                    "budget_remaining": budget - consumed,
                    "dispatch_number": dispatches + 1,
                    "max_dispatches": max_dispatches,
                    "local_mode": local_mode,
                    # A3: a goal may name the bot that pursues it (frontmatter
                    # assigned_agents); the handler validates and falls back.
                    "agent_key": (goal.get("assigned_agents") or [""])[0],
                },
                deduplicate=True,
            )
        except Exception:
            log.debug("Failed to enqueue goal pursuit for %s", slug, exc_info=True)
            return "error", None

        if job_id:
            try:
                coach.clear_block(slug)
            except Exception:
                log.debug("clear_block failed for %s", slug, exc_info=True)
            return "dispatched", (
                f"Dispatched pursuit of goal '{title}' ({budget_remaining_str})"
            )
        return "blocked", f"Goal '{title}' pursuit already queued"

    def _check_memory(self) -> str | None:
        """Run one memory-monitor tick and return an observation string.

        Returns None on OK / NO_DATA (silent), the threshold-crossing
        message otherwise. The observation is appended to the heartbeat's
        log for that tick — visible in /api/activity and the cardiogram.

        Lazy-constructs the monitor on first call so existing tests that
        instantiate Heartbeat without monitor wiring keep working. The
        ceiling callback is the standard one (record_shutdown_reason +
        SIGINT) — see infra/memory_monitor.py for design rationale.

        Never raises — caller's outer except still catches anything that
        slips through, but each subsystem boundary has its own guard.
        """
        try:
            from agntspace.infra.memory_monitor import (
                MemoryAction,
                MemoryMonitor,
                MemoryMonitorConfig,
                default_ceiling_callback,
            )

            if self._memory_monitor is None:
                # First tick — load YAML config + wire the standard ceiling
                # callback. Strategy lives in
                # _meta/memory-monitor/config/limits.yaml (Rule 12). Fail-soft:
                # any error reading or parsing the YAML falls back to the
                # deterministic _DEFAULT_*_MB constants in memory_monitor.py.
                config = MemoryMonitorConfig()
                if self._skill_loader is not None:
                    try:
                        block = self._skill_loader.load_skill_config_file(
                            "memory-monitor", "limits.yaml",
                        )
                        if block:
                            config = MemoryMonitorConfig.from_yaml_block(block)
                    except Exception:
                        log.debug(
                            "memory_monitor: YAML load failed, using defaults",
                            exc_info=True,
                        )
                self._memory_monitor = MemoryMonitor(
                    on_ceiling_exceeded=default_ceiling_callback,
                    config=config,
                )

            snapshot = self._memory_monitor.check()  # type: ignore[union-attr]
            self._last_memory_snapshot = snapshot

            if snapshot.action == MemoryAction.OK:
                # Log every tick at DEBUG so a quiet day still shows the
                # RSS trajectory. Production log level swallows DEBUG by
                # default; troubleshooting can flip it on.
                if snapshot.rss_mb is not None:
                    log.debug("Heartbeat: memory %.0f MB (ok)", snapshot.rss_mb)
                return None

            if snapshot.action == MemoryAction.NO_DATA:
                return None  # Platform doesn't support RSS reading; silent.

            if snapshot.action == MemoryAction.WARN_CROSSED:
                msg = (
                    f"Heartbeat: memory crossed warn threshold "
                    f"({snapshot.rss_mb:.0f} MB > {snapshot.crossed_threshold_mb} MB)"
                )
                log.info(msg)
                return msg

            if snapshot.action == MemoryAction.ALARM_CROSSED:
                msg = (
                    f"Heartbeat: memory crossed alarm threshold "
                    f"({snapshot.rss_mb:.0f} MB > {snapshot.crossed_threshold_mb} MB) "
                    f"— consider restarting before the ceiling is reached"
                )
                log.warning(msg)
                return msg

            if snapshot.action == MemoryAction.CEILING_EXCEEDED:
                msg = (
                    f"Heartbeat: memory ceiling exceeded "
                    f"({snapshot.rss_mb:.0f} MB > {snapshot.crossed_threshold_mb} MB) "
                    f"— graceful shutdown initiated via SIGINT"
                )
                log.error(msg)
                return msg

        except Exception:  # noqa: BLE001
            log.debug("memory_monitor: _check_memory failed", exc_info=True)

        return None

    async def get_history(self, hours: int = 24, limit: int = 200) -> list[dict]:
        """Get heartbeat history for the cardiogram chart."""
        if not self._db:
            return []
        from datetime import timedelta

        cutoff = (datetime.now(UTC) - timedelta(hours=hours)).isoformat()
        cursor = await self._db.execute(
            "SELECT ts, pulse_type, status, observations, active_tasks, blocked_tasks, overdue_tasks "
            "FROM heartbeat_log WHERE ts >= ? ORDER BY ts DESC LIMIT ?",
            (cutoff, limit),
        )
        rows = await cursor.fetchall()
        return [
            {
                "ts": row[0],
                "pulse_type": row[1],
                "status": row[2],
                "observations": row[3],
                "active_tasks": row[4],
                "blocked_tasks": row[5],
                "overdue_tasks": row[6],
            }
            for row in reversed(rows)  # chronological order
        ]

    async def get_deviations(self, limit: int = 50) -> list[dict]:
        """Get recent deviations (non-normal pulses)."""
        if not self._db:
            return []
        cursor = await self._db.execute(
            "SELECT ts, status, observations, blocked_tasks, overdue_tasks, details "
            "FROM heartbeat_log WHERE status != 'normal' ORDER BY ts DESC LIMIT ?",
            (limit,),
        )
        rows = await cursor.fetchall()
        return [
            {
                "ts": row[0],
                "status": row[1],
                "observations": row[2],
                "blocked_tasks": row[3],
                "overdue_tasks": row[4],
                "details": row[5],
            }
            for row in rows
        ]

    async def get_status(self) -> dict:
        """Get current heartbeat status summary."""
        last_pulse = None
        total_pulses = 0
        total_deviations = 0

        if self._db:
            cursor = await self._db.execute(
                "SELECT ts, status FROM heartbeat_log ORDER BY ts DESC LIMIT 1"
            )
            row = await cursor.fetchone()
            if row:
                last_pulse = {"ts": row[0], "status": row[1]}

            cursor = await self._db.execute("SELECT COUNT(*) FROM heartbeat_log")
            total_pulses = (await cursor.fetchone())[0]

            cursor = await self._db.execute(
                "SELECT COUNT(*) FROM heartbeat_log WHERE status != 'normal'"
            )
            total_deviations = (await cursor.fetchone())[0]

        # Include active dispatches from orchestrator
        active_dispatches: dict[str, str] = {}
        if self._orchestrator:
            try:
                active_dispatches = self._orchestrator.get_active_dispatches()
            except Exception:
                pass

        # Goal-pursuit ETA is independent of heartbeat ETA when the two
        # intervals differ. Callers (goals API route, UI) should prefer
        # this block over the heartbeat last_pulse when reporting "when
        # will this goal potentially dispatch" because that's actually
        # what the user is asking about in the pursuit panel.
        goal_pursuit_block: dict = {
            "interval_seconds": self._goal_pursuit_interval,
            "last_pursuit_at": None,
            "next_pursuit_at": None,
        }
        if self._last_goal_pursuit_at is not None:
            from datetime import timedelta
            last_iso = self._last_goal_pursuit_at.isoformat()
            next_dt = self._last_goal_pursuit_at + timedelta(
                seconds=self._goal_pursuit_interval
            )
            goal_pursuit_block["last_pursuit_at"] = last_iso
            goal_pursuit_block["next_pursuit_at"] = next_dt.isoformat()

        # Pacing block — reports the LAST resolved decision so the UI can
        # explain why the next tick is when it is. "disabled" reason means
        # pacing is off and the base interval is in effect (legacy behavior).
        pacing_block: dict = {
            "enabled": False,
            "base_seconds": self._interval,
            "effective_seconds": self._interval,
            "reason": "disabled",
            "multiplier": 1.0,
        }
        if self._last_pacing is not None:
            cfg = self._pacing_config()
            pacing_block = {
                "enabled": bool(cfg and cfg.get("enabled")),
                "base_seconds": self._interval,
                "effective_seconds": self._last_pacing.seconds,
                "reason": self._last_pacing.reason,
                "multiplier": self._last_pacing.multiplier,
            }

        return {
            "running": self._running,
            "interval_seconds": self._interval,
            "goal_pursuit_interval_seconds": self._goal_pursuit_interval,
            "last_pulse": last_pulse,
            "total_pulses": total_pulses,
            "total_deviations": total_deviations,
            "active_dispatches": active_dispatches,
            "goal_pursuit": goal_pursuit_block,
            "pacing": pacing_block,
        }

    def _seconds_until_next_slot(self) -> float:
        """Calculate seconds until the next clock-aligned slot.

        With a 15-minute interval, pulses land on :00, :15, :30, :45.
        With a 30-minute interval, pulses land on :00, :30.
        """
        now = datetime.now(UTC)
        interval_min = self._interval // 60 or 1
        current_min = now.minute
        next_slot = ((current_min // interval_min) + 1) * interval_min
        seconds_into_minute = now.second + now.microsecond / 1_000_000
        wait = (next_slot - current_min) * 60 - seconds_into_minute
        if wait <= 0:
            wait += self._interval
        return wait

    def _now_local(self) -> datetime:
        """Current time in the user's local timezone (naive datetime).

        Falls back to system local time when ScheduleSettings.timezone
        isn't set or parsing fails. Never raises.
        """
        tz_name = ""
        try:
            if self._settings and hasattr(self._settings, "schedule"):
                tz_name = getattr(self._settings.schedule, "timezone", "") or ""
        except Exception:
            tz_name = ""

        if tz_name:
            try:
                from zoneinfo import ZoneInfo
                return datetime.now(ZoneInfo(tz_name)).replace(tzinfo=None)
            except Exception:
                log.debug("Pacing: invalid timezone %r, falling back to system local", tz_name)

        # System local time — works on every platform.
        return datetime.now()

    def _pacing_signals(self) -> dict:
        """Live signals consumed by the pacing decision function.

        Counts are best-effort — pacing falls through to base on any
        error so a broken signal source never blocks the heartbeat.
        """
        pending = 0
        active_goals = 0

        if self._work_queue is not None:
            try:
                status = getattr(self._work_queue, "status", None)
                if callable(status):
                    wq_status = status()
                    # Both dict and sync-only shapes have a 'pending' key.
                    if isinstance(wq_status, dict):
                        pending = int(wq_status.get("pending", 0) or 0)
            except Exception:
                pending = 0

        if self._coach is not None:
            try:
                goals = getattr(self._coach, "list_goals", None)
                if callable(goals):
                    all_goals = goals() or []
                    active_goals = sum(
                        1 for g in all_goals
                        if isinstance(g, dict) and g.get("pursuit_status") == "pursuing"
                    )
            except Exception:
                active_goals = 0

        return {"pending_queue": pending, "active_goals": active_goals}

    def _pacing_config(self) -> dict | None:
        """Load the pacing block from the heartbeat-pulse skill YAML.

        Returns None when the skill loader isn't wired or the skill isn't
        installed — the engine treats None as 'pacing disabled', which
        matches pre-pacing behavior exactly.
        """
        if self._skill_loader is None:
            return None
        try:
            cfg = self._skill_loader.get_skill_config("heartbeat-pulse", None)
        except TypeError:
            # Older SkillLoader signatures require a specific block name.
            try:
                cfg = self._skill_loader.get_skill_config("heartbeat-pulse", "pacing")
                return cfg if isinstance(cfg, dict) else None
            except Exception:
                return None
        except Exception:
            return None

        if not isinstance(cfg, dict):
            return None
        # Accept either the whole skill dict (with a 'pacing:' block) or
        # the pacing block directly — get_skill_config has varied over time.
        return cfg.get("pacing", cfg) if isinstance(cfg.get("pacing"), dict) else cfg

    def _resolve_sleep(self) -> PacingDecision:
        """Compute the next sleep duration, with adaptive pacing if enabled.

        When pacing is off or not configured, returns the clock-aligned
        base sleep so legacy behavior is preserved exactly. When on,
        consults `compute_sleep()` with live signals + the user's local
        time + the YAML config.
        """
        cfg = self._pacing_config()
        if not cfg or not cfg.get("enabled"):
            # Clock-aligned base (legacy behavior).
            wait = self._seconds_until_next_slot()
            decision = PacingDecision(
                seconds=wait,
                reason="base",
                multiplier=1.0,
            )
            self._last_pacing = decision
            return decision

        decision = compute_sleep(
            base_seconds=float(self._interval),
            now_local=self._now_local(),
            cfg=cfg,
            signals=self._pacing_signals(),
        )
        self._last_pacing = decision
        return decision

    async def _loop(self) -> None:
        """Main heartbeat loop — pulses with adaptive pacing when configured.

        When pacing is disabled (default), pulses land on clean clock
        boundaries (e.g. :00, :15, :30, :45). When enabled, sleep duration
        is determined by the pacing decision function, which may slow the
        loop in quiet hours or speed it up when work is pending.
        """
        # Immediate pulse on startup, then defer to pacing.
        try:
            await self.run_once()
        except Exception:
            log.exception("Heartbeat startup pulse failed")

        decision = self._resolve_sleep()
        log.debug(
            "Heartbeat: next pulse in %.0fs (reason=%s, x%.2f)",
            decision.seconds, decision.reason, decision.multiplier,
        )
        await asyncio.sleep(decision.seconds)

        while self._running:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                break
            except Exception:
                log.exception("Heartbeat error")
            decision = self._resolve_sleep()
            await asyncio.sleep(decision.seconds)
