"""HTTP surface for capability-gap proposals (Rule 21 closure).

Three sibling kinds share this router::

    GET    /api/contract-actions/proposals
    POST   /api/contract-actions/proposals/{id}/approve
    POST   /api/contract-actions/proposals/{id}/reject

    GET    /api/tools/proposals
    POST   /api/tools/proposals/{id}/approve
    POST   /api/tools/proposals/{id}/reject

    GET    /api/agents/proposals
    POST   /api/agents/proposals/{id}/approve
    POST   /api/agents/proposals/{id}/reject

Each kind has its own pending queue at::

    <vault>/agntspace/memory/pending/<kind>-proposals/<id>.json

Approval semantics differ by kind:

* **contract-action** — mutates ``domains.yaml`` to add the action
  under the chosen domain (idempotent). Optional body
  ``{"domain": "<override>"}`` to override the proposal's suggested
  domain.
* **tool** — acknowledgment only (creating a tool is a code change).
  Removes pending file + emits activity event so the action plan can
  surface it for a developer.
* **agent** — acknowledgment only (assigning a skill to an agent is a
  manual frontmatter edit). Removes pending file + emits activity
  event.

Reject for all kinds: removes pending file, emits ``user_override``
activity event.

Vault root resolution: ``vault.vault_dir`` is the ``agntspace/``
SUBDIR. The persistence helpers expect the ROOT (the parent). We
centralize that here in ``_vault_root()`` — same gotcha
``proposals.py:_resolve_vault_root`` codifies for the unified inbox.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

log = logging.getLogger(__name__)

router = APIRouter(tags=["capability-proposals"])


# ── Common helpers ────────────────────────────────────────────────────


def _vault_root(request: Request) -> Path | None:
    """Resolve the vault ROOT (parent of ``agntspace/`` subdir).

    Returns ``None`` when the vault isn't wired (setup mode etc.) so
    callers can return 503 without crashing.
    """
    vault = getattr(request.app.state, "vault", None)
    if vault is None:
        return None
    vd = getattr(vault, "vault_dir", None)
    if vd is None:
        return None
    p = Path(vd)
    return p.parent if p.name == "agntspace" else p


def _skills_dir(request: Request) -> Path | None:
    """Resolve the SHIPPED skills dir (read for fallback config)."""
    return getattr(request.app.state, "skills_dir", None)


async def _emit_activity(
    request: Request,
    *,
    category: str,
    action: str,
    summary: str,
    details: dict,
    importance: str = "medium",
) -> None:
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    try:
        activity.log(
            category=category,
            action=action,
            summary=summary,
            details=details,
            importance=importance,
        )
    except Exception:
        pass


# ── Pydantic bodies ───────────────────────────────────────────────────


class _ContractActionApproveRequest(BaseModel):
    domain: str | None = None  # override suggested domain at approval time


class _AgentApproveRequest(BaseModel):
    """Body for ``POST /api/agents/proposals/{id}/approve``.

    ``chosen_owner`` lets the user pick which specialist receives the
    orphan skill. When omitted, the approval falls back to the
    proposal's ``suggested_owner_agent``. Empty body = use suggestion.
    """

    chosen_owner: str | None = None


# ── Contract-action routes ────────────────────────────────────────────


@router.get("/contract-actions/proposals")
async def list_contract_action_proposals(request: Request) -> dict:
    """Return every pending contract-action proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "contract-action")
    serialized = [p.to_dict() for p in items]
    return {
        "proposals": serialized,
        "total": len(serialized),
    }


@router.post("/contract-actions/proposals/{proposal_id}/approve")
async def approve_contract_action_proposal_route(
    request: Request,
    proposal_id: str,
    body: _ContractActionApproveRequest | None = None,
) -> dict[str, Any]:
    """Merge the proposed contract-action mapping into the vault
    override of ``domains.yaml``.

    Optional body: ``{"domain": "<override>"}`` — picks a different
    target domain than the proposal's suggestion. If neither the body
    nor the proposal payload carries a domain, returns 400.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.missing_contract_action_detector import (
        approve_contract_action_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    skills_dir = _skills_dir(request)
    if skills_dir is None:
        raise HTTPException(status_code=503, detail="skills dir unavailable")

    proposal = get_proposal(root, "contract-action", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    domain = (body.domain if body else None)
    ok, msg = approve_contract_action_proposal(
        root, Path(skills_dir), proposal_id, domain=domain,
    )
    if not ok:
        if msg == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        if msg == "no_domain_chosen":
            raise HTTPException(
                status_code=400,
                detail=(
                    "no domain chosen — pass {\"domain\": \"<name>\"} or "
                    "ensure the proposal carries a suggested_domain"
                ),
            )
        raise HTTPException(status_code=400, detail=msg)

    await _emit_activity(
        request,
        category="contract",
        action="contract_action_proposal_approved",
        summary=(
            f"Mapped contract action {proposal.target!r} to domain "
            f"{(domain or proposal.payload.get('suggested_domain') or '?')!r}"
        ),
        details={
            "proposal_id": proposal_id,
            "action": proposal.target,
            "domain": domain or proposal.payload.get("suggested_domain"),
        },
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg}


@router.post("/contract-actions/proposals/{proposal_id}/reject")
async def reject_contract_action_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending contract-action proposal."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "contract-action", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "contract-action", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="contract",
        action="contract_action_proposal_rejected",
        summary=f"Rejected contract-action proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "action": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Contract-drift routes (chip task_38b41814, 2026-07-20) ────────────
# Template actions absent from the live CONTRACT.md. Approve inserts the
# action at the template's tier via targeted line insertion (user's file:
# comments + custom keys preserved), through the VaultWriter, then reloads
# the enforcer so the change takes effect without a restart.


@router.get("/contract-drift/proposals")
async def list_contract_drift_proposals(request: Request) -> dict:
    """Return every pending contract-drift proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "contract-drift")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/contract-drift/proposals/{proposal_id}/approve")
async def approve_contract_drift_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Insert the missing action into the live CONTRACT.md at the
    template's tier, then hot-reload the enforcer."""
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.contract_drift_detector import (
        approve_contract_drift_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    writer = getattr(request.app.state, "writer", None)
    if writer is None:
        raise HTTPException(status_code=503, detail="vault writer unavailable")

    proposal = get_proposal(root, "contract-drift", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    live_path = Path(root) / "agntspace" / "system" / "identity" / "CONTRACT.md"
    ok, msg, new_text = approve_contract_drift_proposal(
        root, live_path, proposal_id,
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    if new_text:
        await writer.awrite(
            "system/identity/CONTRACT.md", new_text,
            trust_reason="contract_drift_approve",
        )
        contract = getattr(request.app.state, "contract", None)
        if contract is not None:
            try:
                contract.reload()
            except Exception:
                log.debug("contract reload after drift approve failed", exc_info=True)

    await _emit_activity(
        request,
        category="contract",
        action="contract_drift_proposal_approved",
        summary=f"Contract action {proposal.target!r} restored: {msg}",
        details={
            "proposal_id": proposal_id,
            "action": proposal.target,
            "tier": (proposal.payload or {}).get("template_tier"),
            "changed_file": bool(new_text),
        },
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg}


@router.post("/contract-drift/proposals/{proposal_id}/reject")
async def reject_contract_drift_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending contract-drift proposal."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "contract-drift", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "contract-drift", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="contract",
        action="contract_drift_proposal_rejected",
        summary=f"Rejected contract-drift proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "action": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Category-orphan routes (Rule 21, 2026-07-20) ──────────────────────
# Finance ledger slugs with usage but no taxonomy entry. Approve adopts
# the slug through finance.category_service.adopt_orphan — the SAME
# orchestration the /finance/categories UI and the manage_categories
# agent tool use — creating the category with a draft description and
# retagging ledger + knowledge graph when the raw slug differs from its
# normalized form. Reject dismisses; the detector re-proposes at the
# next cadence while the gap still exists.


class CategoryOrphanApproveBody(BaseModel):
    """Optional overrides for the adoption; empty body = proposal defaults."""

    description: str | None = None


@router.get("/category-orphans/proposals")
async def list_category_orphan_proposals(request: Request) -> dict:
    """Return every pending category-orphan proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "category-orphan")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/category-orphans/proposals/{proposal_id}/approve")
async def approve_category_orphan_proposal_route(
    request: Request,
    proposal_id: str,
    body: CategoryOrphanApproveBody | None = None,
) -> dict[str, Any]:
    """Adopt the orphan slug into the taxonomy via the shared category
    service (create + retag ledger/graph as needed)."""
    from agntspace.automation.category_orphan_detector import (
        approve_category_orphan_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    ok, msg, result = await approve_category_orphan_proposal(
        root, proposal_id,
        skills=getattr(state, "skills", None),
        ledger=getattr(state, "finance_ledger", None),
        graph=getattr(state, "knowledge_graph", None),
        graph_ready=bool(getattr(state, "ready", True)),
        activity=getattr(state, "activity_logger", None),
        description_override=(body.description if body else None),
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="category_orphan_proposal_approved",
        summary=f"Adopted orphan ledger category: {msg}",
        details={
            "proposal_id": proposal_id,
            "slug": result.get("slug"),
            "created": result.get("created"),
            "retagged": result.get("retagged"),
        },
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/category-orphans/proposals/{proposal_id}/reject")
async def reject_category_orphan_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a pending category-orphan proposal (re-proposes at the
    next cadence while the orphan still carries ledger usage)."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "category-orphan", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "category-orphan", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="category_orphan_proposal_rejected",
        summary=f"Dismissed category-orphan proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "slug": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Email style-rule routes (A4 of email drafts that learn, 2026-11-21) ──
# The same edit in several of the agent's drafts → a proposed style rule.
# Approve makes it active (email_style hands it to the drafter); reject
# cools it down for the YAML's cooldown_days.


def _style_rule_cooldown_days(request: Request) -> int:
    learning = getattr(request.app.state, "email_learning", None)
    cfg = (getattr(learning, "config", None) or {}).get("style_rules") or {}
    return int(cfg.get("cooldown_days", 60))


@router.get("/email-style-rules/proposals")
async def list_email_style_rule_proposals(request: Request) -> dict:
    """Every pending email style-rule proposal, newest first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "email-style-rule")]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/email-style-rules/proposals/{proposal_id}/approve")
async def approve_email_style_rule_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Make the proposed style rule active for every future draft."""
    from agntspace.integrations.email_style_rules import approve_email_style_rule_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg, result = await approve_email_style_rule_proposal(
        root, proposal_id, learning=getattr(request.app.state, "email_learning", None),
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        if msg == "learning_not_running":
            raise HTTPException(status_code=503, detail="Draft learning is not running in this deployment")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request, category="user", action="email_style_rule_proposal_approved",
        summary=f"Approved an email style rule: {msg[:100]}",
        details={"proposal_id": proposal_id, **result}, importance="medium",
    )
    request.state.activity_recorded = True  # this event names the rule; the middleware's generic row would repeat it
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/email-style-rules/proposals/{proposal_id}/reject")
async def reject_email_style_rule_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Discard the proposed rule and do not propose it again for the cooldown."""
    from agntspace.integrations.email_style_rules import reject_email_style_rule_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg, result = await reject_email_style_rule_proposal(
        root, proposal_id, learning=getattr(request.app.state, "email_learning", None),
        cooldown_days=_style_rule_cooldown_days(request),
    )
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request, category="user", action="email_style_rule_proposal_rejected",
        summary=f"Rejected an email style rule: {msg[:100]}",
        details={"proposal_id": proposal_id, **result}, importance="low",
    )
    request.state.activity_recorded = True  # this event names the rule; the middleware's generic row would repeat it
    return {"rejected": proposal_id}


