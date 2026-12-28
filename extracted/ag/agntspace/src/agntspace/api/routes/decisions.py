"""Decision log API — queryable "why" behind every agent action.

Also hosts the scope-revert endpoints, since a revert is scoped by the
same correlation_id that identifies a decision chain.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/decisions", tags=["decisions"])


@router.get("")
async def list_decisions(
    request: Request,
    actor: str | None = None,
    action_type: str | None = None,
    correlation_id: str | None = None,
    goal_id: str | None = None,
    since: str | None = None,
    result_status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    """Return decision records newest-first, filterable by actor/action/correlation/goal/time
    and by OUTCOME (``result_status``: ok / failed / zero_effect / blocked /
    partial / pending — "every tool that claimed success but did nothing" is
    ``?result_status=zero_effect``).

    ``correlation_id`` is the filter behind every "trace →" deep-link
    (PipelinePage, LedgerRow, ProvenancePanel, RecentActivity, ExposurePage,
    MentionsPanel): the destination page sends it to isolate one causal chain.
    ``DecisionLogger.query`` has always supported it — the route simply never
    declared the parameter, so FastAPI silently discarded it and every trace
    link rendered the FULL unfiltered timeline (fixed 2026-07-16).
    """
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is None:
        return {"items": [], "total": 0, "has_more": False}
    items = await decisions.query(
        actor=actor,
        action_type=action_type,
        correlation_id=correlation_id,
        goal_id=goal_id,
        since=since,
        result_status=result_status,
        limit=limit,
        offset=offset,
    )
    # Rule 20: ``len(items)`` is post-slice and saturates at ``limit`` — the
    # count must come from a separate COUNT(*) over the SAME filters, never
    # from the length of the page we just sliced.
    total = await decisions.count_decisions(
        actor=actor,
        action_type=action_type,
        correlation_id=correlation_id,
        goal_id=goal_id,
        since=since,
        result_status=result_status,
    )
    return {
        "items": items,
        "total": total,
        "has_more": (offset + len(items)) < total,
    }


@router.get("/stats")
async def decision_stats(request: Request) -> dict:
    """Aggregate stats: total, by actor, by action type, blocked count."""
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is None:
        return {"total": 0, "by_actor": {}, "by_action_type": {}, "blocked": 0}
    return await decisions.stats()


@router.get("/health")
async def decision_health(request: Request) -> dict:
    """Meta-monitoring (gap #10): attempts, failures, last error, retention state.

    Lets a caller verify the observability layer itself is healthy. If
    `failure_rate` starts climbing, the silent except-pass in record() is
    losing data — check `last_error` for the cause.
    """
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is None:
        return {"status": "unavailable"}
    return decisions.health()


@router.post("/prune")
async def decision_prune(request: Request) -> dict:
    """Apply the retention policy now (usually scheduled, but callable on demand)."""
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is None:
        return {"by_age": 0, "by_count": 0, "total_pruned": 0}
    return await decisions.prune()


class _RetentionConfig(BaseModel):
    max_rows: int | None = None
    max_age_days: int | None = None


@router.put("/retention")
async def update_retention(request: Request, body: _RetentionConfig) -> dict:
    """Update the retention policy at runtime.

    Sent from the admin UI — does not persist across restart (retention
    defaults live in the DecisionLogger constructor). For permanent
    changes, edit main.py or ship a config override.
    """
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is None:
        return {"ok": False, "reason": "DecisionLogger unavailable"}
    if body.max_rows is not None and body.max_rows > 0:
        decisions._max_rows = int(body.max_rows)  # noqa: SLF001
    if body.max_age_days is not None and body.max_age_days > 0:
        decisions._max_age_days = int(body.max_age_days)  # noqa: SLF001
    return {
        "ok": True,
        "max_rows": decisions._max_rows,  # noqa: SLF001
        "max_age_days": decisions._max_age_days,  # noqa: SLF001
    }


# ─────────────────────────────────────────────────────────────────
# Scope revert (turn checkpoint)
# ─────────────────────────────────────────────────────────────────

def _scope_writes_db(request: Request):
    """The aiosqlite handle holding the LIVE scope_file_writes table.

    The recorder writes to audit.db (Stage B.2 round 3, 2026-05-05) — these
    routes kept reading app.state.db (agntspace.db), whose legacy copy went
    stale on 2026-05-06, so revert/preview silently reported "nothing to
    revert" for every scope since. Fixed 2026-07-13: read the audit.db
    replica (falling back to the writer handle, then — for old test wiring —
    the main db).
    """
    return (
        getattr(request.app.state, "audit_db_read", None)
        or getattr(request.app.state, "audit_db", None)
        or getattr(request.app.state, "db", None)
    )


def _flush_scope_writes(request: Request) -> None:
    """Drain the recorder's background queue (2026-07-13 non-blocking record)
    so a revert/preview issued right after a turn sees its newest rows."""
    recorder = getattr(request.app.state, "scope_writes", None)
    if recorder is not None:
        try:
            recorder.flush(timeout=5.0)
        except Exception:
            pass  # best-effort — a stuck drain degrades to slightly-stale reads


@router.get("/{correlation_id}/revert-preview")
async def revert_preview(request: Request, correlation_id: str) -> dict:
    """Describe what a revert would do for this correlation_id, no mutations."""
    from agntspace.vault.scope_writes import ScopeWritesRecorder

    db = _scope_writes_db(request)
    vault_writer = getattr(request.app.state, "vault_writer", None)
    if db is None or vault_writer is None:
        raise HTTPException(status_code=503, detail="vault/db not configured")
    vault_root = Path(vault_writer._vault_dir)  # noqa: SLF001

    await asyncio.to_thread(_flush_scope_writes, request)
    entries = await ScopeWritesRecorder.preview_revert(
        db, correlation_id, vault_root, getattr(request.app.state, "contract", None),
    )
    return {
        "correlation_id": correlation_id,
        "entries": [asdict(e) for e in entries],
        "total": len(entries),
    }


@router.post("/{correlation_id}/revert")
async def revert_scope(request: Request, correlation_id: str) -> dict:
    """Restore files touched in this correlation scope.

    Deletes files created in the scope, restores modified files from
    the captured pre-write snapshot. Never raises — returns a summary
    with per-file outcomes so the UI can surface what happened.
    """
    from agntspace.vault.scope_writes import ScopeWritesRecorder

    db = _scope_writes_db(request)
    vault_writer = getattr(request.app.state, "vault_writer", None)
    if db is None or vault_writer is None:
        raise HTTPException(status_code=503, detail="vault/db not configured")
    vault_root = Path(vault_writer._vault_dir)  # noqa: SLF001

    await asyncio.to_thread(_flush_scope_writes, request)
    summary = await ScopeWritesRecorder.revert(
        db, correlation_id, vault_root, vault_writer,
    )
    summary["correlation_id"] = correlation_id
    return summary
