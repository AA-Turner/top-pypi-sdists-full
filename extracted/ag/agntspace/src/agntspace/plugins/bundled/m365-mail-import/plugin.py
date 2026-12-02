"""Microsoft 365 (Graph) mail import plugin — the "portable" email track.

Reads emails from the user's M365 **cloud** mailbox via Microsoft Graph and
drops them into the vault inbox as markdown, where the existing inbox watcher
ingests them into the ``main`` knowledge base.

Why this exists alongside the COM ``outlook-import`` plugin:
    The COM plugin drives the *Classic Outlook desktop app* and reaches all
    signed-in accounts at once — but it CANNOT see "New Outlook" (the Store
    app) or Outlook-on-the-web, which have no COM/MAPI surface. Graph talks to
    the cloud directly, so it reaches the mailbox regardless of which client
    the user runs. The trade-off: Graph needs an Azure app registration +
    device-code OAuth (a one-time setup), whereas COM needs none.

Cross-platform — Graph is plain httpx, so this works on Windows, macOS, and
Linux. No Windows guard (the COM plugin's defining constraint).

Connect is a one-time setup the user does in the ``/plugins`` panel (device
code: "go to microsoft.com/devicelogin, enter ABC-DEF") — there's no chat
trigger for it, so it lives in the HTTP router, not as an agent tool.

Two selection modes once connected (mirrors COM):
    - Category mode (primary): tag emails with the ``AgntSpace`` category in
      Outlook → ``m365_mail_import`` ingests every tagged email. Durable via
      the central work queue (survives restarts + retries on transient
      failure); needs_llm=False (pure I/O → inbox markdown).
    - Pick mode (secondary): ``m365_mail_list_recent`` surfaces recent inbox
      emails → ``m365_mail_ingest`` ingests one by Graph id.

Registers:
    tools:  m365_mail_import · m365_mail_list_categorized ·
            m365_mail_list_recent · m365_mail_ingest
    routes: GET /status, POST /configure, POST /connect, POST /disconnect,
            POST /run, GET /progress/{id}, GET /jobs, DELETE /jobs/{id}
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

from agntspace.integrations.m365_graph_client import M365GraphClient
from agntspace.integrations.m365_graph_oauth import M365GraphOAuth
from agntspace.integrations.m365_mail_importer import DEFAULT_CATEGORY, M365MailImporter
from agntspace.integrations.m365_mail_multi import import_all_accounts
from agntspace.plugins.base import PluginBase, PluginContext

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
            f"✅ Microsoft 365 import done — **{imported}** emails tagged `{category}` ingested into the **main** KB.",
            f"Skipped {skipped} (already imported) · errors {errors} · took {duration_str}.",
            "The inbox watcher is compiling them into wiki source pages now.",
        ]
    elif job.state == "cancelled":
        lines = [
            f"⚠ Microsoft 365 import cancelled after **{imported}** emails (skipped {skipped}, errors {errors}).",
            "Re-running resumes from the state file — already-ingested emails are skipped.",
        ]
    else:  # failed
        err = job.error or "see /plugins for details"
        lines = [
            f"❌ Microsoft 365 import failed — {err}",
            f"Imported {imported} emails before failing ({duration_str}). Check /plugins → Microsoft 365 Mail for the full error.",
        ]
    return "\n\n".join(lines)


def _format_multi_completion_message(job: JobState) -> str:
    """Chat follow-up for a multi-account import. Deterministic; reads the
    aggregate ``{accounts, totals}`` stored on the JobState's summary."""
    agg = job.summary or {}
    totals = agg.get("totals") or {}
    imported = int(totals.get("imported", job.emails_imported) or 0)
    skipped = int(totals.get("skipped", job.emails_skipped) or 0)
    errors = int(totals.get("errors", len(job.errors)) or 0)
    accounts = agg.get("accounts") or []
    category = job.category or DEFAULT_CATEGORY

    if job.state == "failed":
        return (
            f"❌ Microsoft 365 multi-account import failed — {job.error or 'see /plugins'}.\n\n"
            f"Imported {imported} before failing."
        )

    per_lines = []
    for a in accounts:
        slug = a.get("slug", "?")
        if "summary" in a:
            s = a["summary"]
            per_lines.append(
                f"- **{slug}**: {int(s.get('emails_imported', 0) or 0)} imported, "
                f"{int(s.get('emails_skipped', 0) or 0)} skipped"
            )
        else:
            per_lines.append(f"- **{slug}**: ⚠ {a.get('error', 'failed')}")

    head = (
        f"✅ Microsoft 365 multi-account import done — **{imported}** emails tagged "
        f"`{category}` ingested across {len(accounts)} account(s) "
        f"(skipped {skipped}, errors {errors})."
    )
    return head + "\n\n" + "\n".join(per_lines) + (
        "\n\nThe inbox watcher is compiling them into wiki source pages now."
    )


