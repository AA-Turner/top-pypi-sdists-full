"""Per-file provenance API — which agents/models wrote a vault file, and why.

Read-only surface over audit.db (scope_file_writes + decision_log + cost_log +
activity_events), aggregated by ``vault/file_provenance.py`` — the same helper
the ``query_provenance`` agent tool uses (Rule 25 shared-path), so the UI and
the agent can never disagree about a file's write history.

Distinct from ``vault/provenance.py``, which is the wiki three-layer model's
frontmatter axis (ingested/compiled/researched) — this module is the per-WRITE
audit trail.
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException, Request

from agntspace.vault.file_provenance import build_file_provenance

router = APIRouter(prefix="/provenance", tags=["provenance"])


def _audit_db(request: Request):
    """The aiosqlite handle holding the LIVE audit tables.

    Same fallback chain as the scope-revert routes (see decisions.py:
    scope_file_writes moved to audit.db in Stage B.2 — reading app.state.db
    silently returns nothing).
    """
    return (
        getattr(request.app.state, "audit_db_read", None)
        or getattr(request.app.state, "audit_db", None)
        or getattr(request.app.state, "db", None)
    )


def _flush_scope_writes(request: Request) -> None:
    """Drain the recorder's background queue so the newest writes are visible."""
    recorder = getattr(request.app.state, "scope_writes", None)
    if recorder is not None:
        try:
            recorder.flush(timeout=5.0)
        except Exception:
            pass  # best-effort — a stuck drain degrades to slightly-stale reads


@router.get("/file")
async def file_provenance(
    request: Request,
    path: str,
    limit: int = 20,
    offset: int = 0,
) -> dict:
    """Per-write provenance for one vault file, newest first.

    ``path`` is the LOGICAL vault path (``memory/summaries/week.md``,
    ``knowledge/ai/wiki/Some Article.md``) — the form VaultWriter records.
    Rule 20 shape: {path, items, total, has_more}; ``total`` is a true
    COUNT(*), and per-scope decision/activity lists carry their own true
    ``*_total`` alongside the capped slices.
    """
    if not path or not path.strip():
        raise HTTPException(status_code=422, detail="path is required")
    db = _audit_db(request)
    if db is None:
        return {"path": path, "items": [], "total": 0, "has_more": False}
    await asyncio.to_thread(_flush_scope_writes, request)
    return await build_file_provenance(db, path, limit=limit, offset=offset)
