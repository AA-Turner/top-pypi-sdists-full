"""Memory API — generate, read, search, and health-check memory files."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request

from agntspace.memory.pending import PendingMemoryConflict, resolve_pending_memory_path
from agntspace.vault.reader import dump_frontmatter, set_frontmatter_field

log = logging.getLogger(__name__)

router = APIRouter(prefix="/memory", tags=["memory"])


def _pending_path(request: Request, date: str) -> str:
    try:
        path = resolve_pending_memory_path(request.app.state.vault, date)
    except PendingMemoryConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if path is None:
        raise HTTPException(status_code=404, detail=f"No pending updates for {date}")
    return path


def _sql_journal_db(request: Request):
    """Return the live journal.db connection when the memory read-flip is opted
    in (``[storage] journal_backend = "sqlite"``), else ``None``.

    The single shared gate for every Phase-4 memory read-flip (mirrors
    ``wiki.py:_sql_articles_db``) — the opt-in condition lives in exactly one
    place. Each SQL helper returns the file endpoint's exact shape on success and
    ``None`` on a DB error, so the caller falls back to the file path.
    """
    settings = getattr(request.app.state, "settings", None)
    db = getattr(request.app.state, "journal_db", None)
    if db is not None and getattr(settings, "journal_backend", "files") == "sqlite":
        return db
    return None


def _pending_fetcher(request: Request):
    """Return an ``async (status) -> list[dict]`` that reads pending-memory rows
    from journal.db when the read-flip is on (falling back to the file path on a
    miss), else from the engine. Shared by ``/pending`` + ``/pending/history``."""
    _db = _sql_journal_db(request)

    async def _fetch(status: str) -> list[dict]:
        if _db is not None:
            from agntspace.infra.journal_db import sql_list_pending_memory
            rows = await sql_list_pending_memory(_db, status)
            if rows is not None:
                return rows
        return request.app.state.memory_engine.list_pending_memory(status=status)

    return _fetch


@router.post("/generate")
async def generate_daily_memory(request: Request, date: str | None = None) -> dict:
    """Generate daily memory file for a given date (defaults to today)."""
    engine = request.app.state.memory_engine
    return await engine.generate_daily_memory(date)


@router.get("/today")
async def get_today_memory(request: Request) -> dict:
    """Get today's memory file."""
    from agntspace.infra.timezone import local_today

    date = local_today()
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_read_daily_memory
        res = await sql_read_daily_memory(_db, date)
        if res is not None:
            return {"date": date, **res}
    content = request.app.state.memory_engine.read_daily_memory(date)
    return {"date": date, "content": content, "exists": content is not None}


@router.get("/dates")
async def list_memory_dates(request: Request, limit: int = 30) -> dict:
    """List dates that have memory files.

    Returns ``{items, total, has_more}`` per CLAUDE.md Rule 20.
    """
    rows = None
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_list_memory_dates
        rows = await sql_list_memory_dates(_db, limit=limit + 1)
    if rows is None:
        rows = request.app.state.memory_engine.list_memory_dates(limit=limit + 1)
    has_more = len(rows) > limit
    items = list(rows[:limit])
    return {"items": items, "total": len(items), "has_more": has_more}


@router.post("/compact")
async def compact_memory(request: Request, layer: str | None = None) -> dict:
    """Run layered memory compaction.

    If `layer` is specified (week/month/quarter/year/longterm), compact only that layer.
    If omitted, compacts all layers bottom-up and assembles MEMORY.md.
    """
    engine = request.app.state.memory_engine
    return await engine.compact_memory(layer=layer)


@router.get("/permanent/read")
async def get_permanent_memory(request: Request) -> dict:
    """Get MEMORY.md — assembled view from all summary layers."""
    vault = request.app.state.vault
    if vault.exists("memory/MEMORY.md"):
        doc = vault.read("memory/MEMORY.md")
        return {"content": doc.content, "exists": True}
    return {"content": None, "exists": False}


@router.get("/summaries")
async def list_summaries(request: Request) -> list[dict]:
    """List all memory summary layers with content and metadata."""
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_list_summaries
        res = await sql_list_summaries(_db)
        if res is not None:
            return res
    return await asyncio.to_thread(request.app.state.memory_engine.list_summaries)


@router.get("/summaries/{layer}")
async def get_summary(request: Request, layer: str) -> dict:
    """Get a specific memory summary layer (week/month/quarter/year/longterm)."""
    valid = ("week", "month", "quarter", "year", "longterm")
    if layer not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid layer. Must be one of: {', '.join(valid)}")
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_read_summary
        res = await sql_read_summary(_db, layer)
        if res is not None:
            return res
    return request.app.state.memory_engine.read_summary(layer)


