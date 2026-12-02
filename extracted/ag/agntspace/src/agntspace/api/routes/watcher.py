"""Watcher observability — status, quarantine, manual control."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.automation.raw_watcher import is_reason_sidecar

log = logging.getLogger(__name__)

router = APIRouter(prefix="/watcher", tags=["watcher"])


@router.get("/status")
async def watcher_status(request: Request) -> dict:
    """Return current watcher state: cycles, known files, quarantine, errors."""
    watcher = getattr(request.app.state, "raw_watcher", None)
    if not watcher:
        raise HTTPException(status_code=503, detail="Watcher not initialized")
    try:
        return watcher.get_status()
    except Exception as exc:
        log.exception("watcher status failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/quarantine")
async def list_quarantine(request: Request) -> dict:
    """List all quarantined files across all KBs."""
    vault = getattr(request.app.state, "vault", None)
    if not vault or not vault.paths:
        raise HTTPException(status_code=503, detail="Vault not available")

    kb_dir = vault.paths.resolve("knowledge")
    items: list[dict] = []
    if kb_dir.is_dir():
        seen: set[tuple[str, str]] = set()  # (kb_name, filename) dedup across legacy + canonical
        for kb in kb_dir.iterdir():
            if not kb.is_dir():
                continue
            # Read BOTH canonical (visible) and legacy (dot) names so a
            # half-migrated vault still lists everything. Canonical wins on
            # filename collision (we iterate it first).
            for sub in ("quarantine", ".quarantine"):
                q = kb / "inbox" / sub
                if not q.is_dir():
                    continue
                for f in q.iterdir():
                    if not f.is_file():
                        continue
                    # Never list our own `.reason.txt` sidecars as restorable
                    # items — they're diagnostic metadata paired with a content
                    # file, not independently restorable. Listing them let the
                    # user click Restore on a sidecar → `restore_quarantined_file`
                    # returns False → HTTP 500 (the 2026-07-08 restore error).
                    if is_reason_sidecar(f.name):
                        continue
                    key = (kb.name, f.name)
                    if key in seen:
                        continue
                    seen.add(key)
                    try:
                        st = f.stat()
                        items.append({
                            "kb": kb.name,
                            "filename": f.name,
                            "size": st.st_size,
                            "quarantined_at": st.st_mtime,
                        })
                    except OSError:
                        continue

    return {"count": len(items), "items": items}


class QuarantineAction(BaseModel):
    kb: str
    filename: str


def _resolve_quarantined_file(vault, kb: str, filename: str):
    """Find a quarantined file in either the canonical or legacy subdir.

    Canonical (``quarantine``) wins when the file exists in both. Returns
    the resolved path or ``None`` if absent from both.
    """
    for sub in ("quarantine", ".quarantine"):
        candidate = vault.paths.resolve(f"knowledge/{kb}/inbox/{sub}") / filename
        if candidate.is_file():
            return candidate
    return None


@router.post("/quarantine/restore")
async def restore_quarantined(request: Request, body: QuarantineAction) -> dict:
    """Move a quarantined file back to the KB inbox for retry."""
    vault = getattr(request.app.state, "vault", None)
    if not vault or not vault.paths:
        raise HTTPException(status_code=503, detail="Vault not available")

    # A `.reason.txt` sidecar is never independently restorable — mirror the
    # skip that `restore-all` already does (line ~290) so a stray sidecar
    # name returns a clean skip instead of a 500 (2026-07-08 fix).
    if is_reason_sidecar(body.filename):
        return {"status": "skipped", "reason": "sidecar", "filename": body.filename}

    q = _resolve_quarantined_file(vault, body.kb, body.filename)
    inbox = vault.paths.resolve(f"knowledge/{body.kb}/inbox") / body.filename
    if q is None:
        raise HTTPException(status_code=404, detail=f"Not quarantined: {body.filename}")
    if inbox.exists():
        raise HTTPException(status_code=409, detail=f"File already in inbox: {body.filename}")

    # Canonical restore (2026-07-02 fix): move + mtime bump + sidecar
    # cleanup + failure-state clear via the watcher helper. A bare
    # rename() left the sticky give-up keyed on the inbox path, so the
    # file bounced straight back to quarantine WITHOUT an ingest ever
    # running — reproduced live; see RawWatcher.restore_quarantined_file.
    watcher = getattr(request.app.state, "raw_watcher", None)
    if watcher is not None and hasattr(watcher, "restore_quarantined_file"):
        import asyncio

        ok = await asyncio.to_thread(watcher.restore_quarantined_file, q)
        if not ok:
            raise HTTPException(status_code=500, detail=f"Restore failed: {body.filename}")
    else:
        # Degraded fallback (no watcher wired): plain move + mtime bump —
        # the bump is what lifts the give-up cross-process.
        import os as _os

        try:
            q.rename(inbox)
            _os.utime(inbox, None)
            (q.parent / f"{q.name}.reason.txt").unlink(missing_ok=True)
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"Restore failed: {exc}") from exc
    return {"status": "restored", "kb": body.kb, "filename": body.filename}


@router.post("/quarantine/delete")
async def delete_quarantined(request: Request, body: QuarantineAction) -> dict:
    """Permanently delete a quarantined file."""
    vault = getattr(request.app.state, "vault", None)
    if not vault or not vault.paths:
        raise HTTPException(status_code=503, detail="Vault not available")

    q = _resolve_quarantined_file(vault, body.kb, body.filename)
    if q is None:
        raise HTTPException(status_code=404, detail=f"Not quarantined: {body.filename}")
    try:
        q.unlink()
        # Delete the paired sidecar too — it's hidden from the list now, so
        # deleting the content file must not orphan its `.reason.txt`.
        (q.parent / f"{q.name}.reason.txt").unlink(missing_ok=True)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Delete failed: {exc}") from exc
    return {"status": "deleted", "kb": body.kb, "filename": body.filename}


class QuarantineBulkAction(BaseModel):
    """Multi-file variant of :class:`QuarantineAction`."""

    kb: str
    filenames: list[str]


# Mirrors pipeline.py's _BULK_DELETE_MAX. Independent constant because
# this file doesn't import pipeline; sync the value if the policy ever
# changes.
_QUARANTINE_BULK_DELETE_MAX = 500


@router.post("/quarantine/delete-bulk")
async def delete_quarantined_bulk(
    request: Request, body: QuarantineBulkAction,
) -> dict:
    """Bulk variant of :func:`delete_quarantined`.

    Mirrors pipeline.py's bulk-delete response shape exactly so the UI
    uses one code path for all three bucket types
    (inbox / unsupported / quarantine). Idempotent — already-gone
    files counted as ``deleted`` AND ``missing``, never ``failed``.

    Resolution honors the half-migrated-vault rule: canonical
    ``quarantine`` dir wins over legacy ``.quarantine``, same as the
    single-file path.
    """
    vault = getattr(request.app.state, "vault", None)
    if not vault or not vault.paths:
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

    deleted: list[str] = []
    missing: list[str] = []
    failed: list[dict] = []
    total_bytes = 0

    for raw_name in body.filenames[:_QUARANTINE_BULK_DELETE_MAX]:
        # Defense in depth — path-traversal in a per-item filename is
        # NEVER allowed. The single-file route trusts kb-scoped resolve;
        # bulk lists are a larger attack surface so we explicitly reject
        # path-separator/.. names per-item without aborting the batch.
        if not raw_name or "/" in raw_name or "\\" in raw_name or ".." in raw_name:
            failed.append({"filename": raw_name, "error": "Invalid filename"})
            continue
        q = _resolve_quarantined_file(vault, body.kb, raw_name)
        if q is None:
            missing.append(raw_name)
            deleted.append(raw_name)
            continue
        try:
            try:
                total_bytes += q.stat().st_size
            except OSError:
                pass
            q.unlink()
            deleted.append(raw_name)
        except OSError as exc:
            failed.append({"filename": raw_name, "error": str(exc)})

    truncated = len(body.filenames) > _QUARANTINE_BULK_DELETE_MAX

    # Activity event mirrors the pipeline.py emitter shape so the
    # /api/activity surface treats quarantine + inbox + unsupported
    # bulk deletes uniformly. Best-effort — never let a broken activity
    # logger break the response.
    try:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            activity.log(
                category="user",
                action="watcher_quarantine_deleted_bulk",
                summary=f"Bulk-deleted from quarantine: {len(deleted)} file(s)",
                details={
                    "kb": body.kb,
                    "deleted_count": len(deleted),
                    "missing_count": len(missing),
                    "failed_count": len(failed),
                    "total_bytes": total_bytes,
                    "requested": len(body.filenames),
                    "truncated": truncated,
                },
                importance="medium",
            )
    except Exception:
        log.debug(
            "activity emit failed for watcher_quarantine_deleted_bulk",
            exc_info=True,
        )

    return {
        "status": "ok" if not failed else "partial",
        "kb": body.kb,
        "deleted": deleted,
        "missing": missing,
        "failed": failed,
        "total_bytes": total_bytes,
        "requested": len(body.filenames),
        "truncated": truncated,
    }


@router.post("/quarantine/restore-all")
async def restore_all_quarantined(request: Request) -> dict:
    """Move every quarantined file back to its KB inbox for retry.

    Useful after recovering from an LLM outage: previously-timed-out files
    go back in the queue and the watcher picks them up on its next cycle.
    """
    vault = getattr(request.app.state, "vault", None)
    if not vault or not vault.paths:
        raise HTTPException(status_code=503, detail="Vault not available")

    kb_dir = vault.paths.resolve("knowledge")
    watcher = getattr(request.app.state, "raw_watcher", None)
    restored: list[dict] = []
    if kb_dir.is_dir():
        import asyncio
        import os as _os

        for kb in kb_dir.iterdir():
            if not kb.is_dir():
                continue
            # Walk BOTH canonical and legacy subdirs so a half-migrated
            # vault still restores everything that's stuck.
            for sub in ("quarantine", ".quarantine"):
                q = kb / "inbox" / sub
                if not q.is_dir():
                    continue
                for f in list(q.iterdir()):
                    if not f.is_file():
                        continue
                    if f.name.endswith(".reason.txt"):
                        continue  # sidecar, never content
                    dest = kb / "inbox" / f.name
                    if dest.exists():
                        continue  # don't overwrite active inbox items
                    # Canonical restore (2026-07-02 fix) — see the
                    # single-file route above for the why.
                    if watcher is not None and hasattr(watcher, "restore_quarantined_file"):
                        ok = await asyncio.to_thread(watcher.restore_quarantined_file, f)
                        if ok:
                            restored.append({"kb": kb.name, "filename": f.name})
                        continue
                    try:
                        f.rename(dest)
                        _os.utime(dest, None)
                        (q / f"{f.name}.reason.txt").unlink(missing_ok=True)
                        restored.append({"kb": kb.name, "filename": f.name})
                    except OSError as exc:
                        log.warning("restore %s failed: %s", f, exc)
    return {"status": "ok", "count": len(restored), "restored": restored}


@router.post("/scan")
async def trigger_scan(request: Request) -> dict:
    """Trigger an immediate ingest of pending inbox files (a manual nudge).

    CROSS-PROCESS-CORRECT: ENQUEUES one ``ingest`` work-queue job per KB
    (the WORKER process drains them) instead of running
    ``check_and_ingest()`` on the web process. Running ingest here does
    heavy vision-LLM + image-graph + graph-save work that WEDGES the web
    event loop — every other request (health checks, the pipeline board,
    the M365 panel) hangs HTTP 000 while it runs. The earlier
    fire-and-forget version returned the request fast but moved the wedge
    into a background task that still blocked the loop for minutes. The
    worker owns ingest; the web process only SIGNALS. Returns in <100 ms.

    The per-KB enqueue covers files already routed into ``knowledge/<kb>/
    inbox/``. Global drop-zone routing (``agntspace-inbox/`` → KB inboxes)
    is owned by the scheduler's watcher cycle, which runs every ~30-60 s;
    this manual nudge just accelerates processing of what's already in the
    KB inboxes rather than waiting for that cycle.

    FALLBACK: when there's no work queue (singleton-minimal install) the
    web process IS the worker, so we fire-and-forget a local scan. The
    loop-wedge during the spawned ingest is unavoidable in that deployment
    but bounded to it — multiplexed deployments never hit this path.
    """
    watcher = getattr(request.app.state, "raw_watcher", None)
    if not watcher:
        raise HTTPException(status_code=503, detail="Watcher not initialized")

    wq = getattr(request.app.state, "work_queue", None)
    kb_service = getattr(request.app.state, "kb_service", None)

    if wq is not None and kb_service is not None:
        try:
            slugs = [
                k["slug"]
                for k in kb_service.list_kbs()
                if isinstance(k, dict) and k.get("slug")
            ]
        except Exception:  # noqa: BLE001 — never let a list failure 500 the nudge
            log.exception("manual scan: list_kbs failed")
            slugs = []
        if not slugs:
            slugs = ["main"]
        enqueued = 0
        for slug in slugs:
            try:
                await wq.enqueue(
                    "ingest",
                    {"slug": slug, "retry_reason": "manual_scan"},
                    deduplicate=True,
                )
                enqueued += 1
            except Exception:  # noqa: BLE001 — one failed enqueue mustn't abort the rest
                log.exception("manual scan: enqueue ingest for %s failed", slug)
        return {
            "status": "started",
            "enqueued": enqueued,
            "message": (
                f"Scan started — queued {enqueued} knowledge base(s) for "
                "ingestion. New files appear in the pipeline within a minute."
            ),
        }

    # Singleton-minimal fallback: no work queue, so the web process IS the
    # worker. Fire-and-forget keeps the request fast; the loop-wedge during
    # the spawned ingest is unavoidable in this deployment but bounded.
    async def _run_scan() -> None:
        try:
            await watcher.check_and_ingest()
        except Exception:  # noqa: BLE001 — background task; surface via log only
            log.exception("manual watcher scan failed")

    asyncio.create_task(_run_scan())
    return {
        "status": "started",
        "message": (
            "Scan started — any new files in your inboxes will appear in the "
            "pipeline within a minute."
        ),
    }
