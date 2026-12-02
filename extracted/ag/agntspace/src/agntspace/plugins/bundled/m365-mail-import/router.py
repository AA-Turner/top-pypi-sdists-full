"""Plugin HTTP router for Microsoft 365 (Graph) mail import.

Mounted by ``PluginManager`` at ``/api/plugins/m365-mail-import/``.

Routes:
    GET    /status               — auth state (+ device code while pending) +
                                   tracked count + active/last jobs. PURE READ.
    POST   /configure            — store a BYO Azure app (client_id + tenant_id).
    POST   /connect              — begin the device-code flow + start a
                                   background poller; returns the user_code +
                                   verification_uri for the user to enter.
    POST   /disconnect           — forget tokens (BYO client config kept).
    POST   /run                  — kick off a category import (durable via the
                                   work queue when wired). Returns {job_id}.
    GET    /progress/{job_id}    — live counters + ETA for a running import.
    GET    /jobs                 — newest-first list of recent imports.
    DELETE /jobs/{job_id}        — cooperative cancel.

The device-code flow is advanced ONLY by the background poller (started by
POST /connect) — ``GET /status`` never has a network side effect, so the
panel can poll it freely.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import TYPE_CHECKING

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agntspace.integrations.m365_graph_oauth import (
    DEFAULT_SCOPES,
    M365GraphOAuthError,
)
from agntspace.integrations.m365_mail_importer import DEFAULT_CATEGORY, M365MailImporter

from .jobs import JobRegistry, JobState, new_job_id

if TYPE_CHECKING:
    from agntspace.plugins.base import PluginContext

    from .plugin import M365MailImportPlugin


def _state_path(ctx: PluginContext) -> Path:
    """Incremental-state file lives in the plugin data dir (stable), NOT the
    transient inbox the markdown gets dropped into + ingested out of."""
    return Path(ctx.plugin_data_dir) / "m365-state.json"


class ConfigureRequest(BaseModel):
    client_id: str = Field(..., description="Azure app (client) ID for a device-code public client.")
    tenant_id: str = Field("common", description="Directory (tenant) ID, or 'common'.")


class RunRequest(BaseModel):
    category: str = Field(
        DEFAULT_CATEGORY,
        description="Outlook category emails are tagged with to mark them for import.",
    )


class ConnectRequest(BaseModel):
    slug: str = Field(
        "",
        description=(
            "Account slug to connect (e.g. 'work', 'personal'). Empty = the "
            "default account. Lowercase letters/digits/dashes."
        ),
    )
    label: str = Field("", description="Friendly label for the account (defaults to the slug).")


class AccountRequest(BaseModel):
    slug: str = Field("", description="Account slug. Empty = the default account.")


def make_router(
    ctx: PluginContext,
    registry: JobRegistry,
    plugin: M365MailImportPlugin,
) -> APIRouter:
    router = APIRouter()

    async def _refresh_from_wq(job: JobState | None) -> None:
        """Refresh an in-flight JobState from the SHARED work-queue row.

        Under multiplexed deployment the import runs in the worker process,
        which marks its OWN JobRegistry copy completed; this web process's
        copy (the one the panel polls) never updates. The work queue is
        SQLite-backed + shared, so we read the worker's real outcome here.
        Fail-soft — a read route must never raise because the bridge failed.
        """
        if job is None or job.wq_job_id is None:
            return
        if job.state not in {"pending", "running"}:
            return
        wq = getattr(ctx, "work_queue", None)
        if wq is None or not hasattr(wq, "get_job"):
            return
        try:
            row = await wq.get_job(int(job.wq_job_id))
        except Exception:  # noqa: BLE001 — defensive; bridge is best-effort
            return
        if not row:
            return
        try:
            job.hydrate_from_wq(
                status=str(row.get("status") or ""),
                result=row.get("result"),
                error=str(row.get("error") or ""),
            )
        except Exception:  # noqa: BLE001
            pass

    @router.get("/status")
    async def status() -> dict:
        """Current auth + import state. Pure read — never advances OAuth."""
        oauth = plugin.oauth
        auth = oauth.auth_status() if oauth is not None else {"state": "not_configured"}

        state_path = _state_path(ctx)
        state_exists = state_path.exists()
        email_count = 0
        if state_exists:
            try:
                data = json.loads(state_path.read_text(encoding="utf-8"))
                email_count = len(data.get("emails", {}) or {})
            except Exception:  # noqa: BLE001
                pass

        recent = await registry.list_recent(limit=20)
        # Refresh in-flight jobs from the shared work queue before computing
        # active/last_finished — otherwise (multiplexed deployment) the panel's
        # status would never reflect a worker-completed import.
        for j in recent:
            await _refresh_from_wq(j)
        last_finished: JobState | None = next(
            (j for j in recent if j.state in {"completed", "failed", "cancelled"}),
            None,
        )
        active = [j for j in recent if j.state == "running"]

        # Flatten the nested auth dict into top-level fields the declarative
        # status panel can display directly (it shows one field per row).
        return {
            "auth_state": auth.get("state", "not_configured"),
            "client_source": auth.get("client_source"),
            "tenant": auth.get("tenant", ""),
            "user_code": auth.get("user_code", ""),
            "verification_uri": auth.get("verification_uri", ""),
            "shared_available": auth.get(
                "shared_available",
                bool(oauth.is_shared_app_available()) if oauth else False,
            ),
            "scopes": list(DEFAULT_SCOPES),
            "default_category": DEFAULT_CATEGORY,
            "state_exists": state_exists,
            "state_path": str(state_path),
            "email_count": email_count,
            "active_jobs": [j.to_public_dict() for j in active],
            "last_run": last_finished.to_public_dict() if last_finished else None,
            # Multi-account roll-up: every connected/pending account so the panel
            # can list them + offer "connect another" / "run all".
            "accounts": oauth.list_accounts() if oauth is not None else [],
            "connected_count": (
                len(oauth.connected_account_slugs()) if oauth is not None else 0
            ),
        }

    @router.get("/accounts")
    async def accounts() -> dict:
        """List every Microsoft 365 account (default + named) with its
        connection state. Drives the multi-account panel."""
        oauth = plugin.oauth
        if oauth is None:
            return {"accounts": [], "connected_count": 0}
        return {
            "accounts": oauth.list_accounts(),
            "connected_count": len(oauth.connected_account_slugs()),
        }

    @router.post("/configure")
    async def configure(req: ConfigureRequest) -> dict:
        """Store a BYO Azure app registration so the device-code flow can run.
        There is NO client_secret for a device-code public client."""
        oauth = plugin.oauth
        if oauth is None:
            raise HTTPException(status_code=503, detail="Credential store not available.")
        try:
            oauth.configure_client(req.client_id, req.tenant_id)
        except M365GraphOAuthError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"configured": True, "tenant": (req.tenant_id or "common")}

    @router.post("/connect")
    async def connect(req: ConnectRequest | None = None) -> dict:
        """Begin the device-code flow for one account. Empty body / no slug =
        the default account; a slug connects (and registers) a named account so
        multiple Microsoft 365 mailboxes can be linked. Returns the user_code +
        verification_uri and starts a background poller that completes the
        connection once the user enters the code. Poll ``GET /status`` (or
        ``GET /accounts``) for that account's ``connected`` state."""
        oauth = plugin.oauth
        if oauth is None:
            raise HTTPException(status_code=503, detail="Credential store not available.")
        slug = ((req.slug if req else "") or "").strip().lower()
        label = (req.label if req else "") or ""
        try:
            if slug:
                oauth.register_account(slug, label=label)
            flow = await oauth.start_device_flow(slug or None)
        except M365GraphOAuthError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        plugin.start_connect_poller(int(flow.get("interval") or 5), slug or None)
        return {
            "started": True,
            "slug": flow.get("slug", "default"),
            "user_code": flow.get("user_code", ""),
            "verification_uri": flow.get("verification_uri", ""),
            "expires_in": flow.get("expires_in", 0),
            "message": flow.get("message", ""),
        }

    @router.post("/disconnect")
    async def disconnect(req: AccountRequest | None = None) -> dict:
        """Disconnect one account. Empty slug = the default account. A named
        slug is also removed from the accounts registry."""
        oauth = plugin.oauth
        if oauth is None:
            raise HTTPException(status_code=503, detail="Credential store not available.")
        slug = ((req.slug if req else "") or "").strip().lower()
        if slug:
            oauth.remove_account(slug)
        else:
            oauth.disconnect()
        return {"disconnected": True, "slug": slug or "default"}

    @router.post("/run")
    async def run(req: RunRequest) -> dict:
        """Kick off a category import. Durable via the work queue when wired;
        returns a job_id to poll ``GET /progress/{job_id}``."""
        oauth = plugin.oauth
        if oauth is None:
            raise HTTPException(status_code=503, detail="Credential store not available.")
        if not oauth.is_connected():
            raise HTTPException(
                status_code=400,
                detail=(
                    "Not connected to Microsoft 365. Complete the device-code "
                    "connect first (POST /connect, or use the panel)."
                ),
            )

        category = (req.category or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY

        wq = getattr(ctx, "work_queue", None)
        if wq is not None:
            plugin_job_id = new_job_id()
            created = await registry.create(category=category, job_id=plugin_job_id)
            wq_job_id = await wq.enqueue(
                "m365_mail_import",
                {
                    "category": category,
                    "origin_conversation_id": "",
                    "plugin_job_id": plugin_job_id,
                },
                max_attempts=5,
                deduplicate=False,
            )
            # Bridge: the worker process drains this job in ITS registry; the
            # panel polls /progress on THIS (web) process. Storing wq_job_id
            # lets the read routes refresh this copy from the shared queue row.
            created.wq_job_id = wq_job_id
            return {
                "job_id": plugin_job_id,
                "wq_job_id": wq_job_id,
                "state": "queued",
                "category": category,
                "queued": True,
                "progress_url": f"/api/plugins/m365-mail-import/progress/{plugin_job_id}",
                "status_url": f"/api/work-queue/{wq_job_id}",
            }

        # Fallback (no work queue wired — minimal installs / tests).
        job = await registry.create(category=category)
        importer: M365MailImporter | None = plugin._make_importer(category=category, job=job)
        if importer is None:
            raise HTTPException(status_code=503, detail="Microsoft 365 client unavailable.")

        async def _run_in_background() -> None:
            try:
                await importer.run()
            except Exception as exc:  # noqa: BLE001
                job.mark_failed(f"task crashed: {exc}")

        asyncio.create_task(_run_in_background())

        return {
            "job_id": job.job_id,
            "state": job.state,
            "category": job.category,
            "progress_url": f"/api/plugins/m365-mail-import/progress/{job.job_id}",
        }

    @router.post("/run-all")
    async def run_all(req: RunRequest) -> dict:
        """Import the tagged category from EVERY connected account in one run.
        Durable via the work queue when wired. Returns a job_id to poll."""
        oauth = plugin.oauth
        if oauth is None:
            raise HTTPException(status_code=503, detail="Credential store not available.")
        if not oauth.any_connected():
            raise HTTPException(
                status_code=400,
                detail=(
                    "No connected Microsoft 365 accounts. Connect at least one "
                    "account first (POST /connect, or use the panel)."
                ),
            )
        category = (req.category or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
        # Delegate to the plugin (handles work-queue-vs-fire-and-forget + the
        # JobState + chat follow-up). Panel-triggered → no originating chat.
        return await plugin._async_import_all({"category": category})

    @router.get("/progress/{job_id}")
    async def progress(job_id: str) -> dict:
        job = await registry.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Unknown job_id: {job_id}")
        await _refresh_from_wq(job)
        return job.to_public_dict()

    @router.get("/jobs")
    async def list_jobs(limit: int = 20) -> dict:
        limit = max(1, min(100, limit))
        jobs = await registry.list_recent(limit=limit)
        for j in jobs:
            await _refresh_from_wq(j)
        return {"jobs": [j.to_public_dict() for j in jobs]}

    @router.delete("/jobs/{job_id}")
    async def cancel_job(job_id: str) -> dict:
        ok = await registry.request_cancel(job_id)
        if not ok:
            raise HTTPException(
                status_code=404,
                detail=f"Unknown or already-finished job: {job_id}",
            )
        return {"job_id": job_id, "cancel_requested": True}

    return router