# Memory archives: dated period files preserved alongside the rolling
# summary at each layer. ``week`` archives have format YYYY-Www
# (e.g. 2026-W15), ``month`` is YYYY-MM, ``quarter`` is YYYY-Qn,
# ``year`` is YYYY. ``longterm`` has no archive (single evolving file).
# These routes are the read surface; archive WRITES happen automatically
# as part of compaction in MemoryEngine._archive_periodic_summary.

_ARCHIVE_LAYERS = ("week", "month", "quarter", "year")  # arch:deterministic — locked by MemoryEngine's _archive_periodic_summary writer (longterm has no archives); structural enum, not strategy


@router.get("/archives/{layer}")
async def list_archives(request: Request, layer: str, limit: int = 100) -> dict:
    """List archived period files for a layer, newest first.

    ``longterm`` has no archives (single evolving file) — returns 400.
    Other invalid layers also return 400 to mirror ``/summaries/{layer}``.

    Returns ``{items, total, has_more}`` per Rule 20.
    """
    if layer not in _ARCHIVE_LAYERS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid layer for archives. Must be one of: {', '.join(_ARCHIVE_LAYERS)}",
        )
    rows = None
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_list_archives
        rows = await sql_list_archives(_db, layer)
    if rows is None:
        rows = request.app.state.memory_engine.list_archives(layer)
    # Cap defensively even though list_archives doesn't itself paginate.
    limit = max(1, min(limit, 1000))
    has_more = len(rows) > limit
    items = rows[:limit]
    return {"items": items, "total": len(items), "has_more": has_more}


@router.get("/archives/{layer}/{period}")
async def read_archive(request: Request, layer: str, period: str) -> dict:
    """Read a single archive file by layer + period label.

    Example: GET /memory/archives/week/2026-W15 →
    {layer, period, content, exists, date, model}

    Returns ``exists: false`` (200, not 404) when the archive is missing —
    matches the read_summary contract so the UI can render an empty state
    without error handling.
    """
    if layer not in _ARCHIVE_LAYERS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid layer for archives. Must be one of: {', '.join(_ARCHIVE_LAYERS)}",
        )
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_read_archive
        res = await sql_read_archive(_db, layer, period)
        if res is not None:
            return res
    return request.app.state.memory_engine.read_archive(layer, period)


@router.get("/pending")
async def list_pending_memory(request: Request, include_approved: bool = False) -> list[dict]:
    """List pending memory updates awaiting user approval.

    With ``include_approved=true``, also returns approved items so the
    UI can offer a "revert to pending" action.
    """
    _fetch = _pending_fetcher(request)
    items = await _fetch("pending")
    if include_approved:
        approved = await _fetch("approved")
        for a in approved:
            a["approved"] = True
        items.extend(approved)
    return items


@router.get("/pending/history")
async def list_memory_review_history(request: Request) -> list[dict]:
    """Return all memory review items with their status (pending, approved, rejected)."""
    _fetch = _pending_fetcher(request)
    result = []
    for status in ("pending", "approved", "rejected"):
        items = await _fetch(status)
        for item in items:
            item["status"] = status
        result.extend(items)
    # Sort by date descending
    result.sort(key=lambda x: x.get("date", ""), reverse=True)
    return result


@router.get("/review-history")
async def get_review_history(
    request: Request,
    surface: str | None = None,
    action: str | None = None,
    since: str | None = None,
    limit: int = 50,
) -> dict:
    """Query review history across all surfaces.

    Query params:
        surface: filter by surface (memory/reflection/dream/relationship)
        action: filter by action (approved/rejected/unapproved/restored/batch_approved/batch_confirmed)
        since: ISO timestamp lower bound
        limit: max results (default 50)
    """
    review_history = getattr(request.app.state, "review_history", None)
    if not review_history:
        return {"history": [], "count": 0}
    items = await review_history.query(surface=surface, action=action, since=since, limit=limit)
    return {"history": items, "count": len(items)}


@router.get("/review-history/stats")
async def get_review_history_stats(request: Request) -> dict:
    """Return aggregate review history stats by surface and action."""
    review_history = getattr(request.app.state, "review_history", None)
    if not review_history:
        return {"by_surface": {}, "total": 0}
    return await review_history.stats()


@router.get("/pending/{date}/content")
async def get_pending_content(request: Request, date: str) -> dict:
    """Return the raw content of a pending memory update for editing."""
    reader = request.app.state.vault
    pending_path = _pending_path(request, date)
    if not reader.exists(pending_path):
        raise HTTPException(status_code=404, detail=f"No pending updates for {date}")
    doc = reader.read(pending_path)
    return {"date": date, "content": doc.content or ""}