# ── Video style-rule routes (VID1-05) ──────────────────────────────────
# The same video correction in two or more projects → a proposed style
# rule. Approve writes it into agntspace/system/video/style.yaml (the
# drafts refuse what it forbids); reject cools it down.


def _video_style_cooldown_days(request: Request) -> int:
    svc = getattr(request.app.state, "video_edit", None)
    cfg = (svc.edit_list.config().get("style_rules") if svc is not None else None) or {}
    return int(cfg.get("cooldown_days", 60))


@router.get("/video-style-rules/proposals")
async def list_video_style_rule_proposals(request: Request) -> dict:
    """Every pending video style-rule proposal, newest first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "video-style-rule")]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/video-style-rules/proposals/{proposal_id}/approve")
async def approve_video_style_rule_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Make the proposed rule the default for every later video draft."""
    from agntspace.video.style_rules import approve_video_style_rule_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg, result = await approve_video_style_rule_proposal(
        root, proposal_id, writer=getattr(request.app.state, "vault_writer", None),
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request, category="user", action="video_style_rule_proposal_approved",
        summary=f"Approved a video style rule: {msg[:100]}",
        details={"proposal_id": proposal_id, **result}, importance="medium",
    )
    request.state.activity_recorded = True  # this event names the rule; the middleware's generic row would repeat it
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/video-style-rules/proposals/{proposal_id}/reject")
async def reject_video_style_rule_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Discard the proposed rule and do not propose it again for the cooldown."""
    from agntspace.video.style_rules import reject_video_style_rule_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg, result = await reject_video_style_rule_proposal(
        root, proposal_id, writer=getattr(request.app.state, "vault_writer", None),
        cooldown_days=_video_style_cooldown_days(request),
    )
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request, category="user", action="video_style_rule_proposal_rejected",
        summary=f"Rejected a video style rule: {msg[:100]}",
        details={"proposal_id": proposal_id, **result}, importance="low",
    )
    request.state.activity_recorded = True  # this event names the rule; the middleware's generic row would repeat it
    return {"rejected": proposal_id}


# ── Video style-study routes (VID1-09) ─────────────────────────────────
# Style notes from a video the person likes. Approve adds them to the
# visuals skill's references; reject discards them.


@router.get("/video-style-studies/proposals")
async def list_video_style_study_proposals(request: Request) -> dict:
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "video-style-study")]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/video-style-studies/proposals/{proposal_id}/approve")
async def approve_video_style_study_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Add the reviewed notes to the visuals skill's references."""
    from agntspace.video.style_study import approve_style_study_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    svc = getattr(request.app.state, "video_edit", None)
    skill = str(((svc.edit_list.config().get("style_study") if svc is not None else None) or {}).get(
        "reference_skill") or "video-visuals")
    ok, msg, result = await approve_style_study_proposal(
        root, proposal_id, loader=getattr(request.app.state, "skills", None),
        writer=getattr(request.app.state, "vault_writer", None),
        paths=getattr(svc, "_paths", None), skill=skill,
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request, category="user", action="video_style_study_proposal_approved",
        summary=f"Added style notes to {result.get('skill')}: {msg[:100]}",
        details={"proposal_id": proposal_id, **result}, importance="medium",
    )
    request.state.activity_recorded = True  # this event names the notes; the middleware's generic row would repeat it
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/video-style-studies/proposals/{proposal_id}/reject")
async def reject_video_style_study_route(request: Request, proposal_id: str) -> dict[str, Any]:
    from agntspace.video.style_study import reject_style_study_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg, _result = await reject_style_study_proposal(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request, category="user", action="video_style_study_proposal_rejected",
        summary=f"Discarded style notes: {msg[:100]}", details={"proposal_id": proposal_id}, importance="low",
    )
    request.state.activity_recorded = True  # this event names the notes; the middleware's generic row would repeat it
    return {"rejected": proposal_id}


# ── Finance-duplicate routes (Rule 21, 2026-09-01) ────────────────────
# One summary card for the retro duplicate audit. Approve is an
# ACKNOWLEDGEMENT only (Rule 16 — the resolve/suppress actions live on
# /finance/duplicates, where each group shows its evidence); the detector
# re-files while unresolved groups remain and self-retires at zero.


@router.get("/finance-duplicates/proposals")
async def list_finance_duplicate_proposals_route(request: Request) -> dict:
    """Return the pending duplicate-audit summary card (at most one)."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "finance-duplicate")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/finance-duplicates/proposals/{proposal_id}/approve")
async def approve_finance_duplicate_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Acknowledge the audit finding — consumes the card, changes no data."""
    from agntspace.automation.duplicate_audit_detector import (
        acknowledge_finance_duplicate_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg = acknowledge_finance_duplicate_proposal(root, proposal_id)
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="finance_duplicate_proposal_acknowledged",
        summary="Acknowledged the duplicate-transaction audit card",
        details={"proposal_id": proposal_id},
        importance="low",
    )
    return {"approved": proposal_id, "message": msg, "result": {"acknowledged": True}}


@router.post("/finance-duplicates/proposals/{proposal_id}/reject")
async def reject_finance_duplicate_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss the card (re-proposes at the next scan while unresolved
    duplicate groups remain)."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "finance-duplicate", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "finance-duplicate", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="finance_duplicate_proposal_rejected",
        summary="Dismissed the duplicate-transaction audit card",
        details={"proposal_id": proposal_id},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Contact-candidate routes ──────────────────────────────────────────
#
# Rule 21, people layer (2026-08-27 v2): a well-evidenced `person` entity
# with no card in the contacts collection. Approve is a REAL constructive
# action — PeopleService creates the card (name + entity link) for the
# user to fill in; creation is non-destructive, which is what makes the
# one-click approve offerable (contrast pseudo-entity-stub's acknowledge).


