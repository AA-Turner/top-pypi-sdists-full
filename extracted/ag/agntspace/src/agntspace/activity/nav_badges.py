"""Sidebar badge counts — what is BLOCKED ON YOU, per nav destination.

Owner ask (2026-08-09): "proposals in the menu should show untreated
proposals counter, all menu items should do that, toggable in settings."
Scope chosen with them: **decision queues only** — a badge always means "you
have a decision to make". Tasks/Goals/Projects deliberately get none: a
permanently non-zero backlog count teaches you to ignore the badges that
matter.

Two properties are load-bearing.

**Every number is a TRUE total (Rule 20).** This module never counts a list
it fetched with a limit — it composes the existing authorities that already
compute counts properly (``aggregate_pending_proposals`` for proposals,
``FinanceLedger.count_pending_review`` DB-side, ``ErrorLogger.get_stats``
SQL, the pipeline's persistent ``COUNT(*)``). Where a source genuinely cannot
know its total, the badge carries ``exact: False`` and the UI renders "N+"
rather than lying with a bare number. The pre-existing sidebar poller got
this wrong: it read ``/api/memory/dream-review?limit=50`` and rendered
``queue.length``, so 60 pending beliefs displayed as "50".

**One request, not eight.** The old poller fired five fetches every 30s and
would have needed eight; each badge here is one entry in one response, and
the expensive part (the proposals aggregate, which loads every substrate) is
cached for a few seconds so a sidebar poll cannot become a load source.

A source that is unwired or throws contributes NOTHING — the key is absent,
not zero. Absent renders no badge; a zero would be a claim ("nothing is
waiting") that an unwired service has no standing to make.
"""

from __future__ import annotations

import logging
import time
from typing import Any

log = logging.getLogger(__name__)

# Nav path → what its badge counts. The KEY is the sidebar route so the UI
# can look a badge up by the item it is rendering, with no second mapping to
# keep in sync (the recurring "two hand-kept copies of one truth" failure).
#
# Closed set: a key here must have a counter below, and a counter must have a
# real "waiting on you" meaning. Adding a nav item does NOT add a badge.
BADGE_KEYS: tuple[str, ...] = (  # arch:deterministic — decision queues, agreed with owner 2026-08-09
    "inbox",
    "chat",
    "proposals",
    "memory",
    "finance",
    # A key may name a SUB-route: a starred page row (sidebar favorites) is
    # looked up by its own path, so /finance/ledger carries the drafts the
    # Ledger tab lists as `draft` (owner ask 2026-12-05). Quarantined files
    # stay on the module badge only — the ledger does not list them.
    "finance/ledger",
    "pipeline",
    "logs",
    "skills",
    "agents",
    "settings",
)

# Human labels for the Settings per-item toggles. Kept beside the keys so the
# two cannot drift; the UI translates them.
BADGE_LABELS: dict[str, str] = {
    "inbox": "Everything waiting on you (approvals + proposals)",
    "chat": "Approvals a chat turn is waiting for",
    "proposals": "Proposals awaiting your approval",
    "memory": "Memory beliefs awaiting review",
    "finance": "Receipt drafts awaiting approval",
    "finance/ledger": "Ledger drafts awaiting approval (on a starred Ledger page)",
    "pipeline": "Files that failed to ingest",
    "logs": "Unresolved errors",
    "skills": "Shipped skill updates to accept",
    "agents": "Shipped agent updates to accept",
    "settings": "Devices waiting to be paired",
}

_CACHE_TTL_SECONDS = 20.0  # arch:short-ttl-cache — under the UI's 30s poll


class _Cache:
    __slots__ = ("at", "value")

    def __init__(self) -> None:
        self.at = 0.0
        self.value: dict[str, Any] | None = None


_cache = _Cache()


def _badge(count: int, *, exact: bool = True) -> dict[str, Any]:
    return {"count": int(count), "exact": bool(exact)}


def _quarantined_count(state: Any) -> int:
    """Receipts parked by a failed extraction, awaiting restore/delete.

    Uses the finance module's own counter rather than re-listing the folder —
    the /finance banner reads the same source, so the badge and the banner
    cannot disagree about how many need attention.

    Zero on any failure: a badge that can't read the folder should understate
    rather than block the whole feed.
    """
    paths = getattr(state, "vault_paths", None)
    if paths is None:
        return 0
    try:
        from agntspace.finance.quarantine import count_quarantined

        return int(count_quarantined(paths) or 0)
    except Exception:
        log.debug("nav-badges: quarantine count failed", exc_info=True)
        return 0


