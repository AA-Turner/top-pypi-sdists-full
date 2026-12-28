"""Knowledge graph API — query entities, traverse connections, SPO triples, visualize."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/graph", tags=["graph"])


# ── Entity-resolution audit helpers (Rule #13: every merge is observable) ──
#
# Every successful destructive merge emits three records:
#   1. ``entity_resolution_audit`` row — captures the BEFORE state so
#      ``unmerge_entities`` can reverse it
#   2. ``decision_log`` entry — actor=user, action_type=entity_merged
#   3. activity_logger event — category=knowledge, importance=medium
#
# Both 2 and 3 are non-fatal: a broken decision/activity logger never blocks
# the merge or audit. The audit row itself is the load-bearing reversibility
# anchor; if it fails to persist, the merge result still includes the
# ``audit_id=0`` sentinel so the UI can warn the user.


async def _record_merge_audit(
    request: Request,
    result: dict,
    *,
    triggered_by: str = "api_user",
    source: str = "user_initiated",
) -> int:
    """Persist audit row + emit decision/activity for a successful merge.

    Returns the audit_id (0 when the audit log isn't wired or the merge
    result is missing the required snapshot fields).
    """
    if not result.get("merged"):
        return 0

    audit_log = getattr(request.app.state, "entity_audit", None)
    snapshot = result.get("removed_snapshot") or {}
    if not audit_log or not snapshot.get("canonical_name"):
        return 0

    kept_slug = result.get("slug_keep", "")
    removed_slug = result.get("slug_remove", "")
    repointed_ids = list(result.get("repointed_triple_ids", []) or [])
    aliases = list(snapshot.get("aliases", []) or [])

    try:
        audit_id = await audit_log.record(
            kept_slug=kept_slug,
            removed_slug=removed_slug,
            removed_canonical_name=snapshot.get("canonical_name", ""),
            removed_entity_type=snapshot.get("entity_type", "") or "",
            removed_aliases=aliases,
            repointed_triple_ids=repointed_ids,
            source=source,
            evidence={"removed_entity": snapshot},
        )
    except Exception:
        log.exception("Failed to record entity_resolution_audit row")
        return 0

    decisions = getattr(request.app.state, "decisions", None)
    if decisions is not None:
        try:
            await decisions.record(
                actor="user",
                action_type="entity_merged",
                action_target=f"{removed_slug} -> {kept_slug}",
                contract_action="merge_entities",
                contract_result="allowed",
                triggered_by=triggered_by,
                rationale=f"User merged entity via {triggered_by}",
                details={
                    "audit_id": audit_id,
                    "kept_slug": kept_slug,
                    "removed_slug": removed_slug,
                    "triples_repointed": result.get("triples_repointed", 0),
                    "aliases_inherited": aliases,
                    "source": source,
                },
            )
        except Exception:
            log.debug("merge decision record failed", exc_info=True)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "knowledge",
                "entity_merged",
                f"Merged '{snapshot.get('canonical_name', removed_slug)}' into '{kept_slug}'",
                {
                    "audit_id": audit_id,
                    "kept_slug": kept_slug,
                    "removed_slug": removed_slug,
                    "triples_repointed": result.get("triples_repointed", 0),
                },
                importance="medium",
            )
        except Exception:
            log.debug("merge activity log failed", exc_info=True)

    return audit_id


async def _record_unmerge_event(
    request: Request,
    audit: dict,
    unmerge_result: dict,
    *,
    triggered_by: str = "api_user",
) -> None:
    """Emit decision + activity events for a successful unmerge.

    Audit row's ``retracted_at`` is set by the route handler (via
    ``audit_log.mark_retracted``) — this helper only handles the parallel
    decision + activity records. Non-fatal on every path.
    """
    kept_slug = audit.get("kept_slug", "")
    removed_slug = audit.get("removed_slug", "")
    audit_id = audit.get("id", 0)
    canonical = audit.get("removed_canonical_name") or removed_slug

    decisions = getattr(request.app.state, "decisions", None)
    if decisions is not None:
        try:
            await decisions.record(
                actor="user",
                action_type="entity_unmerged",
                action_target=f"{kept_slug} -> {removed_slug}",
                contract_action="unmerge_entities",
                contract_result="allowed",
                triggered_by=triggered_by,
                rationale=f"User retracted merge audit_id={audit_id}",
                details={
                    "audit_id": audit_id,
                    "kept_slug": kept_slug,
                    "removed_slug": removed_slug,
                    "triples_restored": unmerge_result.get("triples_restored", 0),
                    "triples_missing": unmerge_result.get("triples_missing", 0),
                    "warnings": list(unmerge_result.get("warnings", []) or []),
                },
            )
        except Exception:
            log.debug("unmerge decision record failed", exc_info=True)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "knowledge",
                "entity_unmerged",
                f"Resurrected '{canonical}' from '{kept_slug}' (audit_id={audit_id})",
                {
                    "audit_id": audit_id,
                    "kept_slug": kept_slug,
                    "removed_slug": removed_slug,
                    "triples_restored": unmerge_result.get("triples_restored", 0),
                    "triples_missing": unmerge_result.get("triples_missing", 0),
                },
                importance="medium",
            )
        except Exception:
            log.debug("unmerge activity log failed", exc_info=True)


def _cap_graph_by_degree(data: dict, cap: int) -> dict:
    """Trim graph data to the top-``cap`` nodes by connection count + the edges
    among them. Pure — returns a new dict, never mutates the cached payload.

    Rendering the whole ~6-9k-node graph produces an unreadable hairball plus a
    giant orphan ring regardless of renderer; showing the highest-degree hubs is
    the layout fix (tasks/plan-graph-refactor.md A3). Carries truthful
    ``total_node_count`` / ``total_edge_count`` + ``capped`` so the UI can show
    "top N of M" instead of a silent cap (Rule 20).
    """
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    total_nodes = len(nodes)
    total_edges = len(edges)
    if total_nodes <= cap:
        return {**data, "total_node_count": total_nodes,
                "total_edge_count": total_edges, "capped": False}
    top = sorted(nodes, key=lambda n: n.get("connections", 0), reverse=True)[:cap]
    kept = {n["id"] for n in top}
    kept_edges = [e for e in edges
                  if e.get("source") in kept and e.get("target") in kept]
    return {
        "nodes": top,
        "edges": kept_edges,
        "node_count": len(top),
        "edge_count": len(kept_edges),
        "total_node_count": total_nodes,
        "total_edge_count": total_edges,
        "capped": True,
    }


@router.get("")
async def get_graph(request: Request, cap: int = 0, stale: int = 0) -> dict:
    """Get graph data for UI visualization (nodes + edges).

    ``cap`` (optional, >0): return only the top-``cap`` nodes by degree (the
    meaningful hubs) + the edges among them, with truthful
    ``total_node_count`` / ``total_edge_count`` + ``capped`` (Rule 20). The UI
    passes a cap so ForceAtlas2 lays out a readable hub set instead of the full
    hairball. ``cap=0`` (default) returns the full graph (back-compat).
    """
    graph = request.app.state.knowledge_graph
    # Full-graph serialization is sync CPU work (large vaults: thousands of
    # nodes/edges). Offload so a graph poll never blocks the event loop /
    # chat WebSocket. Warm-cache hits return fast; cold computes are the
    # ones that must not stall the loop. A2 fix (tasks/plan-graph-refactor.md).
    data = await asyncio.to_thread(lambda: graph.get_graph_data(allow_stale=bool(stale)))
    if cap and cap > 0:
        data = _cap_graph_by_degree(data, cap)
    return data


@router.get("/stats")
async def graph_stats(request: Request) -> dict:
    """Get graph statistics including SPO triple data."""
    graph = request.app.state.knowledge_graph
    # Sync O(N+T) scan when cold — offload off the event loop. A2 fix.
    return await asyncio.to_thread(graph.get_stats)


@router.post("/build")
async def rebuild_graph(
    request: Request,
    wait: bool = True,
) -> dict:
    """Force a full rebuild of the knowledge graph from vault files.

    Phase 6 — explicitly forces ``force_full=True`` so this endpoint
    keeps its historical "rebuild from scratch" semantics. For the
    cheap incremental path (typically used after a normal restart) hit
    ``POST /api/graph/refresh`` instead.

    Phase 2 of the process split (2026-05-12): routes through the
    shared work queue when wired. ``?wait=true`` (default) returns
    the resolved result inline; ``?wait=false`` returns
    ``{job_id, status_url}`` for clients ready to poll. The 25-minute
    rebuild timeout matches the long-tail observed on heavy vaults.

    Use cases for force-full:
    - After a bulk vault import / migration
    - When the wiki-link graph or article-entities cross-references look
      stale (rare — Phase 4 keeps them in sync automatically)
    - When the build_index or wikilink_index has been deleted manually
    - To recover from any divergence between the persisted state and
      the on-disk vault
    """

    import asyncio  # noqa: PLC0415

    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        # Bare apps: run inline on the event loop's default executor.
        # graph.build is sync CPU-bound — wrap in to_thread so we
        # don't starve other requests during the rebuild.
        graph = request.app.state.knowledge_graph
        edges = await asyncio.to_thread(graph.build, force_full=True)
        return {
            "rebuilt": True,
            "edges": edges,
            "summary": dict(graph._last_build_summary),  # noqa: SLF001
        }

    job_id = await work_queue.enqueue(
        "graph_rebuild", {"force_full": True}, deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=1800)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"graph rebuild timed out — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "graph rebuild failed").strip()[:500],
    )


@router.post("/refresh")
async def refresh_graph(request: Request) -> dict:
    """Run an incremental graph build (mode chosen automatically).

    Phase 6 — explicit incremental trigger. The mode is picked by the
    same heuristics ``build()`` uses on server boot: incremental when
    the persisted indices are usable, otherwise a full rebuild. The
    response ``summary`` field carries the mode + delta counters so the
    caller can verify what actually happened.

    Use this from the UI's "rebuild graph" button on a normal day —
    it's typically <10s on a vault that's been steady.
    """
    graph = request.app.state.knowledge_graph
    # build() is sync CPU-bound — offload so the incremental rebuild doesn't
    # block every other request for its duration (matches /build's pattern).
    # A2 fix (tasks/plan-graph-refactor.md).
    edges = await asyncio.to_thread(graph.build, force_full=False)
    return {
        "refreshed": True,
        "edges": edges,
        "summary": dict(graph._last_build_summary),
    }


@router.post("/rebuild-registry")
async def rebuild_registry(request: Request) -> dict:
    """Rebuild the entity registry from scanned file frontmatter.

    Walks knowledge dirs, reads frontmatter from each markdown file, and
    populates the registry with entities (title + entity_type + aliases).
    Use this to recover after entities.json has been wiped or to backfill
    entities from existing wiki/agent/skill pages.
    """
    graph = request.app.state.knowledge_graph
    # Both calls are sync CPU/IO-bound (file scan + full build) — offload so
    # the registry rebuild doesn't block the event loop. A2 fix.
    added = await asyncio.to_thread(graph.rebuild_registry_from_files)
    # Rebuild the wikilink/SPO graph so the new entities canonicalize wikilinks
    edges = await asyncio.to_thread(graph.build)
    return {
        "rebuilt": True,
        "entities_registered": added,
        "edges": edges,
        "total_entities": len(graph._registry.entities),
    }


async def _resync_graph_sqlite(request: Request, graph) -> None:
    """Re-materialize graph.db from the graph's current in-memory state.

    sweep/unsweep mutate triple + entity status and force-save to JSON, but the
    graph.db resync is coupled to the coalescing flusher (which a force-save
    bypasses). With ``graph_backend=sqlite`` the boot reloads triples FROM
    graph.db — so without this explicit resync the retractions vanish on the
    next restart (2026-07-06 epistemic audit: the exact reason sweep_junk
    "didn't survive a rebuild"). No-op when the SQL sink isn't wired
    (backend=json / tests).
    """
    sink = getattr(request.app.state, "graph_sqlite_sink", None)
    if sink is None:
        return
    try:
        ents, trips = graph.snapshot_for_sqlite()
    except Exception:
        log.warning("graph.db resync snapshot raced a mutation; skipping", exc_info=True)
        return
    report = await asyncio.to_thread(sink.sync_from, ents, trips)
    ok = bool(report.get("ok"))
    # G1a: force-save under SQL-primary leaves pending until the sink acks.
    if hasattr(graph, "acknowledge_sqlite_persist"):
        await asyncio.to_thread(graph.acknowledge_sqlite_persist, ok)
    if not ok:
        log.warning("graph.db explicit resync failed — pending kept for retry")
        return
    # SQL-primary (2026-08-23): refresh the JSON export from graph.db so the
    # on-disk mirror carries the union across processes, not this one's slice.
    if hasattr(graph, "export_json_from_sqlite"):
        await asyncio.to_thread(graph.export_json_from_sqlite)


async def _update_entity_in_sqlite(request: Request, graph, slug: str) -> None:
    """Targeted single-entity graph.db update for a POINT mutation (retype).

    ``_resync_graph_sqlite`` re-materializes the WHOLE graph — O(graph), 30-80s
    on a large vault, and ×3 under a sibling broadcast. A single entity_type
    change only needs its one row rewritten, so route point mutations here.
    No-op when the SQL sink isn't wired (backend=json / tests) or the entity
    vanished. Fail-soft inside ``sink.update_entity`` (next full sync heals).
    """
    sink = getattr(request.app.state, "graph_sqlite_sink", None)
    if sink is None:
        return
    ent = graph.registry.get(slug)
    if ent is None:
        return
    await asyncio.to_thread(sink.update_entity, slug, ent)


async def _broadcast_to_siblings(
    request: Request,
    path: str,
    params: dict[str, str],
    *,
    ok_statuses: tuple[int, ...] = (200,),
) -> list[dict]:
    """Replay a graph mutation on the sibling processes of a multiplexed
    deploy so their in-memory graphs converge with this one.

    2026-07-06 audit ROOT CAUSE of "cleanup doesn't survive restart": the
    ``start-all`` deployment runs three processes (web / worker / scheduler),
    each with its OWN in-memory graph and its OWN save-flusher that
    re-materializes the WHOLE shared graph.db from its own state. A mutation
    on one process is clobbered by the others' flushers (worker runs ingest,
    scheduler runs dreams, so they go dirty and rewrite graph.db from their
    stale state). Converging ALL processes' in-memory graphs is the fix:
    after the web process mutates, replay the SAME call on the siblings so
    no flusher can write the removed state back. Best-effort — the request
    arrives on the web (base) port and siblings sit at base+1 / base+2 by
    ``start-all`` convention; a singleton deploy or custom ports simply
    receive nothing (degrades to single-process, no harm). Callers MUST pass
    ``broadcast=false`` in ``params`` so the fan-out cannot loop, and any
    shared-DISK side effect (prose cascade, audit artifacts) must be
    disabled in the replayed params — siblings converge MEMORY, the disk
    was already handled once.
    """
    own = request.url.port
    if not own:
        return []
    import httpx
    out: list[dict] = []
    async with httpx.AsyncClient(timeout=150.0) as client:
        for port in (own + 1, own + 2):  # worker, scheduler (start-all convention)
            try:
                resp = await client.post(
                    f"http://127.0.0.1:{port}{path}", params=params,
                )
                out.append({"port": port, "ok": resp.status_code in ok_statuses})
            except Exception:
                out.append({"port": port, "ok": False})  # sibling absent / custom port
    return out


async def _broadcast_sweep_to_siblings(request: Request) -> list[dict]:
    """Fan a real sweep out to the siblings — see ``_broadcast_to_siblings``."""
    return await _broadcast_to_siblings(
        request, "/api/graph/sweep-junk",
        {"dry_run": "false", "broadcast": "false"},
    )


@router.post("/sweep-junk")
async def sweep_junk(request: Request, dry_run: bool = True, broadcast: bool = True) -> dict:
    """Reversibly clean audit-identified noise from the graph.

    ``dry_run=true`` (default) returns per-class counts without mutating.
    ``dry_run=false`` retracts malformed/junk edges + cleans dirty entity
    names, persists, and writes a reversal audit artifact. Reverse via
    ``POST /api/graph/unsweep-junk``. See KnowledgeGraph.sweep_junk.

    ``broadcast`` (default true) fans a real sweep out to the sibling processes
    of a multiplexed deployment so the cleanup survives a restart — see
    ``_broadcast_sweep_to_siblings``. Internal sibling calls set it false.
    """
    graph = request.app.state.knowledge_graph
    result = graph.sweep_junk(dry_run=dry_run)
    if not dry_run:
        # Force the graph.db mirror to match (backend=sqlite loads from it).
        await _resync_graph_sqlite(request, graph)
        # Converge sibling processes so their flushers can't clobber the sweep.
        if broadcast:
            result["siblings"] = await _broadcast_sweep_to_siblings(request)
    return result


class UnsweepRequest(BaseModel):
    audit_path: str


@router.post("/unsweep-junk")
async def unsweep_junk(request: Request, body: UnsweepRequest) -> dict:
    """Reverse a prior sweep from its audit artifact path."""
    graph = request.app.state.knowledge_graph
    result = graph.unsweep_junk(body.audit_path)
    await _resync_graph_sqlite(request, graph)
    return result


class RetypeRequest(BaseModel):
    new_type: str
    reason: str = ""


async def _broadcast_retype_to_siblings(
    request: Request, slug: str, new_type: str, reason: str
) -> list[dict]:
    """Replay an entity retype on the sibling processes of a multiplexed deploy.

    Same durability problem as ``_broadcast_sweep_to_siblings``: each of the
    three ``start-all`` processes owns an in-memory registry + a flusher that
    re-materializes graph.db's ``entities`` from its own state, so a retype on
    the web process alone gets clobbered by a sibling's stale-type flush.
    Best-effort; ``broadcast=false`` on the sibling call stops the fan-out from
    looping. Singleton / custom-port deploys simply receive nothing.
    """
    own = request.url.port
    if not own:
        return []
    import httpx

    async def _one(port: int) -> dict:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"http://127.0.0.1:{port}/api/graph/entity/{slug}/retype",
                    params={"broadcast": "false"},
                    json={"new_type": new_type, "reason": reason},
                )
                return {"port": port, "ok": resp.status_code == 200}
        except Exception:
            return {"port": port, "ok": False}  # sibling absent / custom port

    # PARALLEL, not sequential — the siblings' targeted writes may briefly
    # contend on the graph.db lock with a background full-flush, so serial calls
    # summed to 30-80s. gather bounds the wall-clock to the slowest single call.
    return list(await asyncio.gather(_one(own + 1), _one(own + 2)))


@router.post("/entity/{slug}/retype")
async def retype_entity(
    request: Request, slug: str, body: RetypeRequest, broadcast: bool = True
) -> dict:
    """Correct an entity's type — the reversible fix for the write-once
    ``entity_type`` (2026-07-06 audit Phase 1b).

    The pre-2026-05-01 compile person-default bug froze ~210 entities as
    ``person`` (dam failures, sailboats, Swedish common nouns, citations) and
    the merge path is write-once, so there was NO correction anywhere. This is
    that path. Accepts an exact slug OR a name/alias (mirror of the merge
    route). Persists to graph.db and — on a multiplexed deploy — broadcasts to
    the sibling processes so the change survives a restart. Reversible: retype
    back to the old type (the prior type is in the entity's ``retype_log``).
    """
    graph = request.app.state.knowledge_graph
    reg = graph.registry
    target = slug if reg.get(slug) is not None else (reg.resolve(slug) or slug)
    result = reg.retype_entity(target, body.new_type, reason=body.reason)
    if result is None:
        return {"retyped": False, "error": f"Entity '{slug}' not found"}

    if result["changed"]:
        # This process's IN-MEMORY registry is already corrected — it is the read
        # source for this process, so the change is effective immediately.
        # Persist DURABLY via the graph's NORMAL save path: mark it dirty so the
        # periodic flusher (flush_pending_save -> _resync_graph_db_sqlite)
        # re-materializes the entity into graph.db (the backend=sqlite source of
        # truth) — the SAME durability path every other graph mutation rides.
        graph._dirty = True  # noqa: SLF001

        # AWAIT only the targeted single-row graph.db write, and only with a
        # SHORT (3s) busy_timeout: it gives prompt + confirmable persistence to
        # the source of truth when uncontended, and FAILS FAST (backstop covers
        # it) rather than blocking the response for the full 30s busy_timeout
        # when a sibling full-flush holds the write lock. So the response is
        # bounded at ~3s even under the pre-existing multi-process contention.
        await _update_entity_in_sqlite(request, graph, target)

        # Everything else is BACKGROUNDED — reg.save (a 2.5 MB entities.json
        # export; graph.db above is the real source of truth), the decisions
        # audit row, and the sibling in-memory refresh are all non-critical for
        # reporting an already-applied change and each can stall for seconds
        # under shared-SQLite contention.
        async def _persist_retype_tail() -> None:
            try:
                await asyncio.to_thread(reg.save)
            except Exception:
                log.debug("retype reg.save failed (dirty-flag flush heals)", exc_info=True)
            decisions = getattr(request.app.state, "decisions", None)
            if decisions is not None:
                try:
                    await decisions.record(
                        actor="user",
                        action_type="entity_retyped",
                        action_target=f"{target}: {result['old_type']} -> {result['new_type']}",
                        contract_action="retype_entity",
                        contract_result="allowed",
                        triggered_by="api_user:entity_retype",
                        rationale=(
                            body.reason
                            or f"User retyped {target} from {result['old_type']} to {result['new_type']}"
                        ),
                        details=result,
                    )
                except Exception:
                    log.debug("retype decision record failed", exc_info=True)
            if broadcast:
                await _broadcast_retype_to_siblings(
                    request, target, result["new_type"], body.reason
                )

        asyncio.create_task(_persist_retype_tail())
        result["siblings"] = "dispatched" if broadcast else "skipped"

        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            try:
                activity.log(
                    "user_override",
                    "entity_retyped",
                    f"Changed '{result['name']}' from {result['old_type']} to {result['new_type']}",
                    result,
                    importance="medium",
                )
            except Exception:
                log.debug("retype activity log failed", exc_info=True)

    return {"retyped": result["changed"], **result}


def _strict(request: Request) -> bool:
    from agntspace.security.vault_privacy import strict_enabled
    return strict_enabled(getattr(getattr(request.app.state, "contract", None), "rules", None))


@router.get("/entity/{entity}")
async def get_entity(request: Request, entity: str, depth: int = 2) -> list[dict]:
    """Get all entities connected to a given entity (wiki-link based)."""
    graph = request.app.state.knowledge_graph
    if _strict(request):
        result = graph.query_entity(entity, depth=depth, exclude_gated=True)
        return (result or {}).get("connected", [])
    return graph.get_connected(entity, depth=depth)


@router.get("/entity/{entity}/triples")
async def get_entity_triples(request: Request, entity: str, depth: int = 2) -> dict:
    """Get structured knowledge about an entity (SPO triples + connections)."""
    graph = request.app.state.knowledge_graph
    result = graph.query_entity(entity, depth=depth, exclude_gated=_strict(request))
    if result is None:
        return {"found": False, "message": f"Entity '{entity}' not found."}
    return {"found": True, **result}


@router.get("/query")
async def typed_graph_query(
    request: Request,
    entity: str = "",
    predicate: list[str] = Query(default=[]),  # noqa: B008
    entity_type: list[str] = Query(default=[]),  # noqa: B008
    subject_type: list[str] = Query(default=[]),  # noqa: B008
    object_type: list[str] = Query(default=[]),  # noqa: B008
    chain: list[str] = Query(default=[]),  # noqa: B008
    include_inverse: bool = True,
    depth: int = 1,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    """A typed question to the graph: facts by relationship and by entity
    type, read through inverses, or a chain of relationships followed from
    an entity. The same dispatch the ``query_memory_graph`` agent tool uses
    (``memory/graph_query.typed_query``). Without ``entity`` it returns
    ``{items, total, has_more}`` (``total`` is the true count)."""
    from agntspace.memory.graph_query import is_typed, typed_query

    params = {
        "entity": entity, "predicates": predicate, "entity_types": entity_type,
        "subject_types": subject_type, "object_types": object_type, "chain": chain,
        "include_inverse": include_inverse, "depth": depth, "limit": limit, "offset": offset,
    }
    if not is_typed(params):
        raise HTTPException(
            status_code=400,
            detail="Ask with at least one of: predicate, entity_type, subject_type, object_type, chain.",
        )
    graph = request.app.state.knowledge_graph
    return await asyncio.to_thread(typed_query, graph, params, exclude_gated=_strict(request))


@router.get("/path/{entity_a}/{entity_b}")
async def get_path(request: Request, entity_a: str, entity_b: str) -> dict:
    """Find the connection path between two entities."""
    graph = request.app.state.knowledge_graph
    path = graph.query_path(entity_a, entity_b, exclude_gated=_strict(request))
    if path is None:
        return {"found": False, "message": f"No path between '{entity_a}' and '{entity_b}'."}
    return {"found": True, "path": path}


@router.get("/search")
async def search_entities(request: Request, q: str) -> list[dict]:
    """Search for entities by name (searches both wiki-links and SPO entities)."""
    graph = request.app.state.knowledge_graph
    return graph.search_entities_ungated(q) if _strict(request) else graph.search_entities(q)


class ExtractRequest(BaseModel):
    text: str
    source_file: str = ""
    authority: str = "system"


@router.post("/triples/extract")
async def extract_triples(request: Request, body: ExtractRequest) -> dict:
    """Extract SPO triples from text using LLM."""
    graph = request.app.state.knowledge_graph
    triples = await graph.extract_triples_llm(
        body.text,
        source_file=body.source_file,
        authority=body.authority,
    )
    return {"extracted": len(triples), "triples": triples}


@router.post("/decay/evaluate")
async def evaluate_decay(request: Request) -> dict:
    """Evaluate decay conditions on all entities and triples."""
    graph = request.app.state.knowledge_graph
    return graph.evaluate_decay()


@router.get("/contradictions")
async def get_contradictions(request: Request) -> dict:
    """Find all contradictions in the knowledge graph."""
    graph = request.app.state.knowledge_graph
    contradictions = graph.get_contradictions()
    return {"count": len(contradictions), "contradictions": contradictions}


@router.get("/ontology/predicates")
async def get_predicates(request: Request) -> list[dict]:
    """List all predicate definitions from the ontology."""
    from agntspace.memory.ontology import list_predicates
    return list_predicates()


@router.get("/ontology/entity-types")
async def get_entity_types(request: Request) -> list[dict]:
    """List all entity types from the ontology."""
    from agntspace.memory.ontology import EntityType
    return [{"value": t.value, "name": t.name} for t in EntityType]


@router.get("/ontology/fallbacks")
async def get_fallbacks(request: Request, min_count: int = 1) -> dict:
    """Predicates that fell back to ``related_to`` — candidates for new
    definitions.

    Reads the DURABLE cross-process table (2026-07-25). It previously read
    only this process's in-memory counter, which made it structurally blind:
    extraction runs in the worker (KB ingest) and scheduler (dream phases)
    while this route runs in web, and the dict was wiped on every restart —
    so it reported 0 on a vault with 19k+ indexed documents. The durable
    total is authoritative; this process's un-flushed deltas are merged on
    top so a just-happened fallback isn't missing for up to one flush window.
    """
    from agntspace.memory.ontology_fallbacks import merged_fallback_report

    automation_db = getattr(request.app.state, "automation_db_read", None) or getattr(
        request.app.state, "automation_db", None
    )
    report = await merged_fallback_report(automation_db, min_count=min_count)
    return {"fallbacks": report, "count": len(report)}


@router.post("/ontology/reload")
async def reload_ontology_endpoint(request: Request) -> dict:
    """Force-reload the ontology from the vault's file.

    Rarely needed since 2026-11-10: every process notices a changed file by
    itself within seconds (``ontology.refresh_if_changed``). The directory
    comes from ``vault_skills_dir``, the one resolution the boot load uses.
    This route used to join ``skills`` onto the vault's internal folder, a
    path that does not exist, and so replaced the vault's vocabulary with
    the shipped one in this process."""
    from agntspace.memory.ontology import reload_ontology, vault_skills_dir

    state = request.app.state
    vault = getattr(state, "vault", None) or getattr(
        getattr(state, "knowledge_graph", None), "_vault", None,
    )
    skills_dir = vault_skills_dir(vault)
    return reload_ontology(str(skills_dir) if skills_dir else None)


@router.get("/registry/stats")
async def registry_stats(request: Request) -> dict:
    """Get entity registry statistics."""
    graph = request.app.state.knowledge_graph
    return graph.registry.stats()


@router.get("/registry/search")
async def registry_search(request: Request, q: str, limit: int = 20) -> dict:
    """Search the entity registry.

    Returns ``{items, total, has_more}`` per CLAUDE.md Rule 20.
    """
    graph = request.app.state.knowledge_graph
    # Fetch ALL matches for a truthful total (registry.search already scans the
    # whole in-memory registry then slices, so a high limit costs nothing extra)
    # — `total` must be the real match count, NOT len(sliced items) (Rule 20).
    all_rows = graph.registry.search(q, limit=1_000_000)
    total = len(all_rows)
    items = list(all_rows[:limit])
    return {"items": items, "total": total, "has_more": total > limit}


class MergeRequest(BaseModel):
    keep: str
    remove: str


@router.post("/registry/merge")
async def merge_entities(request: Request, body: MergeRequest) -> dict:
    """Merge two entities (keep one, absorb the other).

    Writes an ``entity_resolution_audit`` row before persisting so the
    operation can be reversed via ``POST /api/graph/merge-audit/{id}/retract``.
    """
    graph = request.app.state.knowledge_graph
    # Resolve names to slugs
    keep_slug = graph.registry.resolve(body.keep)
    remove_slug = graph.registry.resolve(body.remove)
    if not keep_slug:
        return {"merged": False, "error": f"Entity '{body.keep}' not found"}
    if not remove_slug:
        return {"merged": False, "error": f"Entity '{body.remove}' not found"}

    # Use unified merge that also repoints triple references (Fix #8)
    result = graph.merge_entities(keep_slug, remove_slug)
    if not result["merged"]:
        return {"merged": False, "error": result.get("reason", "Merge failed")}

    audit_id = await _record_merge_audit(
        request, result, triggered_by="api_user:registry_merge",
    )

    # Gap 2 fix (2026-04-28): wiki-file merge follow-through. After the
    # graph entity merge, also merge the corresponding wiki article files
    # if both exist. Conservative: skips silently when only one side has
    # a file or when both resolve to the same file. Failures here NEVER
    # block the entity merge response.
    wiki_merge: dict = {"merged": False, "reason": "kb_service_not_wired"}
    kb_service = getattr(request.app.state, "kb_service", None)
    if kb_service is not None and hasattr(kb_service, "merge_wiki_files_for_entity_pair"):
        try:
            wiki_merge = await run_sync_service(kb_service.merge_wiki_files_for_entity_pair, 
                slug_keep=keep_slug, slug_remove=remove_slug,
            )
        except Exception:
            log.exception("wiki-file merge follow-through failed (non-blocking)")
            wiki_merge = {"merged": False, "reason": "exception"}

    return {
        "merged": True,
        "kept": body.keep,
        "removed": body.remove,
        "triples_updated": result["triples_repointed"],
        "audit_id": audit_id,
        "wiki_files": wiki_merge,
    }


@router.get("/article-triples/{article_path:path}")
async def get_article_triples(request: Request, article_path: str) -> dict:
    """Get all triples that are expressed in a wiki article."""
    graph = request.app.state.knowledge_graph
    triples = graph.get_article_triples(article_path)
    return {"article": article_path, "triples": triples, "count": len(triples)}


@router.get("/triple/{triple_id}/articles")
async def get_triple_articles(request: Request, triple_id: int) -> dict:
    """Get all wiki articles that express a given triple."""
    graph = request.app.state.knowledge_graph
    articles = graph.get_triple_articles(triple_id)
    return {"triple_id": triple_id, "articles": articles, "count": len(articles)}


@router.get("/entity/{entity}/at/{date}")
async def get_entity_at_date(
    request: Request, entity: str, date: str, time_type: str = "world",
) -> dict:
    """Query what was known about an entity at a specific point in time.

    time_type=world (default): returns triples valid IN REALITY at the date.
    time_type=system: returns triples we BELIEVED at the date (even if
    they were already stale or we later learned they were wrong).

    Unknown time_type values silently fall back to "world" so a typo
    never returns an error. Use /graph/schema for the valid set.
    """
    graph = request.app.state.knowledge_graph
    tt = time_type if time_type in ("world", "system") else "world"
    result = graph.query_entity_at(entity, date, time_type=tt)
    if result is None:
        return {"found": False, "message": f"No data for '{entity}' at {date}", "time_type": tt}
    return {"found": True, **result}


@router.get("/entity/{entity}/timeline")
async def get_entity_timeline(
    request: Request,
    entity: str,
    since: str | None = None,
    until: str | None = None,
    limit: int = 30,
) -> dict:
    """Belief-change timeline for an entity — "what changed about X" (C8).

    Date-ordered lifecycle events (learned / superseded / retracted /
    no_longer_true / decayed…), newest first, INCLUDING the tombstones the
    live entity view hides. Sibling of ``/entity/{entity}/at/{date}``; the
    same engine backs the ``query_memory_graph(timeline=true)`` agent tool.
    Returns the true pre-cap ``total`` + ``has_more`` (Rule 20).
    """
    graph = request.app.state.knowledge_graph
    result = graph.entity_timeline(entity, since=since, until=until, limit=limit)
    if result is None:
        return {"found": False, "message": f"Entity '{entity}' not found."}
    return {"found": True, **result}


@router.get("/stale-articles")
async def get_stale_articles(request: Request) -> dict:
    """Find wiki articles that may contain outdated information."""
    graph = request.app.state.knowledge_graph
    stale = graph.get_stale_articles()
    return {"stale_articles": stale, "count": len(stale)}


@router.post("/propagate/{triple_id}")
async def propagate_change(request: Request, triple_id: int) -> dict:
    """Find articles affected by a change to a triple."""
    graph = request.app.state.knowledge_graph
    return graph.propagate_change(triple_id)


# ── Embedding backfill ──────────────────────────────────────────────────────


class _BackfillRequest(BaseModel):
    batch_size: int = 50
    max_entities: int | None = None


@router.post("/embeddings/backfill")
async def backfill_embeddings(
    request: Request, payload: _BackfillRequest | None = None,
) -> dict:
    """Compute embeddings for every registered entity not yet cached.

    Side-effect-free w.r.t. the epistemic graph: no triple, status,
    authority, or weight is touched. Embeddings are a similarity lookup
    tool used in entity resolution. Worst case (Ollama unreachable, model
    not pulled): the cache stays empty and the user sees ``embedded=0``.

    Runs in a worker thread (``asyncio.to_thread``) so the embed calls,
    which can take seconds per batch, never block the asyncio main loop.
    """
    graph = request.app.state.knowledge_graph
    registry = graph._registry
    body = payload or _BackfillRequest()
    result = await asyncio.to_thread(
        registry.backfill_embeddings_blocking,
        batch_size=body.batch_size,
        max_entities=body.max_entities,
    )
    return result


# ── Merge proposals (suggest-only) ─────────────────────────────────────────


@router.get("/merge-proposals")
async def list_merge_proposals(
    request: Request,
    embedding_threshold: float = 0.95,
    max_pairs: int = 200,
) -> dict:
    """List likely-duplicate entity pairs the agent suggests merging.

    Pure read — never mutates the graph. The user reviews each proposal
    and explicitly approves or dismisses; only then does ``merge_entities``
    run. Pairs already dismissed are filtered out automatically using the
    persisted ``dismissed_merges.json``.
    """
    graph = request.app.state.knowledge_graph

    # The proposal scan is sync CPU work (pairwise embedding cosine over the
    # entity registry — >10s on a hot vault). Run on the loop it head-of-line
    # blocks EVERY concurrent request: the /graph page fires this for a badge
    # count in parallel with the graph payload, which turned a 50ms graph
    # fetch into an 11s one. Same offload as get_graph (A2 fix).
    def _scan() -> tuple[list, set[tuple[str, str]]]:
        dismissed = graph.load_dismissed_merges()
        proposals = graph.find_merge_proposals(
            embedding_threshold=embedding_threshold,
            max_pairs=max_pairs,
            dismissed=dismissed,
        )
        return proposals, dismissed

    proposals, dismissed = await asyncio.to_thread(_scan)
    # `count` is the length of THIS page, and `max_pairs` bounds the scan itself
    # — so when the two are equal there are almost certainly more pairs that
    # were never examined. Measured on the live vault: the default 200 returns
    # 200 while `max_pairs=5000` returns 3895, so the UI was rendering
    # "200 proposals" for 3895 and offering "Apply all (200)".
    #
    # No true `total` is reported, deliberately: producing one means completing
    # the full pairwise cosine scan, which is exactly the cost `max_pairs`
    # exists to bound. Rule 20's sanctioned fallback applies — expose
    # `has_more` and let the UI render a capped indicator (`200+`) rather than
    # a number that reads as complete.
    capped = len(proposals) >= max_pairs
    return {
        "proposals": proposals,
        "count": len(proposals),
        "has_more": capped,
        "scan_limit": max_pairs,
        "dismissed_count": len(dismissed),
    }


class _MergePairRequest(BaseModel):
    kept_slug: str
    lost_slug: str


@router.post("/merge-proposals/apply")
async def apply_merge_proposal(
    request: Request, payload: _MergePairRequest,
) -> dict:
    """Execute a merge that the user has approved. Repoints triple
    references from ``lost_slug`` to ``kept_slug`` via the existing
    ``merge_entities`` API and records an audit row so the merge can be
    reversed."""
    graph = request.app.state.knowledge_graph
    if not payload.kept_slug or not payload.lost_slug:
        raise HTTPException(
            status_code=400, detail="kept_slug and lost_slug required",
        )
    if payload.kept_slug == payload.lost_slug:
        raise HTTPException(
            status_code=400, detail="kept_slug and lost_slug must differ",
        )
    result = graph.merge_entities(payload.kept_slug, payload.lost_slug)
    if not result.get("merged"):
        raise HTTPException(status_code=404, detail=result.get("reason", "merge failed"))

    audit_id = await _record_merge_audit(
        request, result, triggered_by="api_user:merge_proposal",
    )

    # Gap 2 fix (2026-04-28): wiki-file merge follow-through.
    # Same shape as /registry/merge — non-blocking on failure.
    wiki_merge: dict = {"merged": False, "reason": "kb_service_not_wired"}
    kb_service = getattr(request.app.state, "kb_service", None)
    if kb_service is not None and hasattr(kb_service, "merge_wiki_files_for_entity_pair"):
        try:
            wiki_merge = await run_sync_service(kb_service.merge_wiki_files_for_entity_pair, 
                slug_keep=payload.kept_slug, slug_remove=payload.lost_slug,
            )
        except Exception:
            log.exception("wiki-file merge follow-through failed (non-blocking)")
            wiki_merge = {"merged": False, "reason": "exception"}

    # Strip the lossless snapshot from the response — it's already persisted
    # in the audit row and would inflate the wire payload (and leak internal
    # registry shape to clients that don't need it).
    response = {k: v for k, v in result.items() if k != "removed_snapshot"}
    response["audit_id"] = audit_id
    response["wiki_files"] = wiki_merge
    return response


class _MergeBatchRequest(BaseModel):
    pairs: list[_MergePairRequest]


@router.post("/merge-proposals/apply-batch")
async def apply_merge_proposals_batch(
    request: Request, payload: _MergeBatchRequest,
) -> dict:
    """Apply many merges with a single graph save at the end.

    The single-merge ``/apply`` endpoint serialises the entire graph to
    disk on every call. On a hot vault that's seconds per merge — clicking
    Apply 30 times stacks 30 full saves, slows the server to a crawl, and
    can crash it under contention. This endpoint runs the whole batch in
    memory and saves once.

    Returns ``{merged, repointed, results, skipped}``. Bad pairs land in
    ``skipped`` with a ``reason`` string and never block the rest.
    """
    graph = request.app.state.knowledge_graph
    if not payload.pairs:
        return {"merged": 0, "repointed": 0, "results": [], "skipped": []}
    pairs = [(p.kept_slug, p.lost_slug) for p in payload.pairs]
    batch_result = graph.merge_entities_batch(pairs)

    # Per-pair audit rows so each merge in the batch is independently
    # reversible. Strip the heavy ``removed_snapshot`` from the wire payload
    # afterwards — it's persisted in the audit row.
    # Gap 2 fix (2026-04-28): wiki-file merge follow-through per pair.
    # Each entity pair gets its own wiki-file merge attempt; failures are
    # per-pair and never block the rest of the batch.
    kb_service = getattr(request.app.state, "kb_service", None)
    has_wiki_merge = kb_service is not None and hasattr(
        kb_service, "merge_wiki_files_for_entity_pair",
    )
    for pair_result in batch_result.get("results", []):
        merge_shape = {
            "merged": True,
            "slug_keep": pair_result.get("kept_slug", ""),
            "slug_remove": pair_result.get("lost_slug", ""),
            "triples_repointed": pair_result.get("triples_repointed", 0),
            "repointed_triple_ids": pair_result.get("repointed_triple_ids", []),
            "removed_snapshot": pair_result.get("removed_snapshot", {}),
        }
        audit_id = await _record_merge_audit(
            request, merge_shape, triggered_by="api_user:merge_proposal_batch",
        )
        pair_result["audit_id"] = audit_id
        pair_result.pop("removed_snapshot", None)

        if has_wiki_merge:
            try:
                pair_result["wiki_files"] = await run_sync_service(kb_service.merge_wiki_files_for_entity_pair, 
                    slug_keep=merge_shape["slug_keep"],
                    slug_remove=merge_shape["slug_remove"],
                )
            except Exception:
                log.exception(
                    "batch wiki-file merge follow-through failed for pair %s → %s (non-blocking)",
                    merge_shape["slug_remove"], merge_shape["slug_keep"],
                )
                pair_result["wiki_files"] = {"merged": False, "reason": "exception"}
        else:
            pair_result["wiki_files"] = {"merged": False, "reason": "kb_service_not_wired"}
    return batch_result


# ── Merge audit log + reversibility (#1 + #3 from tasks/er-minimal-plan.md) ──


@router.get("/merge-audit")
async def list_merge_audits(
    request: Request,
    limit: int = 20,
    include_retracted: bool = False,
) -> dict:
    """Recent merge audits — newest first.

    Drives the "Recent merges" panel on the Graph page. Pure read; no
    mutation, no contract gate. Default hides retracted rows so the
    panel surface stays compact; pass ``include_retracted=true`` for the
    full history.
    """
    audit_log = getattr(request.app.state, "entity_audit", None)
    if audit_log is None:
        return {"audits": [], "count": 0, "available": False}

    audits = await audit_log.list_recent(
        limit=max(1, min(int(limit), 200)),
        include_retracted=bool(include_retracted),
    )
    return {
        "audits": [a.to_dict() for a in audits],
        "count": len(audits),
        "available": True,
    }


class _RetractRequest(BaseModel):
    reason: str = ""


@router.post("/merge-audit/{audit_id}/retract")
async def retract_merge_audit(
    request: Request,
    audit_id: int,
    body: _RetractRequest | None = None,
) -> dict:
    """Reverse a previously-applied merge using its audit record.

    Resurrects the destroyed entity at its original slug, walks the
    audit's ``repointed_triple_ids`` and rewrites each triple's
    subject/object back from ``kept_slug`` to ``removed_slug``, marks
    the audit row retracted. Idempotent: re-retracting an already-
    retracted audit returns 409.

    Conservative on edge cases (deleted triples since the merge,
    further mutations that left a triple no longer pointing at
    kept_slug) — does NOT block the unmerge, surfaces them as
    ``warnings`` so the user can inspect.
    """
    audit_log = getattr(request.app.state, "entity_audit", None)
    if audit_log is None:
        raise HTTPException(status_code=503, detail="audit log not wired")

    audit = await audit_log.get(int(audit_id))
    if audit is None:
        raise HTTPException(status_code=404, detail=f"audit_id={audit_id} not found")
    if audit.retracted_at:
        raise HTTPException(
            status_code=409,
            detail=f"audit_id={audit_id} already retracted at {audit.retracted_at}",
        )

    graph = request.app.state.knowledge_graph
    audit_dict = audit.to_dict()
    result = graph.unmerge_entities(audit_dict)
    if not result.get("restored"):
        raise HTTPException(
            status_code=400, detail=result.get("reason", "unmerge failed"),
        )

    reason = (body.reason if body else "") or "user_initiated_retract"
    marked = await audit_log.mark_retracted(int(audit_id), reason)
    if not marked:
        # Lost the race — another caller retracted it. The graph mutation
        # already happened though, so report partial success with a warning.
        result.setdefault("warnings", []).append(
            "audit row was concurrently retracted; graph reverses applied anyway",
        )

    await _record_unmerge_event(
        request, audit_dict, result, triggered_by="api_user:merge_audit_retract",
    )

    return {
        "audit_id": int(audit_id),
        "retracted": True,
        **result,
    }


@router.post("/merge-proposals/dismiss")
async def dismiss_merge_proposal(
    request: Request, payload: _MergePairRequest,
) -> dict:
    """Record that the user rejected a proposed merge. The pair will not
    re-surface on subsequent scans. Idempotent — re-dismissing returns
    ``added=False`` rather than erroring."""
    graph = request.app.state.knowledge_graph
    if not payload.kept_slug or not payload.lost_slug:
        raise HTTPException(
            status_code=400, detail="kept_slug and lost_slug required",
        )
    added = graph.add_dismissed_merge(payload.kept_slug, payload.lost_slug)
    return {
        "dismissed": True,
        "added": added,
        "kept_slug": payload.kept_slug,
        "lost_slug": payload.lost_slug,
    }