@router.get("/contact-candidates/proposals")
async def list_contact_candidate_proposals(request: Request) -> dict:
    """Return every pending contact-candidate proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "contact-candidate")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/contact-candidates/proposals/{proposal_id}/approve")
async def approve_contact_candidate_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Create the contact card via PeopleService (consumed only when the
    card actually landed — Rule 16)."""
    from agntspace.automation.contact_candidate_detector import (
        approve_contact_candidate_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, msg, result = approve_contact_candidate_proposal(
        root, proposal_id,
        people_service=getattr(request.app.state, "people", None),
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="contact_candidate_proposal_approved",
        summary=f"Created contact card for \"{msg}\" — fill in the details at /contacts.",
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/contact-candidates/proposals/{proposal_id}/reject")
async def reject_contact_candidate_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a pending contact-candidate proposal (re-proposes at the
    next cadence while the person's evidence stays above threshold)."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "contact-candidate", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "contact-candidate", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="contact_candidate_proposal_rejected",
        summary=f"Dismissed contact-candidate proposal: {proposal.payload.get('name', proposal.target)}",
        details={"proposal_id": proposal_id, "entity": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Duplicate-article routes ──────────────────────────────────────────
#
# Rule 21 (2026-07-29). The same subject compiled into several wiki pages under
# different taxonomy buckets — a class the graph's entity-merge proposals do not
# see (measured: 1 of 12 clusters covered).
#
# APPROVE IS AN ACKNOWLEDGEMENT, NOT A MERGE, and the route says so rather than
# implying a repair it cannot perform (Rule 16). Merging two wiki pages means
# choosing which title survives, reconciling two bodies and repointing every
# inbound wikilink — none of which the detector has a basis to decide. The card
# carries every member path so the user can act on them directly.


@router.get("/duplicate-articles/proposals")
async def list_duplicate_article_proposals(request: Request) -> dict:
    """Return every pending duplicate-article proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "duplicate-article")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/duplicate-articles/proposals/{proposal_id}/approve")
async def approve_duplicate_article_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Record that the user has reviewed this cluster and clear the card.

    Deliberately does NOT mutate any article — see the module comment above.
    The response says `merged: False` explicitly so a caller cannot read a 200
    as "the duplicates are gone".
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "duplicate-article", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    # Same storage mechanic as reject — clearing the queue entry. The two
    # differ in the JUDGEMENT recorded, which is what the activity event
    # carries; conflating them in the log is what made `feature_liveness`
    # unreadable.
    if not reject_proposal(root, "duplicate-article", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    members = (proposal.payload or {}).get("members") or []
    await _emit_activity(
        request,
        category="knowledge",
        action="duplicate_article_cluster_reviewed",
        summary=f"Reviewed duplicate cluster: {proposal.target}",
        details={
            "proposal_id": proposal_id,
            "target": proposal.target,
            "member_count": len(members),
            "paths": [m.get("path", "") for m in members],
        },
        importance="low",
    )
    return {
        "acknowledged": proposal_id,
        "merged": False,
        "members": len(members),
        "note": "Recorded for review. No article was merged or deleted.",
    }


@router.post("/duplicate-articles/proposals/{proposal_id}/reject")
async def reject_duplicate_article_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a cluster (re-proposes at the next scan while it persists)."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "duplicate-article", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "duplicate-article", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="duplicate_article_proposal_dismissed",
        summary=f"Dismissed duplicate cluster: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Shared-slug routes ───────────────────────────────────────────────────────
#
# 2026-11-23. Two subject articles in one base under one slug (ingest's create
# step wrote 151 of them on the owner's wiki before it asked who held a slug).
# Unlike a duplicate-title cluster, the two repairs are well defined per pair,
# so the card DOES them and says which (Rule 21): Approve folds the page into
# the article that holds the slug, the third button keeps both and gives the
# page a slug of its own. Neither unlinks anything: a folded page is moved to
# the base's archive.


def _shared_slug_paths(proposal) -> tuple[str, str]:
    payload = proposal.payload or {}
    keep = str((payload.get("keep") or {}).get("path") or "")
    other = str((payload.get("other") or {}).get("path") or "")
    return keep, other


async def _resolve_shared_slug(request: Request, proposal_id: str, action: str) -> dict[str, Any]:
    """Run one of the two repairs for a pending shared-slug proposal and clear
    the card when the pair is repaired, by this call or already."""
    from agntspace.api.routes.wiki import invalidate_article_cache
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal
    from agntspace.infra.sync_offload import run_sync_service

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "shared-slug", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    kb_service = getattr(request.app.state, "kb_service", None)
    if kb_service is None:
        raise HTTPException(status_code=503, detail="knowledge base service unavailable")
    keep, other = _shared_slug_paths(proposal)
    method = kb_service.merge_shared_slug_article if action == "merge" else kb_service.separate_shared_slug_article
    try:
        result = await run_sync_service(method, keep, other)
    except FileNotFoundError as exc:
        # One of the two articles is gone: there is no pair left to decide.
        reject_proposal(root, "shared-slug", proposal_id)
        raise HTTPException(status_code=409, detail={
            "code": "article_gone",
            "message": f"One of the two articles no longer exists ({exc}); the card was cleared.",
        }) from exc
    except ValueError as exc:
        if str(exc) != "no_longer_shared":
            raise
        reject_proposal(root, "shared-slug", proposal_id)
        raise HTTPException(status_code=409, detail={
            "code": "no_longer_shared",
            "message": "These two articles no longer share a slug; the card was cleared.",
        }) from exc
    reject_proposal(root, "shared-slug", proposal_id)
    invalidate_article_cache()
    return result


@router.get("/shared-slugs/proposals")
async def list_shared_slug_proposals(request: Request) -> dict:
    """Every pending shared-slug proposal, newest first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = [p.to_dict() for p in list_pending(root, "shared-slug")]
    return {"proposals": items, "total": len(items)}


@router.post("/shared-slugs/proposals/{proposal_id}/approve")
async def approve_shared_slug_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Fold the page into the article that holds the slug: its text is
    appended there, its sources are added, and its file is moved to the base's
    archive."""
    result = await _resolve_shared_slug(request, proposal_id, "merge")
    await _emit_activity(
        request,
        category="knowledge",
        action="shared_slug_article_merged",
        summary=f"Merged \"{result['merged_title']}\" into \"{result['kept_title']}\"",
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"merged": True, **result}


@router.post("/shared-slugs/proposals/{proposal_id}/keep-separate")
async def separate_shared_slug_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Keep both articles; the page gets a slug of its own."""
    result = await _resolve_shared_slug(request, proposal_id, "separate")
    await _emit_activity(
        request,
        category="knowledge",
        action="shared_slug_article_separated",
        summary=f"\"{result['article_title']}\" now has its own slug \"{result['new_slug']}\"",
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"separated": True, **result}


@router.post("/shared-slugs/proposals/{proposal_id}/reject")
async def reject_shared_slug_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Dismiss the card; it returns at the next scan while the pair shares a slug."""
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "shared-slug", proposal_id)
    if proposal is None or not reject_proposal(root, "shared-slug", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="shared_slug_proposal_dismissed",
        summary=f"Dismissed shared-slug card: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Library-duplicates routes ─────────────────────────────────────────
#
# 2026-11-24. One card per base whose library holds a file more than once.


@router.get("/library-duplicates/proposals")
async def list_library_duplicates_proposals(request: Request) -> dict:
    """Every pending library-duplicates proposal, newest first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = [p.to_dict() for p in list_pending(root, "library-duplicates")]
    return {"proposals": items, "total": len(items)}


@router.post("/library-duplicates/proposals/{proposal_id}/approve")
async def approve_library_duplicates_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Keep one copy of each file the base holds more than once: point the
    wiki pages and records that link a spare copy at the copy that stays,
    then move the spare copies to the base's archive folder."""
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal
    from agntspace.infra.sync_offload import run_sync_service

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "library-duplicates", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    kb_service = getattr(request.app.state, "kb_service", None)
    if kb_service is None:
        raise HTTPException(status_code=503, detail="knowledge base service unavailable")
    slug = str(proposal.target)
    result = await run_sync_service(kb_service.fold_library_duplicates, slug)
    reject_proposal(root, "library-duplicates", proposal_id)
    if result["groups"] == 0:
        # Nothing is held twice any more: the card described a past state.
        raise HTTPException(status_code=409, detail={
            "reason": "no_duplicates_left",
            "message": f'The library of "{slug}" no longer holds any file more than once. The card was cleared.',
        })
    await _emit_activity(
        request,
        category="knowledge",
        action="library_duplicates_folded",
        summary=(
            f"Moved {result['moved']} spare library copies in \"{slug}\" to the archive "
            f"({result['pages_repointed']} page links changed, "
            f"{result['kept_because_referenced']} copies kept because something still links them)"
        ),
        details={"proposal_id": proposal_id, **{k: v for k, v in result.items() if k != "moved_paths"}},
        importance="medium",
    )
    return {"folded": True, **result}


@router.post("/library-duplicates/proposals/{proposal_id}/reject")
async def reject_library_duplicates_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Dismiss the card; it returns at the next scan while copies remain."""
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "library-duplicates", proposal_id)
    if proposal is None or not reject_proposal(root, "library-duplicates", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="library_duplicates_proposal_dismissed",
        summary=f"Dismissed library duplicate-files card: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Ontology-predicate routes ─────────────────────────────────────────
#
# Rule 21 slice 2 (2026-07-25). Predicates the extractor keeps producing that
# ontology.yaml cannot express — every one of those facts was stored as the
# generic `related_to`, losing the specific relationship. Approve defines the
# predicate through the SHARED mutation the update_ontology agent tool uses.


class OntologyPredicateApproveBody(BaseModel):
    """Optional richer definition; empty body = the proposal's draft.

    ``name`` is deliberately absent — the predicate being defined comes from
    the proposal, never from the request, so an approve call cannot be
    retargeted at a different predicate than the one under review.
    """

    domain: str | None = None
    range: str | None = None
    inverse: str | None = None
    cardinality: str | None = None
    knowledge_type: str | None = None
    description: str | None = None


@router.get("/ontology-predicates/proposals")
async def list_ontology_predicate_proposals(request: Request) -> dict:
    """Return every pending ontology-predicate proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "ontology-predicate")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/ontology-predicates/proposals/{proposal_id}/approve")
async def approve_ontology_predicate_proposal_route(
    request: Request,
    proposal_id: str,
    body: OntologyPredicateApproveBody | None = None,
) -> dict[str, Any]:
    """Define the predicate in ontology.yaml, reload, and clear its gap row."""
    from agntspace.automation.ontology_gap_detector import (
        approve_ontology_predicate_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    override = (
        {k: v for k, v in body.model_dump().items() if v} if body else None
    )
    ok, msg, result = await approve_ontology_predicate_proposal(
        root, proposal_id,
        vault=getattr(state, "vault", None),
        writer=getattr(state, "writer", None),
        automation_db=getattr(state, "automation_db", None),
        activity=getattr(state, "activity_logger", None),
        definition_override=override,
        graph=getattr(state, "knowledge_graph", None),
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="ontology_predicate_proposal_approved",
        summary=f"Added ontology predicate: {msg}",
        details={
            "proposal_id": proposal_id,
            "predicate": result.get("added"),
            "resolved_fallbacks": result.get("resolved_fallbacks"),
        },
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/ontology-predicates/proposals/{proposal_id}/reject")
async def reject_ontology_predicate_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a pending ontology-predicate proposal.

    Re-proposes at the next cadence while the extractor still produces it —
    dismiss means "not now", not "never", because the gap is still real. To
    silence one permanently add it to the detector's ``never_propose`` list.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "ontology-predicate", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "ontology-predicate", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="ontology_predicate_proposal_rejected",
        summary=f"Dismissed ontology-predicate proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "predicate": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Tool routes ───────────────────────────────────────────────────────


@router.get("/tools/proposals")
async def list_tool_proposals(request: Request) -> dict:
    """Return every pending tool proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "tool")
    serialized = [p.to_dict() for p in items]
    return {
        "proposals": serialized,
        "total": len(serialized),
    }


@router.post("/tools/proposals/{proposal_id}/approve")
async def approve_tool_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve a pending tool proposal by scaffolding a Python stub.

    Tools require Python code to land — but the engine can produce a
    copy-pastable stub at
    ``<vault>/agntspace/system/proposed_tools/<tool_name>.py`` carrying
    the tool name, granting skills, and the registration boilerplate.
    The developer (or healer) replaces the ``raise NotImplementedError``
    with the real handler and moves the file into the codebase.

    HTTP status mapping (closed enum from ``approve_tool_proposal``):

    * 200 ``stub_scaffolded`` — stub written, pending removed.
    * 200 ``stub_already_exists`` — stub on disk, pending removed (idempotent).
    * 404 ``not_found`` — proposal id unknown.
    * 422 ``invalid_tool_name`` — tool name isn't a legal Python
      identifier; refuse to scaffold an unimportable file. Pending
      NOT removed so user retries after renaming.
    * 500 ``stub_write_failed`` — filesystem error; pending NOT
      removed so retry works once the underlying issue is fixed.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.missing_tool_detector import approve_tool_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    proposal = get_proposal(root, "tool", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    ok, status, details = approve_tool_proposal(root, proposal_id)
    if not ok:
        if status == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        if status == "invalid_tool_name":
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "invalid_tool_name",
                    "message": (
                        f"Tool name {details.get('tool_name', '')!r} is not a "
                        "legal Python identifier. Refusing to scaffold an "
                        "unimportable stub. Rename the skill's "
                        "tools_granted entry first."
                    ),
                    **details,
                },
            )
        if status == "stub_write_failed":
            raise HTTPException(
                status_code=500,
                detail={"error": status, **details},
            )
        raise HTTPException(status_code=400, detail={"error": status, **details})

    summary_verb = (
        "Scaffolded stub for"
        if status == "stub_scaffolded"
        else "Stub already exists for"
    )
    await _emit_activity(
        request,
        category="agent",
        action="tool_proposal_approved",
        summary=(
            f"{summary_verb} tool {proposal.target!r} at "
            f"{details.get('stub_path', '')}"
        ),
        details={
            "proposal_id": proposal_id,
            "tool": proposal.target,
            "stub_path": details.get("stub_path", ""),
            "granting_skills": proposal.payload.get("granting_skills", []),
            "edit_status": status,
        },
        importance="medium",
    )
    return {
        "approved": proposal_id,
        "status": status,
        "tool": proposal.target,
        "stub_path": details.get("stub_path", ""),
    }


@router.post("/tools/proposals/{proposal_id}/reject")
async def reject_tool_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending tool proposal."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "tool", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "tool", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="tool_proposal_rejected",
        summary=f"Rejected tool proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "tool": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Remediation-gap routes (Rule 26) ──────────────────────────────────


@router.get("/remediation-gaps/proposals")
async def list_remediation_gap_proposals(request: Request) -> dict:
    """Return every pending remediation-gap proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "remediation-gap")]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/remediation-gaps/proposals/{proposal_id}/approve")
async def approve_remediation_gap_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Acknowledge a remediation gap: the fix is accepted as real work.

    Approval here is deliberately an ACKNOWLEDGEMENT, not an automated fix.
    The gap is by definition one that only code can close — a missing parser,
    a missing OCR path — and pretending otherwise would be the fabricated
    capability Rule 16 forbids. What approval buys is a durable, high-importance
    record in the activity log that the user judged this worth building, which
    is what the agent later reads when asked what needs doing.

    The pending row is removed so the inbox drains. If the gap keeps occurring,
    the detector re-files it at the next cadence — dismissing an acknowledgement
    does not make the underlying gap stop being real.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "remediation-gap", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "remediation-gap", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")

    affected = proposal.payload.get("affected_count", 0)
    await _emit_activity(
        request,
        category="agent",
        action="remediation_gap_acknowledged",
        summary=(
            f"Accepted as work to do: {proposal.title} "
            f"({affected} affected file(s))"
        ),
        details={
            "proposal_id": proposal_id,
            "rule_id": proposal.payload.get("rule_id", proposal.target),
            "affected_count": affected,
            "cause": proposal.payload.get("cause", ""),
            "examples": proposal.examples,
        },
        importance="high",
    )
    return {
        "approved": proposal_id,
        "status": "acknowledged",
        "rule_id": proposal.target,
        "affected_count": affected,
    }


@router.post("/remediation-gaps/proposals/{proposal_id}/reject")
async def reject_remediation_gap_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a remediation-gap proposal.

    Re-files at the next cadence while the gap still occurs — dismiss means
    "not now", never "never again", because the failures are still happening.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "remediation-gap", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "remediation-gap", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="remediation_gap_dismissed",
        summary=f"Dismissed remediation gap: {proposal.target}",
        details={"proposal_id": proposal_id, "rule_id": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Agent routes ──────────────────────────────────────────────────────


@router.get("/agents/proposals")
async def list_agent_proposals(request: Request) -> dict:
    """Return every pending agent-skill ownership proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "agent")
    serialized = [p.to_dict() for p in items]
    return {
        "proposals": serialized,
        "total": len(serialized),
    }


@router.post("/agents/proposals/{proposal_id}/approve")
async def approve_agent_proposal_route(
    request: Request,
    proposal_id: str,
    body: _AgentApproveRequest | None = None,
) -> dict[str, Any]:
    """Add the orphan skill to the chosen agent's ``skills:`` list.

    Approval is **active** — it edits ``<vault>/agntspace/system/agents/{owner}.md``
    in place to append the skill name to the agent's ``skills:`` YAML
    list (idempotent, atomic write, surgical line insert that preserves
    comments).

    Body shape: ``{"chosen_owner": "<agent_key>"}`` — pick which
    specialist receives the orphan. When omitted, falls back to the
    proposal's ``suggested_owner_agent``. The unified inbox sends
    ``chosen_owner`` from the agent picker on the proposal card.

    Returns ``{approved, status, agent_file, owner, skill}`` on success
    so the UI can surface the edited file in a toast and offer a
    deep-link.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.missing_agent_detector import approve_agent_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    proposal = get_proposal(root, "agent", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    chosen_owner = body.chosen_owner if body else None
    ok, status, details = approve_agent_proposal(
        root, proposal_id, chosen_owner=chosen_owner,
    )
    if not ok:
        if status == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        if status == "no_owner_chosen":
            # 422 = unprocessable: the request was structurally valid
            # but the user must pick an owner. Surface the suggestions
            # the proposal carries so the UI can render a picker.
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "no_owner_chosen",
                    "message": (
                        "Pick an agent to receive this skill. Pass "
                        "{\"chosen_owner\": \"<agent_key>\"} in the body."
                    ),
                    "suggested_owners": details.get("suggested_owners", []),
                    "skill": details.get("skill", ""),
                },
            )
        if status == "agent_file_missing":
            raise HTTPException(
                status_code=400,
                detail=(
                    f"agent file not found: {details.get('owner')!r}. "
                    "Did you mistype the agent key? Check "
                    "<vault>/agntspace/system/agents/."
                ),
            )
        if status == "frontmatter_malformed":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Agent {details.get('owner')!r} has malformed YAML "
                    "frontmatter — fix it manually before approving."
                ),
            )
        if status == "agent_has_no_skills_block":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Agent {details.get('owner')!r} has no `skills:` "
                    "block in frontmatter — add one manually first."
                ),
            )
        # Generic write-failed / read-failed — surface the raw status
        # so the user has something to debug.
        raise HTTPException(status_code=500, detail=status)

    summary_verb = (
        "Added"
        if status == "added"
        else "Skill already present on"  # idempotent path
    )
    await _emit_activity(
        request,
        category="agent",
        action="agent_proposal_approved",
        summary=(
            f"{summary_verb} {proposal.target!r} to "
            f"{details.get('owner')!r} skills list"
        ),
        details={
            "proposal_id": proposal_id,
            "skill": proposal.target,
            "owner": details.get("owner"),
            "agent_file": details.get("agent_file"),
            "edit_status": status,
        },
        importance="medium",
    )
    # Build a vault-relative path for the UI deep-link (so the user
    # can click through to /files?path=... and see what changed).
    agent_file_abs = details.get("agent_file") or ""
    rel_path = ""
    if agent_file_abs:
        try:
            rel_path = str(Path(agent_file_abs).relative_to(root)).replace("\\", "/")
        except (ValueError, OSError):
            rel_path = ""
    return {
        "approved": proposal_id,
        "status": status,  # "added" | "already_present"
        "skill": proposal.target,
        "owner": details.get("owner"),
        "agent_file": rel_path,
    }


