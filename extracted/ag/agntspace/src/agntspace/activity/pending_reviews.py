"""Pending-reviews snapshot — ONE aggregation for every "waiting on you" surface.

H3 (2026-07-20). Measured motivation: the live vault carried 190 pending
proposals and 64 pending receipt drafts (oldest ~3 weeks) while the morning
briefing said nothing about either — collection grade A, action grade C.

Rule 25 shared-path corollary: the number the briefing prints, the number
the ``reviews_aging`` outreach nag quotes, and the numbers the existing
tools/routes serve must come from the same helpers. This module composes the
two existing authorities — ``aggregate_pending_proposals`` (the Rule 21
unified inbox) and ``FinanceLedger.count_pending_review`` /
``oldest_pending_draft_age_days`` — and never invents its own counts.

Every field is fail-open: a broken source contributes zeros/None, never an
exception, because the briefing and the heartbeat must not die on a review
counter.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

log = logging.getLogger(__name__)


def _age_days(iso: str | None) -> int | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return max(0, int((datetime.now(UTC) - dt).total_seconds() // 86400))
    except (ValueError, TypeError):
        return None


async def build_pending_reviews_snapshot(
    *,
    vault: Any = None,
    graph: Any = None,
    dispatch_state: Any = None,
    research_store: Any = None,
    ledger: Any = None,
) -> dict:
    """Return the cross-substrate "waiting on you" numbers.

    Shape::

        {"proposals_total": int,
         "proposals_by_kind": {kind: count},
         "proposals_oldest_days": int | None,
         "drafts_pending": int,
         "drafts_annotated_receipts": int,
         "drafts_oldest_days": int | None}

    ``proposals_*`` comes from :func:`aggregate_pending_proposals` (true
    totals, Rule 20); ``drafts_*`` from the finance ledger's DB-side counts.
    A missing service yields that block's zero-state, never an error.
    """
    snapshot: dict[str, Any] = {
        "proposals_total": 0,
        # True until a source says otherwise. A zero-state total IS exact.
        "proposals_exact": True,
        "proposals_by_kind": {},
        "proposals_oldest_days": None,
        "drafts_pending": 0,
        "drafts_annotated_receipts": 0,
        "drafts_oldest_days": None,
    }

    if vault is not None:
        try:
            from agntspace.api.routes.proposals import aggregate_pending_proposals

            # No `semantics=` DELIBERATELY. This caller reads only totals,
            # per-kind counts and ages — it never renders a button, so
            # per-kind button semantics would be loaded and discarded.
            agg = await aggregate_pending_proposals(
                vault=vault, graph=graph,
                dispatch_state=dispatch_state, research_store=research_store,
            )
            snapshot["proposals_total"] = int(agg.get("total") or 0)
            snapshot["proposals_by_kind"] = dict(agg.get("by_kind") or {})
            # Whether that total is the truth or a FLOOR. The four
            # graph-backed queues slice inside the graph, so at exactly their
            # read limit they understate. Carried through so a caller printing
            # a bare number can render "N+" instead (Rule 20).
            snapshot["proposals_exact"] = bool(agg.get("exact", True))
            ages = [
                a for a in (
                    _age_days(i.get("created_at")) for i in agg.get("items") or []
                )
                if a is not None
            ]
            snapshot["proposals_oldest_days"] = max(ages) if ages else None
        except Exception:  # noqa: BLE001 — fail-open per surface
            log.debug("pending-reviews: proposals aggregate failed", exc_info=True)

    if ledger is not None:
        try:
            review = await ledger.count_pending_review()
            snapshot["drafts_pending"] = int(review.get("pending_drafts") or 0)
            snapshot["drafts_annotated_receipts"] = int(
                review.get("annotated_receipts") or 0
            )
            snapshot["drafts_oldest_days"] = await ledger.oldest_pending_draft_age_days()
        except Exception:  # noqa: BLE001 — fail-open per surface
            log.debug("pending-reviews: finance counts failed", exc_info=True)

    return snapshot


def render_pending_reviews_text(snapshot: dict) -> str:
    """Render the snapshot as briefing-context prose. Empty string when
    nothing is waiting — the section's empty_fallback handles the rest."""
    parts: list[str] = []
    p_total = int(snapshot.get("proposals_total") or 0)
    if p_total:
        line = f"{p_total} proposal(s) awaiting review in the unified inbox (/proposals)"
        oldest = snapshot.get("proposals_oldest_days")
        if oldest is not None and oldest >= 1:
            line += f"; oldest has waited {oldest} day(s)"
        kinds = snapshot.get("proposals_by_kind") or {}
        if kinds:
            top = sorted(kinds.items(), key=lambda kv: -kv[1])[:3]
            line += " — mostly " + ", ".join(f"{k} ({n})" for k, n in top)
        parts.append(line)
    d_pending = int(snapshot.get("drafts_pending") or 0)
    if d_pending:
        line = f"{d_pending} receipt draft(s) awaiting approval (/finance)"
        oldest = snapshot.get("drafts_oldest_days")
        if oldest is not None and oldest >= 1:
            line += f"; oldest has waited {oldest} day(s)"
        blocked = int(snapshot.get("drafts_annotated_receipts") or 0)
        if blocked:
            line += f"; {blocked} blocked on your annotation decisions"
        parts.append(line)
    return "\n".join(f"- {p}" for p in parts)
