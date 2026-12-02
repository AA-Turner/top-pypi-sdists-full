"""Admin endpoints — observability layer configuration + health.

Surfaces the knobs that power the accountability layer so a user can
monitor and tune them without editing code. Meant for the /admin page:

    GET  /api/admin/overview          — one-shot snapshot: decisions health,
                                         rate-limit snapshot, retention config
    GET  /api/admin/rate-limits       — status of every configured rate-limit scope
    POST /api/admin/rate-limits/reset — clear tracked buckets for a scope
    GET  /api/admin/cache-stats       — hit/miss counters from the P4.4
                                        conversation-prefetch cache + the
                                        P4.6 per-chunk extraction cache.
                                        Without this, the caches are
                                        invisible — operator can't tell
                                        whether they're hitting or saving
                                        cost.

These are read-mostly. Mutating rate-limit policies at runtime is
deliberately NOT supported — the policies live in code so a user can't
accidentally raise their own limit on a sensitive endpoint from the UI.
If you need a new policy, ship it in ``rate_limit.get_limiter()``.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Request
from pydantic import BaseModel

from agntspace.infra.rate_limit import get_limiter
from agntspace.vault.history_prune import prune_history

log = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


class _ResetRequest(BaseModel):
    scope: str
    caller: str | None = None


@router.get("/overview")
async def admin_overview(request: Request) -> dict:
    """One-shot snapshot combining decision health + rate-limit state + retention."""
    decisions = getattr(request.app.state, "decisions", None)
    evolution = getattr(request.app.state, "evolution", None)
    limiter = get_limiter()

    health = decisions.health() if decisions is not None else {"status": "unavailable"}
    evolution_health = (
        evolution.health() if evolution is not None and hasattr(evolution, "health")
        else {"initialized": False, "status": "unavailable"}
    )

    rate_limits: list[dict] = []
    for scope in ("privacy_forget", "privacy_export", "decisions_prune"):
        rate_limits.append(limiter.snapshot(scope))

    # Rule 26 — subsystem health uses the SAME catalog, not a sibling. These
    # errors are ordinary exception text ("database is locked", disk,
    # permission), which the existing rules already answer correctly; a second
    # catalog would recreate exactly the drift the rule exists to prevent.
    #
    # Only genuinely-failing blocks are annotated: `status` is non-empty when
    # healthy too, so annotating unconditionally would stamp the catch-all onto
    # a working subsystem.
    from agntspace.automation.remediation import annotate_remediation

    failing = [
        block for block in (health, evolution_health)
        if isinstance(block, dict) and block.get("last_error")
    ]
    annotate_remediation(
        failing,
        getattr(request.app.state, "remediation_catalog", None),
        # No signal key: these blocks carry no failure CODE, only an exception
        # message. Deliberately empty rather than naming a field that does not
        # exist here — the matching is entirely on the error text.
        signal_keys=(),
        error_keys=("last_error",),
    )

    return {
        "decision_health": health,
        "evolution_health": evolution_health,
        "rate_limits": rate_limits,
    }


@router.get("/rate-limits")
async def rate_limit_status(request: Request) -> dict:
    """Return the configured rate-limit policies + active bucket counts."""
    limiter = get_limiter()
    scopes = sorted(limiter._policies.keys())  # noqa: SLF001
    return {
        "scopes": [limiter.snapshot(s) for s in scopes],
    }


@router.post("/rate-limits/reset")
async def rate_limit_reset(request: Request, body: _ResetRequest) -> dict:
    """Clear tracked buckets for a scope (and optionally a single caller).

    Use case: the user got themselves locked out during a misconfigured
    script test and wants to reset without restarting the server.
    """
    limiter = get_limiter()
    limiter.reset(scope=body.scope, caller=body.caller)
    return {"ok": True, "scope": body.scope, "caller": body.caller or "all"}


@router.get("/cache-stats")
async def cache_stats(request: Request) -> dict:
    """Hit/miss observability for the perf caches shipped this session.

    Returns:
        {
          "conversation_prefetch": {<P4.4 stats dict> | null},
          "chunk_extraction": {
            "available": bool,
            "config": {"enabled": bool, "max_entries_per_kb": int, "prompt_version": str},
            "per_kb": [
              {"kb": "<slug>", "stats": <P4.6 cache.stats() dict>},
              ...
            ],
            "totals": {
              "hits": int, "misses": int, "writes": int,
              "invalidations": int, "evictions": int,
              "load_failures": int, "save_failures": int,
              "hit_rate": float,
              "kb_count": int,
            }
          }
        }

    Fail-soft: missing caches / broken stats → empty/null payload. The
    /admin UI handles both cases gracefully (renders "not wired" placeholder).
    No mutation, pure read.
    """
    prefetch = getattr(request.app.state, "prefetch_cache", None)
    prefetch_stats: dict | None = None
    if prefetch is not None:
        try:
            prefetch_stats = prefetch.stats()
        except Exception:
            log.debug("prefetch_cache.stats() raised", exc_info=True)
            prefetch_stats = None

    kb_service = getattr(request.app.state, "kb_service", None)
    chunk_payload: dict = {"available": False, "config": None, "per_kb": [], "totals": None}
    if kb_service is not None:
        try:
            cfg = getattr(kb_service, "_chunk_cache_config", None)
            caches = getattr(kb_service, "_chunk_caches", None) or {}
            cfg_dict: dict | None = None
            if cfg is not None:
                cfg_dict = {
                    "enabled": bool(getattr(cfg, "enabled", False)),
                    "max_entries_per_kb": int(getattr(cfg, "max_entries_per_kb", 0)),
                    "prompt_version": str(getattr(cfg, "prompt_version", "")),
                }
            per_kb: list[dict] = []
            totals = {
                "hits": 0, "misses": 0, "writes": 0,
                "invalidations": 0, "evictions": 0,
                "load_failures": 0, "save_failures": 0,
                "kb_count": 0,
            }
            for slug in sorted(caches.keys()):
                try:
                    s = caches[slug].stats()
                except Exception:
                    log.debug("chunk_cache[%s].stats() raised", slug, exc_info=True)
                    continue
                per_kb.append({"kb": slug, "stats": s})
                for key in ("hits", "misses", "writes", "invalidations", "evictions", "load_failures", "save_failures"):
                    totals[key] += int(s.get(key, 0))
                totals["kb_count"] += 1
            total_lookups = totals["hits"] + totals["misses"]
            totals["hit_rate"] = round(totals["hits"] / total_lookups, 4) if total_lookups > 0 else 0.0
            chunk_payload = {
                "available": cfg_dict is not None,
                "config": cfg_dict,
                "per_kb": per_kb,
                "totals": totals,
            }
        except Exception:
            log.debug("chunk_extraction stats assembly failed", exc_info=True)

    # P1.4 embedding query cache — same shape as conversation_prefetch
    # (hits/misses/writes/evictions/hit_rate). Total — fail-soft.
    emb_cache = getattr(request.app.state, "embedding_query_cache", None)
    embedding_query_stats: dict | None = None
    if emb_cache is not None:
        try:
            embedding_query_stats = emb_cache.stats()
        except Exception:
            log.debug("embedding_query_cache.stats() raised", exc_info=True)
            embedding_query_stats = None

    # P1.3 tool result cache — same hit/miss shape as embedding query.
    tool_cache = getattr(request.app.state, "tool_result_cache", None)
    tool_result_stats: dict | None = None
    if tool_cache is not None:
        try:
            tool_result_stats = tool_cache.stats()
        except Exception:
            log.debug("tool_result_cache.stats() raised", exc_info=True)
            tool_result_stats = None

    # P1.2 research cache — SQLite-backed, different shape:
    # {total, expired, by_kind, total_cost_saved_usd, available}.
    research_cache = getattr(request.app.state, "research_cache", None)
    research_stats: dict | None = None
    if research_cache is not None:
        try:
            research_stats = research_cache.stats()
        except Exception:
            log.debug("research_cache.stats() raised", exc_info=True)
            research_stats = None

    return {
        "conversation_prefetch": prefetch_stats,
        "chunk_extraction": chunk_payload,
        "embedding_query": embedding_query_stats,
        "tool_result": tool_result_stats,
        "research": research_stats,
    }


@router.get("/speculation-stats")
async def speculation_stats(request: Request) -> dict:
    """P4.5 speculative-streaming telemetry — alignment + retraction rates.

    Returns the in-memory `SpeculationStatsCollector.snapshot()` payload
    or ``null`` when no collector is wired (legacy installs / test apps).

    Useful for: deciding whether to flip the kill switch from default OFF
    to ON. High alignment rate (>= 0.7) = speculation is paying off; user
    sees text faster on most turns. High divergence rate (>= 0.4) =
    draft model is too dumb for the workload; consider raising
    ``draft_model_tier`` or lowering ``divergence_char_threshold``.

    Pure read; no mutation. Fail-soft: missing collector / broken
    snapshot → returns ``{"available": false}``.
    """
    collector = getattr(request.app.state, "speculation_stats", None)
    if collector is None:
        return {"available": False}
    try:
        snap = collector.snapshot()
    except Exception:
        log.debug("speculation_stats.snapshot() raised", exc_info=True)
        return {"available": False}
    return {"available": True, "stats": snap}


class _HistoryPruneRequest(BaseModel):
    dry_run: bool = True
    cap: int = 20


@router.post("/history-prune")
async def history_prune(
    request: Request, body: _HistoryPruneRequest | None = None
) -> dict:
    """Reclaim ``.history`` version-snapshot bloat (one-time guarded cleanup).

    ``dry_run=true`` (DEFAULT) reports what WOULD be reclaimed and deletes
    nothing — the safe preview mode. ``dry_run=false`` caps each
    ``{article_stem}`` group to the newest ``cap`` files (scope snapshots
    and regular versions independently) and removes nested
    ``.history/.history`` recursion artifacts.

    Only ever touches agent-created ``.history`` files — user content has
    no ``.history`` dir, so this can never delete user data. The live
    writer caps new snapshots; this reclaims the pre-cap backlog.

    The walk is blocking (a bloated vault has millions of files) so it
    runs off the event loop via ``asyncio.to_thread``.
    """
    vault = getattr(request.app.state, "vault", None)
    if vault is None:
        return {"available": False, "reason": "vault_not_wired"}
    # vault_dir == root_dir/agntspace by the vault-centric invariant, so the
    # parent is the vault root that contains every agntspace-* subtree.
    root = vault.vault_dir.parent
    cap = max(1, int(body.cap)) if body else 20
    dry_run = body.dry_run if body else True

    stats = await asyncio.to_thread(prune_history, root, cap=cap, dry_run=dry_run)
    stats["available"] = True
    mb = stats["bytes_freed"] / (1024 * 1024)
    verb = "Would reclaim" if dry_run else "Reclaimed"
    stats["message"] = (
        f"{verb} {stats['files_pruned']} file(s) ({mb:.1f} MB) across "
        f"{stats['history_dirs']} .history dir(s); "
        f"{stats['nested_history_removed']} nested .history removed."
    )
    return stats
