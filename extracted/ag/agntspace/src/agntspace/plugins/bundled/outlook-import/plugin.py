"""Outlook Import plugin — Windows COM-based email importer.

Uses the Outlook desktop app (via a PowerShell COM bridge — no pywin32, no
Azure app registration, no OAuth) to read emails the user has tagged with a
category and drop them into the vault inbox as markdown, where the existing
inbox watcher ingests them into the ``main`` knowledge base.

Outlook desktop aggregates ALL the user's signed-in accounts under one MAPI
namespace, so a single bridge reaches every mailbox — which is exactly why
the COM track was chosen over Microsoft Graph for the many-accounts case.

Two selection modes (both Phase 1):
    - Category mode (primary): tag emails with the ``AgntSpace`` category
      (they stay in place) → ``outlook_import`` ingests every tagged email.
    - Pick mode (secondary): ``outlook_list_recent`` surfaces recent inbox
      emails → ``outlook_ingest_email`` ingests one.

Registers:
    tools:  outlook_list_categorized · outlook_import ·
            outlook_list_recent · outlook_ingest_email
    routes: GET /status, POST /run, GET /progress/{id}, GET /jobs,
            DELETE /jobs/{id}
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from agntspace.plugins.base import PluginBase, PluginContext

from .com_client import OutlookCOMClient
from .converter import convert_email, is_category_match
from .file_writer import (
    derive_email_filename,
    load_state,
    save_state,
    write_email_to_inbox,
)
from .importer import DEFAULT_CATEGORY, OutlookImporter
from .jobs import JobRegistry, JobState, new_job_id
from .router import make_router

if TYPE_CHECKING:
    from fastapi import APIRouter


def _format_completion_message(job: JobState) -> str:
    """Templated chat follow-up posted on terminal state. Deterministic +
    short (no second LLM call) — closes the conversational loop cheaply."""
    summary = job.summary or {}
    imported = int(summary.get("emails_imported") or job.emails_imported)
    skipped = int(summary.get("emails_skipped") or job.emails_skipped)
    errors = int(summary.get("errors_count") or len(job.errors))
    duration = float(summary.get("duration_s") or 0.0)
    category = job.category or DEFAULT_CATEGORY
    mins = int(duration // 60)
    secs = int(duration % 60)
    duration_str = f"{mins}m{secs:02d}s" if mins else f"{secs}s"

    if job.state == "completed":
        lines = [
            f"✅ Outlook import done — **{imported}** emails tagged `{category}` ingested into the **main** KB.",
            f"Skipped {skipped} (already imported / not exactly tagged) · errors {errors} · took {duration_str}.",
            "The inbox watcher is compiling them into wiki source pages now.",
        ]
    elif job.state == "cancelled":
        lines = [
            f"⚠ Outlook import cancelled after **{imported}** emails (skipped {skipped}, errors {errors}).",
            "Re-running resumes from the state file — already-ingested emails are skipped.",
        ]
    else:  # failed
        err = job.error or "see /plugins for details"
        lines = [
            f"❌ Outlook import failed — {err}",
            f"Imported {imported} emails before failing ({duration_str}). Check /plugins → Outlook Import for the full error.",
        ]
    return "\n\n".join(lines)


class OutlookImportPlugin(PluginBase):
    def __init__(self) -> None:
        self._ctx: PluginContext | None = None
        self._lock: asyncio.Lock | None = None
        self._router: APIRouter | None = None
        # One registry per plugin instance, shared between HTTP routes and
        # the agent tool handler — so /progress works regardless of path.
        self._jobs = JobRegistry()

    # ── lifecycle ─────────────────────────────────────────────────────

    def init(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        ctx.log.debug("outlook-import plugin initializing")

        if sys.platform != "win32":
            ctx.log.info(
                "outlook-import: non-Windows platform (%s) — the plugin loads "
                "but imports will fail. Use on Windows with Outlook desktop "
                "installed and signed in.",
                sys.platform,
            )

        ctx.registry.register_tool(
            name="outlook_import",
            description=(
                "Import Outlook emails the user has tagged with a category "
                "(default 'AgntSpace') into the main knowledge base. "
                "Windows-only — uses the Outlook desktop app via COM; no Azure "
                "or OAuth. Tagged emails stay in place in Outlook; their content "
                "is written to the vault inbox as markdown and ingested. "
                "Queued + durable: returns a job_id immediately (survives "
                "restarts, retries on transient failure) and posts a "
                "follow-up in chat when done. Confirm scope with "
                "`outlook_list_categorized` FIRST. Use when the user asks to "
                "'import my tagged emails', 'sync Outlook to the KB', or "
                "'ingest the emails I flagged'."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "default": DEFAULT_CATEGORY,
                        "description": (
                            "Outlook category the emails are tagged with. "
                            "Defaults to 'AgntSpace'."
                        ),
                    },
                },
                "required": [],
            },
            handler=self._sync_handler,
            async_handler=self._async_handler,
            contract_action="write_vault",
            category="outlook",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="outlook_list_categorized",
            description=(
                "List the Outlook emails tagged with a category (default "
                "'AgntSpace') across ALL signed-in accounts, with subject / "
                "sender / folder. Use this to confirm scope with the user "
                "BEFORE calling `outlook_import`. Windows-only, read-only, no "
                "side effects."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "default": DEFAULT_CATEGORY,
                        "description": "Category to enumerate. Defaults to 'AgntSpace'.",
                    },
                },
                "required": [],
            },
            handler=self._sync_list_categorized,
            async_handler=self._async_list_categorized,
            contract_action="read_vault",
            category="outlook",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="outlook_list_recent",
            description=(
                "List the most recent emails in the default Outlook account's "
                "Inbox (subject / sender / snippet / entry_id). Use this for "
                "the pick-and-ingest flow: show the user recent emails, then "
                "call `outlook_ingest_email` with the entry_id of the one they "
                "choose. Windows-only, read-only."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "default": 25,
                        "description": "Max recent emails to return (1-200).",
                    },
                },
                "required": [],
            },
            handler=self._sync_list_recent,
            async_handler=self._async_list_recent,
            contract_action="read_vault",
            category="outlook",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="outlook_ingest_email",
            description=(
                "Ingest ONE specific Outlook email into the main knowledge "
                "base by its entry_id (from `outlook_list_recent`). Writes the "
                "email to the vault inbox as markdown; the watcher ingests it. "
                "Idempotent — re-ingesting an email already imported is a no-op. "
                "Windows-only."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "entry_id": {
                        "type": "string",
                        "description": "The email's Outlook EntryID (from outlook_list_recent).",
                    },
                    "store_id": {
                        "type": "string",
                        "default": "",
                        "description": "Optional Outlook StoreID (from outlook_list_recent).",
                    },
                },
                "required": ["entry_id"],
            },
            handler=self._sync_ingest_email,
            async_handler=self._async_ingest_email,
            contract_action="write_vault",
            category="outlook",
            namespace="integrations",
        )

        self._router = make_router(ctx, self._jobs)
        ctx.log.info("outlook-import plugin ready")

    async def async_init(self, ctx: PluginContext) -> None:
        # One lock per plugin instance — prevents two concurrent imports from
        # racing on the same state file. Created here so it binds to the
        # running event loop.
        self._lock = asyncio.Lock()

        # Durable imports: route through the central work queue (PRD-P9) so an
        # import survives restarts, retries on transient COM failure, and
        # competes fairly with other background work. needs_llm=False because
        # the import is pure I/O (COM → inbox markdown); the LLM-dependent KB
        # ingest defers separately downstream. When no work queue is wired
        # (minimal installs / tests), the tool + route fall back to the
        # original fire-and-forget asyncio path.
        wq = getattr(ctx, "work_queue", None)
        if wq is not None:
            try:
                wq.register_handler("outlook_import", self._wq_handler, needs_llm=False)
            except TypeError:
                # WorkQueue predates the needs_llm kwarg (partial upgrade) —
                # register without it. The import would then defer during an
                # LLM outage (suboptimal but functional).
                wq.register_handler("outlook_import", self._wq_handler)
            ctx.log.info("outlook-import: durable imports via work queue enabled")

    def get_router(self) -> APIRouter | None:
        return self._router

    def shutdown(self) -> None:
        # Nothing to release — COM connections are acquired per-run.
        pass

    # ── helpers ───────────────────────────────────────────────────────

    def _state_path(self) -> Path:
        assert self._ctx is not None
        return Path(self._ctx.plugin_data_dir) / "outlook-state.json"

    @staticmethod
    def _windows_guard() -> dict | None:
        if sys.platform != "win32":
            return {
                "error": (
                    f"Outlook COM is Windows-only (this is {sys.platform}). "
                    "Run on a Windows machine with Outlook desktop installed "
                    "and signed in."
                ),
            }
        return None

    # ── outlook_import (category batch, fire-and-forget) ──────────────

    async def _async_handler(self, inp: dict) -> dict:
        if self._ctx is None:
            return {"error": "plugin not initialized"}
        guard = self._windows_guard()
        if guard:
            return guard

        category = str(inp.get("category") or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY

        conv_id = ""
        try:
            from agntspace.agent.agent import current_conversation_id
            conv_id = current_conversation_id()
        except Exception:
            pass

        wq = getattr(self._ctx, "work_queue", None)
        if wq is not None:
            return await self._enqueue_import(category, conv_id, wq)

        # Fallback (no work queue wired — minimal installs / tests): the
        # original fire-and-forget asyncio path.
        return await self._run_fire_and_forget(category, conv_id)

    async def _enqueue_import(self, category: str, conv_id: str, wq: object) -> dict:
        """Queue a durable import + a 'queued' progress JobState the panel can
        poll immediately. The handler (registered in ``async_init``) runs when
        the queue drains. ``deduplicate=False`` because the import is
        idempotent at the email level (skip-by-Message-ID), so a double-click
        queues a second job that no-ops on the already-imported emails — much
        simpler than carving conv_id/plugin_job_id out of the dedup key."""
        plugin_job_id = new_job_id()
        await self._jobs.create(
            category=category,
            job_id=plugin_job_id,
            origin_conversation_id=conv_id,
        )
        wq_job_id = await wq.enqueue(  # type: ignore[attr-defined]
            "outlook_import",
            {
                "category": category,
                "origin_conversation_id": conv_id,
                "plugin_job_id": plugin_job_id,
            },
            max_attempts=5,
            deduplicate=False,
        )
        return {
            "job_id": plugin_job_id,
            "wq_job_id": wq_job_id,
            "state": "queued",
            "category": category,
            "queued": True,
            "progress_url": f"/api/plugins/outlook-import/progress/{plugin_job_id}",
            "status_url": f"/api/work-queue/{wq_job_id}",
            "message": (
                "Queued. This import survives restarts + retries on transient "
                "failure. I'll post a follow-up here when it's done — watch the "
                "top-right toasts or /plugins → Outlook Import."
            ),
        }

    async def _run_fire_and_forget(self, category: str, conv_id: str) -> dict:
        """Legacy bare-asyncio path used when no work queue is wired."""
        assert self._ctx is not None
        job = await self._jobs.create(category=category, origin_conversation_id=conv_id)
        importer = OutlookImporter(
            writer=self._ctx.vault_writer,
            state_path=self._state_path(),
            category=category,
            activity_logger=self._ctx.activity_logger,
            decisions=self._ctx.decisions,
            job_state=job,
        )

        lock = self._lock

        async def _run_and_followup() -> None:
            try:
                if lock is None:
                    await importer.run()
                else:
                    async with lock:
                        await importer.run()
            except Exception as exc:  # pragma: no cover — safety net
                job.mark_failed(f"task crashed: {exc}")
            await self._post_completion_followup(job)

        asyncio.create_task(_run_and_followup())

        return {
            "job_id": job.job_id,
            "state": "running",
            "category": category,
            "progress_url": f"/api/plugins/outlook-import/progress/{job.job_id}",
            "message": (
                "Started. I'll post a follow-up in this chat when it's done — "
                "watch progress in the top-right toasts or on /plugins."
            ),
        }

    async def _wq_handler(self, payload: dict) -> dict:
        """Work-queue handler for durable Outlook imports.

        Runs the importer against a (re)created progress JobState so the
        /plugins panel + toaster show live progress, then decides retry-vs-done:

          - A connect/run-stage error means the import couldn't run at all
            (transient COM/Outlook issue) → RAISE so the WorkQueue retries with
            backoff (and dead-letters after max_attempts). The importer already
            fired a high-importance ``outlook_import_failed`` activity event, so
            the toaster surfaces each failed attempt — the chat follow-up fires
            only on success.
          - Success (even with per-email errors, or a best-effort state_save
            failure where the emails ARE already in the inbox) → post the chat
            follow-up once + return the summary dict (→ WorkQueue ``result``).

        Restart-survivable: the in-memory JobState is gone after a restart, but
        the WorkQueue row persists; this recreates the JobState by
        ``plugin_job_id`` and the importer re-runs idempotently (skip-by-
        Message-ID), so no email is re-imported.
        """
        if self._ctx is None:
            raise RuntimeError("outlook-import plugin not initialized")

        category = str(payload.get("category") or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
        conv_id = str(payload.get("origin_conversation_id") or "")
        plugin_job_id = str(payload.get("plugin_job_id") or "")

        job: JobState | None = None
        if plugin_job_id:
            job = await self._jobs.get(plugin_job_id)
        if job is None:
            job = await self._jobs.create(
                category=category,
                job_id=plugin_job_id or None,
                origin_conversation_id=conv_id,
            )
        elif conv_id:
            job.origin_conversation_id = conv_id

        importer = OutlookImporter(
            writer=self._ctx.vault_writer,
            state_path=self._state_path(),
            category=category,
            activity_logger=self._ctx.activity_logger,
            decisions=self._ctx.decisions,
            job_state=job,
        )

        lock = self._lock
        if lock is None:
            summary = await importer.run()
        else:
            async with lock:
                summary = await importer.run()

        # Retry decision. A connect/run-stage error means the whole import
        # couldn't run — raise so the queue retries. Per-email errors (no
        # "stage" key) and state_save failures (emails already in the inbox)
        # are NOT whole-import failures: the import succeeded.
        fatal = next(
            (
                str(e.get("error") or "import not runnable")
                for e in summary.errors
                if isinstance(e, dict) and e.get("stage") in {"connect", "run"}
            ),
            None,
        )
        if fatal is not None:
            raise RuntimeError(f"outlook import not runnable: {fatal}")

        await self._post_completion_followup(job)
        return summary.to_dict()

    async def _post_completion_followup(self, job: JobState) -> None:
        if not job.origin_conversation_id:
            return
        if self._ctx is None or self._ctx.conversation_memory is None:
            return
        try:
            text = _format_completion_message(job)
            await self._ctx.conversation_memory.add_message(
                job.origin_conversation_id, "assistant", text,
            )
        except Exception:
            if self._ctx:
                self._ctx.log.exception(
                    "outlook-import: completion follow-up failed for conv %s",
                    job.origin_conversation_id,
                )

    # ── outlook_list_categorized (read-only probe) ────────────────────

    async def _async_list_categorized(self, inp: dict) -> dict:
        if self._ctx is None:
            return {"error": "plugin not initialized"}
        guard = self._windows_guard()
        if guard:
            return guard
        category = str(inp.get("category") or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
        try:
            emails = await asyncio.to_thread(self._list_categorized_impl, category)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}
        return {
            "category": category,
            "total": len(emails),
            "emails": emails,
        }

    def _list_categorized_impl(self, category: str) -> list[dict]:
        with OutlookCOMClient() as client:
            refs = client.list_categorized(category)
        # Re-check exact membership to drop DASL LIKE false-positives so the
        # count the user confirms matches what the import will actually take.
        out: list[dict] = []
        for r in refs:
            if r.categories and not is_category_match(r.categories, category):
                continue
            out.append({
                "subject": r.subject,
                "sender": r.sender,
                "received": r.received,
                "folder": r.folder,
                "entry_id": r.entry_id,
                "store_id": r.store_id,
            })
        return out

    # ── outlook_list_recent (read-only) ───────────────────────────────

    async def _async_list_recent(self, inp: dict) -> dict:
        if self._ctx is None:
            return {"error": "plugin not initialized"}
        guard = self._windows_guard()
        if guard:
            return guard
        try:
            limit = int(inp.get("limit") or 25)
        except (TypeError, ValueError):
            limit = 25
        try:
            emails = await asyncio.to_thread(self._list_recent_impl, limit)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}
        return {"total": len(emails), "emails": emails}

    def _list_recent_impl(self, limit: int) -> list[dict]:
        with OutlookCOMClient() as client:
            refs = client.list_recent(limit=limit)
        return [
            {
                "subject": r.subject,
                "sender": r.sender,
                "received": r.received,
                "snippet": r.snippet,
                "entry_id": r.entry_id,
                "store_id": r.store_id,
            }
            for r in refs
        ]

    # ── outlook_ingest_email (single pick) ────────────────────────────

    async def _async_ingest_email(self, inp: dict) -> dict:
        if self._ctx is None:
            return {"error": "plugin not initialized"}
        guard = self._windows_guard()
        if guard:
            return guard
        entry_id = str(inp.get("entry_id") or "").strip()
        if not entry_id:
            return {"error": "entry_id is required"}
        store_id = str(inp.get("store_id") or "").strip()
        try:
            return await asyncio.to_thread(self._ingest_email_impl, entry_id, store_id)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}

    def _ingest_email_impl(self, entry_id: str, store_id: str) -> dict:
        assert self._ctx is not None
        state_path = self._state_path()
        with OutlookCOMClient() as client:
            raw = client.get_email(entry_id, store_id)

        message_id = str(raw.get("message_id") or "") or entry_id
        state = load_state(state_path)
        if state.get(message_id) is not None:
            return {
                "ingested": False,
                "skipped_reason": "already_imported",
                "message_id": message_id,
            }

        converted = convert_email(raw)
        filename = derive_email_filename(
            subject=raw.get("subject") or "",
            received=raw.get("received") or "",
            uid=message_id,
        )
        target = write_email_to_inbox(
            self._ctx.vault_writer,
            filename=filename,
            markdown=converted.markdown,
        )
        state.put(message_id, filename=f"{filename}.md", received=raw.get("received") or "")
        save_state(state_path, state)

        if self._ctx.activity_logger is not None:
            try:
                self._ctx.activity_logger.log(
                    category="knowledge",
                    action="outlook_email_imported",
                    summary=f"Ingested email: {raw.get('subject') or '(no subject)'}",
                    details={"target": target, "via": "pick"},
                    importance="low",
                )
            except Exception:
                pass

        return {"ingested": True, "message_id": message_id, "target": target}

    # ── sync fallbacks (required by some dispatch paths) ──────────────

    def _run_sync_in_temp_loop(self, coro_fn, inp: dict) -> dict:
        """Shared sync-fallback shim. Prefer the async path when a loop is
        already running; otherwise spin up a temporary loop."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                return {
                    "error": (
                        "Sync dispatch from a running loop is not supported. "
                        "The dispatcher should prefer async_handler."
                    ),
                }
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(coro_fn(inp))
            finally:
                loop.close()
        return loop.run_until_complete(coro_fn(inp))

    def _sync_handler(self, inp: dict) -> dict:
        return self._run_sync_in_temp_loop(self._async_handler, inp)

    def _sync_list_categorized(self, inp: dict) -> dict:
        return self._run_sync_in_temp_loop(self._async_list_categorized, inp)

    def _sync_list_recent(self, inp: dict) -> dict:
        return self._run_sync_in_temp_loop(self._async_list_recent, inp)

    def _sync_ingest_email(self, inp: dict) -> dict:
        return self._run_sync_in_temp_loop(self._async_ingest_email, inp)


plugin = OutlookImportPlugin()
