"""Pipeline API — read-only view of file ingestion status.

Three endpoints, all GET, all read-only:

  GET /pipeline/summary  → counts + small samples for the dashboard card
  GET /pipeline/board    → full Kanban payload for the /pipeline page
  GET /pipeline/recent   → newest activity events (for timelines / debugging)

No new contract action required: GETs are exempt from the activity middleware
classification gate, and these endpoints don't mutate state. The user can act
on what they see via existing routes (/watcher/scan, /watcher/quarantine/restore,
/work-queue/retry).
"""

from __future__ import annotations

import asyncio
import logging
import time as _time_pipeline
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.api.app_cache import app_cache_key
from agntspace.automation.pipeline_status import (
    attach_article_links,
    build_full_board,
    build_summary,
    list_recent_events_unified,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


# ── Phase 3 — dispatch state machine routes ──────────────────────────


@router.get("/dispatch-states")
async def list_dispatch_states(request: Request) -> dict:
    """Read-only — return every (slug, scope) row in a non-active state.

    Used by Phase 4's pipeline-health computation + the UI dormant chip
    list. ``items`` is the canonical list shape per Rule 20.
    """
    svc = getattr(request.app.state, "dispatch_state", None)
    if svc is None:
        return {"items": [], "total": 0, "has_more": False, "available": False}
    rows = await svc.list_non_active_states()
    items = [
        {
            "slug": r.slug,
            "scope": r.scope,
            "state": r.state,
            "consecutive_zero_effects": r.consecutive_zero_effects,
            "consecutive_escalation_failures": r.consecutive_escalation_failures,
            "last_state_change_iso": r.last_state_change_iso,
            "last_attempt_iso": r.last_attempt_iso,
            "last_error_preview": r.last_error_preview,
        }
        for r in rows
    ]
    return {
        "items": items,
        "total": len(items),
        "has_more": False,  # bounded by domain — per (slug, scope) pair
        "available": True,
    }


@router.get("/dispatch-state/{slug}")
async def get_dispatch_state(request: Request, slug: str, scope: str = "watcher_ingest") -> dict:
    """Read one (slug, scope) state row. Returns the active default for
    unknown pairs (every KB starts active)."""
    svc = getattr(request.app.state, "dispatch_state", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Dispatch state service not initialized")
    row = await svc.get_state(slug, scope)
    return {
        "slug": row.slug,
        "scope": row.scope,
        "state": row.state,
        "consecutive_zero_effects": row.consecutive_zero_effects,
        "consecutive_escalation_failures": row.consecutive_escalation_failures,
        "last_state_change_iso": row.last_state_change_iso,
        "last_attempt_iso": row.last_attempt_iso,
        "last_error_preview": row.last_error_preview,
    }


@router.post("/dispatch-state/{slug}/reset")
async def reset_dispatch_state(
    request: Request, slug: str, scope: str = "watcher_ingest",
) -> dict:
    """User-initiated reset: flip back to active, clear all counters.

    The user clicks "Approve retry" on the UI's dormant chip → this route
    fires → state flips to active → next watcher cycle's enqueue runs
    through the normal dispatch path again.

    Idempotent. Returns ``{"reset": false}`` if the row was already active.
    """
    svc = getattr(request.app.state, "dispatch_state", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Dispatch state service not initialized")
    did_reset = await svc.reset(slug, scope)
    if did_reset:
        _invalidate_pipeline_summary_cache(request)
    return {"reset": did_reset, "slug": slug, "scope": scope}


# Phase 6 (2026-04-30) — Rule 21 dispatch-failure proposal lifecycle.
# Rule 21 commitment: every state machine that gives up MUST surface as
# a user-actionable signal in the unified ``/proposals`` inbox. Reject
# (dismiss) sets a cooldown; the dormant row stays dormant but stops
# surfacing as a proposal until the cooldown elapses. Approve goes
# through the existing /reset route above (idempotent reuse — no new
# code needed for the approve path).


class _CooldownBody(BaseModel):
    """POST body for ``/api/pipeline/dispatch-state/{slug}/cooldown``."""

    days: int = 7
    scope: str = "watcher_ingest"


@router.post("/dispatch-state/{slug}/cooldown")
async def set_dispatch_state_cooldown(
    request: Request, slug: str, body: _CooldownBody | None = None,
) -> dict:
    """User dismisses a dispatch-failure proposal — set a cooldown so the
    dormant row stops surfacing in /proposals for ``days`` days. The KB
    stays dormant; the user has decided the failure is known + acceptable
    for now.

    Returns 404 if the row doesn't exist OR is already in active state
    (no proposal would surface anyway). 422 on invalid days.
    """
    svc = getattr(request.app.state, "dispatch_state", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Dispatch state service not initialized")

    body_obj = body or _CooldownBody()
    if body_obj.days <= 0:
        raise HTTPException(status_code=422, detail="days must be > 0")

    try:
        ok = await svc.set_cooldown(slug, scope=body_obj.scope, days=body_obj.days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not ok:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Dispatch state for '{slug}' is active or doesn't exist — "
                f"no proposal surfaces, no cooldown to set"
            ),
        )
    _invalidate_pipeline_summary_cache(request)
    return {"cooldown_set": True, "slug": slug, "scope": body_obj.scope, "days": body_obj.days}


def _vault_paths(request: Request):
    vault = getattr(request.app.state, "vault", None)
    if vault is None or getattr(vault, "paths", None) is None:
        return None
    return vault.paths


def _resolve_inside(base: Path, filename: str) -> Path:
    """Resolve `base / filename` and refuse paths that escape `base`.

    Defends against `filename = "../../etc/passwd"` style traversal. Mirror
    this guard in every endpoint that accepts a user-supplied filename.
    """
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    candidate = (base / filename).resolve()
    base_resolved = base.resolve()
    try:
        candidate.relative_to(base_resolved)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Path escape rejected") from exc
    return candidate


def _emit_pipeline_event(
    request: Request,
    *,
    action: str,
    summary: str,
    details: dict,
    importance: str = "medium",
) -> None:
    """Emit a pipeline_* activity event so the agent sees user file management.

    Rule #13: every manual user action surfaces as a structured event. Pipeline
    routes are user-initiated UI actions, so they get classified by the
    activity middleware too — but the middleware's generic event lacks the
    file/kb context, so we emit a richer one inline. Best-effort: a missing
    or broken activity logger never breaks the request.
    """
    try:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is None:
            return
        activity.log(
            category="user",
            action=action,
            summary=summary,
            details=details,
            importance=importance,
        )
    except Exception:
        log.debug("activity emit failed for pipeline.%s", action, exc_info=True)


# ── Dashboard-poll perf cache (shipped 2026-05-11 night-3) ────────────
# /api/pipeline/summary is polled every 8s by the dashboard PipelineCard.
# Each call walks watcher state + work_queue rows + decision_log for
# today's bucket counts + inbox folder scans for samples. On a busy
# vault with continuous ingest pressure this was producing 14-43s blocks
# in the live trace. Pattern mirrors goals/progress-summary 8s cache.
# Single-flight lock coalesces burst polls.
_PIPELINE_SUMMARY_CACHE: dict[int, dict] = {}
_PIPELINE_SUMMARY_TTL = 8.0
_PIPELINE_SUMMARY_LOCK = asyncio.Lock()


def _invalidate_pipeline_summary_cache(request: Request) -> None:
    """Drop the per-app summary cache so the next GET reflects a mutation.

    Called from every endpoint in this router that changes a value the
    summary surface reads (dispatch state reset, cooldown set, etc.).
    Without this, a mutation lands instantly but the dashboard keeps
    showing stale state until the 8-second TTL expires — and a workflow
    test that does mutate-then-read-immediately FAILS.
    """
    cache_key = app_cache_key(request.app)
    _PIPELINE_SUMMARY_CACHE.pop(cache_key, None)


@router.get("/summary")
async def pipeline_summary(request: Request) -> dict:
    """Top-level counts + small samples for the dashboard PipelineCard.

    Perf: cached for 8s. Single-flight lock coalesces burst polls so a
    cluster of dashboard tabs produces ONE summary build per cycle.
    The unavailable-vault path is NOT cached — it's a 1µs early return
    and caching would mask vault attachments.
    """
    paths = _vault_paths(request)
    if paths is None:
        return {
            "available": False,
            "reason": "vault_not_configured",
            "queued_count": 0,
            "inflight_count": 0,
            "done_today_count": 0,
            "skipped_today_count": 0,
            "crashed_today_count": 0,
            "failed_count": 0,
            "queued_sample": [],
            "inflight_sample": [],
            "done_sample": [],
            "skipped_sample": [],
            "crashed_sample": [],
            "failed_sample": [],
            "watcher": {"running": False, "paused": False},
        }

    cache_key = app_cache_key(request.app)
    now = _time_pipeline.monotonic()
    cached = _PIPELINE_SUMMARY_CACHE.get(cache_key)
    if cached and (now - cached["ts"]) < _PIPELINE_SUMMARY_TTL and cached.get("data") is not None:
        return cached["data"]

    async with _PIPELINE_SUMMARY_LOCK:
        cached = _PIPELINE_SUMMARY_CACHE.get(cache_key)
        if cached and (_time_pipeline.monotonic() - cached["ts"]) < _PIPELINE_SUMMARY_TTL and cached.get("data") is not None:
            return cached["data"]
        activity = getattr(request.app.state, "activity_logger", None)
        work_queue = getattr(request.app.state, "work_queue", None)
        watcher = getattr(request.app.state, "raw_watcher", None)
        kb_service = getattr(request.app.state, "kb_service", None)
        decisions = getattr(request.app.state, "decisions", None)
        dispatch_state = getattr(request.app.state, "dispatch_state", None)

        summary = await build_summary(
            paths=paths,
            activity=activity,
            work_queue=work_queue,
            watcher=watcher,
            kb_service=kb_service,
            decisions=decisions,
            dispatch_state_service=dispatch_state,
            catalog=getattr(request.app.state, "remediation_catalog", None),
        )
        summary["available"] = True
        _PIPELINE_SUMMARY_CACHE[cache_key] = {"ts": _time_pipeline.monotonic(), "data": summary}
        return summary


@router.get("/board")
async def pipeline_board(request: Request, limit: int = 100) -> dict:
    """Full Kanban payload — every queued file, every inflight job, today's log."""
    paths = _vault_paths(request)
    if paths is None:
        return {
            "available": False,
            "reason": "vault_not_configured",
            "queued": [],
            "inflight": [],
            "done": [],
            "skipped": [],
            "crashed": [],
            "failed": [],
            "counts": {
                "queued": 0,
                "inflight": 0,
                "done": 0,
                "skipped": 0,
                "crashed": 0,
                "failed": 0,
            },
            "truncated": {"queued": False, "inflight": False, "failed": False},
            "limit_per_bucket": 0,
        }

    activity = getattr(request.app.state, "activity_logger", None)
    work_queue = getattr(request.app.state, "work_queue", None)
    kb_service = getattr(request.app.state, "kb_service", None)
    decisions = getattr(request.app.state, "decisions", None)

    # Cap at a sane upper bound — UI never asks for more than a few hundred.
    bounded = max(1, min(limit, 500))
    board = await build_full_board(
        paths=paths,
        activity=activity,
        work_queue=work_queue,
        limit_per_bucket=bounded,
        kb_service=kb_service,
        decisions=decisions,
        catalog=getattr(request.app.state, "remediation_catalog", None),
    )
    # Deep-link each ingested row to the article it produced, so "Show in wiki"
    # opens THAT page instead of dropping the user at the root of a KB with
    # thousands of articles. Rows that don't resolve are left alone and the UI
    # falls back to the KB root, labelled honestly.
    await attach_article_links(
        board, articles_db=getattr(request.app.state, "articles_db", None),
    )

    board["available"] = True
    return board


@router.get("/recent")
async def pipeline_recent(
    request: Request,
    limit: int = 50,
    since: str = "",
) -> dict:
    """Recent ingest activity events split into done / skipped / crashed.

    Used by polling clients that want a delta since their last fetch — pass
    `since` (ISO timestamp from the previous response's max event timestamp)
    to avoid re-pulling events the client already has.
    """
    activity = getattr(request.app.state, "activity_logger", None)
    decisions = getattr(request.app.state, "decisions", None)
    bounded = max(1, min(limit, 200))
    events = await list_recent_events_unified(
        activity, decisions, limit=bounded, since_iso=since or None,
    )
    return events


# ── Per-file management ─────────────────────────────────────────────────
# These mirror the watcher's quarantine routes (restore/delete) but cover
# the buckets the watcher doesn't own: drop-zone inbox + library/unsupported/.
# Treated as user-initiated UI actions — same exemption pattern as
# /api/wiki/article DELETE and /api/watcher/quarantine/*.


class InboxFileAction(BaseModel):
    """Identifies a file in either the global inbox or a per-KB inbox."""

    kb: str = ""  # empty => global inbox
    filename: str


class UnsupportedFileAction(BaseModel):
    """Identifies a file in a per-KB library/unsupported/ directory."""

    kb: str
    filename: str


def _resolve_inbox_dir(paths, kb: str) -> Path:
    """Pick the right inbox dir — global when kb is empty, per-KB otherwise."""
    if kb:
        # Validate kb segment so we can't traverse into another path.
        if "/" in kb or "\\" in kb or ".." in kb or not kb:
            raise HTTPException(status_code=400, detail="Invalid KB slug")
        return paths.resolve(f"knowledge/{kb}/inbox")
    return paths.resolve("inbox")


@router.delete("/inbox")
async def delete_inbox_file(request: Request, body: InboxFileAction) -> dict:
    """Remove a file from the global or per-KB inbox.

    Used when the user dropped a file by mistake or wants to abort an item
    before the watcher picks it up. Quarantine + library copies are NOT
    touched — only the staging copy in inbox/.
    """
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")

    inbox = _resolve_inbox_dir(paths, body.kb)
    target = _resolve_inside(inbox, body.filename)
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"File not in inbox: {body.filename}")

    try:
        size = target.stat().st_size
        target.unlink()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Delete failed: {exc}") from exc

    _emit_pipeline_event(
        request,
        action="pipeline_inbox_deleted",
        summary=f"Deleted from inbox: {body.filename}",
        details={"kb": body.kb or "global", "filename": body.filename, "size": size},
    )
    return {"status": "deleted", "kb": body.kb, "filename": body.filename}


@router.post("/unsupported/restore")
async def restore_unsupported_file(request: Request, body: UnsupportedFileAction) -> dict:
    """Move a file out of library/unsupported/ back into the KB inbox for retry.

    Useful when the user adds a plugin that handles the file type, or when
    they want to convert + re-ingest manually. The destination inbox slot
    must be free — we never silently overwrite an active inbox item.
    """
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")

    unsupported = paths.resolve(f"knowledge/{body.kb}/library/unsupported")
    target = _resolve_inside(unsupported, body.filename)
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Not in unsupported: {body.filename}")

    inbox = paths.resolve(f"knowledge/{body.kb}/inbox")
    try:
        inbox.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Inbox create failed: {exc}") from exc

    dest = _resolve_inside(inbox, body.filename)
    if dest.exists():
        raise HTTPException(status_code=409, detail=f"File already in inbox: {body.filename}")

    try:
        target.rename(dest)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Restore failed: {exc}") from exc

    # Also remove the .reason.txt sidecar if present — it's tied to the parked file.
    sidecar = unsupported / (body.filename + ".reason.txt")
    if sidecar.is_file():
        try:
            sidecar.unlink()
        except OSError:
            log.debug("sidecar cleanup failed: %s", sidecar)

    _emit_pipeline_event(
        request,
        action="pipeline_unsupported_restored",
        summary=f"Restored from unsupported: {body.filename}",
        details={"kb": body.kb, "filename": body.filename},
    )
    return {"status": "restored", "kb": body.kb, "filename": body.filename}


@router.delete("/unsupported")
async def delete_unsupported_file(request: Request, body: UnsupportedFileAction) -> dict:
    """Permanently delete a file from library/unsupported/ + its reason sidecar."""
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")

    unsupported = paths.resolve(f"knowledge/{body.kb}/library/unsupported")
    target = _resolve_inside(unsupported, body.filename)
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Not in unsupported: {body.filename}")

    try:
        size = target.stat().st_size
        target.unlink()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Delete failed: {exc}") from exc

    sidecar = unsupported / (body.filename + ".reason.txt")
    if sidecar.is_file():
        try:
            sidecar.unlink()
        except OSError:
            log.debug("sidecar cleanup failed: %s", sidecar)

    _emit_pipeline_event(
        request,
        action="pipeline_unsupported_deleted",
        summary=f"Deleted from unsupported: {body.filename}",
        details={"kb": body.kb, "filename": body.filename, "size": size},
        importance="medium",
    )
    return {"status": "deleted", "kb": body.kb, "filename": body.filename}


# ── Bulk-delete (Task #1, 2026-05-19 night-2) ───────────────────────────
# Multi-select in /pipeline collapses to ONE request instead of N per-file
# DELETEs. Each handler iterates the SAME per-file logic so the path
# traversal guards, size capture, and event emission stay byte-identical
# to the single-file path. Idempotent: an already-gone file is counted
# as "deleted" + "missing" — never "failed" — because the user's intent
# ("make this gone") is satisfied either way.
#
# Architectural rule: a bulk endpoint MUST share its per-item primitive
# with the single-item route. The shared `_bulk_delete_files` helper is
# what makes that mechanical. If a future change adds a new guard to
# the single-file path, the bulk path automatically picks it up.


class InboxFileBulkAction(BaseModel):
    """Multi-file variant of :class:`InboxFileAction`."""

    kb: str = ""  # empty => global inbox
    filenames: list[str]


class UnsupportedFileBulkAction(BaseModel):
    """Multi-file variant of :class:`UnsupportedFileAction`."""

    kb: str
    filenames: list[str]


# Per-request blast radius cap. A user clicking "Select all + Delete"
# on a 2000-entry quarantine should chunk client-side; this cap turns
# the intent into a server-side guarantee so a runaway UI can't pin
# the event loop in one request.
_BULK_DELETE_MAX = 500


def _bulk_delete_files(
    request: Request,
    *,
    base_dir: Path,
    filenames: list[str],
    kb_label: str,
    action: str,
    summary_prefix: str,
    importance: str = "medium",
    extra_cleanup=None,
) -> dict:
    """Shared bulk-delete helper. Returns canonical result shape.

    Keys:
      deleted     — filenames actually removed (or already gone)
      missing     — subset of deleted that were absent at request time
      failed      — [{filename, error}] for per-item OS-level failures
      total_bytes — sum of removed byte sizes (telemetry)
      requested   — original request count (before truncation)
      truncated   — True iff requested > _BULK_DELETE_MAX

    Idempotency: missing-on-disk is success from the user's perspective
    ("make this gone"). Surfaced as a counter so the UI can render
    "Deleted 5 (2 already gone)" but never treat it as an error.
    """
    deleted: list[str] = []
    missing: list[str] = []
    failed: list[dict] = []
    total_bytes = 0
    for raw_name in filenames[:_BULK_DELETE_MAX]:
        try:
            target = _resolve_inside(base_dir, raw_name)
        except HTTPException as exc:
            # Path-traversal attempts are user errors — report per-item
            # rather than failing the whole batch, so a UI bug on ONE
            # filename doesn't poison the other 499.
            failed.append({"filename": raw_name, "error": str(exc.detail)})
            continue
        if not target.is_file():
            missing.append(raw_name)
            deleted.append(raw_name)
            if extra_cleanup is not None:
                try:
                    extra_cleanup(base_dir, raw_name)
                except Exception:
                    log.debug(
                        "extra_cleanup raised for missing %s",
                        raw_name,
                        exc_info=True,
                    )
            continue
        try:
            try:
                total_bytes += target.stat().st_size
            except OSError:
                pass
            target.unlink()
            deleted.append(raw_name)
            if extra_cleanup is not None:
                try:
                    extra_cleanup(base_dir, raw_name)
                except Exception:
                    log.debug(
                        "extra_cleanup raised for %s",
                        raw_name,
                        exc_info=True,
                    )
        except OSError as exc:
            failed.append({"filename": raw_name, "error": str(exc)})

    truncated = len(filenames) > _BULK_DELETE_MAX
    _emit_pipeline_event(
        request,
        action=action,
        summary=f"{summary_prefix}: {len(deleted)} file(s)",
        details={
            "kb": kb_label,
            "deleted_count": len(deleted),
            "missing_count": len(missing),
            "failed_count": len(failed),
            "total_bytes": total_bytes,
            "requested": len(filenames),
            "truncated": truncated,
        },
        importance=importance,
    )

    return {
        "status": "ok" if not failed else "partial",
        "kb": kb_label,
        "deleted": deleted,
        "missing": missing,
        "failed": failed,
        "total_bytes": total_bytes,
        "requested": len(filenames),
        "truncated": truncated,
    }


def _remove_reason_sidecar(base: Path, filename: str) -> None:
    """Strip a ``<filename>.reason.txt`` sidecar if present.

    Used by unsupported bulk-delete so the user's "delete" intent
    removes BOTH the parked file AND its explanation — same as the
    single-file route does inline at line 502.
    """
    sidecar = base / (filename + ".reason.txt")
    if sidecar.is_file():
        try:
            sidecar.unlink()
        except OSError:
            log.debug("sidecar cleanup failed: %s", sidecar)


@router.delete("/inbox/bulk")
async def delete_inbox_files_bulk(
    request: Request, body: InboxFileBulkAction,
) -> dict:
    """Bulk variant of :func:`delete_inbox_file`."""
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")
    if not body.filenames:
        return {
            "status": "ok",
            "kb": body.kb,
            "deleted": [],
            "missing": [],
            "failed": [],
            "total_bytes": 0,
            "requested": 0,
            "truncated": False,
        }
    inbox = _resolve_inbox_dir(paths, body.kb)
    return _bulk_delete_files(
        request,
        base_dir=inbox,
        filenames=body.filenames,
        kb_label=body.kb or "global",
        action="pipeline_inbox_deleted_bulk",
        summary_prefix="Bulk-deleted from inbox",
    )


@router.delete("/unsupported/bulk")
async def delete_unsupported_files_bulk(
    request: Request, body: UnsupportedFileBulkAction,
) -> dict:
    """Bulk variant of :func:`delete_unsupported_file` — also strips
    each removed file's matching ``.reason.txt`` sidecar."""
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")
    if not body.filenames:
        return {
            "status": "ok",
            "kb": body.kb,
            "deleted": [],
            "missing": [],
            "failed": [],
            "total_bytes": 0,
            "requested": 0,
            "truncated": False,
        }
    unsupported = paths.resolve(f"knowledge/{body.kb}/library/unsupported")
    return _bulk_delete_files(
        request,
        base_dir=unsupported,
        filenames=body.filenames,
        kb_label=body.kb,
        action="pipeline_unsupported_deleted_bulk",
        summary_prefix="Bulk-deleted from unsupported",
        extra_cleanup=_remove_reason_sidecar,
    )


# ── Per-file ingest-now (used by drag-drop + Queued "Ingest now" button) ──


def _file_in_library(paths, kb: str, filename: str) -> str:
    """Return the relative path under library/ if `filename` is there.

    Walks the KB's library tree (capped, breadth-first) looking for an
    exact filename match. Used by ingest-now to distinguish a real "file
    is missing" 404 from a benign race where another path already
    processed the file. Empty string when not found.
    """
    if not kb:
        return ""
    try:
        library = paths.resolve(f"knowledge/{kb}/library")
    except Exception:
        return ""
    if not library.is_dir():
        return ""
    # Cap walk so a huge library doesn't burn time. 500 entries is plenty —
    # if the file isn't in the first 500 we treat it as a real miss.
    try:
        for seen, f in enumerate(library.rglob(filename)):
            if f.is_file() and f.name == filename:
                # Return path relative to vault root for the UI to display
                try:
                    return str(f.relative_to(paths.root_dir)).replace("\\", "/")
                except Exception:
                    return str(f).replace("\\", "/")
            if seen > 500:
                break
    except OSError:
        return ""
    return ""


def _resolve_file_state(paths, kb: str, filename: str) -> dict:
    """Locate a file across all the places it might end up after ingest.

    Used by /pipeline Crashed-bucket cards to decide which per-file
    actions to enable. A file that's still in inbox can be retried,
    quarantined, or deleted; one that's been moved to library can only
    be opened or shown in the wiki.

    Returns ``{location, path, library_path, can_retry, can_quarantine,
    can_delete}``. ``location`` ∈ {``inbox``, ``quarantine``,
    ``unsupported``, ``library``, ``missing``}. Path is absolute string.
    Never raises — file-system errors collapse to ``missing``.
    """
    if not kb or not filename:
        return {
            "location": "missing",
            "path": "",
            "library_path": "",
            "can_retry": False,
            "can_quarantine": False,
            "can_delete": False,
        }
    if "/" in kb or "\\" in kb or ".." in kb:
        return {
            "location": "missing",
            "path": "",
            "library_path": "",
            "can_retry": False,
            "can_quarantine": False,
            "can_delete": False,
        }
    if "/" in filename or "\\" in filename or ".." in filename:
        return {
            "location": "missing",
            "path": "",
            "library_path": "",
            "can_retry": False,
            "can_quarantine": False,
            "can_delete": False,
        }

    # Lookup order matches the ingest pipeline's own state transitions:
    # inbox (queued) → in-flight (no on-disk presence) → quarantine OR
    # library OR library/unsupported. Quarantine is checked BEFORE the
    # bare inbox so a file with the same name in both surfaces as
    # quarantined (the more recent state).
    try:
        kb_inbox = paths.resolve(f"knowledge/{kb}/inbox")
        for sub in ("quarantine", ".quarantine"):
            q = kb_inbox / sub / filename
            try:
                if q.is_file():
                    return {
                        "location": "quarantine",
                        "path": str(q),
                        "library_path": "",
                        "can_retry": True,   # restore-from-quarantine path
                        "can_quarantine": False,
                        "can_delete": True,
                    }
            except OSError:
                continue
        bare = kb_inbox / filename
        try:
            if bare.is_file():
                return {
                    "location": "inbox",
                    "path": str(bare),
                    "library_path": "",
                    "can_retry": True,
                    "can_quarantine": True,
                    "can_delete": True,
                }
        except OSError:
            pass
    except Exception:
        log.debug("file_state inbox check failed", exc_info=True)

    # Library/unsupported sidecar
    try:
        unsupported = paths.resolve(f"knowledge/{kb}/library/unsupported") / filename
        if unsupported.is_file():
            return {
                "location": "unsupported",
                "path": str(unsupported),
                "library_path": "",
                "can_retry": True,   # restore-from-unsupported path
                "can_quarantine": False,
                "can_delete": True,
            }
    except Exception:
        log.debug("file_state unsupported check failed", exc_info=True)

    # Library — file already ingested (partial or full) earlier
    lib_path = _file_in_library(paths, kb, filename)
    if lib_path:
        try:
            abs_path = str(paths.root_dir / lib_path)
        except Exception:
            abs_path = lib_path
        return {
            "location": "library",
            "path": abs_path,
            "library_path": lib_path,
            "can_retry": False,    # already processed; user opens the wiki page
            "can_quarantine": False,
            "can_delete": False,
        }

    return {
        "location": "missing",
        "path": "",
        "library_path": "",
        "can_retry": False,
        "can_quarantine": False,
        "can_delete": False,
    }


@router.get("/file-state")
async def file_state(request: Request, kb: str, filename: str) -> dict:
    """Where is this file right now? Drives Crashed-bucket per-file actions."""
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")
    return _resolve_file_state(paths, kb, filename)


@router.post("/quarantine-now")
async def quarantine_now(request: Request, body: InboxFileAction) -> dict:
    """Move a file from a per-KB inbox into ``inbox/quarantine/``.

    Used by the Crashed-bucket card's "Quarantine" action — the user has
    decided this file isn't going to ingest cleanly and wants the work
    queue to stop retrying it. Mirrors the watcher's quarantine move
    that happens automatically on repeated timeouts, but as a deliberate
    user action.

    Global inbox not supported here — the watcher routes global files
    into a per-KB inbox before any quarantine decision is meaningful.
    """
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")
    if not body.kb:
        raise HTTPException(status_code=400, detail="kb is required (per-KB inbox only)")
    if "/" in body.kb or "\\" in body.kb or ".." in body.kb:
        raise HTTPException(status_code=400, detail="Invalid KB slug")

    inbox = paths.resolve(f"knowledge/{body.kb}/inbox")
    target = _resolve_inside(inbox, body.filename)
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Not in {body.kb} inbox: {body.filename}")

    # Use the canonical visible directory name; mirrors raw_watcher.
    quarantine_dir = inbox / "quarantine"
    try:
        quarantine_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Quarantine dir create failed: {exc}") from exc

    dest = quarantine_dir / body.filename
    if dest.exists():
        # Don't silently overwrite — the user may have a manually-quarantined
        # copy from a previous attempt.
        raise HTTPException(
            status_code=409,
            detail=f"Already in quarantine: {body.filename}",
        )

    try:
        target.rename(dest)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Quarantine move failed: {exc}") from exc

    _emit_pipeline_event(
        request,
        action="pipeline_quarantined",
        summary=f"User quarantined {body.filename} in KB {body.kb}",
        details={"kb": body.kb, "filename": body.filename},
        importance="medium",
    )
    return {"status": "quarantined", "kb": body.kb, "filename": body.filename}


def _pick_default_kb(paths) -> str:
    """Pick a target KB for global-inbox files when the user doesn't specify one.

    Mirrors the watcher's auto-routing rule (post-2026-04-28 fix): ALWAYS
    target the canonical default KB (``main``), or the legacy ``general``
    if a pre-migration vault still has it. Returns "" when no default KB
    exists — the caller surfaces that to the user as "create main first"
    rather than silently dumping content into a dedicated KB.

    Production-bug regression (2026-04-28): previously fell through to
    ``kbs[0]`` (alphabetically-first KB) when no default existed, which
    leaked unrelated content into whichever dedicated KB happened to come
    first by name. Dedicated bases must NEVER receive auto-routed content
    from outside their own inbox.
    """
    kb_root = paths.resolve("knowledge")
    if not kb_root.is_dir():
        return ""
    try:
        kbs = {p.name for p in kb_root.iterdir() if p.is_dir()}
    except OSError:
        return ""
    if "main" in kbs:
        return "main"
    if "general" in kbs:
        return "general"  # legacy vaults that haven't migrated yet
    # No default KB exists. Refuse to silently route into a dedicated KB.
    # The caller surfaces this as a clear "create `main` first" message.
    return ""


@router.post("/queued/ingest-now")
async def ingest_now(request: Request, body: InboxFileAction) -> dict:
    """Trigger ingest for one queued file immediately.

    Powers the Queued column's "Ingest now" button AND the drag-drop
    interaction (drag a Queued card onto the In Flight column). Bypasses
    the watcher's pause flag — the user explicitly asked for processing.

    For per-KB inbox files: calls ``kb_service.ingest(kb)`` directly. The
    KB's whole inbox is processed (not just this one file) — `kb.ingest`
    isn't per-file scoped — but the dragged file is guaranteed to be in
    that batch. The toast reflects total counts.

    For global inbox files: routes the file into a target KB (``general``
    if it exists, else the first KB alphabetically) by moving it into
    that KB's inbox, then calls ``kb_service.ingest(target_kb)``. Mirrors
    the watcher's auto-routing rule.
    """
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault not available")

    kb_service = getattr(request.app.state, "kb_service", None)
    if kb_service is None:
        raise HTTPException(status_code=503, detail="KB service not available")

    target_kb = body.kb

    if not target_kb:
        # Global inbox — verify file, route to a target KB
        global_inbox = paths.resolve("inbox")
        target = _resolve_inside(global_inbox, body.filename)
        if not target.is_file():
            # Race-friendly: file disappeared from inbox between drag-start
            # and drop. Most common cause: work queue or watcher cycle
            # processed it in parallel. Check every KB's library/ — if it's
            # already there, return a clear "already processed" success
            # instead of a confusing 404 that the user can't action on.
            target_kb_guess = _pick_default_kb(paths) or ""
            lib_path = _file_in_library(paths, target_kb_guess, body.filename)
            if lib_path:
                _emit_pipeline_event(
                    request,
                    action="pipeline_force_ingest_already_processed",
                    summary=f"Drag of {body.filename} — already processed in {target_kb_guess}",
                    details={"kb": target_kb_guess, "filename": body.filename, "library_path": lib_path},
                    importance="low",
                )
                return {
                    "status": "already_processed",
                    "kb": target_kb_guess,
                    "target_filename": body.filename,
                    "target_status": "already_processed",
                    "target_message": (
                        f"{body.filename} was already processed by a parallel path "
                        f"(work queue or watcher) before your drag landed. It's in {lib_path}."
                    ),
                    "library_path": lib_path,
                }
            raise HTTPException(status_code=404, detail=f"Not in global inbox: {body.filename}")

        target_kb = _pick_default_kb(paths)
        if not target_kb:
            raise HTTPException(
                status_code=409,
                detail="No KB exists yet. Create one first or drop the file directly into a KB inbox.",
            )

        # Move file into the chosen KB's inbox
        kb_inbox = paths.resolve(f"knowledge/{target_kb}/inbox")
        try:
            kb_inbox.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"Inbox create failed: {exc}") from exc
        dest = _resolve_inside(kb_inbox, body.filename)
        if dest.exists():
            raise HTTPException(
                status_code=409,
                detail=f"File already exists in {target_kb}/inbox/ — pick a different KB or rename first.",
            )
        try:
            target.rename(dest)
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"Route to KB failed: {exc}") from exc
    else:
        # Per-KB inbox — verify the file is actually there before triggering
        if "/" in target_kb or "\\" in target_kb or ".." in target_kb:
            raise HTTPException(status_code=400, detail="Invalid KB slug")
        kb_inbox = paths.resolve(f"knowledge/{target_kb}/inbox")
        target = _resolve_inside(kb_inbox, body.filename)
        if not target.is_file():
            # Same race-friendly check as the global path — the file may have
            # been processed by a parallel work-queue retry between drag-start
            # and drop. Library hit = success, not a confusing 404.
            lib_path = _file_in_library(paths, target_kb, body.filename)
            if lib_path:
                _emit_pipeline_event(
                    request,
                    action="pipeline_force_ingest_already_processed",
                    summary=f"Drag of {body.filename} — already processed in {target_kb}",
                    details={"kb": target_kb, "filename": body.filename, "library_path": lib_path},
                    importance="low",
                )
                return {
                    "status": "already_processed",
                    "kb": target_kb,
                    "target_filename": body.filename,
                    "target_status": "already_processed",
                    "target_message": (
                        f"{body.filename} was already processed by a parallel path "
                        f"(work queue or watcher) before your drag landed. It's in {lib_path}."
                    ),
                    "library_path": lib_path,
                }
            raise HTTPException(status_code=404, detail=f"Not in {target_kb} inbox: {body.filename}")

    _emit_pipeline_event(
        request,
        action="pipeline_force_ingest",
        summary=f"User triggered ingest of {body.filename} → KB {target_kb}",
        details={"kb": target_kb, "filename": body.filename, "via": "global" if not body.kb else "per_kb"},
    )

    # Pre-flight freeze check — call is_pipeline_frozen() ourselves rather
    # than waiting for kb.ingest to raise. We need to know NOW (before
    # firing the background task) so we can return 423 with the thaw
    # instructions instead of a misleading 202.
    if hasattr(kb_service, "is_pipeline_frozen") and kb_service.is_pipeline_frozen():  # type: ignore[attr-defined]
        raise HTTPException(
            status_code=423,
            detail=(
                "Ingestion pipeline is frozen. Thaw via Settings → Inbox watcher → "
                "'Freeze all ingestion' or PUT /api/settings/pipeline-freeze body "
                "{\"frozen\": false} to proceed."
            ),
        )

    # Fire-and-forget the ingest. kb.ingest() processes up to 10 files via
    # LLM and can take 30s–3+ minutes, which is way too long to block a
    # user-driven HTTP request (the UI hangs the whole time, no toast, no
    # board refresh, the dragged card stays visible). Instead we kick off
    # the work as a background task and return 202 immediately. The board's
    # 8s polling cycle will pick up the result. Optimistic UI on the client
    # bridges the gap visually: the card moves to In Flight on drop and
    # disappears once polling confirms the file landed in library/.
    import asyncio as _aio

    async def _bg_ingest() -> None:
        try:
            await kb_service.ingest(target_kb)
        except Exception:
            log.exception(
                "background ingest from drag-drop failed for kb=%s target=%s",
                target_kb, body.filename,
            )

    _aio.create_task(_bg_ingest())

    # Honest status: the file IS now in the target KB inbox (we just moved
    # it there for global drops; per-KB drops verified it earlier). The
    # actual extraction runs in the background. UI shows In Flight via
    # optimistic state until polling reflects the move to library.
    return {
        "status": "queued_for_ingest",
        "kb": target_kb,
        "target_filename": body.filename,
        "target_status": "queued_for_ingest",
        "target_message": (
            f"{body.filename} queued for ingestion in KB {target_kb}. "
            "Processing happens in the background — refresh in ~30s to see "
            "it in the wiki."
        ),
        # Legacy-shape fields kept so older UI clients still render:
        "batch_ingested_count": 0,
        "batch_skipped_count": 0,
    }