class M365MailImportPlugin(PluginBase):
    def __init__(self) -> None:
        self._ctx: PluginContext | None = None
        self._lock: asyncio.Lock | None = None
        self._router: APIRouter | None = None
        self._oauth: M365GraphOAuth | None = None
        # One registry per plugin instance, shared between HTTP routes and
        # the agent tool handler — so /progress works regardless of path.
        self._jobs = JobRegistry()
        # Background device-code poller task (started by POST /connect).
        self._connect_task: asyncio.Task | None = None

    # ── lifecycle ─────────────────────────────────────────────────────

    def init(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        ctx.log.debug("m365-mail-import plugin initializing")

        # Build the OAuth client once from the encrypted credential store.
        # Absent in minimal installs / tests → tools degrade with a clear
        # "credential store not available" message rather than crashing.
        store = getattr(ctx, "credential_store", None)
        if store is None:
            ctx.log.info(
                "m365-mail-import: no credential store wired — the plugin "
                "loads but connect/import will report unavailable."
            )
        self._oauth = M365GraphOAuth(store)

        ctx.registry.register_tool(
            name="m365_mail_import",
            description=(
                "Import Microsoft 365 emails the user has tagged with a "
                "category (default 'AgntSpace') into the main knowledge base. "
                "Reaches the cloud mailbox via Microsoft Graph — works with "
                "New Outlook, Classic Outlook, web, or mobile (unlike the COM "
                "outlook_import tool which needs Classic Outlook). Requires a "
                "one-time connect in /plugins → Microsoft 365 Mail. Tagged "
                "emails stay in place; their content is written to the vault "
                "inbox as markdown and ingested. Queued + durable: returns a "
                "job_id immediately and posts a follow-up in chat when done. "
                "Confirm scope with `m365_mail_list_categorized` FIRST. Use "
                "when the user asks to 'import my tagged M365 emails', 'sync "
                "Outlook 365 to the KB', or 'ingest the cloud emails I flagged'."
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
            category="m365",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="m365_mail_list_categorized",
            description=(
                "List the Microsoft 365 emails tagged with a category (default "
                "'AgntSpace') via Graph, with subject / sender / received. Use "
                "this to confirm scope with the user BEFORE calling "
                "`m365_mail_import`. Read-only, no side effects. Requires a "
                "connected M365 account."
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
            category="m365",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="m365_mail_list_recent",
            description=(
                "List the most recent emails in the connected Microsoft 365 "
                "account's Inbox (subject / sender / received / id) via Graph. "
                "Use this for the pick-and-ingest flow: show the user recent "
                "emails, then call `m365_mail_ingest` with the id of the one "
                "they choose. Read-only. Requires a connected M365 account."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "default": 25,
                        "description": "Max recent emails to return (1-100).",
                    },
                },
                "required": [],
            },
            handler=self._sync_list_recent,
            async_handler=self._async_list_recent,
            contract_action="read_vault",
            category="m365",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="m365_mail_ingest",
            description=(
                "Ingest ONE specific Microsoft 365 email into the main "
                "knowledge base by its Graph message id (from "
                "`m365_mail_list_recent`). Writes the email to the vault inbox "
                "as markdown; the watcher ingests it. Idempotent — re-ingesting "
                "an email already imported is a no-op. Requires a connected "
                "M365 account."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "message_id": {
                        "type": "string",
                        "description": "The email's Graph message id (from m365_mail_list_recent).",
                    },
                },
                "required": ["message_id"],
            },
            handler=self._sync_ingest_email,
            async_handler=self._async_ingest_email,
            contract_action="write_vault",
            category="m365",
            namespace="integrations",
        )

        ctx.registry.register_tool(
            name="m365_mail_import_all",
            description=(
                "Import category-tagged Microsoft 365 emails from EVERY "
                "connected account in one run (e.g. a personal Outlook.com "
                "mailbox AND a work mailbox). Loops every account the user has "
                "connected in /plugins → Microsoft 365 Mail and ingests each "
                "one's tagged emails into the main knowledge base. Use when the "
                "user has multiple M365 accounts connected and wants to 'import "
                "tagged emails from all my accounts' or 'sync all my Outlook "
                "mailboxes'. Queued + durable; returns a job_id and posts a "
                "chat follow-up when done."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "default": DEFAULT_CATEGORY,
                        "description": "Outlook category to import. Defaults to 'AgntSpace'.",
                    },
                },
                "required": [],
            },
            handler=self._sync_import_all,
            async_handler=self._async_import_all,
            contract_action="write_vault",
            category="m365",
            namespace="integrations",
        )

        self._router = make_router(ctx, self._jobs, self)
        ctx.log.info("m365-mail-import plugin ready")

    async def async_init(self, ctx: PluginContext) -> None:
        # One lock per plugin instance — prevents two concurrent imports from
        # racing on the same state file. Created here so it binds to the
        # running event loop.
        self._lock = asyncio.Lock()

        # Durable imports through the central work queue (PRD-P9): survive
        # restarts, retry on transient Graph failure, compete fairly with
        # other background work. needs_llm=False because the import is pure
        # I/O (Graph → inbox markdown); the LLM-dependent KB ingest defers
        # separately downstream. When no work queue is wired (minimal installs
        # / tests), the tool + route fall back to a fire-and-forget asyncio
        # path.
        wq = getattr(ctx, "work_queue", None)
        if wq is not None:
            for job_type, handler in (
                ("m365_mail_import", self._wq_handler),
                ("m365_mail_import_all", self._wq_handler_all),
            ):
                try:
                    wq.register_handler(job_type, handler, needs_llm=False)
                except TypeError:
                    wq.register_handler(job_type, handler)
            ctx.log.info("m365-mail-import: durable imports via work queue enabled")

    def get_router(self) -> APIRouter | None:
        return self._router

    def shutdown(self) -> None:
        # Cancel an in-flight device-code poller, if any.
        task = self._connect_task
        if task is not None and not task.done():
            task.cancel()
        self._connect_task = None

    # ── accessors used by the router ──────────────────────────────────

    @property
    def oauth(self) -> M365GraphOAuth | None:
        return self._oauth

    def _make_client(self) -> M365GraphClient | None:
        if self._oauth is None:
            return None
        return M365GraphClient(self._oauth)

    def _make_importer(self, *, category: str, job: JobState | None) -> M365MailImporter | None:
        assert self._ctx is not None
        client = self._make_client()
        if client is None or self._oauth is None:
            return None
        return M365MailImporter(
            client=client,
            oauth=self._oauth,
            writer=self._ctx.vault_writer,
            state_path=self._state_path(),
            category=category,
            activity_logger=self._ctx.activity_logger,
            decisions=self._ctx.decisions,
            job_state=job,
        )

    # ── connect (device-code poller) ──────────────────────────────────

    def start_connect_poller(self, interval: int, slug: str | None = None) -> None:
        """Spawn a background task that polls the device-code token endpoint
        for one account (default if omitted) until the user finishes consenting
        (or the flow expires/declines). Cancels any prior poller. Bounded by the
        device-code expiry (~15min); the loop also self-exits on every terminal
        status.

        GET /status stays a pure read — this is the only place that advances
        the OAuth flow, so a status poll never has a network side effect.
        """
        task = self._connect_task
        if task is not None and not task.done():
            task.cancel()
        self._connect_task = asyncio.create_task(self._connect_loop(interval, slug))

    async def _connect_loop(self, interval: int, slug: str | None = None) -> None:
        if self._oauth is None:
            return
        wait = max(2, int(interval or 5))
        # Hard cap on iterations as a belt-and-braces backstop (the device
        # code itself expires after ~15min, which poll_device_token honors).
        for _ in range(240):
            try:
                result = await self._oauth.poll_device_token(slug)
            except Exception:  # noqa: BLE001
                if self._ctx:
                    self._ctx.log.debug("m365: connect poll failed", exc_info=True)
                await asyncio.sleep(wait)
                continue
            status = str(result.get("status") or "")
            if status in {"connected", "expired", "declined", "error", "no_pending"}:
                if self._ctx:
                    self._ctx.log.info(
                        "m365: device-code flow ended for account %s: %s",
                        slug or "default", status,
                    )
                return
            if status == "slow_down":
                wait += 5
            await asyncio.sleep(wait)

    # ── helpers ───────────────────────────────────────────────────────

    def _state_path(self) -> Path:
        assert self._ctx is not None
        return Path(self._ctx.plugin_data_dir) / "m365-state.json"

    def _unavailable(self) -> dict | None:
        if self._ctx is None:
            return {"error": "plugin not initialized"}
        if self._oauth is None or getattr(self._ctx, "credential_store", None) is None:
            return {
                "error": (
                    "Microsoft 365 credential store not available on this "
                    "server. Connect requires the encrypted credential store."
                ),
            }
        if not self._oauth.is_connected():
            return {
                "error": (
                    "Not connected to Microsoft 365. Open /plugins → Microsoft "
                    "365 Mail and complete the device-code connect first."
                ),
            }
        return None

    # ── m365_mail_import (category batch, durable) ────────────────────

    async def _async_handler(self, inp: dict) -> dict:
        guard = self._unavailable()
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
        return await self._run_fire_and_forget(category, conv_id)

    async def _enqueue_import(self, category: str, conv_id: str, wq: object) -> dict:
        """Queue a durable import + a 'queued' progress JobState the panel can
        poll immediately. ``deduplicate=False`` because the import is
        idempotent at the email level (skip-by-Message-ID)."""
        plugin_job_id = new_job_id()
        created = await self._jobs.create(
            category=category,
            job_id=plugin_job_id,
            origin_conversation_id=conv_id,
        )
        wq_job_id = await wq.enqueue(  # type: ignore[attr-defined]
            "m365_mail_import",
            {
                "category": category,
                "origin_conversation_id": conv_id,
                "plugin_job_id": plugin_job_id,
            },
            max_attempts=5,
            deduplicate=False,
        )
        # Bridge so /progress can refresh this web-process JobState from the
        # shared work-queue row (the worker drains it in a separate process).
        created.wq_job_id = wq_job_id
        return {
            "job_id": plugin_job_id,
            "wq_job_id": wq_job_id,
            "state": "queued",
            "category": category,
            "queued": True,
            "progress_url": f"/api/plugins/m365-mail-import/progress/{plugin_job_id}",
            "status_url": f"/api/work-queue/{wq_job_id}",
            "message": (
                "Queued. This import survives restarts + retries on transient "
                "failure. I'll post a follow-up here when it's done — watch the "
                "top-right toasts or /plugins → Microsoft 365 Mail."
            ),
        }

    async def _run_fire_and_forget(self, category: str, conv_id: str) -> dict:
        """Legacy bare-asyncio path used when no work queue is wired."""
        job = await self._jobs.create(category=category, origin_conversation_id=conv_id)
        importer = self._make_importer(category=category, job=job)
        if importer is None:
            return {"error": "Microsoft 365 client unavailable"}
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
            "progress_url": f"/api/plugins/m365-mail-import/progress/{job.job_id}",
            "message": (
                "Started. I'll post a follow-up in this chat when it's done — "
                "watch progress in the top-right toasts or on /plugins."
            ),
        }

    async def _wq_handler(self, payload: dict) -> dict:
        """Work-queue handler for durable M365 imports.

        Recreates a progress JobState (the in-memory one is gone after a
        restart, but the WorkQueue row persists), runs the importer, then
        decides retry-vs-done:

          - A connect/run-stage error means the import couldn't run at all
            (token/Graph issue) → RAISE so the WorkQueue retries with backoff
            (and dead-letters after max_attempts). The importer already fired a
            high-importance ``m365_mail_import_failed`` activity event.
          - Success (even with per-email errors, or a best-effort state_save
            failure where the emails ARE already in the inbox) → post the chat
            follow-up once + return the summary dict.

        Restart-survivable + idempotent (skip-by-Message-ID), so no email is
        re-imported.
        """
        if self._ctx is None:
            raise RuntimeError("m365-mail-import plugin not initialized")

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

        importer = self._make_importer(category=category, job=job)
        if importer is None:
            # No client → treat as a connect-stage failure so the queue retries
            # (the user may connect before the next attempt).
            raise RuntimeError("m365 import not runnable: client unavailable")

        lock = self._lock
        if lock is None:
            summary = await importer.run()
        else:
            async with lock:
                summary = await importer.run()

        fatal = next(
            (
                str(e.get("error") or "import not runnable")
                for e in summary.errors
                if isinstance(e, dict) and e.get("stage") in {"connect", "run"}
            ),
            None,
        )
        if fatal is not None:
            raise RuntimeError(f"m365 import not runnable: {fatal}")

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
                    "m365-mail-import: completion follow-up failed for conv %s",
                    job.origin_conversation_id,
                )

    # ── m365_mail_import_all (every connected account, durable) ───────

    def _unavailable_multi(self) -> dict | None:
        """Guard for multi-account import: store present + ≥1 account connected."""
        if self._ctx is None:
            return {"error": "plugin not initialized"}
        if self._oauth is None or getattr(self._ctx, "credential_store", None) is None:
            return {"error": "Microsoft 365 credential store not available on this server."}
        if not self._oauth.any_connected():
            return {
                "error": (
                    "No connected Microsoft 365 accounts. Open /plugins → "
                    "Microsoft 365 Mail and connect at least one account first."
                ),
            }
        return None

    async def _do_import_all(self, category: str) -> dict:
        """Run the multi-account import once (no JobState). Returns the
        aggregate ``{category, accounts, totals, ...}`` dict."""
        assert self._ctx is not None and self._oauth is not None
        return await import_all_accounts(
            self._oauth,
            writer=self._ctx.vault_writer,
            state_dir=Path(self._ctx.plugin_data_dir),
            category=category,
            activity_logger=self._ctx.activity_logger,
            decisions=self._ctx.decisions,
        )

    async def _async_import_all(self, inp: dict) -> dict:
        guard = self._unavailable_multi()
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
            return await self._enqueue_import_all(category, conv_id, wq)
        return await self._run_all_fire_and_forget(category, conv_id)

    async def _enqueue_import_all(self, category: str, conv_id: str, wq: object) -> dict:
        plugin_job_id = new_job_id()
        created = await self._jobs.create(
            category=category, job_id=plugin_job_id, origin_conversation_id=conv_id,
        )
        wq_job_id = await wq.enqueue(  # type: ignore[attr-defined]
            "m365_mail_import_all",
            {
                "category": category,
                "origin_conversation_id": conv_id,
                "plugin_job_id": plugin_job_id,
            },
            max_attempts=5,
            deduplicate=False,
        )
        # Bridge so /progress refreshes this web-process JobState from the
        # shared work-queue row (the worker drains it in a separate process).
        created.wq_job_id = wq_job_id
        accounts = self._oauth.connected_account_slugs() if self._oauth else []
        return {
            "job_id": plugin_job_id,
            "wq_job_id": wq_job_id,
            "state": "queued",
            "category": category,
            "accounts": accounts,
            "queued": True,
            "progress_url": f"/api/plugins/m365-mail-import/progress/{plugin_job_id}",
            "status_url": f"/api/work-queue/{wq_job_id}",
            "message": (
                f"Queued a multi-account import across {len(accounts)} connected "
                "account(s). Survives restarts + retries; I'll post a follow-up "
                "here when it's done."
            ),
        }

    async def _run_all_fire_and_forget(self, category: str, conv_id: str) -> dict:
        job = await self._jobs.create(category=category, origin_conversation_id=conv_id)
        accounts = self._oauth.connected_account_slugs() if self._oauth else []

        async def _run_and_followup() -> None:
            await self._drive_import_all(job, category)
            await self._post_completion_followup_multi(job)

        asyncio.create_task(_run_and_followup())
        return {
            "job_id": job.job_id,
            "state": "running",
            "category": category,
            "accounts": accounts,
            "progress_url": f"/api/plugins/m365-mail-import/progress/{job.job_id}",
            "message": (
                f"Started a multi-account import across {len(accounts)} connected "
                "account(s). I'll post a follow-up here when it's done."
            ),
        }

    async def _drive_import_all(self, job: JobState, category: str) -> dict:
        """Run the multi-account import + drive the coarse JobState. Returns the
        aggregate dict. Never raises — a crash marks the job failed."""
        job.mark_running()
        lock = self._lock
        try:
            if lock is None:
                agg = await self._do_import_all(category)
            else:
                async with lock:
                    agg = await self._do_import_all(category)
        except Exception as exc:  # pragma: no cover — safety net
            job.mark_failed(f"multi-import crashed: {exc}")
            return {"error": str(exc), "totals": {"imported": 0, "skipped": 0, "errors": 1}}
        totals = agg.get("totals") or {}
        job.emails_imported = int(totals.get("imported", 0) or 0)
        job.emails_skipped = int(totals.get("skipped", 0) or 0)
        job.mark_completed(agg)
        return agg

    async def _wq_handler_all(self, payload: dict) -> dict:
        """Durable work-queue handler for the multi-account import. Mirrors the
        single-account handler: recreate the JobState, run, RAISE only when NO
        account could run at all (so the queue retries), else return the
        aggregate + post the follow-up."""
        if self._ctx is None:
            raise RuntimeError("m365-mail-import plugin not initialized")
        category = str(payload.get("category") or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
        conv_id = str(payload.get("origin_conversation_id") or "")
        plugin_job_id = str(payload.get("plugin_job_id") or "")

        job = await self._jobs.get(plugin_job_id) if plugin_job_id else None
        if job is None:
            job = await self._jobs.create(
                category=category, job_id=plugin_job_id or None, origin_conversation_id=conv_id,
            )
        elif conv_id:
            job.origin_conversation_id = conv_id

        agg = await self._drive_import_all(job, category)
        # Retry only when the whole run produced zero successful accounts AND
        # there was at least one account to try (a connect/token-wide failure).
        accounts = agg.get("accounts") or []
        if accounts and not any("summary" in a for a in accounts):
            raise RuntimeError(
                "m365 multi-import: no account could be imported — "
                + "; ".join(str(a.get("error")) for a in accounts if a.get("error"))
            )
        await self._post_completion_followup_multi(job)
        return agg

    async def _post_completion_followup_multi(self, job: JobState) -> None:
        if not job.origin_conversation_id:
            return
        if self._ctx is None or self._ctx.conversation_memory is None:
            return
        try:
            text = _format_multi_completion_message(job)
            await self._ctx.conversation_memory.add_message(
                job.origin_conversation_id, "assistant", text,
            )
        except Exception:
            if self._ctx:
                self._ctx.log.exception("m365-mail-import: multi follow-up failed")

    # ── m365_mail_list_categorized (read-only probe) ──────────────────

    async def _async_list_categorized(self, inp: dict) -> dict:
        guard = self._unavailable()
        if guard:
            return guard
        category = str(inp.get("category") or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
        client = self._make_client()
        if client is None:
            return {"error": "Microsoft 365 client unavailable"}
        try:
            refs = await client.list_categorized(category)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}
        emails = [
            {
                "subject": r.subject,
                "sender": r.sender_name,
                "sender_email": r.sender_email,
                "received": r.received,
                "id": r.id,
            }
            for r in refs
        ]
        return {"category": category, "total": len(emails), "emails": emails}

    # ── m365_mail_list_recent (read-only) ─────────────────────────────

    async def _async_list_recent(self, inp: dict) -> dict:
        guard = self._unavailable()
        if guard:
            return guard
        try:
            limit = int(inp.get("limit") or 25)
        except (TypeError, ValueError):
            limit = 25
        client = self._make_client()
        if client is None:
            return {"error": "Microsoft 365 client unavailable"}
        try:
            refs = await client.list_recent(limit=limit)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}
        emails = [
            {
                "subject": r.subject,
                "sender": r.sender_name,
                "sender_email": r.sender_email,
                "received": r.received,
                "id": r.id,
            }
            for r in refs
        ]
        return {"total": len(emails), "emails": emails}

    # ── m365_mail_ingest (single pick) ────────────────────────────────

    async def _async_ingest_email(self, inp: dict) -> dict:
        guard = self._unavailable()
        if guard:
            return guard
        message_id = str(inp.get("message_id") or "").strip()
        if not message_id:
            return {"error": "message_id is required"}
        importer = self._make_importer(category=DEFAULT_CATEGORY, job=None)
        if importer is None:
            return {"error": "Microsoft 365 client unavailable"}
        try:
            return await importer.ingest_one(message_id)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}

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

    def _sync_import_all(self, inp: dict) -> dict:
        return self._run_sync_in_temp_loop(self._async_import_all, inp)


plugin = M365MailImportPlugin()