@router.post("/agents/proposals/refresh")
async def refresh_agent_proposals_route(request: Request) -> dict[str, Any]:
    """Re-run the missing-agent detector NOW (bypasses heartbeat cadence).

    Useful when the heuristic was changed and the user wants to refresh
    stale suggestions without waiting for the next 24h scan. Clears the
    pending queue first (so re-detection writes fresh entries) then
    triggers ``detect_and_propose()`` on the live detector.

    Body: none. Returns the detector's report dict.
    """
    detector = getattr(request.app.state, "missing_agent_detector", None)
    if detector is None:
        raise HTTPException(status_code=503, detail="detector unavailable")

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    # Clear existing pending agent proposals so re-detection isn't
    # short-circuited by skip_if_pending. Keeps the operation honest:
    # the user is asking "what would the detector propose RIGHT NOW".
    from agntspace.automation.capability_proposals import (
        list_pending,
        reject_proposal,
    )
    cleared = 0
    for p in list_pending(root, "agent"):
        if reject_proposal(root, "agent", p.proposal_id):
            cleared += 1

    try:
        report = await detector.detect_and_propose()
    except Exception as exc:
        log.exception("missing-agent refresh failed")
        raise HTTPException(status_code=500, detail=f"detect failed: {exc}") from exc

    await _emit_activity(
        request,
        category="agent",
        action="missing_agent_proposals_refreshed",
        summary=(
            f"User triggered missing-agent re-detection: cleared "
            f"{cleared} stale, wrote {report.get('proposals_written', 0)} "
            f"fresh proposals."
        ),
        details={"cleared": cleared, **{k: v for k, v in report.items() if k != "proposals"}},
        importance="medium",
    )
    return {
        "cleared_stale": cleared,
        **report,
    }


@router.post("/agents/proposals/{proposal_id}/reject")
async def reject_agent_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending agent-skill proposal."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "agent", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "agent", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="agent_proposal_rejected",
        summary=f"Rejected orphan-skill ownership proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "skill": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Skill-completeness routes ────────────────────────────────────────


@router.get("/skill-completeness/proposals")
async def list_skill_completeness_proposals(request: Request) -> dict:
    """Return every pending skill-completeness proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "skill-completeness")
    serialized = [p.to_dict() for p in items]
    return {
        "proposals": serialized,
        "total": len(serialized),
    }


@router.post("/skill-completeness/proposals/{proposal_id}/approve")
async def approve_skill_completeness_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve a skill-completeness proposal by scaffolding empty
    ``triggers: []`` and/or ``tools_granted: []`` blocks in the
    skill's SKILL.md frontmatter (2026-05-16 active-approve sweep).

    The scaffolder closes the structural-gap side — adds the YAML
    blocks the user is missing. Trigger phrases + tool names remain
    the user's responsibility because they're domain-specific. The
    response carries the vault-relative ``skill_path`` so the UI can
    deep-link to ``/files?path=...`` for value entry.

    HTTP status mapping (closed enum from
    ``approve_skill_completeness_proposal``):

    * 200 ``scaffolded_blocks`` — at least one block added, pending removed.
    * 200 ``already_complete`` — both blocks present already, pending removed.
    * 404 ``not_found`` — proposal id unknown.
    * 410 ``skill_md_missing`` — SKILL.md file vanished between detect + approve.
    * 422 ``skill_path_missing`` — legacy proposal without payload.skill_path.
      User refreshes detector to get a fresh proposal with the path.
    * 409 ``frontmatter_malformed`` — fix YAML manually first.
    * 500 ``skill_md_unreadable`` / ``write_failed`` — filesystem error.

    Failure paths preserve the pending proposal so retry works after
    the underlying issue is fixed.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.skill_completeness_detector import (
        approve_skill_completeness_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    proposal = get_proposal(root, "skill-completeness", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    # Legacy-payload fallback: proposals written BEFORE the detector
    # learned to stamp ``skill_path`` (pre-2026-04-29) leave the field
    # empty. Resolve via SkillLoader before invoking the approve
    # function so the scaffolder has a target file. Mirrors the
    # detector's prefix logic so the same vault-relative shape works
    # for both old + new proposals.
    payload = proposal.payload or {}
    if not (payload.get("skill_path") or "").strip():
        skill_loader = getattr(request.app.state, "skills", None)
        if skill_loader is not None:
            try:
                skill_obj = skill_loader.get_skill(proposal.target)
                raw = (
                    (getattr(skill_obj, "path", "") or "")
                    if skill_obj is not None
                    else ""
                )
                if raw:
                    p = Path(raw)
                    resolved = ""
                    if p.is_absolute():
                        try:
                            resolved = str(
                                p.relative_to(root),
                            ).replace("\\", "/")
                        except ValueError:
                            resolved = str(p).replace("\\", "/")
                    else:
                        resolved = (
                            "agntspace/system/skills/"
                            + raw.replace("\\", "/")
                        )
                    if resolved:
                        # Stamp the proposal payload on disk so the
                        # approve function sees the resolved path.
                        import json

                        from agntspace.automation.capability_proposals import (
                            pending_dir,
                        )
                        file_path = pending_dir(root, "skill-completeness") / (
                            f"{proposal_id}.json"
                        )
                        try:
                            data = json.loads(
                                file_path.read_text(encoding="utf-8"),
                            )
                            data.setdefault("payload", {})[
                                "skill_path"
                            ] = resolved
                            file_path.write_text(
                                json.dumps(data), encoding="utf-8",
                            )
                        except OSError:
                            log.debug(
                                "skill-completeness route: payload "
                                "rewrite failed",
                                exc_info=True,
                            )
            except Exception:
                log.debug(
                    "skill-completeness route: skill_path fallback "
                    "failed for %s",
                    proposal.target,
                    exc_info=True,
                )

    ok, status, details = approve_skill_completeness_proposal(
        root, proposal_id,
    )
    if not ok:
        if status == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        if status == "skill_path_missing":
            raise HTTPException(
                status_code=422,
                detail={
                    "error": status,
                    "message": (
                        f"Proposal for {proposal.target!r} has no skill_path. "
                        "Re-run the detector via "
                        "POST /api/skill-completeness/proposals/refresh "
                        "to get a fresh proposal with the path."
                    ),
                    **details,
                },
            )
        if status == "skill_md_missing":
            raise HTTPException(
                status_code=410,
                detail={
                    "error": status,
                    "message": (
                        f"SKILL.md for {proposal.target!r} vanished between "
                        "detect and approve. Restore the file, then refresh."
                    ),
                    **details,
                },
            )
        if status == "frontmatter_malformed":
            raise HTTPException(
                status_code=409,
                detail={
                    "error": status,
                    "message": (
                        f"SKILL.md for {proposal.target!r} has malformed "
                        "frontmatter. Fix the YAML manually before approving."
                    ),
                    **details,
                },
            )
        if status in ("skill_md_unreadable", "write_failed"):
            raise HTTPException(
                status_code=500,
                detail={"error": status, **details},
            )
        raise HTTPException(status_code=400, detail={"error": status, **details})

    summary_verb = (
        "Scaffolded empty blocks for"
        if status == "scaffolded_blocks"
        else "Both blocks already present on"
    )
    added_blocks = details.get("added_blocks") or []
    await _emit_activity(
        request,
        category="agent",
        action="skill_completeness_proposal_approved",
        summary=(
            f"{summary_verb} {proposal.target!r}"
            f" (added: {', '.join(added_blocks) or '<none>'})"
        ),
        details={
            "proposal_id": proposal_id,
            "skill": proposal.target,
            "skill_path": details.get("skill_path", ""),
            "added_blocks": added_blocks,
            "missing_triggers": details.get("missing_triggers", False),
            "missing_tools_granted": details.get("missing_tools_granted", False),
            "edit_status": status,
        },
        importance="medium",
    )
    return {
        "approved": proposal_id,
        "status": status,
        "skill": details.get("skill", ""),
        "skill_path": details.get("skill_path", ""),
        "added_blocks": added_blocks,
        "missing_triggers": details.get("missing_triggers", False),
        "missing_tools_granted": details.get("missing_tools_granted", False),
    }


@router.post("/skill-completeness/proposals/refresh")
async def refresh_skill_completeness_proposals_route(
    request: Request,
) -> dict[str, Any]:
    """Re-run the skill-completeness detector NOW (bypasses heartbeat
    cadence). Same shape as ``/agents/proposals/refresh``.

    Useful when the detector's payload schema was updated (e.g. when
    ``skill_path`` was added 2026-04-29) and the user wants existing
    proposals rewritten with fresh payloads instead of waiting for the
    next 24h scan. Clears the pending queue first so re-detection
    isn't short-circuited by ``skip_if_pending``.
    """
    detector = getattr(request.app.state, "skill_completeness_detector", None)
    if detector is None:
        raise HTTPException(status_code=503, detail="detector unavailable")

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    from agntspace.automation.capability_proposals import (
        list_pending,
        reject_proposal,
    )
    cleared = 0
    for p in list_pending(root, "skill-completeness"):
        if reject_proposal(root, "skill-completeness", p.proposal_id):
            cleared += 1

    try:
        report = await detector.detect_and_propose()
    except Exception as exc:
        log.exception("skill-completeness refresh failed")
        raise HTTPException(status_code=500, detail=f"detect failed: {exc}") from exc

    await _emit_activity(
        request,
        category="agent",
        action="skill_completeness_proposals_refreshed",
        summary=(
            f"User triggered skill-completeness re-detection: cleared "
            f"{cleared} stale, wrote {report.get('proposals_written', 0)} "
            f"fresh proposals."
        ),
        details={"cleared": cleared, **{k: v for k, v in report.items() if k != "proposals"}},
        importance="medium",
    )
    return {"cleared_stale": cleared, **report}


@router.post("/skill-completeness/proposals/{proposal_id}/reject")
async def reject_skill_completeness_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending skill-completeness proposal."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "skill-completeness", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "skill-completeness", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="skill_completeness_proposal_rejected",
        summary=f"Rejected skill-completeness proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "skill": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Stale-skill routes (Hermes-borrow #3, 2026-05-16 night) ────────


@router.get("/stale-skills/proposals")
async def list_stale_skill_proposals_route(request: Request) -> dict[str, Any]:
    """List pending stale-skill proposals (Rule 20 shape).

    Hermes-borrow #3 follow-up — companion to the MVP detector shipped
    in commit 5a7671f. Read-only — surfaces what's in the queue so
    the unified inbox + Skills page can render counts.
    """
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0, "has_more": False, "available": False}
    try:
        items = list_pending(root, "stale-skill")
    except Exception:
        log.exception("stale-skill list_pending failed")
        return {"proposals": [], "total": 0, "has_more": False, "available": False}
    payload = [p.to_dict() for p in items]
    return {
        "proposals": payload,
        "total": len(payload),
        "has_more": False,
        "available": True,
    }


# ── Model-catalog staleness routes (Rule 21, 2026-07-02) ─────────────


@router.get("/model-catalog/proposals")
async def list_model_catalog_proposals(request: Request) -> dict:
    """Return every pending model-catalog staleness proposal (at most
    one in practice — the catalog is a single unit), newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "model-catalog")
    serialized = [p.to_dict() for p in items]
    return {
        "proposals": serialized,
        "total": len(serialized),
    }


