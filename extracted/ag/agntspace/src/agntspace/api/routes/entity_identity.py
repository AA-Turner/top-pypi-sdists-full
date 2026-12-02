"""Entity-identity merge proposal routes.

Surfaces the EntityIdentityService's split-brain pairs (fold-equal name
variants + LLM-verified first-name containment) as user-reviewable merge
proposals. Approval routes through the EXISTING reversible merge path
(``KnowledgeGraph.merge_entities`` + ``entity_resolution_audit`` row +
wiki-file follow-through) — exactly what ``POST /api/graph/registry/merge``
does, so a proposal-approved merge is retractable from the Recent-merges
panel like any manual merge. Rejection records a cooldown so the pair
stays quiet for the configured window.

Three verbs, not two. ``/approve`` takes the detector's proposed direction;
``/approve-swapped`` takes the same merge with the survivor reversed. The
third exists because the direction is a GUESS — ``choose_keep_side`` ranks by
authority then triple count, neither of which knows which of two
near-identical spellings is correct — and without a way to say "same entity,
wrong survivor" the user's only honest-looking option was Reject, which
discards a true finding and cools the pair for the configured window.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
)
from agntspace.infra.sync_offload import run_sync_service

from .graph import _record_merge_audit

log = logging.getLogger(__name__)

router = APIRouter(prefix="/graph/identity-proposals", tags=["entity-identity"])

_KIND = "entity-identity"


def _service(request: Request):
    svc = getattr(request.app.state, "entity_identity", None)
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail="Entity identity service not available",
        )
    return svc


def _vault_dir(request: Request):
    svc = _service(request)
    return svc._vault_root  # noqa: SLF001 — same-process service handle


class ScanRequest(BaseModel):
    dry_run: bool = True
    max_llm_pairs: int | None = None


@router.post("/scan")
async def scan_identity_proposals(request: Request, body: ScanRequest | None = None) -> dict:
    """Run an identity scan now (dry_run default True — preview only)."""
    svc = _service(request)
    body = body or ScanRequest()
    try:
        return await svc.scan(
            dry_run=body.dry_run,
            max_llm_pairs=body.max_llm_pairs,
            caller="api",
        )
    except Exception as exc:  # noqa: BLE001
        log.exception("identity scan failed")
        raise HTTPException(status_code=500, detail=f"scan failed: {exc}") from exc


@router.get("")
async def list_identity_proposals(request: Request) -> dict:
    """Pending identity merge proposals. Rule 20 shape."""
    vault_dir = _vault_dir(request)
    proposals = [p.to_dict() for p in list_pending(vault_dir, _KIND)]
    return {"items": proposals, "total": len(proposals), "has_more": False}


@router.post("/{proposal_id}/approve")
async def approve_identity_proposal(request: Request, proposal_id: str) -> dict:
    """Approve: merge reversibly via the canonical merge path."""
    return await _approve(request, proposal_id, swap=False)


@router.post("/{proposal_id}/approve-swapped")
async def approve_identity_proposal_swapped(request: Request, proposal_id: str) -> dict:
    """Approve, direction reversed — keep the name the proposal wanted to absorb.

    Same merge, same reversibility, opposite survivor. It exists because
    ``choose_keep_side`` ranks by authority then triple count, and neither
    can know which of two near-identical spellings is the right one. Before
    this route a user who agreed the pair was one entity but disagreed with
    the surviving name had only "Not the same" — which discards a TRUE
    finding and cools the pair for the configured window, so the split
    quietly persists.
    """
    return await _approve(request, proposal_id, swap=True)


async def _approve(request: Request, proposal_id: str, *, swap: bool) -> dict:
    """Shared body for both approve directions.

    410 when either entity no longer exists in the registry (e.g. the
    user already merged manually) — the stale proposal is cleaned up so
    the inbox isn't haunted by it.
    """
    vault_dir = _vault_dir(request)
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="Proposal not found")

    payload = proposal.payload or {}
    keep_slug = str(payload.get("keep_slug") or "")
    remove_slug = str(payload.get("remove_slug") or "")
    if not keep_slug or not remove_slug:
        reject_proposal(vault_dir, _KIND, proposal_id)
        raise HTTPException(
            status_code=422,
            detail="Proposal payload missing keep/remove slugs (legacy or "
            "corrupt entry — removed; re-run the scan)",
        )

    graph = getattr(request.app.state, "knowledge_graph", None)
    if graph is None:
        raise HTTPException(status_code=503, detail="Knowledge graph not available")

    registry = getattr(graph, "registry", None)
    entities = getattr(registry, "_entities", {}) or {}
    if keep_slug not in entities or remove_slug not in entities:
        reject_proposal(vault_dir, _KIND, proposal_id)
        raise HTTPException(
            status_code=410,
            detail="One side of the pair no longer exists (already merged "
            "or removed) — stale proposal cleaned up",
        )

    # The user's correction of the detector's guess. Recorded below with BOTH
    # sides so the decision trail says what was proposed and what was chosen —
    # a swap that only logged its outcome would be indistinguishable from the
    # detector having proposed that direction in the first place.
    detector_keep, detector_remove = keep_slug, remove_slug
    keep_name = str(payload.get("keep_name") or keep_slug)
    remove_name = str(payload.get("remove_name") or remove_slug)
    if swap:
        keep_slug, remove_slug = remove_slug, keep_slug
        keep_name, remove_name = remove_name, keep_name

    result = graph.merge_entities(keep_slug, remove_slug)
    if not result.get("merged"):
        raise HTTPException(
            status_code=409,
            detail=f"Merge refused: {result.get('reason', 'unknown')}",
        )

    audit_id = await _record_merge_audit(
        request, result,
        triggered_by=(
            "api_user:identity_proposal_swapped" if swap
            else "api_user:identity_proposal"
        ),
    )

    # Wiki-file merge follow-through — non-blocking, mirrors registry/merge.
    wiki_merge: dict = {"merged": False, "reason": "kb_service_not_wired"}
    kb_service = getattr(request.app.state, "kb_service", None)
    if kb_service is not None and hasattr(kb_service, "merge_wiki_files_for_entity_pair"):
        try:
            wiki_merge = await run_sync_service(kb_service.merge_wiki_files_for_entity_pair, 
                slug_keep=keep_slug, slug_remove=remove_slug,
            )
        except Exception:  # noqa: BLE001
            log.exception("wiki-file merge follow-through failed (non-blocking)")
            wiki_merge = {"merged": False, "reason": "exception"}

    reject_proposal(vault_dir, _KIND, proposal_id)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "memory",
                "entity_identity_merged_swapped" if swap else "entity_identity_merged",
                (
                    f"Approved identity merge (direction corrected): "
                    f"'{remove_name}' into '{keep_name}' — the detector had "
                    f"proposed keeping '{remove_name}'"
                    if swap else
                    f"Approved identity merge: '{remove_name}' into '{keep_name}'"
                ),
                {
                    "proposal_id": proposal_id,
                    "rule": payload.get("rule", ""),
                    "keep_slug": keep_slug,
                    "remove_slug": remove_slug,
                    "swapped": swap,
                    # Present on every row so "the user agreed" and "the user
                    # reversed it" are one comparison, not a join against the
                    # proposal file that approval has already deleted.
                    "detector_keep_slug": detector_keep,
                    "detector_remove_slug": detector_remove,
                    "audit_id": audit_id,
                },
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("identity approve activity log failed", exc_info=True)

    return {
        "approved": True,
        "kept": keep_slug,
        "removed": remove_slug,
        "swapped": swap,
        # What the card said before the click. The CLI echoes the server's own
        # account of what happened rather than a banner of its own, so the
        # reversal has to be visible in the response.
        "message": (
            f"Kept '{keep_name}' and absorbed '{remove_name}' "
            f"(reversed from the proposed direction)."
            if swap else ""
        ),
        "triples_updated": result.get("triples_repointed", 0),
        "audit_id": audit_id,
        "wiki_files": wiki_merge,
    }


@router.post("/{proposal_id}/reject")
async def reject_identity_proposal(request: Request, proposal_id: str) -> dict:
    """Reject: cooldown the pair + remove the pending proposal."""
    svc = _service(request)
    vault_dir = _vault_dir(request)
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="Proposal not found")

    payload = proposal.payload or {}
    keep_slug = str(payload.get("keep_slug") or "")
    remove_slug = str(payload.get("remove_slug") or "")
    if keep_slug and remove_slug:
        try:
            from agntspace.memory.entity_identity import pair_key

            cfg = svc.config()
            svc.record_cooldown(
                pair_key(keep_slug, remove_slug),
                "user_rejected",
                days=float(cfg.get("cooldown_days", 30)),
            )
        except Exception:  # noqa: BLE001
            log.debug("identity reject cooldown failed", exc_info=True)

    reject_proposal(vault_dir, _KIND, proposal_id)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "memory",
                "entity_identity_rejected",
                f"Rejected identity merge proposal for "
                f"'{payload.get('keep_name', keep_slug)}' / "
                f"'{payload.get('remove_name', remove_slug)}'",
                {"proposal_id": proposal_id, "rule": payload.get("rule", "")},
                importance="low",
            )
        except Exception:  # noqa: BLE001
            log.debug("identity reject activity log failed", exc_info=True)

    return {"rejected": True, "proposal_id": proposal_id}