@router.post("/pending/{date}/approve")
async def approve_memory_updates(request: Request, date: str) -> dict:
    """Approve pending memory updates for a date → adds to MEMORY.md.

    If a JSON body with ``content`` is provided, the pending file is
    rewritten with the edited content before the normal approval flow
    runs.  This lets users edit-then-approve in one step.

    ``rejected_bullets`` (list of bullet lines) is the per-bullet veto:
    vetoed bullets are stripped from the approved content AND recorded in
    the corrections ledger as semantic tombstones, then the regeneration
    cascade is queued. Per-file approval with no per-bullet veto was the
    exact seam where the ABTB false memory entered permanent memory.
    """
    # If the user sent edited content, rewrite the pending file first
    try:
        body = await request.json()
    except Exception:
        body = {}
    edited = body.get("content") if isinstance(body, dict) else None
    vetoed_raw = body.get("rejected_bullets") if isinstance(body, dict) else None
    vetoed: list[str] = (
        [str(b).strip() for b in vetoed_raw if str(b).strip()]
        if isinstance(vetoed_raw, list) else []
    )

    reader = request.app.state.vault
    writer = request.app.state.vault_writer
    pending_path = _pending_path(request, date)

    if vetoed:
        # Vetoed bullets must NOT survive into the approved file — approved
        # files are re-injected into every future compaction as
        # user-confirmed facts. Strip server-side even when the client
        # already sent kept-only content (defense in depth).
        if not reader.exists(pending_path):
            raise HTTPException(status_code=404, detail=f"No pending updates for {date}")
        base = edited if edited is not None else (reader.read(pending_path).content or "")
        veto_set = set(vetoed)
        edited = "\n".join(ln for ln in base.split("\n") if ln.strip() not in veto_set)

    if edited is not None:
        if not reader.exists(pending_path):
            raise HTTPException(status_code=404, detail=f"No pending updates for {date}")
        doc = reader.read(pending_path)
        # Rebuild the file preserving frontmatter but replacing body
        await writer.awrite(pending_path, dump_frontmatter(doc.metadata or {}, edited),
                            trust_reason="memory_edited_before_approve")

    # Capture the pending file's correlation_id BEFORE approve_memory_updates
    # mutates the frontmatter (status pending→approved). Fed into the
    # evolution layer after approval so the corresponding run's posterior
    # gets the user's positive signal.
    _pending_corr_id = ""
    try:
        _pending = reader.read(_pending_path(request, date))
        _pending_corr_id = str((_pending.metadata or {}).get("correlation_id", ""))
    except Exception:
        pass

    engine = request.app.state.memory_engine
    approved = engine.approve_memory_updates(date)
    if not approved:
        raise HTTPException(status_code=404, detail=f"No pending updates for {date}")

    # Record feedback for relationship learning
    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.record_feedback("approval", f"Memory updates for {date}")

    review_history = getattr(request.app.state, "review_history", None)
    if review_history:
        await review_history.record("memory", date, "approved")

    # Evolution feedback loop — closes the cycle from user approval to
    # reflex posterior. Silently no-ops when no correlation_id is
    # stamped (legacy pending files) or no run matches (memory
    # consolidation hasn't migrated to invoke_skill yet).
    evolution = getattr(request.app.state, "evolution", None)
    if evolution is not None and _pending_corr_id:
        await evolution.record_feedback_by_correlation(_pending_corr_id, 1.0)

    # Per-bullet veto → corrections ledger (semantic tombstones) + cascade.
    corrections_added: list[dict] = []
    cascade_job_id: int | None = None
    if vetoed:
        from agntspace.infra.timezone import local_today
        from agntspace.memory.corrections import normalize_claim_from_bullet

        today = local_today()
        for bullet in vetoed:
            claim = normalize_claim_from_bullet(bullet)
            if not claim:
                continue
            entry = await asyncio.to_thread(engine.corrections.add, claim, "", date=today)
            corrections_added.append(entry)
        if corrections_added:
            await asyncio.to_thread(
                engine.strike_corrected_from_memory_md,
                [e["claim"] for e in corrections_added],
            )
            cascade_job_id = await _enqueue_correction_cascade(request)
            if activity:
                activity.log(
                    category="memory",
                    action="memory_corrected",
                    summary=(
                        f"User vetoed {len(corrections_added)} bullet(s) while "
                        f"approving memory updates for {date}"
                    ),
                    details={
                        "date": date,
                        "claims": [e["claim"] for e in corrections_added],
                        "cascade_job_id": cascade_job_id,
                    },
                    importance="high",
                )

    cascade_state = "not_needed"
    if corrections_added:
        cascade_state = "queued" if cascade_job_id is not None else "unavailable"
    return {
        "status": "approved",
        "date": date,
        "rejected_bullets": len(corrections_added),
        "cascade": cascade_state,
    }