@router.post("/model-catalog/proposals/{proposal_id}/approve")
async def approve_model_catalog_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve a model-catalog staleness proposal — acknowledgment only.

    Refreshing the catalog is a research + edit task (verify provider
    lineups, update the three model-routing YAMLs + code family gates,
    bump ``catalog.refreshed``). Auto-bumping the stamp here would
    fabricate a verification (Rule 16), so approval removes the pending
    file, emits an activity event carrying the refresh instructions,
    and returns them so the UI can surface the next step.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.model_catalog_detector import (
        approve_model_catalog_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    proposal = get_proposal(root, "model-catalog", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    ok, status, details = approve_model_catalog_proposal(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")

    await _emit_activity(
        request,
        category="agent",
        action="model_catalog_proposal_approved",
        summary=(
            "Model-catalog refresh acknowledged — ask the agent to "
            "'refresh the model catalog' (verify provider lineups, update "
            "models/pricing/capabilities YAML + vault copies, bump "
            "catalog.refreshed)."
        ),
        details={
            "proposal_id": proposal_id,
            "target": proposal.target,
            **details,
        },
        importance="high",
    )
    return {
        "approved": proposal_id,
        "status": status,
        "target": proposal.target,
        **details,
    }


@router.post("/model-catalog/proposals/{proposal_id}/reject")
async def reject_model_catalog_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending model-catalog staleness proposal.

    Note: while the catalog stays stale the detector re-proposes at
    its next cadence (24h default). Silence it durably by refreshing
    the catalog or setting ``enabled: false`` in the vault copy of
    ``model-catalog-detect/config/detect.yaml``.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "model-catalog", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "model-catalog", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="model_catalog_proposal_rejected",
        summary=f"Rejected model-catalog refresh proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Model-market routes (Rule 21, 2026-09-11) ────────────────────────
#
# A local model the registry offers that the capability table has never heard
# of. Approval is ACKNOWLEDGEMENT: adopting a model means writing a measured
# capability entry (tool_calling, ctx_window, vision) and pulling weights, and
# a button claiming either would overstate what it did (Rule 16).


@router.get("/model-market/proposals")
async def list_model_market_proposals(request: Request) -> dict:
    """Pending model-market proposals — one per uncovered model, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "model-market")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/model-market/proposals/{proposal_id}/approve")
async def approve_model_market_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Acknowledge a new-model finding: clear the card, record the model.

    Nothing is pulled and nothing is routed. The screen stops offering this
    model once the capability table can describe it — which is the same thing
    as the vault being able to route to it.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    proposal = get_proposal(root, "model-market", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    # `reject_proposal` is the file-removal primitive BOTH verbs share (the
    # model-catalog approve does the same) — the name describes the storage
    # operation, not the user's judgement, which the activity event records.
    if not reject_proposal(root, "model-market", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")

    payload = proposal.payload if isinstance(proposal.payload, dict) else {}
    await _emit_activity(
        request,
        category="llm",
        action="model_market_proposal_approved",
        summary=(
            f"Noted {proposal.target} as a model to consider — nothing was pulled "
            "and nothing was routed to it."
        ),
        details={
            "proposal_id": proposal_id,
            "target": proposal.target,
            "capabilities": payload.get("capabilities", []),
            "url": payload.get("url", ""),
        },
        importance="low",
    )
    return {"approved": proposal_id, "target": proposal.target, "pulled": False}


@router.post("/model-market/proposals/{proposal_id}/reject")
async def reject_model_market_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a new-model finding.

    The screen runs daily, so a dismissed model returns tomorrow. Silence it
    durably by adding it to the capability table, or by widening
    ``ignore_patterns`` in the model-market-detect skill config.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "model-market", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "model-market", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="llm",
        action="model_market_proposal_rejected",
        summary=f"Dismissed new-model suggestion: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Model-release routes (Rule 21, 2026-10-02) ───────────────────────
#
# A cloud provider lists a recent model the model-routing catalog does not
# name. One card per provider. Both verbs are remembered per model id in the
# vault (`model_release_detector.record_decision`), so a decided model never
# returns — unlike the model-market card, whose dismissal lasts a day.


@router.get("/model-release/proposals")
async def list_model_release_proposals(request: Request) -> dict:
    """Pending model-release proposals — one per provider, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "model-release")]
    return {"proposals": serialized, "total": len(serialized)}


async def _decide_model_release(request: Request, proposal_id: str, decision: str) -> dict[str, Any]:
    import asyncio

    from agntspace.automation.model_release_detector import record_decision

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, status, details = await asyncio.to_thread(record_decision, root, proposal_id, decision)
    if not ok:
        if status == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=500, detail="the decision could not be saved")
    models = details.get("models", [])
    provider = details.get("provider", "")
    verb = "Acknowledged" if decision == "acknowledged" else "Dismissed"
    await _emit_activity(
        request,
        category="llm",
        action=f"model_release_proposal_{'approved' if decision == 'acknowledged' else 'rejected'}",
        summary=(
            f"{verb} {len(models)} {provider} model release(s): {', '.join(models)} — "
            "the model catalog and routing are unchanged."
        ),
        details={"proposal_id": proposal_id, "provider": provider, "models": models, "decision": decision},
        importance="low",
    )
    return {"proposal_id": proposal_id, "decision": decision, "provider": provider, "models": models}


@router.post("/model-release/proposals/{proposal_id}/approve")
async def approve_model_release_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Acknowledge the releases on a card. Nothing is added to the catalog and
    nothing routes to them; the models are remembered so the card stays gone."""
    return await _decide_model_release(request, proposal_id, "acknowledged")


@router.post("/model-release/proposals/{proposal_id}/reject")
async def reject_model_release_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Dismiss the releases on a card as not relevant; they are not proposed again."""
    return await _decide_model_release(request, proposal_id, "dismissed")


# ── Model-health routes (Rule 21, 2026-08-12) ────────────────────────


@router.get("/model-health/proposals")
async def list_model_health_proposals(request: Request) -> dict:
    """Pending model-health proposals — one per routed-to model whose
    failure evidence crossed the thresholds."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "model-health")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/model-health/proposals/{proposal_id}/approve")
async def approve_model_health_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve a model-health proposal — acknowledgment only. The detector
    reports evidence; changing what routes to the model stays the USER'S
    move (the /llm Routing panel, a per-agent pin on a module card) — an
    approve click that rerouted work would override the choice this
    feature area exists to protect.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.model_health_detector import (
        approve_model_health_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "model-health", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    ok, status, details = approve_model_health_proposal(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="model_health_proposal_approved",
        summary=(
            f"Model-health finding acknowledged for {details.get('model', '?')} — "
            "levers: /llm Routing panel, per-agent model pins, ollama pull."
        ),
        details={"proposal_id": proposal_id, "target": proposal.target, **details},
        importance="medium",
    )
    return {"approved": proposal_id, "status": status, "target": proposal.target, **details}


@router.post("/model-health/proposals/{proposal_id}/reject")
async def reject_model_health_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending model-health proposal. While the model
    keeps failing at threshold the detector re-proposes at its next
    cadence; silence it durably by changing the routing or raising the
    thresholds in the vault copy of ``model-health-detect/config/detect.yaml``.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "model-health", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "model-health", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="model_health_proposal_rejected",
        summary=f"Rejected model-health proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Ollama-model-update routes (Rule 21, 2026-08-12) ─────────────────


@router.get("/ollama-model-update/proposals")
async def list_ollama_update_proposals(request: Request) -> dict:
    """Pending ollama-model-update proposals — one per installed local
    model whose upstream tag has moved."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "ollama-model-update")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/ollama-model-update/proposals/{proposal_id}/approve")
async def approve_ollama_update_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve an ollama-model-update proposal — acknowledgment only. The
    pull stays manual (`ollama pull <model>` / the /llm Pull button):
    it is a long download, and an approve click claiming to have updated
    the model would overstate what it did (Rule 16). A completed pull
    changes the local digest and retires the finding on the next scan.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.ollama_update_detector import (
        approve_ollama_update_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "ollama-model-update", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    ok, status, details = approve_ollama_update_proposal(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="ollama_model_update_approved",
        summary=(
            f"Update acknowledged for local model {details.get('model', '?')} — "
            f"run `ollama pull {details.get('model', '')}` or use the /llm Pull button."
        ),
        details={"proposal_id": proposal_id, "target": proposal.target, **details},
        importance="medium",
    )
    return {"approved": proposal_id, "status": status, "target": proposal.target, **details}


@router.post("/ollama-model-update/proposals/{proposal_id}/reject")
async def reject_ollama_update_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending ollama-model-update proposal. While the
    installed copy stays behind upstream the detector re-proposes at its
    next cadence; pulling the update (digest change) retires it durably.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "ollama-model-update", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "ollama-model-update", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="ollama_model_update_rejected",
        summary=f"Rejected ollama-model-update proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Agent-anomaly routes (Rule 21; routes added 2026-07-28) ──────────
#
# The detector has shipped proposals of kind ``agent-anomaly`` since
# 2026-05-20 and the unified inbox has always serialized them with
# ``/api/agent-anomaly/proposals/{id}/approve`` and ``/reject`` — but those
# routes were never written, so both buttons 404'd. Found while giving every
# proposal kind honest button semantics: the card promised two actions the
# server could not perform, which is the dead-button failure mode
# ``_WIRED_ACTIONS`` prevents on the remediation side and nothing prevented
# here. Approval is an acknowledgement — the detector reports behaviour, and
# no button can retro-actively change what an agent already did.


@router.get("/agent-anomaly/proposals")
async def list_agent_anomaly_proposals(request: Request) -> dict:
    """Pending agent-anomaly proposals, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "agent-anomaly")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/agent-anomaly/proposals/{proposal_id}/approve")
async def approve_agent_anomaly_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Acknowledge a flagged behaviour — acknowledgment ONLY.

    Changes no agent configuration. The anomaly already happened; the value
    of the click is the durable record that a human judged it real, which is
    what the agent reads later when asked what has been going wrong.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "agent-anomaly", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "agent-anomaly", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")

    await _emit_activity(
        request,
        category="agent",
        action="agent_anomaly_acknowledged",
        summary=f"Acknowledged agent anomaly: {proposal.title}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="high",
    )
    return {
        "approved": proposal_id,
        "status": "acknowledged",
        "target": proposal.target,
        "note": (
            "Acknowledgment only — no agent configuration changed. Tune or "
            "disable the rule in _meta/agent-anomaly/config/rules.yaml if "
            "this behaviour is expected on this vault."
        ),
    }


@router.post("/agent-anomaly/proposals/{proposal_id}/reject")
async def reject_agent_anomaly_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss an agent-anomaly proposal.

    Re-proposes at the next cadence while the rule keeps matching.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "agent-anomaly", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "agent-anomaly", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="agent_anomaly_dismissed",
        summary=f"Dismissed agent-anomaly proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Feature-liveness routes (Rule 21, 2026-07-15) ────────────────────
#
# The detector asks daily, in SQL, whether shipped subsystems actually
# produce. These routes are the user's review surface for what it found.


@router.get("/feature-liveness/proposals")
async def list_feature_liveness_proposals(request: Request) -> dict:
    """Pending feature-liveness proposals, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "feature-liveness")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/feature-liveness/proposals/{proposal_id}/approve")
