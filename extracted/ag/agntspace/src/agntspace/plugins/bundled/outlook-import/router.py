"""Plugin HTTP router.

Mounted by ``PluginManager`` at ``/api/plugins/outlook-import/``.

Routes:
    POST   /run                  — kick off a category import asynchronously.
                                   Returns {job_id, state}; poll /progress.
    GET    /progress/{job_id}    — live counters + ETA for a running job.
    GET    /jobs                 — newest-first list of recent jobs.
    DELETE /jobs/{job_id}        — cooperative cancel.
    GET    /status               — static plugin state + last_run summary.

Both POST /run and the agent-invoked ``outlook_import`` tool register their
run in the same ``JobRegistry``, so ``/progress`` works regardless of which
path started the import.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .com_client import _read_classic_profiles, evaluate_classic_profiles
from .importer import DEFAULT_CATEGORY, OutlookImporter
from .jobs import JobRegistry, JobState, new_job_id

if TYPE_CHECKING:
    from agntspace.plugins.base import PluginContext


def _state_path(ctx: PluginContext) -> Path:
    """Incremental-state file lives in the plugin data dir (stable), NOT the
    transient inbox the markdown gets dropped into + ingested out of."""
    return Path(ctx.plugin_data_dir) / "outlook-state.json"


class RunRequest(BaseModel):
    category: str = Field(
        DEFAULT_CATEGORY,
        description="Outlook category emails are tagged with to mark them for import.",
    )


def make_router(ctx: PluginContext, registry: JobRegistry) -> APIRouter:
    router = APIRouter()

    @router.get("/status")
    async def status() -> dict:
        """Current plugin state. Includes last-run summary for the /plugins UI card."""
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
        last_finished: JobState | None = next(
            (j for j in recent if j.state in {"completed", "failed", "cancelled"}),
            None,
        )
        active = [j for j in recent if j.state == "running"]

        # Read-only registry pre-flight (no COM, no dialog) so the panel can
        # warn up-front when the user's mail is in "New Outlook"/web — i.e. no
        # Classic Outlook MAPI profile, which this COM plugin can't reach.
        classic_ok, classic_detail = evaluate_classic_profiles(_read_classic_profiles())

        return {
            "platform": sys.platform,
            "platform_supported": sys.platform == "win32",
            "classic_profile_configured": classic_ok,
            "classic_profile_detail": classic_detail,
            "default_category": DEFAULT_CATEGORY,
            "state_exists": state_exists,
            "state_path": str(state_path),
            "email_count": email_count,
            "active_jobs": [j.to_public_dict() for j in active],
            "last_run": last_finished.to_public_dict() if last_finished else None,
        }

    @router.post("/run")
    async def run(req: RunRequest) -> dict:
        """Kick off a category import asynchronously. Returns immediately with
        a job_id. Poll ``GET /progress/{job_id}`` for live counters."""
        if sys.platform != "win32":
            raise HTTPException(
                status_code=400,
                detail=(
                    "Outlook COM is Windows-only. This server is running on "
                    f"{sys.platform}. Use a Windows machine with the Outlook "
                    "desktop app installed and signed in."
                ),
            )

        category = (req.category or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY

        # Durable path: route through the central work queue when wired so the
        # import survives restarts + retries on transient failure. The handler
        # is registered by the plugin in async_init (job_type "outlook_import",
        # needs_llm=False). REST-triggered imports carry no chat conversation,
        # so origin_conversation_id is "" and the follow-up becomes a no-op.
        wq = getattr(ctx, "work_queue", None)
        if wq is not None:
            plugin_job_id = new_job_id()
            await registry.create(category=category, job_id=plugin_job_id)
            wq_job_id = await wq.enqueue(
                "outlook_import",
                {
                    "category": category,
                    "origin_conversation_id": "",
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
            }

        # Fallback (no work queue wired — minimal installs / tests).
        job = await registry.create(category=category)
        importer = OutlookImporter(
            writer=ctx.vault_writer,
            state_path=_state_path(ctx),
            category=category,
            activity_logger=ctx.activity_logger,
            decisions=ctx.decisions,
            job_state=job,
        )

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
            "progress_url": f"/api/plugins/outlook-import/progress/{job.job_id}",
        }

    @router.get("/progress/{job_id}")
    async def progress(job_id: str) -> dict:
        job = await registry.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Unknown job_id: {job_id}")
        return job.to_public_dict()

    @router.get("/jobs")
    async def list_jobs(limit: int = 20) -> dict:
        limit = max(1, min(100, limit))
        jobs = await registry.list_recent(limit=limit)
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