@router.post("/pending/{date}/reject")
async def reject_memory_updates(request: Request, date: str) -> dict:
    """Reject pending memory updates for a date. Marks them as rejected."""
    reader = request.app.state.vault
    writer = request.app.state.vault_writer

    pending_path = _pending_path(request, date)
    if not reader.exists(pending_path):
        raise HTTPException(status_code=404, detail=f"No pending updates for {date}")

    try:
        body = await request.json()
    except Exception:
        body = {}
    reason = body.get("reason", "") if isinstance(body, dict) else ""

    # Mark as rejected. Rebuild the frontmatter through the YAML emitter —
    # NEVER string-interpolate the user's reason into the YAML block: a reason
    # containing quotes / ": " / a leading "- " corrupts the file and 500s
    # every later read (2026-07-14 pending-memory incident).
    doc = reader.read(pending_path)
    meta = dict(doc.metadata or {})
    meta["status"] = "rejected"
    if reason:
        meta["rejection_reason"] = reason
    content = dump_frontmatter(meta, doc.content or "")
    await writer.awrite(pending_path, content, trust_reason="memory_rejected")

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.record_feedback("rejection", f"Memory updates for {date}" + (f" — {reason}" if reason else ""))

    review_history = getattr(request.app.state, "review_history", None)
    if review_history:
        await review_history.record("memory", date, "rejected", reason=reason)

    # Evolution feedback loop — rejection signal (score 0.0).
    evolution = getattr(request.app.state, "evolution", None)
    pending_corr_id = str((doc.metadata or {}).get("correlation_id", ""))
    if evolution is not None and pending_corr_id:
        await evolution.record_feedback_by_correlation(pending_corr_id, 0.0)

    return {"status": "rejected", "date": date}


@router.post("/pending/{date}/unapprove")
async def unapprove_memory_updates(request: Request, date: str) -> dict:
    """Revert an approved memory update — marks it as pending again.

    Note: this does NOT remove the facts from MEMORY.md (that would require
    memory correction). It resets the pending file status so the user can
    review and decide again.
    """
    reader = request.app.state.vault
    writer = request.app.state.vault_writer

    pending_path = _pending_path(request, date)
    if not reader.exists(pending_path):
        raise HTTPException(status_code=404, detail=f"No pending updates for {date}")

    doc = reader.read(pending_path)
    # SET the field (see MemoryEngine.approve_memory_updates): a
    # `raw.replace("status: approved", ...)` wrote a quoted status back
    # unchanged behind "unapproved", and rewrote any fact containing the
    # literal.
    content = set_frontmatter_field(doc.raw, "status", "pending")
    await writer.awrite(pending_path, content, trust_reason="memory_unapproved")

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.log("memory", "unapproved", f"Memory updates for {date} reverted to pending",
                     importance="medium")

    review_history = getattr(request.app.state, "review_history", None)
    if review_history:
        await review_history.record("memory", date, "unapproved")

    return {"status": "unapproved", "date": date}