async def approve_feature_liveness_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Acknowledge and close this review card without claiming recovery.

    There is deliberately no auto-fix here. Making a dead subsystem live
    is a code change; marking it alive because a button was clicked would
    fabricate exactly the verification this detector exists to supply
    (Rule 16). Acknowledgment emits an audit event but deliberately leaves
    the incident pending. Only measured recovery or explicitly disabling the
    configured expectation closes the underlying condition. The reviewed
    measurement stays suppressed until its evidence materially changes.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.feature_liveness_detector import acknowledge_incident

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "feature-liveness", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not acknowledge_incident(root, proposal):
        raise HTTPException(status_code=409, detail="proposal changed before acknowledgment")
    await _emit_activity(
        request,
        category="agent",
        action="feature_liveness_acknowledged",
        summary=(
            f"Acknowledged feature error: {proposal.title}. The review card "
            "was closed without claiming measured recovery."
        ),
        details={
            "proposal_id": proposal_id,
            "target": proposal.target,
            "count": proposal.payload.get("count"),
            "last_seen": proposal.payload.get("last_seen"),
        },
        importance="high",
    )
    return {
        "approved": proposal_id,
        "status": "acknowledged",
        "closed": True,
        "target": proposal.target,
        "note": "Acknowledged and removed. A materially changed incident will create a new card.",
    }


@router.post("/feature-liveness/proposals/{proposal_id}/reject")
# ui-exempt:deprecated — compatibility endpoint; incidents have no UI close action.
async def reject_feature_liveness_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Record a dismissal attempt without closing the operational incident.

    The incident stays visible while the subsystem remains silent. To close
    an expectation that is intentionally unused, set ``enabled: false`` on its entry
    in the vault copy of ``feature-liveness-detect/config/detect.yaml`` —
    a visible, reviewed edit rather than a click that hides a dead feature.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "feature-liveness", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="feature_liveness_dismissed",
        summary=f"Dismissal did not close feature error: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {
        "rejected": proposal_id,
        "status": "still_open",
        "persistent": True,
        "note": "Operational incidents close only after measured recovery or an explicitly disabled expectation.",
    }


@router.post("/stale-skills/proposals/{proposal_id}/approve")
async def approve_stale_skill_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve = actually archive the skill.

    Moves ``<skills_dir>/<category>/<name>/`` to
    ``<skills_dir>/<category>/.archive/<name>/`` (dot-prefixed →
    universal skip rule excludes it from every traversal so the
    archived skill is gone from agent's world). Pending proposal file
    is removed on successful move.

    Failure paths return HTTP status codes mapping to the closed enum
    in ``approve_stale_skill_proposal``:

      - ``not_found`` → 404
      - ``skill_not_loaded`` → 410 Gone (proposal stale; cleaned up)
      - ``path_unresolvable`` / ``skill_md_missing`` → 422 (config issue)
      - ``move_failed`` → 500 (filesystem error)

    On success: reloads the SkillLoader so the archived skill drops
    from the active cache. Emits HIGH-importance activity event —
    vault structural changes warrant a toast.
    """
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.stale_skill_detector import (
        approve_stale_skill_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")

    skills_loader = getattr(request.app.state, "skills", None)
    skills_dir = getattr(request.app.state, "skills_dir", None)
    if skills_loader is None or skills_dir is None:
        raise HTTPException(status_code=503, detail="skills not wired")

    proposal = get_proposal(root, "stale-skill", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")

    ok, status, details = approve_stale_skill_proposal(
        root, proposal_id,
        skill_loader=skills_loader,
        skills_dir=Path(skills_dir),
    )
    if not ok:
        if status == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        if status == "skill_not_loaded":
            raise HTTPException(
                status_code=410,
                detail={
                    "error": status,
                    "message": (
                        f"Skill '{proposal.target}' no longer in the loader — "
                        "stale proposal cleaned up."
                    ),
                    **details,
                },
            )
        if status in ("path_unresolvable", "skill_md_missing"):
            raise HTTPException(
                status_code=422,
                detail={"error": status, **details},
            )
        if status == "move_failed":
            raise HTTPException(
                status_code=500,
                detail={"error": status, **details},
            )
        # Defensive fallthrough — unknown status
        raise HTTPException(status_code=400, detail={"error": status, **details})

    # Filesystem move succeeded — reload loader so archived skill drops
    # from cache. Fail-soft: a reload failure doesn't undo the archive.
    try:
        skills_loader.load_all()
    except Exception:
        log.warning("skill_loader.load_all() failed post-archive", exc_info=True)

    await _emit_activity(
        request,
        category="skills",
        action="stale_skill_archived",
        summary=f"Archived stale skill: {proposal.target}",
        details={
            "proposal_id": proposal_id,
            "skill": proposal.target,
            "from": details.get("from", ""),
            "to": details.get("to", ""),
        },
        importance="high",
    )
    return {
        "approved": proposal_id,
        "status": status,
        "skill": proposal.target,
        "archived_to": details.get("to", ""),
    }


@router.post("/stale-skills/proposals/{proposal_id}/reject")
async def reject_stale_skill_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject = remove pending file, keep skill active.

    Acknowledges the user's "no — keep this skill". The MVP doesn't
    write a cooldown marker yet (would prevent re-proposing for N
    months); for now, the same skill will re-propose on the next
    weekly heartbeat tick if it stays stale. User can pin the skill
    in detect.yaml's pinned_skills to permanently exempt.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "stale-skill", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "stale-skill", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="skills",
        action="stale_skill_proposal_rejected",
        summary=f"Kept stale skill: {proposal.target}",
        details={"proposal_id": proposal_id, "skill": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Calendar promotions (Calendar v2, 2026-07-27) ────────────────────


@router.get("/calendar-promotions/proposals")
async def list_calendar_promotion_proposals(request: Request) -> dict:
    """Return every pending calendar-promotion proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "calendar-promotion")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/calendar-promotions/proposals/{proposal_id}/approve")
async def approve_calendar_promotion_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Create the real calendar entry and resolve the originating open loop.

    A birthday/anniversary routes through ``CalendarService.record_person_date``
    so it lands as a graph fact AND a yearly event — the same call the agent
    tool makes, so approving here is never a thinner result than asking.
    """
    from agntspace.automation.calendar_promotion_detector import (
        approve_calendar_promotion_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    body: dict = {}
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 — an empty body is the normal case
        body = {}
    ok, msg, result = await approve_calendar_promotion_proposal(
        root, proposal_id,
        calendar_service=getattr(state, "calendar_service", None),
        calendar_store=getattr(state, "calendar_store", None),
        activity=getattr(state, "activity_logger", None),
        writer=getattr(state, "writer", None),
        vault_reader=getattr(state, "vault", None),
        overrides=body if isinstance(body, dict) else None,
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="calendar_promotion_proposal_approved",
        summary=f"Added to the calendar from the follow-up list: {msg}",
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/calendar-promotions/proposals/{proposal_id}/reject")
async def reject_calendar_promotion_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss a pending calendar-promotion proposal.

    The open loop stays exactly where it is. Re-proposes at the next cadence
    while the entry is still on the follow-up list — dismiss means "not now",
    because the request genuinely still has no date attached.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "calendar-promotion", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "calendar-promotion", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="calendar_promotion_proposal_rejected",
        summary=f"Left on the follow-up list: {proposal.target}",
        details={"proposal_id": proposal_id},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Calendar over-booking (Calendar v2 P5) ───────────────────────────


@router.get("/calendar-overbookings/proposals")
async def list_overbooking_proposals(request: Request) -> dict:
    """Return every pending over-booking proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "calendar-overbooking")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/calendar-overbookings/proposals/{proposal_id}/approve")
async def approve_overbooking_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Move the conflicting event to the suggested time, or acknowledge it.

    A request body may carry its own ``start``/``end`` — the user's chosen time
    always beats the computed suggestion. When the proposal is advisory (no
    free slot was found), approving records the acknowledgement and changes
    nothing, which is the honest outcome rather than a no-op dressed as a fix.
    """
    from agntspace.automation.overbooking_detector import approve_overbooking_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 — an empty body is the normal case
        body = {}
    ok, msg, result = await approve_overbooking_proposal(
        root, proposal_id,
        calendar_store=getattr(state, "calendar_store", None),
        activity=getattr(state, "activity_logger", None),
        overrides=body if isinstance(body, dict) else None,
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="overbooking_proposal_approved",
        summary=(
            f"Resolved a double-booking: {result.get('summary', '')}"
            if result.get("moved")
            else f"Acknowledged a double-booking: {result.get('summary', '')}"
        ),
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/calendar-overbookings/proposals/{proposal_id}/reject")
async def reject_overbooking_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Dismiss an over-booking proposal — both events stay exactly as they are.

    Re-proposes at the next cadence while the clash still exists, because
    dismissing means "I know, it's fine", and a clash the user deliberately
    kept is still worth one reminder if it is still there next week.
    """
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "calendar-overbooking", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "calendar-overbooking", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="overbooking_proposal_rejected",
        summary=f"Kept the double-booking: {proposal.target}",
        details={"proposal_id": proposal_id},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Pseudo-entity stubs (Rule 21) ────────────────────────────────────
#
# Wiki pages whose title describes something rather than naming it, so no
# source can ever fill them. Same acknowledge-only shape as duplicate-article
# and for the same reason: the remedy is a DELETE, and `delete_article` is a
# hard unlink() with no archive. A one-click approve that destroys pages is
# not a trade to make on the user's behalf, and claiming a repair that is not
# performed is what Rule 16 forbids. The card carries the path so the user can
# act on it directly.


