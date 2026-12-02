"""Memory engine — generates daily memory files, compacts into layered summaries.

This is the brain's consolidation process:
1. Daily: gathers all activity → writes memory/YYYY/MM/memory_YYYY-MM-DD.md
2. Weekly: compacts dailies → memory/summaries/week.md
3. Monthly: compacts weeklies → memory/summaries/month.md
4. Quarterly: compacts monthlies → memory/summaries/quarter.md
5. Yearly: compacts quarterlies → memory/summaries/year.md
6. Long-term: distills permanent facts → memory/summaries/longterm.md

Each layer only reads from the layer below it. MEMORY.md is an assembled view.
Daily files are never deleted — they are the epistemic ground truth.
Also supports real-time fact extraction during conversations.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agntspace.coach.service import CoachService
    from agntspace.infra.cost_tracker import CostTracker
    from agntspace.integrations.email_client import EmailIntegration
    from agntspace.journal.service import JournalService
    from agntspace.llm.base import LLMProvider
    from agntspace.memory.conversation import ConversationMemory
    from agntspace.memory.graph import KnowledgeGraph
    from agntspace.tasks.service import TaskService
    from agntspace.trust.service import TrustService
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter

from agntspace.memory.pending import pending_memory_date, resolve_pending_memory_path
from agntspace.vault.reader import dump_frontmatter, set_frontmatter_field

log = logging.getLogger(__name__)


class MemoryEngine:
    """Generates daily memory files and maintains the knowledge base."""

    def __init__(
        self,
        vault_reader: VaultReader,
        vault_writer: VaultWriter,
        llm: LLMProvider,
        conversation_memory: ConversationMemory | None = None,
        journal: JournalService | None = None,
        task_service: TaskService | None = None,
        trust_service: TrustService | None = None,
        coach: CoachService | None = None,
        email: EmailIntegration | None = None,
        cost_tracker: CostTracker | None = None,
        knowledge_graph: KnowledgeGraph | None = None,
        skill_loader: object | None = None,
        model_router: object | None = None,
        mention_indexer=None,
    ) -> None:
        self._reader = vault_reader
        self._writer = vault_writer
        self._llm = llm
        self._model_router = model_router
        self._memory = conversation_memory
        self._journal = journal
        self._tasks = task_service
        self._trust = trust_service
        self._coach = coach
        self._email = email
        self._costs = cost_tracker
        self._graph = knowledge_graph
        self._skill_loader = skill_loader
        self._agent: object | None = None  # injected post-hoc from main.py
        self._orchestrator: object | None = None  # injected post-hoc for activity tracking
        self._activity: object | None = None  # injected post-hoc — ActivityLogger
        self._decisions: object | None = None  # injected post-hoc — DecisionLogger
        self._contract: object | None = None  # injected post-hoc — ContractEnforcer
        # Phase 1 second-brain integration. None = no-op.
        self._mention_indexer = mention_indexer
        # User corrections ledger — lazy (see `corrections` property).
        self._corrections: object | None = None
        # 2026-05-12 perf relief: real-time triple extraction during chat
        # makes a synchronous LLM call after every substantive message.
        # On a 1700-article vault with local 32B reasoning model, a single
        # call can wedge the event loop for 5+ minutes. Default True for
        # back-compat; main.py reads ``config.toml [memory].realtime_extraction``
        # and flips False when the user opts out.
        self._realtime_extraction_enabled: bool = True

    def _index_mentions(self, path: str, text: str, context_type: str) -> None:
        """Phase 1 — index entity references from generated memory content
        into the graph as ``references`` triples. Never raises."""
        indexer = self._mention_indexer
        if indexer is None:
            return
        try:
            indexer.index(text, source_path=path, context_type=context_type)
        except Exception:  # noqa: BLE001
            log.debug("MentionIndexer failed for %s", path, exc_info=True)

    def _get_model_name(self) -> str:
        """Extract the current model name."""
        try:
            if self._agent and hasattr(self._agent, "_llm") and hasattr(self._agent._llm, "_model"):
                return self._agent._llm._model
        except Exception:
            pass
        try:
            if hasattr(self._llm, "_model"):
                return self._llm._model
        except Exception:
            pass
        return "unknown"

    async def generate_daily_memory(self, date: str | None = None) -> dict:
        """Generate the daily memory file for a given date via the main agent.

        Gathers all activity, sends to agent for synthesis with [[wiki-links]],
        writes memory file, updates MEMORY.md, rebuilds graph.

        Wrapped in ``scoped_operation`` (Rule #17 Tier B) so every vault
        write + triple extraction + compaction under this call shares
        one ``memory-consolidate-*`` correlation id visible in /decisions.
        """
        if not date:
            from agntspace.infra.timezone import local_today
            date = local_today()

        # Gather all activity for this day — no vault writes yet so this
        # runs OUTSIDE the scoped_operation block. The early-return path
        # for empty activity doesn't need observability wrapping either.
        activity = await self._gather_activity(date)

        if not activity.strip():
            return {"date": date, "status": "no_activity"}

        from agntspace.activity.scoped import scoped_operation

        year, month, day = date.split("-")
        memory_path = f"memory/{year}/{month}/memory_{date}.md"

        # Sprint α-bis-2 follow-up (2026-05-11): emit performance-category
        # _started/_completed/_failed events so the frontend toaster lights
        # up a sticky progress toast for this nested work. scoped_operation
        # already emits the same triple at category="automation" for the
        # /decisions audit trail; this twin pair at category="performance"
        # is the UI signal (matches daily_cycle._do_safe_generate +
        # heartbeat goal pursuit patterns). Skipped above for empty-activity
        # days — silent skip, no flicker toast.
        _started_emitted = False
        if self._activity is not None:
            try:
                self._activity.log(
                    category="performance",
                    action="memory_consolidate_started",
                    summary=f"Memory consolidation for {date} started",
                    details={"date": date, "target": memory_path},
                    importance="low",
                )
                _started_emitted = True
            except Exception:
                log.debug("memory_consolidate: started event failed", exc_info=True)

        try:
            async with scoped_operation(
                writer=self._writer,
                contract=self._contract,
                decisions=self._decisions,
                activity=self._activity,
                actor="main",
                action_type="memory_consolidate",
                action_target=memory_path,
                reason="memory_consolidate",
                scope_prefix="memory-consolidate",
                rationale=f"Daily memory consolidation for {date}",
                caller="daily_cycle",
                skill_context=["memory-consolidate"],
            ) as _scope:
                result = await self._do_generate_daily_memory(date, activity, memory_path, _scope)
        except Exception as exc:
            if self._activity is not None and _started_emitted:
                try:
                    self._activity.log(
                        category="performance",
                        action="memory_consolidate_failed",
                        summary=f"Memory consolidation for {date} failed",
                        details={
                            "date": date,
                            "target": memory_path,
                            "error": str(exc)[:240],
                        },
                        importance="low",
                    )
                except Exception:
                    log.debug("memory_consolidate: failed event failed", exc_info=True)
            raise

        if self._activity is not None and _started_emitted:
            try:
                self._activity.log(
                    category="performance",
                    action="memory_consolidate_completed",
                    summary=f"Memory consolidation for {date} completed",
                    details={
                        "date": date,
                        "target": memory_path,
                        "status": (result or {}).get("status") if isinstance(result, dict) else None,
                    },
                    importance="low",
                )
            except Exception:
                log.debug("memory_consolidate: completed event failed", exc_info=True)
        return result

    async def _do_generate_daily_memory(
        self, date: str, activity: str, memory_path: str, _scope: object,
    ) -> dict:
        """Internal memory generation body — caller owns the scoped_operation."""
        # (Original body below. Kept inside a helper so callers that
        # already own a scope — e.g., post-EOD cascade — don't re-wrap.)

        # Synthesis prompt: asks for prose + permanent facts ONLY.
        # Triples are NOT requested here — entity extraction runs as a
        # separate pass on the synthesized memory_content, so structural
        # labels in `activity` (e.g., "## User Journal") can never leak
        # into the graph as entities.
        task_instruction = (
            f"Synthesize today's activity ({date}) into a daily memory file.\n\n"
            "Create [[wiki-links]] for every person, company, project, and key concept.\n"
            "Link generously — more connections = smarter graph.\n\n"
            "CRITICAL: NEVER fabricate, invent, or hallucinate information. "
            "Every person, project, task, and fact you mention MUST appear in "
            "the activity data provided below. If the day was quiet with little "
            "activity, produce a short memory noting that — do NOT fill gaps "
            "with invented content.\n\n"
            "Output exactly two fenced blocks:\n"
            "1. ```memory\n(the daily memory content with sections and [[links]])\n```\n"
            "2. ```permanent\n(new facts for MEMORY.md, or 'no updates')\n```\n\n"
            "Output ONLY these two fenced blocks, nothing else."
        )

        # Track activity so constellation shows memory consolidation
        if self._orchestrator and hasattr(self._orchestrator, "_active_tasks"):
            self._orchestrator._active_tasks["main"] = f"Memory consolidation ({date})"
        try:
            response_text = await self._agent.process_task(
                task=task_instruction, context=activity, model_tier="capable",
                slot="memory-consolidate",
            )
        finally:
            if self._orchestrator and hasattr(self._orchestrator, "_active_tasks"):
                self._orchestrator._active_tasks.pop("main", None)

        # Sanitize — local models sometimes output raw JSON
        from agntspace.automation.daily_cycle import sanitize_llm_output
        response_text = sanitize_llm_output(response_text)

        # ── Fabrication detection (Rule #16) ──────────────────────
        try:
            from agntspace.automation.fabrication_detector import check_memory_fabrication
            fab_report = check_memory_fabrication(response_text, activity, layer="daily", vault_reader=self._reader)
            if fab_report.was_modified:
                response_text = fab_report.clean_output
                log.warning(
                    "Daily memory consolidation: stripped %d fabricated names: %s",
                    len(fab_report.fabricated_names),
                    ", ".join(fab_report.fabricated_names),
                )
        except Exception as fab_exc:
            log.debug("Fabrication check failed for daily memory: %s", fab_exc)

        # ── Corrections tombstone net ──────────────────────────────
        # Runs on the raw response BEFORE block extraction, so a corrected
        # claim can neither land in the daily file (ground truth for every
        # future compaction) nor in the pending memory updates (the
        # per-file approval path where the poison used to enter).
        corrected_claims = self._active_corrected_claims()
        if corrected_claims:
            _yaml_cfg = self._load_compaction_config()
            response_text = self._apply_corrections_filter(
                response_text, corrected_claims,
                (_yaml_cfg.get("corrections", {}) if _yaml_cfg else {}),
                label="memory-daily",
            )

        # Parse output
        memory_content = self._extract_block(response_text, "memory")
        permanent_updates = self._extract_block(response_text, "permanent")

        if not memory_content:
            # Fallback: strip any fenced blocks from raw response to avoid
            # leaking ```permanent and ```triples sections into the memory file
            memory_content = self._strip_fenced_blocks(response_text)

        # Write daily memory file — memory_path was computed by the
        # outer scope wrapper and passed in.
        #
        # Local clock: `date` is already the user's calendar day (local_today()
        # at :127), so a UTC wall clock here would contradict the filename this
        # very content lands in — "memory_2026-07-15.md" stamped 22:30 for an
        # event the user lived at 00:30 on the 16th.
        from agntspace.infra.timezone import now_local

        now = now_local()
        model = self._get_model_name()

        full_content = (
            f"---\n"
            f'title: "Memory — {date}"\n'
            f'date: "{date}"\n'
            f'generated_at: "{now.strftime("%H:%M %Z")}"\n'
            f"type: daily_memory\n"
            f"author: agent\n"
            f"agent: main\n"
            f'model: "{model}"\n'
            f'description: "Daily memory consolidation — synthesized from journal, tasks, goals, conversations, and observations. Ground truth for what happened this day."\n'
            f"---\n\n"
            f"{memory_content}"
        )
        await self._writer.awrite(memory_path, full_content)
        log.info("Daily memory written: %s", memory_path)
        self._index_mentions(memory_path, memory_content, "daily_memory")

        # Write permanent facts as PENDING (user must approve before they go into MEMORY.md)
        if permanent_updates and "no updates" not in permanent_updates.lower():
            await asyncio.to_thread(self._write_pending_memory, permanent_updates, date)

        # RC3 (2026-07-06 audit): do NOT extract triples from the daily-memory
        # SYNTHESIS. The synthesis is assembled from activity logs and heavily
        # narrates the agent's OWN operations — a live-vault sample found ~90%
        # of daily-memory-derived triples were self-narration / system state
        # (``light-dream created 22-hippocampal-triples``, ``watcher-ingest
        # status_is dormant``, ``news-watcher collaborates_with fact-checker``,
        # ``system-activity-log-for-<date> published_at <date>``), NOT user
        # knowledge. Extracting them minted authority=system believed triples
        # that flooded retrieval. Real user-world facts reach the graph at their
        # TRUE source (chat/journal extraction + KB ingest) and through the
        # dream consolidation pipeline (which carries justification chains) —
        # never by re-narrating the agent's day into system-authority beliefs.
        # The daily-memory FILE remains the human-readable consolidation; it
        # just no longer auto-mints graph triples. The graph rebuilds on its own
        # cadence (post-ingest, dream phases, scheduled), so no build() here.
        triples_extracted = 0

        # Per-file provenance: stamp the consolidation's file inputs into the
        # exit decision (extra_details merge). The journal entry is the only
        # discrete FILE input; conversations/activity are DB reads and are
        # named abstractly rather than fabricated as paths (Rule 16).
        if hasattr(_scope, "extra_details"):
            _daily_srcs = []
            _journal_path = f"journal/user/user-journal_{date}.md"
            if self._reader.exists(_journal_path):
                _daily_srcs.append(_journal_path)
            _scope.extra_details.setdefault("source_files", {})["daily"] = _daily_srcs
            _scope.extra_details["source_notes"] = (
                "activity log + conversations for the day (DB reads, not files)"
            )

        # Auto-compact the week layer after daily generation (natural cadence)
        try:
            if self._agent:
                _week_srcs: list[str] = []
                await self._compact_layer("week", sources_out=_week_srcs)
                if _week_srcs and hasattr(_scope, "extra_details"):
                    _scope.extra_details.setdefault("source_files", {})["week"] = _week_srcs
                await asyncio.to_thread(self._assemble_memory_md)
                log.info("Week summary auto-compacted after daily memory generation")
        except Exception:
            log.debug("Week auto-compaction failed", exc_info=True)

        return {
            "date": date,
            "path": memory_path,
            "permanent_updates": bool(permanent_updates and "no updates" not in permanent_updates.lower()),
            "triples_extracted": triples_extracted,
            "status": "generated",
        }

    async def extract_from_conversation(self, text: str, is_user: bool = True) -> list[str]:
        """Real-time fact extraction from a conversation message.

        Two layers, both operating on structure-stripped content:
        1. Fast regex (English-capitalization hint): every message.
        2. LLM triple extraction (multilingual): messages with 50+ words.

        Returns list of [[wiki-links]] found or created.
        """
        if not text or len(text) < 10:
            return []

        from agntspace.text import extract_entity_candidates

        links: list[str] = []

        # Layer 1: regex candidates. All markdown structure is stripped
        # inside extract_entity_candidates; candidates cannot span newlines.
        for name in extract_entity_candidates(text):
            links.append(f"[[{name}]]")
            if self._graph:
                # Registry sanitizer is the final chokepoint and will reject
                # any residual junk (e.g., control chars) without callers
                # needing to know about it.
                self._graph.add_entity(
                    name,
                    entity_type="entity",
                    authority="inferred" if is_user else "system",
                    decay_condition="when:unaccessed:90d",
                )

        if links and self._graph:
            self._graph.save()

        # Layer 2: LLM triple extraction for substantial messages.
        # extract_triples_llm strips markdown structure internally before
        # sending to the model, so scaffolding can never confuse it.
        # 2026-05-12 perf relief: gated by ``_realtime_extraction_enabled``.
        # When False, only Layer 1 (regex) fires — chat turns finish fast.
        # User opts in/out via ``config.toml [memory].realtime_extraction``.
        word_count = len(text.split())
        if word_count >= 50 and self._graph and self._llm and self._realtime_extraction_enabled:
            try:
                authority = "explicit" if is_user else "system"
                from agntspace.infra.timezone import local_today
                today = local_today()
                extracted = await self._graph.extract_triples_llm(
                    text,
                    source_file=f"conversation/{today}",
                    source_date=today,
                    authority=authority,
                )
                if extracted:
                    log.info("Real-time extraction: %d triples from conversation", len(extracted))
            except Exception:
                log.debug("Real-time triple extraction failed", exc_info=True)

        return links

    async def batch_extract_from_recent_eod_reports(
        self,
        dates: list[str],
        *,
        skip_quiet_days: bool = True,
        skip_already_extracted: bool = True,
    ) -> dict:
        """P2.3 consumer — extract triples from N EOD reports in ONE LLM call.

        The wired consumer for ``KnowledgeGraph.batch_extract_triples_llm``.
        Runs at the END of the catch-up backfill (`_run_fill_workflow`) so
        a multi-day backlog of EOD reports collapses to ONE LLM call
        instead of N sequential ``extract_triples_llm`` calls.

        Args:
            dates: List of ISO YYYY-MM-DD dates to extract from. Each date
                maps to ``journal/agnt/eod-report_{date}.md``. Order
                preserved through to the batch primitive.
            skip_quiet_days: When True (default), skips reports whose
                frontmatter has ``quiet_day: true`` (deterministic
                placeholders for past dates with no signal — no real
                content to extract from). Set False to force-extract
                placeholder content (rarely useful).
            skip_already_extracted: When True (default), skips reports
                whose frontmatter has ``triples_batch_extracted: true``
                (idempotency marker stamped after a prior successful
                extraction). Re-running on a clean catch-up backlog is
                a fast no-op. Set False to force re-extraction (e.g. user
                edited the EOD content and wants the new facts captured).

        Returns:
            Dict with counts:
              - ``processed_count``: number of EOD reports actually sent
                to the LLM (passed every gate).
              - ``skipped_missing``: dates whose EOD file doesn't exist.
              - ``skipped_quiet``: dates skipped due to ``quiet_day: true``.
              - ``skipped_already_extracted``: dates skipped due to the
                idempotency marker.
              - ``total_triples_extracted``: sum of triples across all
                processed sources.
              - ``per_source``: dict ``{source_file -> triple_count}``
                for forensic visibility.

        Idempotency: stamps ``triples_batch_extracted: true`` in the EOD
        frontmatter post-extraction. Survives across catch-up cycles.
        Manual user edits to remove the marker → next run re-extracts
        (correct behavior — user edits are signal).

        Fail-soft contract: missing graph or no eligible sources returns
        zero counts without raising. Graph extraction failures bubble up
        through the primitive's per-source fallback. Frontmatter rewrite
        failures log at debug; the extraction still counts as successful
        even if the marker write failed (next run re-extracts but the
        triples already landed — duplicates handled by add_triple's
        dedup index).
        """
        result = {
            "processed_count": 0,
            "skipped_missing": 0,
            "skipped_quiet": 0,
            "skipped_already_extracted": 0,
            "total_triples_extracted": 0,
            "per_source": {},
        }

        if not dates:
            return result

        # The reports are files in the journal folder and the extraction
        # sends them to the model.
        from agntspace.security.gated_sources import may_send  # noqa: PLC0415
        if not may_send(getattr(self, "_contract", None), "journal/agnt"):
            result["skipped_gated"] = len(dates)
            return result

        if not self._graph or not hasattr(self._graph, "batch_extract_triples_llm"):
            log.debug(
                "batch_extract_from_recent_eod_reports: no graph or batch primitive; no-op",
            )
            return result

        # Walk dates: gather eligible sources, count gate hits.
        sources: list[dict] = []
        eligible_paths: list[str] = []  # parallel list — used for post-extraction marker writes
        for date in dates:
            path = f"journal/agnt/eod-report_{date}.md"
            if not self._reader.exists(path):
                result["skipped_missing"] += 1
                continue
            try:
                doc = self._reader.read(path)
            except Exception:
                log.debug("EOD read failed for %s", path, exc_info=True)
                result["skipped_missing"] += 1
                continue

            meta = doc.metadata or {}
            if skip_quiet_days and bool(meta.get("quiet_day")):
                result["skipped_quiet"] += 1
                continue
            if skip_already_extracted and bool(meta.get("triples_batch_extracted")):
                result["skipped_already_extracted"] += 1
                continue

            content = doc.content or ""
            if not content.strip():
                # Empty EOD body — skip cleanly (no LLM call earns nothing).
                result["skipped_missing"] += 1
                continue

            sources.append({
                "text": content,
                "source_file": path,
                "source_date": date,
            })
            eligible_paths.append(path)

        if not sources:
            log.info(
                "batch_extract_from_recent_eod_reports: 0 eligible sources "
                "(missing=%d, quiet=%d, already=%d)",
                result["skipped_missing"],
                result["skipped_quiet"],
                result["skipped_already_extracted"],
            )
            return result

        # ── The headline call: ONE LLM round-trip for N sources ──
        try:
            extraction = await self._graph.batch_extract_triples_llm(
                sources, authority="system",
            )
        except Exception as exc:
            log.warning(
                "batch_extract_from_recent_eod_reports: batch primitive raised: %s",
                exc, exc_info=True,
            )
            return result

        # Map back to per-source counts + total.
        for path in eligible_paths:
            triples = extraction.get(path, []) or []
            count = len(triples)
            result["per_source"][path] = count
            result["total_triples_extracted"] += count

        result["processed_count"] = len(eligible_paths)

        # Stamp idempotency marker on every processed source. Failure on
        # one path doesn't block the others — the marker write is best-
        # effort; the triples have already landed in the graph.
        for path in eligible_paths:
            try:
                await asyncio.to_thread(self._mark_eod_triples_extracted, path)
            except Exception:
                log.debug(
                    "Failed to stamp triples_batch_extracted on %s",
                    path, exc_info=True,
                )

        log.info(
            "batch_extract_from_recent_eod_reports: %d sources → %d triples "
            "(missing=%d, quiet=%d, already=%d)",
            result["processed_count"],
            result["total_triples_extracted"],
            result["skipped_missing"],
            result["skipped_quiet"],
            result["skipped_already_extracted"],
        )

        if self._activity is not None:
            try:
                self._activity.log(
                    "knowledge", "batch_eod_extraction",
                    f"Batch-extracted {result['total_triples_extracted']} triples from {result['processed_count']} EOD reports",
                    {
                        "processed_count": result["processed_count"],
                        "total_triples": result["total_triples_extracted"],
                        "skipped_missing": result["skipped_missing"],
                        "skipped_quiet": result["skipped_quiet"],
                        "skipped_already_extracted": result["skipped_already_extracted"],
                    },
                    importance="medium" if result["total_triples_extracted"] >= 3 else "low",
                )
            except Exception:
                pass

        return result

    def _mark_eod_triples_extracted(self, path: str) -> None:
        """Stamp ``triples_batch_extracted: true`` in the EOD report's
        frontmatter so future runs of batch_extract_from_recent_eod_reports
        skip it. Idempotent — re-stamping is a no-op write.

        Reads the file, updates metadata, re-serializes via
        python-frontmatter, writes through VaultWriter with the
        ``daily_cycle_idempotency_marker`` trust_reason so the
        runtime guard accepts the write without forcing the caller to
        re-authorize a contract action. Failures are swallowed (caller
        catches and continues) — the marker is a perf optimization,
        not a correctness requirement.
        """
        import frontmatter  # local import to avoid hard dep at module load

        if not self._reader.exists(path):
            return
        doc = self._reader.read(path)
        meta = dict(doc.metadata or {})
        if meta.get("triples_batch_extracted") is True:
            return  # already marked — no-op
        meta["triples_batch_extracted"] = True
        post = frontmatter.Post(content=doc.content or "", **meta)
        new_content = frontmatter.dumps(post)
        # Trust reason matches the daily-cycle pattern for internal
        # bookkeeping writes — same shape as graph_persist (Rule 17 Tier B).
        self._writer.write(
            path, new_content, trust_reason="daily_cycle_idempotency_marker",
        )

    def get_memory_path(self, date: str) -> str:
        """Get the vault path for a daily memory file.

        Args:
            date: ISO date string in YYYY-MM-DD format.

        Raises:
            ValueError: If date is not in YYYY-MM-DD format.
        """
        parts = date.split("-")
        if len(parts) != 3:
            raise ValueError(f"Invalid date format (expected YYYY-MM-DD): {date!r}")
        year, month, _day = parts
        return f"memory/{year}/{month}/memory_{date}.md"

    def read_daily_memory(self, date: str) -> str | None:
        """Read a daily memory file."""
        path = self.get_memory_path(date)
        if self._reader.exists(path):
            return self._reader.read(path).content
        return None

    def list_memory_dates(self, limit: int = 30) -> list[str]:
        """List dates that have memory files."""
        files = self._reader.list_files("memory", "**/*.md")
        dates = []
        for f in files:
            if f.name.startswith("memory_") and f.name != "MEMORY.md":
                date = f.stem.replace("memory_", "")
                dates.append(date)
        dates.sort(reverse=True)
        return dates[:limit]

    async def _gather_activity(self, date: str) -> str:
        """Gather all activity for a given date into a text summary.

        Primary sources (user-authored):
        - User journal (thoughts, decisions, learnings)
        - User notes created/modified today
        - User reflections

        Secondary sources (agent + system):
        - Agent observations
        - Conversations (with content summaries)
        - Email status
        - Tasks, goals, trust, costs
        """
        # The summary built here is a prompt. A service whose folder is
        # gated for a cloud model is read as absent (owner decision
        # 2026-11-10); the run continues on what is not gated.
        from agntspace.security.gated_sources import model_source  # noqa: PLC0415
        _contract = getattr(self, "_contract", None)
        _journal_src = model_source(_contract, self._journal, "journal", refuse=False)
        _tasks_src = model_source(_contract, self._tasks, "projects", refuse=False)
        _coach_src = model_source(_contract, self._coach, "goals", refuse=False)
        parts = []

        # ── Primary: User-authored content ──

        # User journal
        if _journal_src:
            # entry_text — a rich note lives in its own file, so the raw daily
            # content is a link stub. Consolidating from it meant the day's
            # notes never entered memory at all.
            entry_text = _journal_src.entry_text(date)
            if entry_text:
                parts.append(f"## User Journal\n{entry_text}")

        # User reflections (from journal Reflections section)
        if _journal_src:
            reflections = _journal_src.get_section("Reflections", date)
            if reflections:
                parts.append(f"## User Reflections\n{reflections}")

            # User focus (from journal Focus section)
            focus = _journal_src.get_section("Focus", date)
            if focus:
                parts.append(f"## User Focus\n{focus}")

        # ── Secondary: Agent + system ──

        # Agent activity (rich structured summary from ActivityLogger, or plain observations fallback)
        if hasattr(self, "_activity") and self._activity:
            activity_summary = self._activity.get_daily_summary(date)
            if activity_summary:
                parts.append(f"## System Activity\n{activity_summary}")
        elif _journal_src:
            agent_obs = _journal_src.get_agent_observations(date)
            if agent_obs:
                parts.append(f"## Agent Observations\n{agent_obs.content}")

        # Conversations (with content summaries, not just counts)
        if self._memory:
            convs = await self._memory.list_conversations(limit=50)
            day_convs = [c for c in convs if c.get("updated_at", "").startswith(date)]
            if day_convs:
                parts.append(f"## Conversations ({len(day_convs)} today)")
                for c in day_convs[:8]:
                    title = c.get("title", "Untitled")
                    msgs = await self._memory.get_messages(c["id"], limit=10)
                    if msgs:
                        # First user message = topic, last assistant message = outcome
                        first_user = next((m for m in msgs if m.role == "user"), None)
                        last_assistant = next((m for m in reversed(msgs) if m.role == "assistant"), None)
                        topic = first_user.content[:120] if first_user else "?"
                        outcome = last_assistant.content[:120] if last_assistant else "?"
                        parts.append(f"### {title}\n- Topic: {topic}\n- Outcome: {outcome}\n- Messages: {len(msgs)}")

        # Email
        if self._email and self._email.is_connected:
            try:
                count = self._email.get_inbox_count()
                parts.append(f"## Email\nInbox: {count.get('total', '?')} total, {count.get('unread', '?')} unread")
            except Exception:
                pass

        # Tasks (with more detail). Only tasks completed ON this date count
        # as the day's completions — a task done weeks ago must never
        # re-enter "today's" narrative as a fresh completion (the
        # Presentation-ABTB false-memory bug: an unfiltered status=="done"
        # list was labeled "Completed today:" for 8 weeks straight).
        if _tasks_src:
            from agntspace.tasks.recurrence import completed_on, completion_suffix, schedule_suffix

            tasks = _tasks_src.list_tasks()
            active = [t for t in tasks if t.get("status") not in ("done", "cancelled")]
            # Repeating completions stay open, so the date lives on last_completed.
            done_today = [t for t in tasks if completed_on(t, date)]
            if tasks:
                parts.append(
                    f"## Tasks\n{len(active)} active, {len(done_today)} completed on {date}"
                )
                for t in active[:5]:
                    brief = t.get("brief", "")[:80]
                    parts.append(
                        f"- [{t.get('status')}] {t.get('title', '?')}: {brief}"
                        f"{schedule_suffix(t, day=date)}"
                    )
                if done_today:
                    parts.append(f"Completed on {date}:")
                    for t in done_today[:5]:
                        parts.append(
                            f"- {t.get('title', '?')} (completed {date}{completion_suffix(t)})"
                        )
                    if len(done_today) > 5:
                        parts.append(f"- …and {len(done_today) - 5} more completed on {date}")

        # Goals
        if _coach_src:
            goals = _coach_src.list_goals(status_filter="active")
            if goals:
                parts.append(f"## Goals\n{len(goals)} active goals")
                for g in goals:
                    parts.append(f"- {g.get('title', '?')} (due: {g.get('target_date', 'no date')})")

        # Trust — current levels + recent changes
        if self._trust:
            trust_data = self._trust.get_trust_data()
            if trust_data:
                active = [t for t in trust_data if t.get("completed", 0) > 0]
                if active:
                    parts.append("## Trust")
                    for t in active:
                        parts.append(f"- {t['domain']}: {t['level']} ({t.get('completed', 0)} tasks)")
            try:
                recent_changes = self._trust.get_recent_changes(since_date=date)
                if recent_changes:
                    parts.append("## Trust Changes Today")
                    parts.extend(recent_changes)
            except Exception:
                pass

        # Costs
        if self._costs:
            try:
                daily = await self._costs.get_daily_cost()
                if daily > 0:
                    parts.append(f"## Costs\n${daily:.2f} spent today on LLM calls")
            except Exception:
                pass

        return "\n\n".join(parts) if parts else ""

    def _write_pending_memory(self, updates: str, date: str) -> None:
        """Write proposed permanent facts to a pending file for user approval.

        Facts don't go into MEMORY.md until approved. Same pattern as reflections.

        Stamps the enclosing ``correlation_id`` in frontmatter so the
        approval endpoint can feed the user's accept/reject back into the
        evolution layer's feedback signal (matching run → posterior update).
        Silently empty when no scope is active.
        """
        from agntspace.activity.decisions import current_correlation_id
        corr_id = current_correlation_id() or ""

        pending_path = resolve_pending_memory_path(self._reader, date) or f"memory/pending/memory-updates_{date}.md"
        corr_line = f"correlation_id: \"{corr_id}\"\n" if corr_id else ""
        content = (
            f"---\ntitle: \"Pending Memory Updates — {date}\"\n"
            f"date: \"{date}\"\ntype: pending_memory\nauthor: agent\nagent: main\nstatus: pending\n"
            f"source: memory_{date}\n{corr_line}---\n\n"
            f"The following facts were extracted from today's activity.\n"
            f"Approve to add them to permanent memory (MEMORY.md).\n\n"
            f"{updates.strip()}\n"
        )
        self._writer.write(pending_path, content)
        log.info("Pending memory updates written for %s", date)

    def approve_memory_updates(self, date: str) -> bool:
        """Approve pending memory updates and add them to MEMORY.md."""
        pending_path = resolve_pending_memory_path(self._reader, date)
        if pending_path is None:
            return False

        doc = self._reader.read(pending_path)

        # Extract the facts (skip the instruction text)
        lines = doc.content.split("\n")
        facts = [line for line in lines if line.strip().startswith("- ") or line.strip().startswith("Add:") or line.strip().startswith("Update:")]
        if not facts:
            # Take everything after the instruction paragraph
            fact_text = doc.content.split("\n\n", 1)[-1].strip()
        else:
            fact_text = "\n".join(facts)

        # Add to MEMORY.md
        memory_path = "memory/MEMORY.md"
        if not self._reader.exists(memory_path):
            self._writer.write(memory_path, _MEMORY_TEMPLATE, trust_reason="memory_approve_create")
        # Reverting only resets review status; it deliberately retains MEMORY.md.
        # Exact-text dedup also makes retry after an interrupted status write safe.
        # This is textual identity, not semantic merging or a memory correction.
        existing = self._reader.read(memory_path).content
        if facts:
            seen = {line.strip() for line in existing.splitlines()}
            new_facts = []
            for fact in facts:
                if fact.strip() not in seen:
                    new_facts.append(fact)
                    seen.add(fact.strip())
            fact_text = "\n".join(new_facts)
        else:
            seen_blocks = {block.strip() for block in existing.split("\n\n")}
            new_blocks = []
            for block in fact_text.split("\n\n"):
                if block.strip() and block.strip() not in seen_blocks:
                    new_blocks.append(block)
                    seen_blocks.add(block.strip())
            fact_text = "\n\n".join(new_blocks)
        if fact_text:
            self._writer.append(memory_path, f"\n{fact_text}\n", trust_reason="memory_approve")

        # Mark as approved. SET the field — never `raw.replace("status:
        # pending", ...)`, the shape of the 2026-08-05 reflection-approve bug.
        # Measured on a temp vault (2026-09-25): on a file with no `status:`
        # key, or a quoted one, the replace matched nothing, the file was
        # written back unchanged behind "approved", the inbox kept offering
        # it, and every further click appended its facts to MEMORY.md again.
        # And it was not scoped to the frontmatter: a fact reading "status:
        # pending" became "status: approved" in this file, which compaction
        # re-injects as user-confirmed facts (`_gather_approved_facts`).
        approved_content = set_frontmatter_field(doc.raw, "status", "approved")
        self._writer.write(pending_path, approved_content, trust_reason="memory_approve")

        # Upgrade authority: user-approved facts become explicit
        if self._graph:
            upgraded = self._graph.upgrade_authority(pending_path, "explicit")
            if upgraded:
                log.info("Upgraded %d triples to explicit authority", upgraded)

        log.info("Memory updates approved for %s", date)
        return True

    def list_pending_memory(self, status: str = "pending") -> list[dict]:
        """List memory update files by status (default: pending).

        Scoped to current and legacy memory-update filenames so sibling
        pending files owned by other subsystems (e.g. ``relationship-evolution.md``,
        which has its own approval surface under /api/relationship/pending)
        don't leak into the memory review queue.
        """
        try:
            files = self._reader.list_files("memory/pending", "*.md")
        except Exception:
            return []
        results = []
        for f in files:
            date = pending_memory_date(f.name)
            if date is None:
                continue
            try:
                doc = self._reader.read(f"memory/pending/{f.name}")
                if doc.metadata.get("status") != status:
                    continue
                results.append({
                    "path": f"memory/pending/{f.name}",
                    "date": date,
                    "title": doc.metadata.get("title", f.stem),
                })
            except Exception:
                continue
        return results

    # ── Layered Memory Compaction ──
    #
    # Each layer compacts ONLY from the layer below it:
    #   dailies → week.md → month.md → quarter.md → year.md → longterm.md
    #
    # MEMORY.md is assembled from all summary files — never LLM-rewritten as a whole.

    _SUMMARY_DIR = "memory/summaries"

    def _read_summary(self, layer: str) -> str:
        """Read a summary layer file. Returns empty string if missing."""
        path = f"{self._SUMMARY_DIR}/{layer}.md"
        if self._reader.exists(path):
            return self._reader.read(path).content
        return ""

    def _write_summary(self, layer: str, content: str, title: str) -> None:
        """Write a summary layer file with frontmatter.

        Writes TWO files:
        1. Current summary at summaries/{layer}.md — used by MEMORY.md assembly
        2. Dated archive at summaries/{layer}/{period_label}.md — permanent record

        Archive naming by layer:
        - week:     summaries/week/2026-W15.md  (~52/year)
        - month:    summaries/month/2026-04.md  (12/year)
        - quarter:  summaries/quarter/2026-Q2.md (4/year)
        - year:     summaries/year/2026.md       (1/year)
        - longterm: no archive (single evolving file)
        """
        # An instant and a calendar period are different things and must not
        # share one clock here. `now` stamps `updated` (a universal instant);
        # `local` derives the archive PERIOD and the `date` frontmatter, which
        # are the user's calendar. Deriving the period from UTC meant that a
        # run just after local midnight on the 1st (UTC+2: 00:30 local =
        # 22:30 UTC on the last of the prior month) still read the PREVIOUS
        # month — and wrote this month's content over that month's permanent
        # archive at summaries/month/YYYY-MM.md. Same shape at week/quarter/year.
        from agntspace.infra.timezone import to_local

        now = datetime.now(UTC)
        local = to_local(now)
        model = self._get_model_name()
        date_str = local.strftime("%Y-%m-%d")
        period_label = self._period_label(layer, local)

        layer_descriptions = {
            "week": "Rolling 7-day memory summary — vivid detail of recent events, decisions, and interactions. Compacted from daily memory files.",
            "month": "Rolling 30-day memory summary — key events and patterns from the past month. Compacted from weekly summaries.",
            "quarter": "Rolling 90-day memory summary — fading detail, patterns and themes only. Compacted from monthly summaries.",
            "year": "Rolling 365-day memory summary — what defined the year. Compacted from quarterly summaries.",
            "longterm": "Permanent long-term memory — stable identity, relationships, and preferences confirmed over 3+ months. Never expires.",
        }
        description = layer_descriptions.get(layer, f"Memory summary layer: {layer}.")

        # title comes from the compaction skill's YAML (user-editable config,
        # Rule 12), so it is not a constant; description is a config-side
        # string too. Both were interpolated into quoted scalars.
        # `date`/`generated_at` are the user's LOCAL calendar/clock (tz pass);
        # `updated` below stays a UTC instant. The emitter keeps them YAML-safe.
        meta: dict = {
            "title": title,
            "date": date_str,
            "generated_at": local.strftime("%H:%M %Z"),
            "type": "memory_summary",
            "layer": layer,
        }
        if period_label:
            meta["period"] = period_label
        meta.update({
            "updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "author": "agent",
            "agent": "main",
            "model": model,
            "description": description,
        })
        full = dump_frontmatter(meta, content)

        # 1. Current summary (overwritten each cycle — MEMORY.md reads this)
        self._writer.write(f"{self._SUMMARY_DIR}/{layer}.md", full)

        # 2. Dated archive (permanent record — longterm has no archive)
        if period_label:
            archive_path = f"{self._SUMMARY_DIR}/{layer}/{period_label}.md"
            self._writer.write(archive_path, full)
            log.info("Memory archive saved: %s", archive_path)

    @staticmethod
    def _period_label(layer: str, now: datetime) -> str:
        """Generate the period label for archive filenames."""
        if layer == "week":
            week_num = now.isocalendar()[1]
            return f"{now.year}-W{week_num:02d}"
        if layer == "month":
            return now.strftime("%Y-%m")
        if layer == "quarter":
            q = (now.month - 1) // 3 + 1
            return f"{now.year}-Q{q}"
        if layer == "year":
            return str(now.year)
        return ""  # longterm — no archive

    def _gather_dailies(self, days: int) -> list[tuple[str, str]]:
        """Gather daily memory files for the last N days. Returns (date, content) pairs.

        Walks LOCAL days because the files are NAMED by local days
        (``local_today()`` at :127). Walking UTC instead made the reader
        disagree with the writer: at UTC+2, between local midnight and 02:00
        the UTC date is still yesterday, so ``days_ago=0`` resolved to
        yesterday's file and today's was never read at all — compaction
        silently consumed 6 of the last 7 days, always missing the newest.
        """
        from agntspace.infra.timezone import now_local

        now = now_local()
        results = []
        for days_ago in range(days):
            d = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            content = self.read_daily_memory(d)
            if content:
                results.append((d, content))
        return results

    def _gather_approved_facts(
        self,
        corrected_claims: list[str] | None = None,
        corrections_cfg: dict | None = None,
    ) -> str:
        """Gather user-confirmed facts as provenance signal.

        When the corrections ledger has active entries, approved-file content
        is filtered through the tombstone net FIRST — approved pending files
        are re-injected into every compaction as "highest epistemic
        authority", which is exactly the vector that kept the ABTB false
        memory alive. A later user correction must beat an earlier approval.
        """
        parts = []
        try:
            files = self._reader.list_files("memory/pending", "*.md")
        except Exception:
            return ""
        for f in files:
            try:
                doc = self._reader.read(f"memory/pending/{f.name}")
                if doc.metadata.get("status") == "approved":
                    date = doc.metadata.get("source", "").replace("memory_", "")
                    content = doc.content or ""
                    if corrected_claims:
                        content = self._apply_corrections_filter(
                            content, corrected_claims, corrections_cfg,
                            label=f"approved-facts:{date}", emit_activity=False,
                        )
                    if content.strip():
                        parts.append(f"### User-confirmed facts ({date})\n{content[:300]}")
            except Exception:
                continue
        return "\n\n".join(parts) if parts else ""

    @property
    def corrections(self):
        """The user corrections ledger (memory/corrections.md) — lazy."""
        if self._corrections is None:
            from agntspace.memory.corrections import CorrectionsLedger
            self._corrections = CorrectionsLedger(self._reader, self._writer)
        return self._corrections

    def _active_corrected_claims(self) -> list[str]:
        """Active tombstone claims, never raising (empty ledger → [])."""
        try:
            return self.corrections.active_claims()
        except Exception:
            log.debug("corrections ledger unavailable", exc_info=True)
            return []

    def _apply_corrections_filter(
        self,
        text: str,
        corrected_claims: list[str],
        corrections_cfg: dict | None,
        *,
        label: str,
        emit_activity: bool = True,
    ) -> str:
        """Deterministic corrections tombstone net (Rule 15 validation gate).

        The ``corrections_rules`` prompt clause is the primary defense; this
        strips restatements of user-corrected claims that leak through
        anyway — same philosophy as the fabrication detector. Thresholds
        come from compaction.yaml's ``corrections:`` block.
        """
        if not text or not corrected_claims:
            return text
        cfg = corrections_cfg or {}
        try:
            from agntspace.memory.corrections import filter_corrected_claims
            report = filter_corrected_claims(
                text, corrected_claims,
                min_token_len=int(cfg.get("min_token_len", 4)),
                overlap_threshold=float(cfg.get("overlap_threshold", 0.75)),
            )
        except Exception:
            log.debug("corrections filter failed for %s", label, exc_info=True)
            return text
        if not report.was_modified:
            return text
        log.warning(
            "Corrections net (%s): stripped %d line(s) restating corrected claims: %s",
            label, len(report.stripped_lines),
            "; ".join(report.matched_claims),
        )
        if emit_activity and self._activity is not None:
            try:
                self._activity.log(
                    category="memory",
                    action="correction_enforced",
                    summary=(
                        f"Stripped {len(report.stripped_lines)} line(s) from {label} "
                        "that restated user-corrected claims"
                    ),
                    details={
                        "label": label,
                        "matched_claims": report.matched_claims,
                        "stripped_lines": report.stripped_lines[:10],
                    },
                    importance="high",
                )
            except Exception:
                log.debug("correction_enforced event failed", exc_info=True)
        return report.clean_output

    def strike_corrected_from_memory_md(self, claims: list[str]) -> int:
        """Immediately strip lines restating ``claims`` from MEMORY.md.

        The regeneration cascade is the real fix (it rebuilds every layer
        with the tombstones active); this closes the window until the
        cascade lands, because MEMORY.md is what the agent reads for
        context on the very next turn. Returns the number of lines struck.
        """
        if not claims or not self._reader.exists("memory/MEMORY.md"):
            return 0
        yaml_cfg = self._load_compaction_config()
        cfg = yaml_cfg.get("corrections", {}) if yaml_cfg else {}
        doc = self._reader.read("memory/MEMORY.md")
        body = doc.content or ""
        cleaned = self._apply_corrections_filter(
            body, claims, cfg, label="MEMORY.md", emit_activity=False,
        )
        if cleaned == body:
            return 0
        struck = len(body.splitlines()) - len(cleaned.splitlines())
        raw = doc.raw or ""
        if body and body in raw:
            new_raw = raw.replace(body, cleaned, 1)
        else:  # no frontmatter or unexpected shape — write the body directly
            new_raw = cleaned
        self._writer.write("memory/MEMORY.md", new_raw, trust_reason="memory_correction")
        log.info("MEMORY.md: struck %d line(s) for user corrections", struck)
        return struck

    def user_edit_summary(self, layer: str, content: str) -> dict:
        """Apply a user's manual edit to a summary layer file.

        Writes through VaultWriter (journal.db mirror hook fires) with the
        frontmatter preserved via the YAML emitter, stamps ``user_edited``,
        and re-assembles MEMORY.md so the boot view matches immediately.

        NOTE: without a corrections-ledger entry the edit only lasts until
        the next compaction rewrites the layer — callers surface that in
        the UI and offer the correction flow for durable removals.
        """
        from agntspace.infra.timezone import local_today

        path = f"{self._SUMMARY_DIR}/{layer}.md"
        if not self._reader.exists(path):
            raise FileNotFoundError(f"No summary for layer {layer!r}")
        doc = self._reader.read(path)
        meta = dict(doc.metadata or {})
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        meta["updated"] = now
        meta["user_edited"] = now
        self._writer.write(
            path, dump_frontmatter(meta, content),
            trust_reason="memory_summary_user_edit",
        )
        self._assemble_memory_md()
        log.info("Summary layer '%s' edited by user (%d chars)", layer, len(content))
        return {"layer": layer, "updated": now, "date": local_today()}

    async def compact_memory(self, layer: str | None = None) -> dict:
        """Run layered memory compaction.

        If layer is specified, compact only that layer.
        If layer is None, compact all layers that are due:
        - week: always (runs on daily cycle)
        - month: if week.md has changed since last month compact
        - quarter: if month.md has changed since last quarter compact
        - year: if quarter.md has changed since last year compact
        - longterm: if year.md has changed since last longterm compact

        Also evaluates graph decay and reweight.

        Wrapped in ``scoped_operation`` (Rule #17 Tier B) so every layer
        write + graph reweight produced inside shares one
        ``memory-compact-*`` correlation id.
        """
        from agntspace.activity.scoped import scoped_operation

        _target = f"memory/summaries/{layer or 'all'}.md"

        # Sprint α-bis-2 follow-up (2026-05-11): twin performance-category
        # events so the frontend toaster lights up a sticky progress toast
        # for this nested work (scoped_operation emits the same triple at
        # category="automation" for the audit trail; UI hook only reads
        # category="performance"). Same shape as memory_consolidate.
        _started_emitted = False
        if self._activity is not None:
            try:
                self._activity.log(
                    category="performance",
                    action="memory_compact_started",
                    summary=f"Memory compaction ({layer or 'all layers'}) started",
                    details={"layer": layer or "all", "target": _target},
                    importance="low",
                )
                _started_emitted = True
            except Exception:
                log.debug("memory_compact: started event failed", exc_info=True)

        try:
            async with scoped_operation(
                writer=self._writer,
                contract=self._contract,
                decisions=self._decisions,
                activity=self._activity,
                actor="main",
                action_type="memory_compact",
                action_target=_target,
                reason="memory_compact",
                scope_prefix="memory-compact",
                rationale=f"Memory compaction ({layer or 'all layers'})",
                caller="daily_cycle",
                skill_context=["memory-consolidate"],
            ) as _scope:
                result = await self._do_compact_memory(layer, _scope)
        except Exception as exc:
            if self._activity is not None and _started_emitted:
                try:
                    self._activity.log(
                        category="performance",
                        action="memory_compact_failed",
                        summary=f"Memory compaction ({layer or 'all layers'}) failed",
                        details={
                            "layer": layer or "all",
                            "target": _target,
                            "error": str(exc)[:240],
                        },
                        importance="low",
                    )
                except Exception:
                    log.debug("memory_compact: failed event failed", exc_info=True)
            raise

        if self._activity is not None and _started_emitted:
            try:
                self._activity.log(
                    category="performance",
                    action="memory_compact_completed",
                    summary=f"Memory compaction ({layer or 'all layers'}) completed",
                    details={"layer": layer or "all", "target": _target},
                    importance="low",
                )
            except Exception:
                log.debug("memory_compact: completed event failed", exc_info=True)
        return result

    async def _do_compact_memory(self, layer: str | None, _scope: object) -> dict:
        """Internal compaction body — caller owns the scoped_operation."""
        # Evaluate decay + reweight before compaction
        decay_stats = {}
        if self._graph:
            decay_stats = self._graph.evaluate_decay()
            self._graph.reweight()

        results: dict[str, str] = {}

        # Per-file provenance: record which input files each layer was built
        # from — lands in the exit decision's details (extra_details merge)
        # so /api/provenance/file can show the compaction's true sources.
        def _stamp_sources(lyr: str, srcs: list[str]) -> None:
            if srcs and hasattr(_scope, "extra_details"):
                _scope.extra_details.setdefault("source_files", {})[lyr] = srcs

        if layer:
            # Compact a single specific layer
            _srcs: list[str] = []
            result = await self._compact_layer(layer, sources_out=_srcs)
            _stamp_sources(layer, _srcs)
            results[layer] = result
        else:
            # Compact all layers bottom-up: week first, then month, etc.
            # Each layer reads from the layer below, so order matters.
            for lyr in ("week", "month", "quarter", "year", "longterm"):
                try:
                    _srcs = []
                    result = await self._compact_layer(lyr, sources_out=_srcs)
                    _stamp_sources(lyr, _srcs)
                    results[lyr] = result
                except Exception as exc:
                    log.warning("Compaction of %s layer failed: %s", lyr, exc)
                    results[lyr] = "error"
                    # Log activity event so the failure is visible in /decisions
                    if self._activity and hasattr(self._activity, "log"):
                        try:
                            self._activity.log(
                                category="memory",
                                action="compaction_failed",
                                summary=f"Memory compaction of {lyr} layer failed: {exc}",
                                importance="medium",
                            )
                        except Exception:
                            pass

        # Assemble MEMORY.md from all summary files
        await asyncio.to_thread(self._assemble_memory_md)

        return {"status": "compacted", "layers": results, "decay": decay_stats}

    def _load_compaction_config(self) -> dict:
        """Load compaction config from memory-consolidate skill YAML.

        Returns the full config dict with ``layers``, ``provenance_rules``,
        and ``output_constraint``. Falls back to ``_LAYER_CONFIG`` when the
        skill loader or YAML is unavailable.
        """
        if not self._skill_loader:
            return {}
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "memory-consolidate", "compaction.yaml",
            )
            return cfg if isinstance(cfg, dict) else {}
        except Exception:
            return {}

    async def _compact_layer(
        self, layer: str, sources_out: list[str] | None = None,
    ) -> str:
        """Compact a single memory layer via the main agent.

        ``sources_out``: optional accumulator — receives the logical paths of
        every input file that contributed source content, so the owning scope
        can stamp them into its exit decision (per-file provenance).
        """
        # Try skill-driven config first, fall back to hardcoded _LAYER_CONFIG
        yaml_cfg = self._load_compaction_config()
        yaml_layers = yaml_cfg.get("layers", {}) if yaml_cfg else {}
        provenance = yaml_cfg.get("provenance_rules", "") if yaml_cfg else ""
        output_constraint = yaml_cfg.get("output_constraint", "") if yaml_cfg else ""
        corrections_rules = (yaml_cfg.get("corrections_rules", "") if yaml_cfg else "") or _CORRECTIONS_RULES
        corrections_cfg = yaml_cfg.get("corrections", {}) if yaml_cfg else {}

        if layer in yaml_layers:
            lc = yaml_layers[layer]
            config = {
                "prompt": lc.get("prompt", "").strip(),
                "title": lc.get("title", layer.title()),
                "source_desc": lc.get("source_desc", ""),
                "max_tokens": lc.get("max_tokens", 768),
            }
            # Append provenance rules + output constraint from YAML
            if provenance:
                config["prompt"] += f"\n{provenance}"
            if output_constraint:
                config["prompt"] += f"\n{output_constraint}"
        else:
            config = _LAYER_CONFIG.get(layer)

        if not config:
            return "unknown_layer"

        # Gather source content from the layer below
        source_content = self._gather_layer_source(layer, config, sources_out)
        if not source_content.strip():
            log.info("Skipping %s compaction: no source material available", layer)
            return "no_source"

        # Read current summary for this layer (context for the agent)
        current = self._read_summary(layer)

        # User corrections — semantic tombstones. Claims listed here must
        # never be restated by any layer, no matter what the source asserts.
        corrected_claims = self._active_corrected_claims()

        # Include approved facts for ALL layers (provenance must survive compaction)
        approved = self._gather_approved_facts(corrected_claims, corrections_cfg)
        if approved:
            approved = f"\n\n## User-Confirmed Facts (highest epistemic authority — preserve [user-confirmed] tags)\n{approved}"

        corrections_section = ""
        prompt_text = config["prompt"]
        if corrected_claims:
            try:
                block = self.corrections.render_block()
            except Exception:
                block = ""
            if block:
                corrections_section = (
                    "\n\n## User Corrections — claims the user marked FALSE (never restate)\n"
                    f"{block}"
                )
                # Never mutate config["prompt"] in place — the fallback branch
                # hands out the shared module-level _LAYER_CONFIG dict.
                if corrections_rules:
                    prompt_text = f"{prompt_text}\n{corrections_rules}"

        context = (
            f"Current {layer} summary:\n{current or '(empty — first compaction)'}\n\n"
            f"Source material from {config['source_desc']}:\n{source_content}"
            f"{approved}"
            f"{corrections_section}"
        )

        task_instruction = (
            f"Compact the {layer} memory layer. {prompt_text}\n\n"
            "Preserve [[wiki-links]], [user-confirmed] tags, and date markers. "
            "Output ONLY markdown bullet points. Never output JSON or tool calls.\n\n"
            "CRITICAL: NEVER fabricate, invent, or hallucinate information. "
            "Every person, project, task, and fact you mention MUST appear in "
            "the source material below. If the source is thin, produce a "
            "shorter summary — do NOT fill gaps with invented content."
        )

        # Track activity so constellation shows memory compaction
        if self._orchestrator and hasattr(self._orchestrator, "_active_tasks"):
            self._orchestrator._active_tasks["main"] = f"Memory compaction ({layer})"
        try:
            response_text = await self._agent.process_task(
                task=task_instruction, context=context, model_tier="capable",
                slot="memory-consolidate",
            )
        finally:
            if self._orchestrator and hasattr(self._orchestrator, "_active_tasks"):
                self._orchestrator._active_tasks.pop("main", None)

        # Sanitize — local models sometimes output raw JSON instead of markdown
        from agntspace.automation.daily_cycle import sanitize_llm_output
        response_text = sanitize_llm_output(response_text)

        # ── Fabrication detection (Rule #16) ──────────────────────
        # Memory compaction is especially vulnerable: a fabrication at
        # one layer becomes "source data" for the next. Check strictly.
        try:
            from agntspace.automation.fabrication_detector import check_memory_fabrication
            fab_report = check_memory_fabrication(response_text, source_content, layer=layer, vault_reader=self._reader)
            if fab_report.was_modified:
                response_text = fab_report.clean_output
                log.warning(
                    "Memory compaction '%s': stripped %d fabricated names: %s",
                    layer, len(fab_report.fabricated_names),
                    ", ".join(fab_report.fabricated_names),
                )
                activity = getattr(self, "_activity", None)
                if activity:
                    try:
                        activity.log(
                            category="system",
                            action="fabrication_stripped",
                            summary=f"Fabricated names removed from memory-{layer}: {', '.join(fab_report.fabricated_names)}",
                            details={
                                "layer": layer,
                                "fabricated_names": fab_report.fabricated_names,
                                "flagged_lines": fab_report.flagged_lines[:10],
                            },
                            importance="high",
                        )
                    except Exception:
                        pass
        except Exception as fab_exc:
            log.debug("Fabrication check failed for memory-%s: %s", layer, fab_exc)

        # ── Corrections tombstone net (deterministic post-filter) ─
        # The prompt clause is the primary defense; this strips any
        # user-corrected claim that leaked through anyway before it
        # becomes "source data" for the layer above.
        if corrected_claims:
            response_text = self._apply_corrections_filter(
                response_text, corrected_claims, corrections_cfg,
                label=f"memory-{layer}",
            )

        await asyncio.to_thread(self._write_summary, layer, response_text, config["title"])
        log.info("Memory layer '%s' compacted (%d chars)", layer, len(response_text))
        return "compacted"

    @staticmethod
    def _daily_memory_path(date: str) -> str:
        """Logical vault path of a daily memory file for a YYYY-MM-DD date."""
        year, month, _day = date.split("-")
        return f"memory/{year}/{month}/memory_{date}.md"

    def _gather_layer_source(
        self, layer: str, config: dict, sources_out: list[str] | None = None,
    ) -> str:
        """Gather source content for a specific layer.

        When ``sources_out`` is given, the logical path of every input file
        that actually contributed content is appended — the compaction scope
        stamps this into its exit decision (``extra_details["source_files"]``)
        so per-file provenance can show WHAT each summary was built from.
        """
        parts = []

        def _src(path: str) -> None:
            if sources_out is not None:
                sources_out.append(path)

        if layer == "week":
            # Source: last 7 days of daily memory files
            # Use generous slices — truncation at 600 chars was losing critical facts
            for date, content in self._gather_dailies(7):
                parts.append(f"### {date}\n{content[:2000]}")
                _src(self._daily_memory_path(date))

        elif layer == "month":
            # Source: current week.md + last 4 weeks of dailies (8-30 days ago)
            week = self._read_summary("week")
            if week:
                parts.append(f"## Current Week Summary\n{week}")
                _src(f"{self._SUMMARY_DIR}/week.md")
            for date, content in self._gather_dailies(30):
                # Only include days older than 7 (week already covers recent)
                now = datetime.now(UTC)
                d = datetime.fromisoformat(date)
                if (now.date() - d.date()).days > 7:
                    parts.append(f"### {date}\n{content[:1200]}")
                    _src(self._daily_memory_path(date))

        elif layer == "quarter":
            # Source: current month.md
            month = self._read_summary("month")
            if month:
                parts.append(f"## Current Month Summary\n{month}")
                _src(f"{self._SUMMARY_DIR}/month.md")
            # Also check for previous quarter summary for context
            prev = self._read_summary("quarter")
            if prev:
                parts.append(f"## Previous Quarter Summary (for continuity)\n{prev}")
                _src(f"{self._SUMMARY_DIR}/quarter.md")

        elif layer == "year":
            # Source: current quarter.md
            quarter = self._read_summary("quarter")
            if quarter:
                parts.append(f"## Current Quarter Summary\n{quarter}")
                _src(f"{self._SUMMARY_DIR}/quarter.md")
            prev = self._read_summary("year")
            if prev:
                parts.append(f"## Previous Year Summary (for continuity)\n{prev}")
                _src(f"{self._SUMMARY_DIR}/year.md")

        elif layer == "longterm":
            # Source: current year.md + existing longterm (to preserve identity facts)
            year = self._read_summary("year")
            if year:
                parts.append(f"## Current Year Summary\n{year}")
                _src(f"{self._SUMMARY_DIR}/year.md")
            prev = self._read_summary("longterm")
            if prev:
                parts.append(f"## Existing Long-term Memory (preserve unless outdated)\n{prev}")
                _src(f"{self._SUMMARY_DIR}/longterm.md")

        return "\n\n".join(parts)

    def _assemble_memory_md(self) -> None:
        """Assemble MEMORY.md from all summary layer files.

        MEMORY.md is a VIEW — concatenation of summaries — not a source of truth.
        This is what the agent reads on boot for context.

        Crash-safe: writes to a temp file first, then overwrites. If assembly fails
        partway through, the previous MEMORY.md remains intact.
        """
        from agntspace.infra.timezone import local_today
        now = local_today()
        sections = []

        for layer, heading in (
            ("week", "This Week"),
            ("month", "This Month"),
            ("quarter", "This Quarter"),
            ("year", "This Year"),
            ("longterm", "Long-term"),
        ):
            content = self._read_summary(layer)
            if content:
                sections.append(f"## {heading}\n\n{content}")
            else:
                sections.append(f"## {heading}\n\n*(no data yet)*")

        assembled = "\n\n".join(sections)
        full_content = (
            f"---\ntitle: \"Memory\"\ndate: \"{now[:10]}\"\nupdated: \"{now}\"\nauthor: agent\nagent: main\n"
            f"note: \"Assembled view — do not edit directly. Source: memory/summaries/\"\n"
            f"---\n\n{assembled}\n"
        )

        # Write to temp file first, then overwrite — crash-safe
        try:
            self._writer.write("memory/.MEMORY.md.tmp", full_content)
            self._writer.write("memory/MEMORY.md", full_content)
            log.info("MEMORY.md assembled from %d layers", len(sections))
        except Exception:
            log.error("MEMORY.md assembly failed — previous version preserved")
            raise

    def read_summary(self, layer: str) -> dict:
        """Read a specific summary layer. Returns dict with content and metadata."""
        path = f"{self._SUMMARY_DIR}/{layer}.md"
        if self._reader.exists(path):
            doc = self._reader.read(path)
            return {
                "layer": layer,
                "content": doc.content,
                "updated": doc.metadata.get("updated", ""),
                # Provenance stamps _write_summary already records — surface
                # them instead of dropping the frontmatter (read_archive
                # precedent). The UI shows which model generated the layer.
                "model": doc.metadata.get("model", ""),
                "generated_at": doc.metadata.get("generated_at", ""),
                "agent": doc.metadata.get("agent", ""),
                "exists": True,
                "size": len(doc.content.encode("utf-8")) if doc.content else 0,
            }
        return {
            "layer": layer,
            "content": None,
            "updated": None,
            "model": "",
            "generated_at": "",
            "agent": "",
            "exists": False,
            "size": 0,
        }

    def list_summaries(self) -> list[dict]:
        """List all summary layer files with metadata."""
        results = []
        for layer in ("week", "month", "quarter", "year", "longterm"):
            results.append(self.read_summary(layer))
        return results

    def list_archives(self, layer: str) -> list[dict]:
        """List all archive files for a given layer, newest first.

        Returns list of dicts with period, path, date, and size.
        """
        archive_dir = f"{self._SUMMARY_DIR}/{layer}"
        try:
            files = self._reader.list_files(archive_dir, "*.md")
        except Exception:
            return []
        results = []
        for f in sorted(files, reverse=True):
            try:
                doc = self._reader.read(f"{archive_dir}/{f.name}")
                results.append({
                    "period": f.stem,  # e.g. "2026-W15", "2026-04", "2026-Q2"
                    "path": f"{archive_dir}/{f.name}",
                    "date": doc.metadata.get("date", ""),
                    "size": len(doc.content.encode("utf-8")) if doc.content else 0,
                })
            except Exception:
                continue
        return results

    def read_archive(self, layer: str, period: str) -> dict:
        """Read a specific archive file by layer and period label.

        E.g. read_archive("week", "2026-W15") → content of summaries/week/2026-W15.md
        """
        path = f"{self._SUMMARY_DIR}/{layer}/{period}.md"
        if self._reader.exists(path):
            doc = self._reader.read(path)
            return {
                "layer": layer,
                "period": period,
                "content": doc.content,
                "date": doc.metadata.get("date", ""),
                "model": doc.metadata.get("model", ""),
                "exists": True,
            }
        return {"layer": layer, "period": period, "content": None, "exists": False}

    def search_archives(self, query: str, layers: list[str] | None = None, max_results: int = 10) -> list[dict]:
        """Search across all archive files for a query string.

        Searches newest archives first. Returns matching excerpts with context.
        Used by the deep_memory_recall tool for historical queries.
        """
        if layers is None:
            layers = ["week", "month", "quarter", "year"]  # not longterm (single file)

        query_lower = query.lower()
        matches: list[dict] = []

        for layer in layers:
            archives = self.list_archives(layer)
            for archive in archives:
                if len(matches) >= max_results:
                    break
                try:
                    doc = self._reader.read(archive["path"])
                    content = doc.content
                    if not content or query_lower not in content.lower():
                        continue
                    # Extract excerpt around match
                    idx = content.lower().index(query_lower)
                    start = max(0, idx - 300)
                    end = min(len(content), idx + 300)
                    excerpt = content[start:end].strip()
                    matches.append({
                        "layer": layer,
                        "period": archive["period"],
                        "date": archive.get("date", ""),
                        "excerpt": f"...{excerpt}...",
                        "path": archive["path"],
                    })
                except Exception:
                    continue

        return matches

    # ─────────────────────────────────────────────────────────────────
    # Research baseline scan (Smart add #1 of plan-research-perplexity.md)
    # ─────────────────────────────────────────────────────────────────
    #
    # Drives the user-facing research-web / research-deep skills. The
    # audit source's vault scan was keyword-count + path-score; ours uses
    # the SPO graph (entity registry, 4-tier resolution, embeddings) so
    # the baseline is what the user ALREADY KNOWS semantically — drives
    # better targeted queries → better synthesis.
    #
    # Pure read. No LLM, no network, no vault writes. Fail-open: every
    # missing piece (no graph, no archives, no embeddings) returns an
    # empty section instead of raising. The research tool consumes the
    # output as additional prompt context; missing sections degrade the
    # research quality, never break the call.

    def research_baseline(
        self,
        topic: str,
        *,
        max_entities: int = 5,
        max_triples: int = 8,
        max_articles: int = 3,
        max_summaries: int = 4,
    ) -> dict:
        """Scan the vault's existing knowledge for what's known about ``topic``.

        Returns a dict with four sections, each capped to bounded size so
        the caller can paste the whole thing into a Perplexity prompt
        without blowing the context window:

            {
              "topic": str,                    # echoed back for caller convenience
              "entities": list[dict],          # graph entities matching the topic
              "triples": list[dict],           # 1-hop connected facts
              "articles": list[dict],          # top wiki articles by hybrid match
              "memory_excerpts": list[dict],   # archive layer mentions
              "available": bool,               # any of the above non-empty
            }

        Section semantics:

        * ``entities`` — top-N entity registry matches by graph centrality
          AND name similarity. Each carries ``slug``, ``name``,
          ``entity_type``, ``connections`` (degree).
        * ``triples`` — connected triples for the matched entities,
          1 hop. Each carries ``subject``, ``predicate``, ``object``,
          ``confidence``, ``source_files`` (ASCII list).
        * ``articles`` — wiki articles whose title or body mentions the
          topic. Sorted by simple substring score; embedding hybrid is a
          follow-up. Each carries ``slug``, ``title``, ``path``,
          ``snippet`` (≤200 chars).
        * ``memory_excerpts`` — hits from the rolling memory archives
          (week / month / quarter / year). Each carries ``layer``,
          ``period``, ``excerpt``.

        ``available`` is True iff ANY section has content. Callers branch
        on it to decide whether to inject the baseline into the LLM
        prompt at all (no baseline → no point asking the LLM to "ground
        in what the user knows").
        """
        result: dict = {
            "topic": topic,
            "entities": [],
            "triples": [],
            "articles": [],
            "memory_excerpts": [],
            "available": False,
        }

        if not topic or not isinstance(topic, str):
            return result

        topic_clean = topic.strip()
        if not topic_clean:
            return result

        # ── Section 1 + 2: graph entities + their 1-hop triples ────────
        if self._graph is not None:
            try:
                hits = self._graph.search_entities(topic_clean) or []
            except Exception:
                hits = []
            seen_slugs: set[str] = set()
            for hit in hits[: max_entities * 2]:  # over-fetch, dedup, then cap
                slug = hit.get("entity") or hit.get("slug") or ""
                if not slug or slug in seen_slugs:
                    continue
                seen_slugs.add(slug)
                ent_type = "unknown"
                try:
                    reg_entry = (self._graph.registry.entities or {}).get(slug, {})
                    ent_type = reg_entry.get("entity_type") or "unknown"
                except Exception:
                    pass
                result["entities"].append({
                    "slug": slug,
                    "name": hit.get("entity", slug),
                    "entity_type": ent_type,
                    "connections": int(hit.get("connections") or 0),
                })
                if len(result["entities"]) >= max_entities:
                    break

            # 1-hop triples for each surfaced entity. We dedupe on
            # (subj, pred, obj) so an entity appearing twice doesn't
            # double-count.
            seen_triples: set[tuple[str, str, str]] = set()
            for ent in result["entities"]:
                try:
                    info = self._graph.query_entity(ent["slug"], depth=1) or {}
                except Exception:
                    info = {}
                connected = info.get("triples") or []
                for triple in connected:
                    if not isinstance(triple, dict):
                        continue
                    subj = triple.get("subject") or triple.get("source") or ""
                    pred = triple.get("predicate") or triple.get("relation") or ""
                    obj = triple.get("object") or triple.get("target") or ""
                    if not subj or not pred or not obj:
                        continue
                    key = (subj, pred, obj)
                    if key in seen_triples:
                        continue
                    seen_triples.add(key)
                    result["triples"].append({
                        "subject": subj,
                        "predicate": pred,
                        "object": obj,
                        "confidence": float(triple.get("confidence") or 0.0),
                        "source_files": list(triple.get("source_files") or []),
                    })
                    if len(result["triples"]) >= max_triples:
                        break
                if len(result["triples"]) >= max_triples:
                    break

        # ── Section 3: wiki articles via vault search ──────────────────
        # Use the simplest read available — vault list + substring match
        # on title + first 800 chars of body. Embedding hybrid is a
        # follow-up; for now we want correctness + zero new deps.
        if self._reader is not None:
            try:
                wiki_files = self._reader.list_files("knowledge", "**/wiki/**/*.md") or []
            except Exception:
                wiki_files = []
            topic_lower = topic_clean.lower()
            article_hits: list[tuple[int, dict]] = []
            for wpath in wiki_files:
                try:
                    rel = (
                        wpath.relative_to(self._reader.root) if hasattr(self._reader, "root") else wpath
                    )
                except Exception:
                    rel = wpath
                rel_str = str(rel).replace("\\", "/")
                # Cheap pre-filter — skip history/archive/quarantine dirs.
                if any(part.startswith(".") for part in rel_str.split("/") if part):
                    continue
                try:
                    doc = self._reader.read(rel_str)
                except Exception:
                    continue
                title = (doc.metadata or {}).get("title") or wpath.stem
                body = (doc.content or "")[:800]
                title_lower = (title or "").lower()
                body_lower = body.lower()
                # Score: title match counts more than body.
                score = (10 if topic_lower in title_lower else 0) + body_lower.count(topic_lower)
                if score == 0:
                    continue
                snippet_idx = body_lower.find(topic_lower)
                if snippet_idx >= 0:
                    start = max(0, snippet_idx - 80)
                    snippet = body[start : snippet_idx + 120].strip()
                else:
                    snippet = body[:200].strip()
                article_hits.append((score, {
                    "slug": (doc.metadata or {}).get("slug") or wpath.stem.lower().replace(" ", "-"),
                    "title": title,
                    "path": rel_str,
                    "snippet": snippet,
                }))
            article_hits.sort(key=lambda pair: -pair[0])
            for _score, art in article_hits[:max_articles]:
                result["articles"].append(art)

        # ── Section 4: memory archive excerpts ─────────────────────────
        try:
            mem_hits = self.search_archives(
                topic_clean,
                layers=["week", "month", "quarter", "year"],
                max_results=max_summaries,
            )
        except Exception:
            mem_hits = []
        for hit in mem_hits[:max_summaries]:
            result["memory_excerpts"].append({
                "layer": hit.get("layer", ""),
                "period": hit.get("period", ""),
                "excerpt": hit.get("excerpt", ""),
            })

        result["available"] = bool(
            result["entities"] or result["triples"]
            or result["articles"] or result["memory_excerpts"],
        )
        return result

    @staticmethod
    def _extract_block(text: str, label: str) -> str | None:
        """Extract content from a fenced code block."""
        marker = f"```{label}"
        start = text.find(marker)
        if start == -1:
            return None
        start = text.index("\n", start) + 1
        end = text.find("```", start)
        if end == -1:
            return text[start:].strip()
        return text[start:end].strip()

    @staticmethod
    def _strip_fenced_blocks(text: str) -> str:
        """Remove all fenced code blocks from text, keeping only prose.

        When the LLM fails to produce proper labeled blocks, the raw response
        contains ```memory, ```permanent, ```triples sections. This strips them
        so only the narrative memory content remains.
        """
        # Remove fenced blocks (```label ... ```) but keep text outside them
        cleaned = re.sub(r"```\w*\n.*?```", "", text, flags=re.DOTALL)
        # Also remove standalone ``` markers and block labels
        cleaned = re.sub(r"```\w*", "", cleaned)
        # Collapse excessive blank lines
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        result = cleaned.strip()
        # If stripping removed everything, return original minus obvious non-memory blocks
        if not result:
            return text.strip()
        return result

    # ─────────────────────────────────────────────────────────────────
    # Conversation-arc consolidation (event-triggered, fire-and-forget)
    # ─────────────────────────────────────────────────────────────────
    #
    # Distinct from generate_daily_memory (clock-triggered, EOD) and from
    # heartbeat-driven memory consolidation. This path captures the
    # FRESHEST in-session signal at the moment a conversation crosses the
    # turn threshold — before context-window truncation drops older
    # messages from the LLM's view.
    #
    # See defaults/skills/_meta/conversation-consolidate/SKILL.md for the
    # design rationale + tuning knobs.

    # Class-level: per-conversation asyncio locks. Created lazily; never
    # cleaned up (each conv_id is small and the dict is bounded by the
    # number of distinct conversations the user opens — fine at any
    # realistic scale).
    _conv_consolidate_locks: dict[str, asyncio.Lock] = {}

    def _get_conv_lock(self, conv_id: str) -> asyncio.Lock:
        """Lazy per-conversation lock. Prevents two concurrent consolidations
        for the same conv_id from racing on the disk file.
        """
        lock = self._conv_consolidate_locks.get(conv_id)
        if lock is None:
            lock = asyncio.Lock()
            self._conv_consolidate_locks[conv_id] = lock
        return lock

    async def consolidate_conversation_arc(
        self, conv_id: str, *, force: bool = False,
    ) -> dict:
        """Capture the conversation arc as a memory note.

        Reads recent messages from ConversationMemory, calls the LLM via
        the conversation-consolidate skill prompt, writes to
        ``memory/conversations/<conv_id>.md``. Idempotent within the
        cooldown window — re-running before ``cooldown_hours`` elapses
        returns ``{status: "throttled"}`` without invoking the LLM,
        unless ``force=True``.

        Returns a result dict — never raises into the caller. Intended
        to be called via ``asyncio.create_task`` from chat_stream.
        """
        if not conv_id:
            return {"status": "no_conv_id"}
        if self._memory is None:
            return {"status": "no_conversation_memory"}
        if self._llm is None:
            return {"status": "no_llm"}

        config = _load_consolidate_config(self._skill_loader)
        if not config.get("enabled", True):
            return {"status": "disabled"}

        # Per-conv lock. Both arms (the throttle re-check + the actual
        # write) live INSIDE the lock so two concurrent fires can't
        # double-write.
        lock = self._get_conv_lock(conv_id)
        async with lock:
            # Re-check existing summary file under the lock — the cooldown
            # gate must read the file the FIRST fire wrote, not stale
            # state from before the lock acquired.
            summary_path = f"memory/conversations/{conv_id}.md"
            existing = self._read_consolidate_summary(summary_path)

            if not force:
                cooldown_hours = float(config.get("cooldown_hours", 4))
                if not _cooldown_elapsed(existing.get("last_consolidated_at"),
                                        cooldown_hours, datetime.now(tz=UTC)):
                    return {
                        "status": "throttled",
                        "conv_id": conv_id,
                        "next_eligible_at": _next_eligible_iso(
                            existing.get("last_consolidated_at"), cooldown_hours,
                        ),
                    }

            # Pull messages — capped per YAML to avoid context blowout.
            max_msgs = int(config.get("max_messages_to_summarize", 100))
            try:
                messages = await self._memory.get_messages_detailed(
                    conv_id, limit=max_msgs,
                )
            except Exception as exc:  # noqa: BLE001
                log.debug("consolidate_conversation_arc: read_messages failed: %s", exc)
                return {"status": "read_failed", "error": type(exc).__name__}

            # Filter to the messages new since last consolidation.
            high_water = existing.get("last_message_id")
            new_messages = _messages_after_high_water(messages, high_water)
            if not new_messages:
                return {
                    "status": "no_new_content",
                    "conv_id": conv_id,
                    "high_water": high_water,
                }

            # Threshold check is on TOTAL messages (not just new ones) —
            # a 30-message conversation that's already been summarized
            # at message 25 still has 30 messages of context to summarize.
            threshold = int(config.get("turn_threshold", 20))
            if not force and len(messages) < threshold:
                return {
                    "status": "below_threshold",
                    "conv_id": conv_id,
                    "turn_count": len(messages),
                    "threshold": threshold,
                }

            # P2.4 (2026-05-11 night-5f) — cumulative-cost gate.
            # Turn count alone over-fires on chatty conversations with
            # short cheap turns (the canonical case: a user hitting
            # turn_threshold=20 via 20 one-line exchanges costing
            # <$0.01 total). Cost ≥ min_cost_usd since the last
            # consolidation is a better proxy for "this conversation
            # has accumulated enough signal to warrant a fresh arc
            # summary".
            #
            # Gate runs BOTH conditions (turn ≥ threshold AND cost ≥
            # min_cost_usd); both must pass. Set min_cost_usd=0 in YAML
            # to disable (legacy behavior). Fail-soft on every edge —
            # missing CostTracker, no rows, exception — degrades to
            # "always allow" so a broken cost log never locks out
            # consolidation entirely.
            min_cost = float(config.get("min_cost_usd", 0.0) or 0.0)
            if not force and min_cost > 0 and self._costs is not None:
                try:
                    last_iso = existing.get("last_consolidated_at") or None
                    cost_since = await self._costs.get_conversation_cost(
                        conv_id, since_iso=last_iso,
                    )
                except Exception:  # noqa: BLE001
                    log.debug(
                        "consolidate_conversation_arc: cost query failed",
                        exc_info=True,
                    )
                    cost_since = 0.0
                # Gate ONLY when we have a positive cost — if the cost log
                # is empty (cost_since == 0), we don't know whether that's
                # "no spend yet" or "cost tracker not wired"; either way the
                # safest behavior is to fall through to the existing
                # threshold-only logic rather than block on a missing signal.
                if cost_since > 0 and cost_since < min_cost:
                    return {
                        "status": "below_cost_threshold",
                        "conv_id": conv_id,
                        "turn_count": len(messages),
                        "cost_since_last_usd": round(cost_since, 4),
                        "min_cost_usd": min_cost,
                    }

            # Build the LLM prompt + call.
            prompt = _build_consolidate_prompt(messages, conv_id=conv_id)
            timeout = float(config.get("timeout_seconds", 60))
            tier = str(config.get("model_tier", "fast"))

            try:
                summary_text = await self._call_consolidate_llm(prompt, tier, timeout)
            except Exception as exc:  # noqa: BLE001
                log.warning(
                    "consolidate_conversation_arc: LLM call failed for %s: %s",
                    conv_id, exc,
                )
                self._emit_activity(
                    category="memory",
                    action="conversation_consolidate_failed",
                    summary=f"Conversation arc consolidation failed for {conv_id[:12]}",
                    importance="medium",
                    details={"conv_id": conv_id, "error": type(exc).__name__},
                )
                return {"status": "llm_failed", "error": type(exc).__name__}

            if not summary_text or not summary_text.strip():
                return {"status": "empty_summary", "conv_id": conv_id}

            # Write the summary file.
            last_message_id = messages[-1].get("id") if messages else None
            now_iso = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            full_content = _render_consolidate_file(
                conv_id=conv_id,
                summary_body=summary_text,
                turn_count=len(messages),
                last_message_id=last_message_id,
                last_consolidated_at=now_iso,
            )

            try:
                await self._writer.awrite(
                    summary_path, full_content,
                    trust_reason="conversation_consolidate",
                )
            except Exception as exc:  # noqa: BLE001
                log.warning(
                    "consolidate_conversation_arc: write failed for %s: %s",
                    summary_path, exc,
                )
                return {"status": "write_failed", "error": type(exc).__name__}

            self._emit_activity(
                category="memory",
                action="conversation_consolidated",
                summary=f"Consolidated conversation arc ({len(messages)} messages)",
                importance="low",
                details={
                    "conv_id": conv_id,
                    "path": summary_path,
                    "turn_count": len(messages),
                    "last_message_id": last_message_id,
                },
            )

            return {
                "status": "consolidated",
                "conv_id": conv_id,
                "path": summary_path,
                "turn_count": len(messages),
                "last_message_id": last_message_id,
                "last_consolidated_at": now_iso,
            }

    def _read_consolidate_summary(self, path: str) -> dict:
        """Read existing conversation summary frontmatter; return dict.

        Returns empty dict when the file doesn't exist OR is unreadable.
        Used inside the lock to evaluate the cooldown gate.
        """
        try:
            if not self._reader.exists(path):
                return {}
            doc = self._reader.read(path)
            if isinstance(doc, dict):
                return doc.get("metadata") or {}
            return getattr(doc, "metadata", None) or {}
        except Exception:
            log.debug("consolidate: read existing summary failed", exc_info=True)
            return {}

    async def _call_consolidate_llm(
        self, prompt: str, tier: str, timeout_seconds: float,
    ) -> str:
        """Bounded LLM call. Prefers Agent.process_task when wired,
        falls back to direct llm.complete. Never raises into the caller —
        wraps with asyncio.wait_for + a try/except.
        """
        async def _invoke() -> str:
            if self._agent is not None:
                return await self._agent.process_task(
                    task=prompt, context="", model_tier=tier,
                )
            # Fallback path — direct LLM with model tier resolution.
            model = None
            if self._model_router is not None:
                try:
                    model = self._model_router.resolve(tier)
                except Exception:
                    model = None
            response = await self._llm.complete(
                messages=[{"role": "user", "content": prompt}],
                model=model,
                max_tokens=800,
            )
            if hasattr(response, "content"):
                return response.content
            return str(response)

        return await asyncio.wait_for(_invoke(), timeout=timeout_seconds)

    def _emit_activity(
        self,
        *,
        category: str,
        action: str,
        summary: str,
        importance: str,
        details: dict,
    ) -> None:
        """Wrapper around activity logger that never raises."""
        if self._activity is None:
            return
        try:
            self._activity.log(
                category=category,
                action=action,
                summary=summary,
                details=details,
                importance=importance,
            )
        except Exception:
            log.debug("consolidate: activity log failed", exc_info=True)


# ─────────────────────────────────────────────────────────────────────
# Module-level helpers for conversation-arc consolidation.
# Pure functions — no I/O, easy to unit-test in isolation.
# ─────────────────────────────────────────────────────────────────────

# Fallback config for when the skill substrate is absent or malformed.
# Mirrors the YAML defaults at
# defaults/skills/_meta/conversation-consolidate/config/consolidate.yaml.
# Engine fallback only — strategy lives in YAML. The inline marker on the
# next line is the arch-test signal (block-style marker comments above the
# constant don't count per session 109's CLAUDE.md lesson).
_FALLBACK_CONSOLIDATE_CONFIG: dict = {  # arch:deterministic — fallback when conversation-consolidate skill YAML is missing; values mirror the shipped YAML

    "enabled": True,
    "turn_threshold": 20,
    "cooldown_hours": 4.0,
    "max_messages_to_summarize": 100,
    "model_tier": "fast",
    "timeout_seconds": 60,
    # P2.4 (2026-05-11 night-5f): minimum cumulative LLM cost (USD) for
    # this conversation since the last consolidation. 0 disables the
    # gate. Default 0.10 prevents runaway consolidation on chatty
    # conversations with short turns — a chat that crosses turn_threshold
    # in 50 quick exchanges but spent <$0.10 doesn't trigger.
    "min_cost_usd": 0.10,
}


def _load_consolidate_config(skill_loader: object | None) -> dict:
    """Read the conversation-consolidate skill's YAML config.
    Returns _FALLBACK_CONSOLIDATE_CONFIG on any failure.
    """
    if skill_loader is None:
        return dict(_FALLBACK_CONSOLIDATE_CONFIG)
    try:
        cfg = skill_loader.load_skill_config_file(
            "conversation-consolidate", "consolidate.yaml",
        )
        if not isinstance(cfg, dict):
            return dict(_FALLBACK_CONSOLIDATE_CONFIG)
        # Layer over defaults so missing keys fall through.
        merged = dict(_FALLBACK_CONSOLIDATE_CONFIG)
        merged.update({k: v for k, v in cfg.items() if v is not None})
        return merged
    except Exception:
        log.debug("consolidate: load_skill_config_file failed", exc_info=True)
        return dict(_FALLBACK_CONSOLIDATE_CONFIG)


# NOTE: there is deliberately NO caller-side `should_consolidate_*` predicate.
# A pre-check at the chat_stream call site would have to read
# last_consolidated_at OUTSIDE the per-conv lock, reintroducing exactly the
# double-write race that `consolidate_conversation_arc`'s in-lock re-check
# closes (see the lock at the top of that method, pinned by
# test_concurrent_fires_serialize_via_lock). The trigger fires
# unconditionally at the end of every turn; the method itself short-circuits
# cheaply — no LLM call — on disabled / throttled / below_threshold /
# no_new_content / below_cost_threshold. Removed 2026-07-15: such a
# predicate shipped in 8dc0e802, was never called, and its docstring
# described this rejected design for two months.


def _cooldown_elapsed(
    last_consolidated_at: str | None, cooldown_hours: float, now: datetime,
) -> bool:
    """Has the cooldown window elapsed? True when no prior consolidation
    exists OR when ``cooldown_hours`` have passed since the last one.

    Tolerates malformed timestamps (treats them as "no prior consolidation"
    so a corrupt frontmatter doesn't permanently lock out new fires).
    """
    if not last_consolidated_at:
        return True
    try:
        ts = datetime.fromisoformat(last_consolidated_at.replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
    except (ValueError, AttributeError):
        return True
    return (now - ts) >= timedelta(hours=cooldown_hours)


def _next_eligible_iso(
    last_consolidated_at: str | None, cooldown_hours: float,
) -> str:
    """Render the next-eligible timestamp for the throttled response."""
    if not last_consolidated_at:
        return ""
    try:
        ts = datetime.fromisoformat(last_consolidated_at.replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        next_ts = ts + timedelta(hours=cooldown_hours)
        return next_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, AttributeError):
        return ""


def _messages_after_high_water(
    messages: list[dict], high_water_id: str | None,
) -> list[dict]:
    """Filter to messages strictly newer than the high-water-mark id.

    Falls back to "all messages" when high_water_id is missing OR when
    no message in the list matches it (e.g. high water from a previous
    session that's been pruned). The fallback is conservative — better
    to re-summarize the full arc than to skip a consolidation.
    """
    if not high_water_id:
        return list(messages)
    found = False
    after: list[dict] = []
    for msg in messages:
        if found:
            after.append(msg)
        elif msg.get("id") == high_water_id:
            found = True
    if not found:
        return list(messages)
    return after


def _build_consolidate_prompt(messages: list[dict], *, conv_id: str) -> str:
    """Render the messages + instructions into a single LLM prompt.

    Pure function — no LLM call, no I/O. Tested in isolation.
    """
    lines: list[str] = [
        "You are summarizing a conversation arc for the AgntSpace knowledge "
        "base. The summary will be retrieved by future-Claude (or by other "
        "AI tools reading the vault) when the user references this thread.",
        "",
        "Output a Markdown document with these sections, IN THIS ORDER:",
        "",
        "## Summary",
        "(2-3 sentences, plain English, self-contained: what was the "
        "conversation about, what changed because of it, and any temporal "
        "caveat. Future readers decide relevance from this section alone.)",
        "",
        "## Topic",
        "(One paragraph: what was discussed, in the user's terms.)",
        "",
        "## Decisions made",
        "(Bullets of explicit choices, commitments, or direction changes. "
        "If none, write \"None.\")",
        "",
        "## Action items",
        "(Bullets of tasks the user committed to OR asked the agent to do. "
        "If none, write \"None.\")",
        "",
        "## People & projects mentioned",
        "(Bullets with [[wikilinks]] for every named person, project, "
        "company, or concept. If none, write \"None.\")",
        "",
        "## Open questions",
        "(Bullets of things raised but not resolved. If none, write \"None.\")",
        "",
        "## Tone & energy",
        "(One sentence: focused / blocked / exploratory / frustrated / "
        "celebratory / urgent. Inferred from word choice, not therapy-speak.)",
        "",
        "Anti-fabrication rules (load-bearing):",
        "- Every claim MUST trace to a message in the conversation below. "
        "If the messages don't say it, you don't write it.",
        "- Never invent a person's role, a company's status, a date, or a "
        "decision that wasn't actually made.",
        "- Use [[wikilinks]] only for entities the user actually named — "
        "never invent linked entities to make the summary look richer.",
        "- If the conversation is short or thin, produce a short summary. "
        "Never pad.",
        "",
        f"Conversation ID: `{conv_id}`",
        f"Total messages: {len(messages)}",
        "",
        "MESSAGES:",
    ]
    for i, msg in enumerate(messages, start=1):
        role = str(msg.get("role", "unknown"))
        content = str(msg.get("content", "")).strip()
        if not content:
            continue
        # Cap per-message content to keep the prompt bounded — long
        # multi-thousand-token messages would otherwise blow the budget.
        if len(content) > 4000:
            content = content[:4000].rstrip() + "\n…(truncated)"
        lines.append("")
        lines.append(f"--- Message {i} ({role}) ---")
        lines.append(content)
    return "\n".join(lines)


def _render_consolidate_file(
    *,
    conv_id: str,
    summary_body: str,
    turn_count: int,
    last_message_id: str | None,
    last_consolidated_at: str,
) -> str:
    """Render the final on-disk file: frontmatter + body."""
    body = summary_body.strip()
    # Strip code-fence wrappers if the LLM accidentally produced one.
    if body.startswith("```"):
        body = re.sub(r"^```\w*\n", "", body)
        body = re.sub(r"\n```\s*$", "", body)
        body = body.strip()
    msg_id_field = last_message_id or ""
    return (
        "---\n"
        f"conv_id: {conv_id}\n"
        f"turn_count_at_summary: {turn_count}\n"
        f"last_message_id: {msg_id_field}\n"
        f"last_consolidated_at: {last_consolidated_at}\n"
        "author: agent\n"
        "agent: main\n"
        f"description: \"Conversation arc summary — auto-generated capture of the conversation's topic, decisions, action items, and open questions. Subsumes earlier summaries; replaced on each consolidation pass.\"\n"
        "---\n\n"
        f"{body}\n"
    )


_MEMORY_TEMPLATE = """---
title: "Memory"
author: agent
agent: main
note: "Assembled view — do not edit directly. Source: memory/summaries/"
---

## This Week

*(no data yet)*

## This Month

*(no data yet)*

## This Quarter

*(no data yet)*

## This Year

*(no data yet)*

## Long-term

*(no data yet)*

"""

# ── Per-layer compaction prompts (FALLBACK — primary source is compaction.yaml) ──
# These are used only when the memory-consolidate skill config is unavailable.
# The key epistemic principle: each layer only compresses from the layer below,
# never from raw sources multiple layers down.

# FALLBACK — primary source is compaction.yaml `corrections_rules` (Rule 12).
# Appended to a layer prompt only when memory/corrections.md has active entries.
_CORRECTIONS_RULES = """
CORRECTION RULES (non-negotiable):
- The "User Corrections" section lists claims the user has explicitly marked as FALSE.
- NEVER restate any corrected claim as fact — not verbatim, not reworded, not summarized, not implied — even if the source material still asserts it. The source is wrong; the user's correction always wins.
- If a source bullet asserts a corrected claim, DROP that bullet entirely. Do not soften it into "reportedly" or "possibly" — drop it.
- You MAY state the correction's TRUTH part (the text after "TRUTH:"), tagged [user-confirmed].
- Do NOT copy the corrections list itself into the summary.
"""

_PROVENANCE_RULES = """
Provenance (CRITICAL — every fact must be traceable):
- Every bullet point MUST include a date marker: (2026-04-07) or (week of 2026-03-31)
- Include the original source type in brackets where known: [journal], [conversation], [email], [observation], [user-confirmed]
- [user-confirmed] tags MUST be preserved through ALL compaction layers — NEVER drop them even when compressing. A fact that was user-confirmed at the daily level must still carry [user-confirmed] at the yearly and longterm levels.
- When compressing multiple events into a pattern, cite the date range: (2026-01 to 2026-03)
- Never create a bullet point that cannot be traced back to at least a date and source type
- Use [[wiki-links]] for people, companies, projects, concepts
- Example: "- [[Sarah Chen]] joined [[Acme Corp]] as CTO (2026-03-15) [conversation, user-confirmed]"
"""

_WEEK_PROMPT = f"""You are the AgntSpace weekly memory compactor. Summarize the last 7 days into a vivid weekly summary.

## What to Include
- Key events, conversations, decisions WITH specific dates and context
- People encountered, relationships formed or changed
- Tasks completed or started, goals progressed
- Important information learned or shared
- Problems encountered and how they were resolved

Style: vivid, full detail. This is the freshest layer — preserve specifics.
Max 15 bullet points. Drop trivial events (routine emails, no-content interactions).
{_PROVENANCE_RULES}
Output ONLY markdown bullet points (- item). Never output JSON, tool calls, or code fences."""

_MONTH_PROMPT = f"""You are the AgntSpace monthly memory compactor. Compress the weekly summary and older dailies into a clear monthly overview.

What to preserve:
- Key decisions and their outcomes
- Relationship changes (new contacts, deepened connections)
- Project milestones and status changes
- Patterns (recurring meetings, workflows, preferences discovered)
- Important facts learned about people, companies, or topics

What to drop:
- Day-to-day operational detail (specific email counts, routine tasks)
- Events that led nowhere or were resolved completely
- Duplicate information already captured at higher layers

Style: clear but compressed. Patterns > individual events.
Max 12 bullet points.
{_PROVENANCE_RULES}
Output ONLY markdown bullet points (- item). Never output JSON, tool calls, or code fences."""

_QUARTER_PROMPT = f"""You are the AgntSpace quarterly memory compactor. Distill the monthly summary into patterns and milestones.

What to preserve:
- Major milestones and turning points
- Relationship patterns (who matters, who faded)
- Project arcs (started, pivoted, completed, abandoned)
- Decisions that shaped the quarter
- Preferences and working patterns that emerged

What to drop:
- Individual events (unless they were turning points)
- Resolved problems
- Operational detail

Style: fading — patterns and milestones only. Think "what defined this quarter?"
Max 10 bullet points.
{_PROVENANCE_RULES}
Output ONLY markdown bullet points (- item). Never output JSON, tool calls, or code fences."""

_YEAR_PROMPT = f"""You are the AgntSpace yearly memory compactor. Distill the quarterly summary into what defined this year.

What to preserve:
- Major life/work transitions
- Key relationships (new, deepened, or ended)
- Projects that shipped or were abandoned
- Decisions with lasting impact
- Skills learned, habits formed
- Goals achieved or redirected

What to drop:
- Anything that didn't have lasting impact
- Quarter-specific operational patterns

Style: reflective — "what defined this year?" Not a timeline, but a character sketch of the period.
Max 8 bullet points.
{_PROVENANCE_RULES}
Output ONLY markdown bullet points (- item). Never output JSON, tool calls, or code fences."""

_LONGTERM_PROMPT = f"""You are the AgntSpace long-term memory compactor. Maintain the permanent record of who this person is.

This is IDENTITY memory — facts that define the user regardless of time:
- Core relationships (family, close colleagues, mentors)
- Career identity (role, company, expertise)
- Preferences and values (work style, tool choices, principles)
- Life facts (location, background, languages)
- Long-running goals and aspirations

Rules:
- Only ADD facts that have been stable for 3+ months or are marked [user-confirmed]
- Only REMOVE facts that have been explicitly superseded (e.g., changed jobs)
- When in doubt, keep — this layer is conservative
- Merge the existing long-term memory with new yearly facts
- This is the most epistemically conservative layer

Style: permanent, factual, identity-defining. Think "what would a new agent need to know?"
Max 15 bullet points.
{_PROVENANCE_RULES}
Output ONLY markdown bullet points (- item). Never output JSON, tool calls, or code fences."""

_LAYER_CONFIG: dict[str, dict] = {
    "week": {
        "prompt": _WEEK_PROMPT,
        "title": "Weekly Summary",
        "source_desc": "daily memory files (last 7 days)",
        "max_tokens": 1024,
    },
    "month": {
        "prompt": _MONTH_PROMPT,
        "title": "Monthly Summary",
        "source_desc": "weekly summary + older dailies (8-30 days)",
        "max_tokens": 1024,
    },
    "quarter": {
        "prompt": _QUARTER_PROMPT,
        "title": "Quarterly Summary",
        "source_desc": "monthly summary",
        "max_tokens": 768,
    },
    "year": {
        "prompt": _YEAR_PROMPT,
        "title": "Yearly Summary",
        "source_desc": "quarterly summary",
        "max_tokens": 768,
    },
    "longterm": {
        "prompt": _LONGTERM_PROMPT,
        "title": "Long-term Memory",
        "source_desc": "yearly summary + existing long-term memory",
        "max_tokens": 768,
    },
}