@router.get("/health")
async def memory_health(request: Request) -> dict:
    """Comprehensive memory health check.

    Returns metrics, issues detected, and an overall health score (0.0-1.0).
    """
    graph = request.app.state.knowledge_graph
    engine = request.app.state.memory_engine

    # Gather stats
    stats = graph.get_stats()
    spo = stats.get("spo", {})
    active = spo.get("active_triples", 0)
    decayed = spo.get("decayed_triples", 0)
    superseded = spo.get("superseded_triples", 0)
    total_triples = active + decayed + superseded

    # Detect orphaned entities (in registry but no active triples reference them)
    orphaned_entities: list[str] = []
    active_slugs: set[str] = set()
    for t in graph._triples:
        if t.get("status") == "active":
            active_slugs.add(t.get("subject", ""))
            obj = t.get("object")
            if obj:
                active_slugs.add(obj)
    for slug, ent in graph._registry.entities.items():
        if ent.get("status") != "decayed" and slug not in active_slugs:
            orphaned_entities.append(slug)

    # Detect orphaned triples (reference non-existent entities)
    orphaned_triples: list[int] = []
    entity_slugs = set(graph._registry.entities.keys())
    for t in graph._triples:
        if t.get("status") != "active":
            continue
        if t["subject"] not in entity_slugs or t.get("object") and t["object"] not in entity_slugs:
            orphaned_triples.append(t["id"])

    # Contradictions
    contradictions = graph.get_contradictions()

    # Daily memory coverage (last 7 days)
    dates = engine.list_memory_dates(limit=7)
    from datetime import timedelta

    from agntspace.infra.timezone import now_local
    expected_dates = [(now_local() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    missing_days = [d for d in expected_dates if d not in dates]

    # Compute health score
    issues: list[dict] = []
    score = 1.0

    if orphaned_entities:
        issues.append({"type": "orphaned_entities", "count": len(orphaned_entities), "severity": "low", "items": orphaned_entities[:10]})
        score -= min(0.1, len(orphaned_entities) * 0.01)

    if orphaned_triples:
        issues.append({"type": "orphaned_triples", "count": len(orphaned_triples), "severity": "medium", "items": orphaned_triples[:10]})
        score -= min(0.15, len(orphaned_triples) * 0.02)

    if contradictions:
        issues.append({"type": "contradictions", "count": len(contradictions), "severity": "medium", "items": contradictions[:5]})
        score -= min(0.15, len(contradictions) * 0.03)

    if missing_days:
        issues.append({"type": "missing_daily_memories", "count": len(missing_days), "severity": "low", "items": missing_days})
        score -= min(0.1, len(missing_days) * 0.02)

    stale_ratio = decayed / total_triples if total_triples else 0
    if stale_ratio > 0.5:
        issues.append({"type": "high_decay_ratio", "ratio": round(stale_ratio, 2), "severity": "medium"})
        score -= 0.1

    authority = spo.get("authority_breakdown", {})
    explicit_count = authority.get("explicit", 0)
    verification_ratio = explicit_count / active if active else 0
    if active > 10 and verification_ratio < 0.1:
        issues.append({"type": "low_verification_ratio", "ratio": round(verification_ratio, 2), "severity": "low"})
        score -= 0.05

    # Orphaned justification dependencies (justified_by refs to non-existent triples)
    all_triple_ids = {t["id"] for t in graph._triples}
    orphaned_deps = []
    for t in graph._triples:
        if t.get("status") != "active":
            continue
        for jb_id in t.get("justified_by", []):
            if jb_id not in all_triple_ids:
                orphaned_deps.append({"triple_id": t["id"], "missing": jb_id})
    if orphaned_deps:
        issues.append({
            "type": "orphaned_dependencies", "count": len(orphaned_deps),
            "severity": "high", "items": orphaned_deps[:10],
        })
        score -= min(0.2, len(orphaned_deps) * 0.03)

    score = max(0.0, round(score, 2))

    status = "healthy" if score >= 0.8 else "degraded" if score >= 0.5 else "critical"

    return {
        "status": status,
        "score": score,
        "stats": stats,
        "issues": issues,
        "summary": {
            "active_triples": active,
            "decayed_triples": decayed,
            "superseded_triples": superseded,
            "total_entities": spo.get("entities", 0),
            "orphaned_entities": len(orphaned_entities),
            "orphaned_triples": len(orphaned_triples),
            "contradictions": len(contradictions),
            "missing_daily_memories": len(missing_days),
            "stale_ratio": round(stale_ratio, 2),
            "verification_ratio": round(verification_ratio, 2),
        },
    }


@router.post("/health/repair")
async def memory_repair(request: Request) -> dict:
    """Auto-repair detected memory issues.

    - Removes orphaned triples (reference non-existent entities)
    - Runs decay evaluation
    - Resolves contradictions via authority ranking
    - Rebuilds graph indices
    """
    graph = request.app.state.knowledge_graph
    repaired: dict[str, int] = {}

    # 1. Remove orphaned triples (reference non-existent entities)
    entity_slugs = set(graph._registry.entities.keys())
    clean_triples = []
    removed_ids: set[int] = set()
    for t in graph._triples:
        if t.get("status") == "active":
            subj_ok = t["subject"] in entity_slugs
            obj_ok = not t.get("object") or t["object"] in entity_slugs
            if not (subj_ok and obj_ok):
                removed_ids.add(t["id"])
                continue
        clean_triples.append(t)
    graph._triples = clean_triples
    repaired["orphaned_triples_removed"] = len(removed_ids)

    # 1b. Clean orphaned justified_by references (triples whose justifications were removed)
    all_triple_ids = {t["id"] for t in graph._triples}
    deps_cleaned = 0
    for t in graph._triples:
        justified_by = t.get("justified_by", [])
        valid = [jb for jb in justified_by if jb in all_triple_ids]
        if len(valid) < len(justified_by):
            t["justified_by"] = valid
            deps_cleaned += 1
            # If an inferred triple lost ALL its justifications, mark uncertain
            if not valid and t.get("authority") == "inferred" and t.get("epistemic_status") not in ("verified", "superseded", "retracted"):
                t["epistemic_status"] = "uncertain"
    repaired["orphaned_dependencies_cleaned"] = deps_cleaned

    # 2. Run decay evaluation
    decay_result = graph.evaluate_decay()
    repaired["entities_decayed"] = decay_result["entities_decayed"]
    repaired["triples_decayed"] = decay_result["triples_decayed"]

    # 3. Resolve contradictions by marking lower-authority/confidence facts as superseded
    contradictions = graph.get_contradictions()
    resolved = 0
    for c in contradictions:
        existing = c.get("existing")
        incoming = c.get("incoming") or c.get("new")
        if not existing or not incoming:
            continue
        # Keep the higher-authority one
        auth_rank = {"explicit": 3, "system": 2, "inferred": 1}
        e_rank = auth_rank.get(existing.get("authority", "inferred"), 1)
        i_rank = auth_rank.get(incoming.get("authority", "inferred"), 1)
        loser_id = incoming["id"] if e_rank >= i_rank else existing["id"]
        for t in graph._triples:
            if t["id"] == loser_id and t["status"] == "active":
                t["status"] = "superseded"
                resolved += 1
                break
    repaired["contradictions_resolved"] = resolved

    # 4. Save and rebuild
    if resolved:
        graph._dirty = True
        graph.save()

    # Offload the sync rebuild off the event loop. A2 fix.
    await asyncio.to_thread(graph.build)
    repaired["graph_rebuilt"] = True

    log.info("Memory repair: %s", repaired)
    return {"repaired": repaired}


@router.post("/pending/batch-approve")
async def batch_approve_memory(request: Request) -> dict:
    """Batch approve pending memory updates.

    Body: ``{"dates": ["2026-04-15", "2026-04-16"]}``
    If ``dates`` is empty or omitted, approves ALL pending items.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
    dates = body.get("dates", []) if isinstance(body, dict) else []

    engine = request.app.state.memory_engine
    pending = engine.list_pending_memory(status="pending")

    if dates:
        pending = [p for p in pending if p.get("date") in dates]

    # Collect correlation_ids BEFORE approving (which rewrites frontmatter).
    reader = request.app.state.vault
    date_corr_ids: list[tuple[str, str]] = []
    for item in pending:
        date = item.get("date", "")
        if not date:
            continue
        try:
            _d = reader.read(_pending_path(request, date))
            cid = str((_d.metadata or {}).get("correlation_id", ""))
            if cid:
                date_corr_ids.append((date, cid))
        except Exception:
            pass

    approved = 0
    skipped = 0
    errors: list[str] = []
    approved_dates: list[str] = []

    for item in pending:
        date = item.get("date", "")
        try:
            ok = engine.approve_memory_updates(date)
            if ok:
                approved += 1
                approved_dates.append(date)
            else:
                skipped += 1
        except Exception as exc:
            errors.append(f"{date}: {exc}")

    # Record ONE batch feedback event
    activity = getattr(request.app.state, "activity_logger", None)
    if activity and approved:
        activity.record_feedback("approval", f"Batch approved {approved} memory updates")

    # Record in review history
    review_history = getattr(request.app.state, "review_history", None)
    if review_history and approved:
        await review_history.record(
            "memory", ",".join(approved_dates), "batch_approved",
            details={"approved": approved, "skipped": skipped},
        )

    # Evolution feedback — one positive signal per approved date whose
    # pending file had a correlation_id stamped.
    evolution = getattr(request.app.state, "evolution", None)
    if evolution is not None:
        for date, cid in date_corr_ids:
            if date in approved_dates:
                await evolution.record_feedback_by_correlation(cid, 1.0)

    return {"approved": approved, "skipped": skipped, "errors": errors}


# ── Retrieval quality (Session C / P2) — read-only diagnostics ──────────────
# GET (not POST): running the eval mutates no vault data; it's a measurement.
# Read-only ⇒ no contract gate, and no UI/workflow-test mandate (those guards
# target mutating routes). The CLI `agntspace memory-eval` calls this route.


@router.get("/retrieval-eval")
async def retrieval_eval(
    request: Request,
    top_k: int = 8,  # matches the C4 injection depth — eval what production shows
    max_cases: int = 25,
    scope: str = "all",
    abstention_floor: float | None = None,
) -> dict:
    """Score retrieval quality on this vault — the P1 measurability gate (G5).

    Runs the user's eval cases (memory-recall/config/eval-cases.yaml) — or, if
    none are authored, auto-generated name-recall sanity cases from the graph —
    through the SAME ``gather_ranked_memories`` retriever the live agent uses,
    and reports hit_rate / MRR / recall@1 (+ abstain_* for should-abstain
    negatives, C6). Unless overridden by the query param, the abstention floor
    is the LIVE injection floor from auto-injection.yaml, so abstain cases
    score exactly what production would have suppressed. Honest counts
    (Rule 20): reports how many cases were available vs actually evaluated.
    """
    from agntspace.memory.retrieval_eval import (
        generate_cases_from_graph,
        load_eval_cases,
        run_eval,
    )

    st = request.app.state
    graph = getattr(st, "knowledge_graph", None)
    agent = getattr(st, "agent", None)
    skill_loader = getattr(agent, "_skill_loader", None) if agent else None

    floor = abstention_floor
    if floor is None and agent is not None:
        try:
            raw_floor = agent._auto_injection_config().get("min_attention_score", 0)  # noqa: SLF001
            if isinstance(raw_floor, (int, float)) and raw_floor > 0:
                floor = float(raw_floor)
        except Exception:
            floor = None

    _settings = getattr(st, "settings", None)
    cases = load_eval_cases(skill_loader,
                            vault_root=getattr(_settings, "root_dir", None))
    case_source = "user"
    if not cases:
        cases = generate_cases_from_graph(graph, max_cases=max_cases)
        case_source = "auto:graph-name-recall"
    cases_available = len(cases)
    cases = cases[:max_cases]

    _reader = getattr(st, "vault", None)
    report = await run_eval(
        cases,
        knowledge_graph=graph,
        vault_search=getattr(st, "vault_search", None),
        vault_embeddings=getattr(st, "vault_embeddings", None),
        memory_engine=getattr(st, "memory_engine", None),
        top_k=top_k,
        scope=scope,
        abstention_floor=floor,
        # C7/C5 — same fusion profile + recency hook production uses.
        skill_loader=skill_loader,
        vault_root=getattr(_settings, "root_dir", None),
        path_mtime=getattr(_reader, "file_mtime", None) if _reader else None,
    )
    out = report.to_dict()
    out["case_source"] = case_source
    out["cases_available"] = cases_available  # Rule 20: true total, pre-cap
    out["evaluated"] = report.total
    out["abstention_floor"] = floor
    return out


@router.get("/retrieval-trace")
async def retrieval_trace(request: Request) -> dict:
    """Return the last per-turn auto-injection trace — what `# Relevant
    Memories` were surfaced for the most recent chat turn, with scores +
    signal breakdown. ``trace`` is null until the first auto-injecting turn."""
    agent = getattr(request.app.state, "agent", None)
    from agntspace.security.vault_privacy import strict_enabled
    if strict_enabled(getattr(getattr(request.app.state, "contract", None), "rules", None)):
        return {"trace": None}
    return {"trace": getattr(agent, "_last_retrieval_trace", None) if agent else None}


# ── User corrections ledger (memory/corrections.md) ─────────────────────────
# The durable half of the correction loop: append-only semantic tombstones
# read by every compaction (never-restate clause + deterministic post-filter),
# plus a work-queue regeneration cascade that rebuilds all layers bottom-up.


async def _enqueue_correction_cascade(request: Request) -> int | None:
    """Queue the full bottom-up recompaction (wq job ``memory_correction_cascade``).

    The payload is constant on purpose: WorkQueue dedups pending jobs on
    (job_type, payload), so a burst of corrections coalesces into ONE rebuild.
    Returns the job id, or None when the queue is unavailable / enqueue
    failed — callers surface that in the response (never silently, PRD P9).
    """
    wq = getattr(request.app.state, "work_queue", None)
    if wq is None:
        return None
    try:
        return await wq.enqueue("memory_correction_cascade", {"reason": "user_correction"})
    except Exception:
        log.warning("Correction cascade enqueue failed", exc_info=True)
        return None


@router.get("/corrections")
async def list_memory_corrections(
    request: Request, limit: int = 100, include_retracted: bool = False,
) -> dict:
    """List user memory corrections (semantic tombstones), newest first.

    Returns ``{items, total, has_more}`` per Rule 20 — ``total`` is the true
    pre-slice count of the filtered set.
    """
    engine = request.app.state.memory_engine
    entries = await asyncio.to_thread(engine.corrections.list_entries, include_retracted)
    items_all = [e.to_dict() for e in reversed(entries)]  # newest first
    # /calibrate (ARMS Phase 5): the memories a correction was linked to and
    # the skill it noted a fix on.
    calibrations = getattr(request.app.state, "calibrations", None)
    if calibrations is not None:
        try:
            linked = await calibrations.by_correction()
        except Exception:
            log.debug("calibrations unavailable for the corrections list", exc_info=True)
            linked = {}
        for item in items_all:
            item["calibration"] = linked.get(item["id"])
    total = len(items_all)
    limit = max(1, min(limit, 1000))
    return {"items": items_all[:limit], "total": total, "has_more": total > limit}


@router.post("/corrections")
async def add_memory_correction(request: Request) -> dict:
    """Record a user correction: a claim marked NOT TRUE (+ optional truth).

    Body: ``{"claim": "...", "truth": "..."}``. Appends to the append-only
    ledger, immediately strikes matching lines from MEMORY.md (the view the
    agent reads next turn), and enqueues the regeneration cascade that
    rebuilds every summary layer with the tombstone active.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
    claim = str(body.get("claim") or "").strip() if isinstance(body, dict) else ""
    truth = str(body.get("truth") or "").strip() if isinstance(body, dict) else ""
    if not claim:
        raise HTTPException(status_code=422, detail="claim is required")

    from agntspace.memory.calibrate import record_correction

    engine = request.app.state.memory_engine
    recorded = await record_correction(engine, getattr(request.app.state, "work_queue", None), claim, truth)
    entry, struck, cascade_job_id = recorded["entry"], recorded["struck"], recorded["cascade_job_id"]

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.log(
            category="memory",
            action="memory_corrected",
            summary=f"User corrected a false memory: NOT TRUE: {entry['claim'][:120]}",
            details={
                "correction_id": entry["id"],
                "claim": entry["claim"],
                "truth": entry["truth"],
                "created": entry["created"],
                "memory_md_lines_struck": struck,
                "cascade_job_id": cascade_job_id,
            },
            importance="high",
        )

    return {
        "status": "recorded" if entry["created"] else "already_recorded",
        "correction": entry,
        "memory_md_lines_struck": struck,
        "cascade": "queued" if cascade_job_id is not None else "unavailable",
        "cascade_job_id": cascade_job_id,
    }


@router.post("/calibrations")
async def calibrate_memory(request: Request) -> dict:
    """One correction, three places (ARMS Phase 5, the same action as
    ``/calibrate`` in the chat): the corrections ledger, links to the memory
    files that state the wrong claim, and a fix parked on the skill it belongs
    to (``skill`` names it; otherwise the closest skill by meaning, if close
    enough). Body: ``{"claim", "truth"?, "skill"?}``."""
    from agntspace.memory import calibrate as cal

    try:
        body = await request.json()
    except Exception:
        body = {}
    body = body if isinstance(body, dict) else {}
    state = request.app.state
    skills = getattr(state, "skills", None)
    skill = str(body.get("skill") or "").strip()
    if skill and (skills is None or skills.get_skill(skill) is None):
        raise HTTPException(status_code=404, detail={"reason": "unknown_skill", "skill": skill})
    store = getattr(state, "calibrations", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"reason": "calibrations_unavailable"})
    search = getattr(getattr(state, "agent", None), "_tool_executor", None)
    try:
        result = await cal.calibrate(
            cfg=cal.load_config(skills), engine=getattr(state, "memory_engine", None),
            work_queue=getattr(state, "work_queue", None), search=getattr(search, "_search", None),
            skills=skills, notes=getattr(state, "skill_notes", None), store=store,
            claim=str(body.get("claim") or ""), truth=str(body.get("truth") or ""), skill=skill,
        )
    except cal.CalibrationError as exc:
        raise HTTPException(status_code=422, detail=exc.reason) from exc
    activity = getattr(state, "activity_logger", None)
    if activity:
        activity.log(
            category="memory",
            action="memory_calibrated",
            summary=f"Calibrated: NOT TRUE: {result['claim'][:120]}",
            details={k: result[k] for k in ("correction_id", "claim", "truth", "skill", "skill_match", "note_id")}
            | {"linked_memories": len(result["linked_memories"])},
            importance="high",
        )
        request.state.activity_recorded = True
    return result


@router.post("/corrections/{correction_id}/retract")
async def retract_memory_correction(request: Request, correction_id: str) -> dict:
    """Retract a correction (append-only — adds a retraction line).

    The claim may reappear in future compactions once retracted; no cascade
    is queued (nothing needs removing from the layers).
    """
    from agntspace.infra.timezone import local_today

    engine = request.app.state.memory_engine
    ok = await asyncio.to_thread(engine.corrections.retract, correction_id, date=local_today())
    if not ok:
        raise HTTPException(status_code=404, detail=f"No active correction {correction_id!r}")

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.log(
            category="memory",
            action="memory_correction_retracted",
            summary=f"User retracted memory correction {correction_id}",
            details={"correction_id": correction_id},
            importance="medium",
        )
    return {"status": "retracted", "id": correction_id}


@router.put("/summaries/{layer}")
async def edit_summary(request: Request, layer: str) -> dict:
    """Apply a user's manual edit to a memory summary layer.

    Writes through VaultWriter so the journal.db mirror stays in sync.
    NOT durable across compactions by itself — the response says so, and
    the UI offers the corrections flow for durable removals.
    """
    valid = ("week", "month", "quarter", "year", "longterm")
    if layer not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid layer. Must be one of: {', '.join(valid)}")
    try:
        body = await request.json()
    except Exception:
        body = {}
    content = body.get("content") if isinstance(body, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise HTTPException(status_code=422, detail="content is required")

    engine = request.app.state.memory_engine
    try:
        result = await asyncio.to_thread(engine.user_edit_summary, layer, content)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"No {layer} summary exists yet") from None

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.log(
            category="memory",
            action="memory_summary_edited",
            summary=f"User edited the {layer} memory summary",
            details={"layer": layer, "chars": len(content)},
            importance="medium",
        )
    return {"status": "saved", "durable": False, **result}


# Wildcard route LAST — must be after all specific paths.
# Regex constrains to YYYY-MM-DD so it won't swallow named sub-routes
# like /memory/affective-map or /memory/dream-review that live on other routers.
@router.get("/{date:path}")
async def get_memory(request: Request, date: str) -> dict:
    """Get memory file for a specific date (YYYY-MM-DD)."""
    import re
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise HTTPException(status_code=400, detail=f"Invalid date format: {date!r} — expected YYYY-MM-DD")
    _db = _sql_journal_db(request)
    if _db is not None:
        from agntspace.infra.journal_db import sql_read_daily_memory
        res = await sql_read_daily_memory(_db, date)
        if res is not None:
            return {"date": date, **res}
    content = request.app.state.memory_engine.read_daily_memory(date)
    return {"date": date, "content": content, "exists": content is not None}