@router.get("/pseudo-entity-stubs/proposals")
async def list_pseudo_entity_proposals(request: Request) -> dict:
    """Return every pending pseudo-entity-stub proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "pseudo-entity-stub")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/pseudo-entity-stubs/proposals/{proposal_id}/approve")
async def approve_pseudo_entity_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Record that the user agrees this page can never be filled.

    Deliberately does NOT delete — see the module comment above. The response
    says `deleted: False` explicitly so a caller cannot read a 200 as "the
    page is gone".
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "pseudo-entity-stub", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    # Same storage mechanic as reject — clearing the queue entry. What differs
    # is the JUDGEMENT recorded, which the activity event carries.
    if not reject_proposal(root, "pseudo-entity-stub", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    payload = proposal.payload or {}
    await _emit_activity(
        request,
        category="knowledge",
        action="pseudo_entity_stub_confirmed",
        summary=f"Confirmed unfillable stub: {proposal.target}",
        details={
            "proposal_id": proposal_id,
            "target": proposal.target,
            "title": payload.get("title", ""),
            "kb": payload.get("kb", ""),
            "age_days": payload.get("age_days"),
        },
        importance="low",
    )
    return {
        "acknowledged": proposal_id,
        "deleted": False,
        "path": payload.get("path", proposal.target),
        "note": "Recorded for review. The page was not deleted.",
    }


@router.post("/pseudo-entity-stubs/proposals/{proposal_id}/reject")
async def reject_pseudo_entity_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss — the title is a legitimate name for a real subject.

    The scan runs daily and the page is still an old empty stub, so this
    returns tomorrow unless the page fills or is renamed.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "pseudo-entity-stub", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "pseudo-entity-stub", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="pseudo_entity_stub_dismissed",
        summary=f"Dismissed unfillable-stub proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Market-data gaps (investor) ──────────────────────────────────────
#
# Approve is the only proposal kind here that reaches the NETWORK, so it is
# gated on `fetch_market_data` twice: by the contract-middleware mapping in
# front of this route, and again inside the approve function (which the cron
# path also uses, where no middleware exists). Belt and braces on the one
# action that leaves the machine.


@router.get("/falsifier-breaches/proposals")
async def list_falsifier_breach_proposals(request: Request) -> dict[str, Any]:
    """# arch:bounded-by-domain — one per open falsifier, a short list by construction."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"items": [], "total": 0, "has_more": False}
    rows = [p.as_dict() for p in list_pending(root, "falsifier-breach")]
    return {"items": rows, "total": len(rows), "has_more": False}


@router.post("/falsifier-breaches/proposals/{proposal_id}/approve")
async def approve_falsifier_breach_proposal(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """ACKNOWLEDGE. Deliberately not a repair, and the card says so.

    A falsifier says the stated reason for holding no longer survives its own
    test. Whether that means exit, trim, or "I hold anyway" is a judgement the
    journal exists to RECORD, not one a detector may make — so this clears the
    reminder and nothing else. It does not sell, does not mark the falsifier
    tripped, and does not close the thesis.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault not ready")
    found = get_proposal(root, "falsifier-breach", proposal_id)
    if found is None:
        raise HTTPException(status_code=404, detail="no such proposal")
    # Same clear-the-card primitive both verbs use. They differ in what they
    # MEAN, and the semantics file is where that difference is stated; making
    # them differ mechanically here would be inventing a distinction the
    # product cannot act on.
    reject_proposal(root, "falsifier-breach", proposal_id)
    return {
        "acknowledged": True,
        "proposal_id": proposal_id,
        "note": (
            "Acknowledged. Nothing was sold and the falsifier is unchanged — "
            "open the instrument to mark it tripped, retire it, or revise the "
            "thesis."
        ),
    }


@router.post("/falsifier-breaches/proposals/{proposal_id}/reject")
async def reject_falsifier_breach_proposal(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss without recording a view.

    The breach is still true and the instrument page still shows it, so this
    hides the reminder rather than the fact.
    """
    from agntspace.automation.capability_proposals import reject_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault not ready")
    return {"dismissed": reject_proposal(root, "falsifier-breach", proposal_id)}


@router.get("/market-data-gaps/proposals")
async def list_market_data_gap_proposals(request: Request) -> dict:
    """Return every pending market-data gap proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "market-data-gap")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/market-data-gaps/proposals/{proposal_id}/approve")
async def approve_market_data_gap_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Fetch the missing price / rate from a connected provider.

    Returns 200 with ``approved: null`` and an explanatory message when the
    refresh ran but nothing answered — the proposal deliberately stays open,
    because the position is still unpriced and clearing the card would hide a
    gap rather than close it. A 4xx would be wrong: the request succeeded, the
    world just did not have the number.
    """
    from agntspace.investor.gap_detector import approve_market_data_gap_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    ok, msg, result = await approve_market_data_gap_proposal(
        root, proposal_id,
        market=getattr(state, "market_data", None),
        # `contract`, NOT `contract_enforcer` — main.py sets
        # `app.state.contract`. The wrong name here is not an error, it is
        # a None, and a None SKIPS the gate silently: the guard whose
        # input can be empty is a no-op. Caught by reading main.py after
        # a live approve sailed through without asking.
        contract=getattr(state, "contract", None),
        activity=getattr(state, "activity_logger", None),
    )
    if not ok and msg == "proposal_not_found":
        raise HTTPException(status_code=404, detail="proposal not found")
    if ok:
        await _emit_activity(
            request,
            category="user",
            action="market_data_gap_proposal_approved",
            summary=f"Closed market-data gap: {msg}",
            details={"proposal_id": proposal_id, "result": result},
            importance="medium",
        )
    return {
        "approved": proposal_id if ok else None,
        "closed": ok,
        "message": msg,
        "result": result,
    }


@router.post("/market-data-gaps/proposals/{proposal_id}/reject")
async def reject_market_data_gap_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss — this position is priced by hand on purpose.

    A privately-held company has no feed and never will; dismissing says so.
    The scan re-files while the gap is real, which is the honest semantics for
    a gap that has not gone away.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "market-data-gap", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "market-data-gap", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="market_data_gap_dismissed",
        summary=f"Dismissed market-data gap: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Corporate actions + dividends (investor) ─────────────────────────
#
# The only approve verbs in this file that WRITE TO THE FINANCIAL LEDGER.
# Gated on `financial_entry` twice — by the contract-middleware mapping in
# front of these routes, and again inside the approve function, which the
# CLI and any future cron path also use.


def _ca_kind(shape: str) -> str:
    from agntspace.investor.corporate_actions import KIND_DIVIDEND, KIND_SPLIT

    return KIND_SPLIT if shape == "corporate-actions" else KIND_DIVIDEND


async def _ca_list(request: Request, shape: str) -> dict:
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, _ca_kind(shape))
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