def _skill_sync(state: Any):  # noqa: ANN202
    """Mirror of ``api/routes/skills._build_skill_sync``.

    Skill/agent sync have no ``app.state`` service — the routes construct one
    per request from settings. Constructing it the same way is what keeps the
    badge and ``/api/skills/sync/status`` reporting the same number; reading
    ``skill_sync_last_report`` instead would show a count frozen at boot.
    """
    from agntspace.setup.init import _find_defaults_dir
    from agntspace.skills.sync import SkillSync

    settings = getattr(state, "settings", None)
    if settings is None:
        return None
    return SkillSync(
        skills_dir=settings.skills_dir,
        defaults_dir=_find_defaults_dir() / "skills",
    )


def _agent_sync(state: Any):  # noqa: ANN202
    """Mirror of ``api/routes/orchestrator._build_agent_sync``."""
    from agntspace.setup.init import _find_defaults_dir
    from agntspace.skills.sync import AgentSync

    settings = getattr(state, "settings", None)
    if settings is None:
        return None
    return AgentSync(
        agents_dir=settings.vault_dir / "system" / "agents",
        defaults_dir=_find_defaults_dir() / "vault" / "agents",
    )


async def build_nav_badges(state: Any, *, use_cache: bool = True) -> dict[str, Any]:
    """``{"badges": {key: {"count", "exact"}}, "generated_at": float}``.

    ``state`` is the FastAPI ``app.state``. Every lookup is defensive: this
    runs on a 30-second poll from the sidebar and must never be the reason a
    page errors.
    """
    now = time.time()
    if use_cache and _cache.value is not None and (now - _cache.at) < _CACHE_TTL_SECONDS:
        return _cache.value

    badges: dict[str, dict[str, Any]] = {}

    # ── proposals + finance: the shared "waiting on you" snapshot ──
    # Same helper the morning briefing and the reviews_aging nag read, so the
    # sidebar number and the briefing sentence cannot disagree (Rule 25).
    try:
        from agntspace.activity.pending_reviews import build_pending_reviews_snapshot

        snap = await build_pending_reviews_snapshot(
            vault=getattr(state, "vault", None),
            graph=getattr(state, "knowledge_graph", None),
            dispatch_state=getattr(state, "dispatch_state", None),
            research_store=getattr(state, "research_proposal_store", None),
            ledger=getattr(state, "finance_ledger", None),
        )
        if getattr(state, "vault", None) is not None:
            badges["proposals"] = _badge(
                snap.get("proposals_total") or 0,
                # The four graph-backed proposal queues slice inside the
                # graph, so at exactly their read limit the total is a floor.
                # `aggregate_pending_proposals` reports that; honour it here
                # rather than printing a confident number (Rule 20).
                exact=bool(snap.get("proposals_exact", True)),
            )
        if getattr(state, "finance_ledger", None) is not None:
            # Pending drafts PLUS quarantined receipts. Both are "waiting on
            # your decision", which is what this badge means.
            #
            # Quarantine was missing and it is the half that matters most: a
            # DRAFT is visible proof the receipt arrived, while a quarantined
            # file produced nothing at all. Live 2026-08-10 — a scanned
            # invoice sat parked and the owner asked "why are today's
            # invoices not in the ledger?", because the only surface naming it
            # was a banner on /finance, which you see only if you already
            # suspect something is wrong.
            badges["finance"] = _badge(
                (snap.get("drafts_pending") or 0) + _quarantined_count(state),
            )
            badges["finance/ledger"] = _badge(snap.get("drafts_pending") or 0)
    except Exception:
        log.debug("nav-badges: pending-reviews snapshot failed", exc_info=True)

    # ── memory: pending consolidations awaiting approval ──
    # NOTE the dream-review queue is deliberately NOT added here: it is
    # already a proposal kind (`dream_belief`) inside the proposals count, and
    # adding it again would double-count the same decision in two badges.
    # Mirrors `api/routes/memory._pending_fetcher`: journal.db when the
    # read-flip is on, else the engine. Reading only the engine would show a
    # different number from /memory on a sqlite-backed vault — one decision,
    # two counts, which is the disagreement Rule 25's shared-path rule bans.
    try:
        rows: list | None = None
        settings = getattr(state, "settings", None)
        db = getattr(state, "journal_db", None)
        if db is not None and getattr(settings, "journal_backend", "files") == "sqlite":
            from agntspace.infra.journal_db import sql_list_pending_memory

            rows = await sql_list_pending_memory(db, "pending")
        if rows is None:
            engine = getattr(state, "memory_engine", None)
            if engine is not None:
                rows = engine.list_pending_memory(status="pending")
        if rows is not None:
            # Every row is already status="pending" — no client-side filter,
            # which is what makes this a true count rather than a slice.
            badges["memory"] = _badge(len(rows))
    except Exception:
        log.debug("nav-badges: memory pending failed", exc_info=True)

    # ── pipeline: files that failed to ingest ──
    # Reuses the dashboard's own counter rather than writing a third way to
    # count the same thing. It counts DISTINCT FILES by latest result, so a
    # file that crashed 20× and then succeeded is not 20 crashes — a raw row
    # count over a retry storm is not a per-file truth (Rule 20).
    #
    # This block is also a worked example of the silent-miss it warns about:
    # the first version called `decisions.count_action_type(...)`, a method
    # that exists in CLAUDE.md's prose and NOT in the code. Guarded by
    # `hasattr`, it failed to nothing — the badge simply never appeared, which
    # from outside is indistinguishable from "nothing is failing". Verified
    # live against `/api/pipeline/board` instead of assumed.
    try:
        decisions = getattr(state, "decisions", None)
        if decisions is not None:
            from datetime import UTC, datetime, timedelta

            from agntspace.automation.pipeline_status import (
                count_persistent_ingest_buckets,
            )

            since = (datetime.now(UTC) - timedelta(days=1)).isoformat()
            buckets = await count_persistent_ingest_buckets(decisions, since_iso=since)
            badges["pipeline"] = _badge(int(buckets.get("crashed") or 0))
    except Exception:
        log.debug("nav-badges: pipeline crashed count failed", exc_info=True)

    # ── chat: confirmation asks waiting for the user (bots A2 parked) ──
    # The gate's durable-store count, so asks another process holds are
    # counted too; a floor renders "N+" (Rule 20).
    try:
        gate = getattr(getattr(state, "agent", None), "_confirm_gate", None)
        if gate is not None and hasattr(gate, "list_pending_async"):
            data = await gate.list_pending_async()
            badges["chat"] = _badge(int(data.get("total") or 0), exact=not bool(data.get("has_more")))
    except Exception:
        log.debug("nav-badges: pending confirmations failed", exc_info=True)

    # ── logs: unresolved errors ──
    try:
        errors = getattr(state, "error_logger", None)
        if errors is not None:
            stats = await errors.get_stats()
            badges["logs"] = _badge(int(stats.get("unresolved") or 0))
    except Exception:
        log.debug("nav-badges: error stats failed", exc_info=True)

    # ── skills / agents: shipped defaults awaiting an accept/keep-mine ──
    # These have no app.state service: the routes BUILD the sync object per
    # request. Reuse those builders so the badge and `/api/skills/sync/status`
    # cannot report different numbers.
    for key, builder in (("skills", _skill_sync), ("agents", _agent_sync)):
        try:
            sync = builder(state)
            if sync is None:
                continue
            badges[key] = _badge(int((sync.status() or {}).get("pending_count") or 0))
        except Exception:
            log.debug("nav-badges: %s sync status failed", key, exc_info=True)

    # ── settings: devices waiting to be paired ──
    try:
        pairing = getattr(state, "pairing", None)
        if pairing is not None and hasattr(pairing, "get_pending"):
            rows = await pairing.get_pending()
            badges["settings"] = _badge(len(rows or []))
    except Exception:
        log.debug("nav-badges: pairing pending failed", exc_info=True)

    # ── inbox (A4): approvals + proposals, one number for the simple sidebar.
    # A floor in either part makes the sum a floor (Rule 20).
    parts = [badges[k] for k in ("chat", "proposals") if k in badges]
    if parts:
        badges["inbox"] = _badge(sum(int(b["count"]) for b in parts), exact=all(bool(b["exact"]) for b in parts))

    out = {"badges": badges, "generated_at": now}
    _cache.value = out
    _cache.at = now
    return out


def invalidate_cache() -> None:
    """Drop the short-TTL cache. Called by tests; production relies on the
    TTL because a stale badge for a few seconds is harmless and re-computing
    the proposals aggregate on every mutation would not be."""
    _cache.value = None
    _cache.at = 0.0
