"""Entity retype proposal routes (audit Phase 1b — detection half).

Surfaces the EntityRetypeDetector's mistyped-`person` entities as
user-reviewable retype proposals. Approval routes through the EXISTING
reversible retype path (``EntityRegistry.retype_entity`` + ``retype_log`` +
the targeted graph.db write / dirty-flag backstop — exactly what
``POST /api/graph/entity/{slug}/retype`` does), so an approved retype is
undoable by retyping back. Rejection records a cooldown so the entity stays
quiet for the configured window.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
)

from .graph import _broadcast_retype_to_siblings, _update_entity_in_sqlite

log = logging.getLogger(__name__)

router = APIRouter(prefix="/graph/retype-proposals", tags=["entity-retype"])

_KIND = "entity-retype"


def _service(request: Request):
    svc = getattr(request.app.state, "entity_retype_detector", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Entity retype detector not available")
    return svc


def _vault_dir(request: Request):
    return _service(request)._vault_root  # noqa: SLF001 — same-process service handle


class ScanRequest(BaseModel):
    dry_run: bool = True
    max_llm_entities: int | None = None


@router.post("/scan")  # ui-exempt:background — primarily heartbeat-driven; manual trigger is ops/CLI/API, proposals surface in /proposals
async def scan_retype_proposals(request: Request, body: ScanRequest | None = None) -> dict:
    """Run a type-plausibility scan now (dry_run default True — preview only)."""
    svc = _service(request)
    body = body or ScanRequest()
    try:
        return await svc.scan(
            dry_run=body.dry_run,
            max_llm_entities=body.max_llm_entities,
            caller="api",
        )
    except Exception as exc:  # noqa: BLE001
        log.exception("retype scan failed")
        raise HTTPException(status_code=500, detail=f"scan failed: {exc}") from exc


@router.get("")
async def list_retype_proposals(request: Request) -> dict:
    """Pending retype proposals. Rule 20 shape."""
    vault_dir = _vault_dir(request)
    proposals = [p.to_dict() for p in list_pending(vault_dir, _KIND)]
    return {"items": proposals, "total": len(proposals), "has_more": False}


@router.post("/{proposal_id}/approve")
async def approve_retype_proposal(request: Request, proposal_id: str) -> dict:
    """Approve: retype the entity reversibly via the canonical retype path.

    410 when the entity no longer exists (e.g. merged/removed since the scan) —
    the stale proposal is cleaned up so the inbox isn't haunted by it.
    """
    vault_dir = _vault_dir(request)
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="Proposal not found")

    payload = proposal.payload or {}
    slug = str(payload.get("slug") or proposal.target or "")
    new_type = str(payload.get("suggested_type") or "")
    if not slug or not new_type:
        reject_proposal(vault_dir, _KIND, proposal_id)
        raise HTTPException(
            status_code=422,
            detail="Proposal payload missing slug/suggested_type (legacy or corrupt "
            "entry — removed; re-run the scan)",
        )

    graph = getattr(request.app.state, "knowledge_graph", None)
    if graph is None:
        raise HTTPException(status_code=503, detail="Knowledge graph not available")
    reg = graph.registry
    if reg.get(slug) is None:
        reject_proposal(vault_dir, _KIND, proposal_id)
        raise HTTPException(
            status_code=410,
            detail="Entity no longer exists (merged or removed) — stale proposal cleaned up",
        )

    result = reg.retype_entity(slug, new_type, reason=f"approved retype proposal {proposal_id}")
    if result is None:
        reject_proposal(vault_dir, _KIND, proposal_id)
        raise HTTPException(status_code=410, detail="Entity vanished mid-approve — cleaned up")

    if result.get("changed"):
        # Same durable + fast persistence as POST /entity/{slug}/retype: mark the
        # graph dirty (flusher backstop → graph.db source of truth), AWAIT the
        # fail-fast targeted write, BACKGROUND the export + sibling refresh.
        graph._dirty = True  # noqa: SLF001
        await _update_entity_in_sqlite(request, graph, slug)
        asyncio.create_task(asyncio.to_thread(reg.save))
        asyncio.create_task(
            _broadcast_retype_to_siblings(request, slug, result["new_type"], f"proposal {proposal_id}")
        )

    reject_proposal(vault_dir, _KIND, proposal_id)  # remove from inbox

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "user_override",
                "entity_retyped",
                f"Approved retype: '{result.get('name', slug)}' "
                f"{result.get('old_type')} → {result.get('new_type')}",
                {"proposal_id": proposal_id, **result},
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("retype approve activity log failed", exc_info=True)

    return {"approved": True, **result}


@router.post("/{proposal_id}/reject")
async def reject_retype_proposal(request: Request, proposal_id: str) -> dict:
    """Reject: cooldown the entity + remove the pending proposal."""
    svc = _service(request)
    vault_dir = _vault_dir(request)
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="Proposal not found")

    slug = str((proposal.payload or {}).get("slug") or proposal.target or "")
    if slug:
        try:
            cfg = svc.config()
            svc.record_cooldown(slug, "user_rejected", days=float(cfg.get("cooldown_days", 30)))
        except Exception:  # noqa: BLE001
            log.debug("retype reject cooldown failed", exc_info=True)

    reject_proposal(vault_dir, _KIND, proposal_id)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "user_override",
                "entity_retype_rejected",
                f"Rejected retype proposal for '{(proposal.payload or {}).get('name', slug)}'",
                {"proposal_id": proposal_id},
                importance="low",
            )
        except Exception:  # noqa: BLE001
            log.debug("retype reject activity log failed", exc_info=True)

    return {"rejected": True, "proposal_id": proposal_id}