async def _ca_approve(request: Request, shape: str, proposal_id: str) -> dict[str, Any]:
    from agntspace.investor.corporate_actions import (
        approve_corporate_action_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    ok, msg, result = await approve_corporate_action_proposal(
        root, proposal_id,
        kind=_ca_kind(shape),
        ledger=getattr(state, "investor_ledger", None),
        replay=getattr(state, "investor_replay", None),
        # `contract`, NOT `contract_enforcer` — main.py sets `app.state.contract`,
        # and getattr on the wrong name returns None, which SKIPS the gate in
        # silence. Same trap that shipped once already this session.
        contract=getattr(state, "contract", None),
        activity=getattr(state, "activity_logger", None),
    )
    if not ok and msg == "proposal_not_found":
        raise HTTPException(status_code=404, detail="proposal not found")
    if ok:
        await _emit_activity(
            request,
            category="user",
            action="corporate_action_proposal_approved",
            summary=f"Recorded a corporate action: {msg}",
            details={"proposal_id": proposal_id, "result": result},
            importance="high",
        )
    return {
        "approved": proposal_id if ok else None,
        "recorded": ok,
        "message": msg,
        "result": result,
    }


async def _ca_reject(request: Request, shape: str, proposal_id: str) -> dict[str, Any]:
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    kind = _ca_kind(shape)
    proposal = get_proposal(root, kind, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, kind, proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="corporate_action_dismissed",
        summary=f"Dismissed corporate-action proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


@router.get("/corporate-actions/proposals")
async def list_corporate_action_proposals(request: Request) -> dict:
    """Pending splits the ledger has not recorded."""
    return await _ca_list(request, "corporate-actions")


@router.post("/corporate-actions/proposals/{proposal_id}/approve")
async def approve_corporate_action_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Record the split and replay the tax lots.

    Returns 200 with ``recorded: false`` and a reason when the ledger refuses —
    the request succeeded, the write did not, and the card stays up because the
    split genuinely has not been applied.
    """
    return await _ca_approve(request, "corporate-actions", proposal_id)


@router.post("/corporate-actions/proposals/{proposal_id}/reject")
async def reject_corporate_action_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss — this did not happen to your holding, or you have handled it."""
    return await _ca_reject(request, "corporate-actions", proposal_id)


@router.get("/dividend-events/proposals")
async def list_dividend_event_proposals(request: Request) -> dict:
    """Pending dividends the ledger has not recorded."""
    return await _ca_list(request, "dividend-events")


@router.post("/dividend-events/proposals/{proposal_id}/approve")
async def approve_dividend_event_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Record the dividend against its payment date."""
    return await _ca_approve(request, "dividend-events", proposal_id)


@router.post("/dividend-events/proposals/{proposal_id}/reject")
async def reject_dividend_event_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss — already recorded elsewhere, or not yours."""
    return await _ca_reject(request, "dividend-events", proposal_id)


# ── Uncategorized-line routes ─────────────────────────────────────────
#
# Rule 21 (2026-08-06). A blank `category_slug` means three different things —
# not yet classified, deliberately skipped, and the classifier could not place
# it — and all three render as the same empty dropdown, which reads as a
# DECISION. Only the third is a capability gap, and it had no surface at all.
#
# APPROVE IS A REAL MUTATION, not an acknowledgement: it records the phrase in
# the VAULT's `dont_autoclassify` (SkillSync-preserved, so user-owned data),
# which is self-resolving — `needs_classification` then returns False, the
# sweep stops re-queueing it, and the detector cannot re-propose it.


@router.get("/uncategorized-lines/proposals")
async def list_uncategorized_line_proposals(request: Request) -> dict:
    """Return every pending uncategorized-line proposal, newest-first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "uncategorized-line")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/uncategorized-lines/proposals/{proposal_id}/approve")
async def approve_uncategorized_line_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Record the phrase as legitimately not auto-classifiable."""
    from agntspace.automation.uncategorized_line_detector import (
        approve_uncategorized_line_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    state = request.app.state
    ok, msg, result = await approve_uncategorized_line_proposal(
        root, proposal_id,
        skills=getattr(state, "skills", None),
        activity=getattr(state, "activity_logger", None),
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    return {"approved": proposal_id, "message": msg, "result": result}


@router.post("/uncategorized-lines/proposals/{proposal_id}/reject")
async def reject_uncategorized_line_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Dismiss the proposal. The phrase re-proposes at the next cadence while
    those lines are still blank — dismiss is not never-again, because the gap
    is still real. Setting a category on the lines resolves it for good."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "uncategorized-line", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "uncategorized-line", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="uncategorized_line_proposal_rejected",
        summary=f"Dismissed uncategorized-line proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "phrase": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Integration-gap routes (Rule 21, bots A2, 2026-09-02) ────────────────


@router.get("/integration-gaps/proposals")
async def list_integration_gap_proposals(request: Request) -> dict:
    """Pending integration-gap proposals — one per integration the agent
    kept needing and could not use."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "integration-gap")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/integration-gaps/proposals/{proposal_id}/approve")
async def approve_integration_gap_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve = acknowledge. Connecting an integration means the user's
    own credentials in the Settings form (Rule 7); no route can do that
    for them, and claiming so would be a fabricated capability (Rule 16).
    The response carries the Settings anchor so the card can deep-link."""
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.integration_gap_detector import (
        approve_integration_gap_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "integration-gap", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    ok, status, details = approve_integration_gap_proposal(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="integration_gap_proposal_approved",
        summary=(
            f"Integration gap acknowledged for {details.get('label', proposal.target)} — "
            f"connect it under /settings#{details.get('settings_anchor', '')}."
        ),
        details={"proposal_id": proposal_id, "target": proposal.target, **details},
        importance="medium",
    )
    return {"approved": proposal_id, "status": status, "target": proposal.target, **details}


@router.post("/integration-gaps/proposals/{proposal_id}/reject")
async def reject_integration_gap_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject and remove a pending integration-gap proposal. While the agent
    keeps hitting the same unconnected integration the detector re-proposes
    at its next cadence; silence it durably by connecting the integration or
    raising ``min_attempts`` in the vault copy of
    ``integration-gap-detect/config/detect.yaml``."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "integration-gap", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "integration-gap", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="integration_gap_proposal_rejected",
        summary=f"Rejected integration-gap proposal: {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Site-session-stale routes (Rule 21 + Rule 30, bots B2, 2026-09-03) ────


# ── routine-blocked-offline (bots B6, 2026-09-07) ───────────────────────


@router.get("/routine-blocked-offline/proposals")
async def list_routine_blocked_offline_proposals(request: Request) -> dict:
    """Pending blocked-run proposals — one per routine that could not run
    because this computer was asleep or off past the catch-up window."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "routine-blocked-offline")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/routine-blocked-offline/proposals/{proposal_id}/approve")
async def approve_routine_blocked_offline_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Approve = ACKNOWLEDGE. The missed runs are not run — nothing can
    un-miss them — the ledger rows are marked seen so the same misses are
    not proposed twice, and the card clears."""
    from agntspace.automation.blocked_offline_detector import approve_blocked_offline_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, status, details = await approve_blocked_offline_proposal(root, proposal_id, cron=getattr(request.app.state, "cron", None))
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="system",
        action="routine_blocked_offline_acknowledged",
        summary=f"Acknowledged that {details.get('job_name', proposal_id)} missed scheduled runs while this computer was off",
        details={"proposal_id": proposal_id, **details},
        importance="medium",
    )
    return {"approved": proposal_id, "status": status, **details}


@router.post("/routine-blocked-offline/proposals/{proposal_id}/reject")
async def reject_routine_blocked_offline_proposal_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Reject = dismiss the card; the detector proposes again at its next
    cadence if the routine keeps missing runs."""
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "routine-blocked-offline", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "routine-blocked-offline", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="system",
        action="routine_blocked_offline_dismissed",
        summary=f"Dismissed the blocked-runs card for {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id, "target": proposal.target}


@router.get("/site-session-stale/proposals")
async def list_site_session_stale_proposals(request: Request) -> dict:
    """Pending stale-session proposals — one per signed-in site whose
    session is old or expired."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    items = list_pending(root, "site-session-stale")
    serialized = [p.to_dict() for p in items]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/site-session-stale/proposals/{proposal_id}/approve")
async def approve_site_session_stale_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Approve = sign out of that site NOW: cookies + storage removed from
    the agent browser's profile, any screen on it closed. The user's click
    is the act (Rule 30) — the detector never does this on its own."""
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.site_session_stale_detector import (
        approve_site_session_stale_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "site-session-stale", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    profile = getattr(request.app.state, "browser_profile", None)
    pool = getattr(request.app.state, "browser", None)
    ok, status, details = await approve_site_session_stale_proposal(root, proposal_id, profile=profile, pool=pool)
    if not ok:
        code = 503 if status == "profile_unavailable" else 404
        raise HTTPException(status_code=code, detail=status.replace("_", " "))
    await _emit_activity(
        request,
        category="security",
        action="site_session_stale_proposal_approved",
        summary=f"Signed out of {details.get('host', proposal.target)} in the agent browser (stale-session proposal approved)",
        details={"proposal_id": proposal_id, "target": proposal.target, **details},
        importance="high",
    )
    return {"approved": proposal_id, "status": status, "target": proposal.target, **details}


@router.post("/site-session-stale/proposals/{proposal_id}/reject")
async def reject_site_session_stale_proposal_route(
    request: Request, proposal_id: str,
) -> dict[str, Any]:
    """Reject = keep the session and dismiss the card. The detector
    re-proposes at its next cadence while the session is still that old;
    sign in again (Settings → Computer) to reset the clock."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, "site-session-stale", proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    if not reject_proposal(root, "site-session-stale", proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="agent",
        action="site_session_stale_proposal_rejected",
        summary=f"Kept the agent-browser session for {proposal.target}",
        details={"proposal_id": proposal_id, "target": proposal.target},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── Routine suggestions (ARMS Phase 4, 2026-10-31) ──────────────────────


@router.get("/routine-suggestions/proposals")
async def list_routine_suggestion_proposals(request: Request) -> dict:
    """Every pending routine suggestion, newest first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "routine-suggestion")]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/routine-suggestions/proposals/{proposal_id}/approve")
async def approve_routine_suggestion_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Create a routine DRAFT from the suggestion: never a live schedule. The
    proposal is consumed only once the draft exists (Rule 16)."""
    from agntspace.automation.routine_suggestion_detector import approve_routine_suggestion

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    detector = getattr(request.app.state, "routine_suggestion_detector", None)
    default_agent = str(((getattr(detector, "_config", None) or {}).get("default_agent")) or "planner")
    ok, msg, result = approve_routine_suggestion(
        root, proposal_id,
        drafts=getattr(request.app.state, "routine_drafts", None),
        orchestrator=getattr(request.app.state, "orchestrator", None),
        default_agent=default_agent,
    )
    if not ok:
        if msg == "proposal_not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    await _emit_activity(
        request,
        category="user",
        action="routine_suggestion_proposal_approved",
        summary=f"Made a routine draft from a suggestion: {msg} — save it on the Routines page to schedule it.",
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"approved": proposal_id, "message": msg, "result": result, "next": "/routines"}


@router.get("/unused-apps/proposals")
async def list_unused_app_proposals(request: Request) -> dict:
    """Pending unused-app proposals, newest first."""
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, "unused-app")]
    return {"proposals": serialized, "total": len(serialized)}


@router.post("/unused-apps/proposals/{proposal_id}/approve")
async def approve_unused_app_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Acknowledge: the user reviewed it. Disconnects nothing (Rule 16);
    retiring the app is the user's move on the Plugins page or in Settings."""
    from agntspace.automation.unused_app_detector import acknowledge_unused_app

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, result = acknowledge_unused_app(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user",
        action="unused_app_proposal_approved",
        summary=f"Reviewed an unused app: {result.get('label', '')} — disconnect it in {result.get('where', 'Settings')} to retire it.",
        details={"proposal_id": proposal_id, **result},
        importance="medium",
    )
    return {"approved": proposal_id, **result, "next": "/connections"}


@router.post("/unused-apps/proposals/{proposal_id}/reject")
async def reject_unused_app_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Keep it: the answer is remembered, so the app is not proposed again for keep_days."""
    from agntspace.automation.unused_app_detector import keep_unused_app

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, result = keep_unused_app(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user_override",
        action="unused_app_proposal_rejected",
        summary=f"Kept an app the detector called unused: {result.get('label', '')}",
        details={"proposal_id": proposal_id, **result},
        importance="low",
    )
    return {"rejected": proposal_id}


@router.post("/routine-suggestions/proposals/{proposal_id}/reject")
async def reject_routine_suggestion_route(request: Request, proposal_id: str) -> dict[str, Any]:
    """Not a routine: drop the card and never suggest this action again."""
    from agntspace.automation.routine_suggestion_detector import dismiss_routine_suggestion

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    ok, result = dismiss_routine_suggestion(root, proposal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="proposal not found")
    await _emit_activity(
        request,
        category="user_override",
        action="routine_suggestion_proposal_rejected",
        summary=f"Said a suggested routine is not wanted: {result.get('task', '')}",
        details={"proposal_id": proposal_id, **result},
        importance="low",
    )
    return {"rejected": proposal_id}


# ── The CI lesson loop (Rule 21, 2026-11-19) ────────────────────────────
#
# Two kinds written by ``automation/lesson_loop_proposer.py`` from what the
# Agent runs page measures: a failure that came back with no lesson
# (``lesson-gap``) and a lesson class recorded again after its guard shipped
# (``guard-not-held``). Both verbs record a decision and clear the card; the
# lesson and the guard are work in the repository, which no route does.


def _list_lesson_loop(request: Request, kind: str) -> dict:
    from agntspace.automation.capability_proposals import list_pending

    root = _vault_root(request)
    if root is None:
        return {"proposals": [], "total": 0}
    serialized = [p.to_dict() for p in list_pending(root, kind)]
    return {"proposals": serialized, "total": len(serialized)}


async def _decide_lesson_loop(request: Request, kind: str, proposal_id: str, decision: str) -> dict[str, Any]:
    from agntspace.automation.capability_proposals import get_proposal
    from agntspace.automation.lesson_loop_proposer import decide_lesson_loop_proposal

    root = _vault_root(request)
    if root is None:
        raise HTTPException(status_code=503, detail="vault unavailable")
    proposal = get_proposal(root, kind, proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="proposal not found")
    ok, status, details = decide_lesson_loop_proposal(root, kind, proposal_id, decision)
    if not ok:
        raise HTTPException(status_code=404 if status == "not_found" else 500, detail=f"proposal not decided: {status}")
    slug = kind.replace("-", "_")
    verb, said, key = {
        "acknowledged": ("approved", "Acknowledged", "approved"),
        "expected": ("marked_expected", "Expected, not a mistake", "expected"),
    }.get(decision, ("rejected", "Dismissed", "rejected"))
    await _emit_activity(
        request,
        category="agent",
        action=f"{slug}_proposal_{verb}",
        summary=f"{said}: {proposal.title}",
        details={"proposal_id": proposal_id, "target": proposal.target, **details},
        importance="low" if decision == "dismissed" else "medium",
    )
    return {key: proposal_id, "status": status, "target": proposal.target, **details}


@router.get("/lesson-gaps/proposals")
async def list_lesson_gap_proposals(request: Request) -> dict:
    """Pending cards for repeated CI failures that no lesson names."""
    return _list_lesson_loop(request, "lesson-gap")


@router.post("/lesson-gaps/proposals/{proposal_id}/approve")
async def approve_lesson_gap_proposal(request: Request, proposal_id: str) -> dict[str, Any]:
    """Acknowledge. Writes no lesson: the draft is for the repository's own lesson file."""
    return await _decide_lesson_loop(request, "lesson-gap", proposal_id, "acknowledged")


@router.post("/lesson-gaps/proposals/{proposal_id}/reject")
async def reject_lesson_gap_proposal(request: Request, proposal_id: str) -> dict[str, Any]:
    """Dismiss until the same failure happens again."""
    return await _decide_lesson_loop(request, "lesson-gap", proposal_id, "dismissed")


@router.post("/lesson-gaps/proposals/{proposal_id}/expected")
async def expected_lesson_gap_proposal(request: Request, proposal_id: str) -> dict[str, Any]:
    """The failure is a check doing its job (a merge gate), not a mistake: no lesson is proposed for it again."""
    return await _decide_lesson_loop(request, "lesson-gap", proposal_id, "expected")


@router.get("/guards-not-held/proposals")
async def list_guard_not_held_proposals(request: Request) -> dict:
    """Pending cards for lesson classes recorded again after their guard shipped."""
    return _list_lesson_loop(request, "guard-not-held")


@router.post("/guards-not-held/proposals/{proposal_id}/approve")
async def approve_guard_not_held_proposal(request: Request, proposal_id: str) -> dict[str, Any]:
    """Acknowledge. Repairs no guard: that is a change in the repository."""
    return await _decide_lesson_loop(request, "guard-not-held", proposal_id, "acknowledged")


@router.post("/guards-not-held/proposals/{proposal_id}/reject")
async def reject_guard_not_held_proposal(request: Request, proposal_id: str) -> dict[str, Any]:
    """Dismiss until the class is recorded once more."""
    return await _decide_lesson_loop(request, "guard-not-held", proposal_id, "dismissed")
