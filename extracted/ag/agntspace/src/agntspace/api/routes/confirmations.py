"""Confirmation-gate API — the HTTP face of the contract's `confirm` tier.

The ConfirmationGate (security/confirmations.py) records pending
confirmations per conversation; the user normally resolves them in-band
("confirm" / "cancel" in chat, any configured language). These routes give
non-typed surfaces the same lever:

- ``GET  /api/confirmations/{conversation_id}`` — the pending asks, so the
  chat UI can re-hydrate its inline Approve/Decline bar after a reload or
  reconnect (the live path is the ``confirmation_request`` WS frame).
- ``POST /api/confirmations/{conversation_id}/respond`` — arm or void the
  SAME gate the typed reply drives (``arm_pending`` / ``void_pending`` —
  matching is never re-implemented here). The chat UI's Decline button
  uses this (voiding needs no LLM turn); its Approve button deliberately
  sends the chat message "confirm" instead, because an approval only takes
  effect when the LLM re-issues the gated tool call — which needs a chat
  turn. A route-armed approval is honest about that: ``takes_effect:
  "next_turn"``.

Contract-middleware note: deliberately unmapped (same as
``/api/mcp/elicitations/*/respond``) — responding to a confirmation IS the
user exercising the confirmation surface itself; gating it behind a
contract action would be circular. The gate emits the
``confirmation_granted`` / ``confirmation_declined`` activity events
(high importance) on both surfaces, so Rule 13 visibility is carried by
the gate, not the route.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

log = logging.getLogger(__name__)

router = APIRouter(prefix="/confirmations", tags=["confirmations"])


def _gate(request: Request):  # noqa: ANN202 — ConfirmationGate, lazy app.state
    agent = getattr(request.app.state, "agent", None)
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    return agent._confirm_gate  # noqa: SLF001 — the gate lives on the Agent


class _TierRevert(BaseModel):
    action: str
    tier: str


def _tier_deps(request: Request):  # noqa: ANN202
    state = request.app.state
    contract = getattr(state, "contract", None)
    vault = getattr(state, "vault", None)
    writer = getattr(state, "vault_writer", None) or getattr(state, "writer", None)
    if contract is None or vault is None or writer is None:
        raise HTTPException(status_code=503, detail="Contract editing is not available in this process")
    return contract, vault, writer


@router.get("")
async def list_all_pending_confirmations(request: Request) -> dict:
    """Every pending ask across every thread (A4 — the /inbox page).
    ``total`` is the durable store's true count; ``has_more`` says when the
    working set is a floor (Rule 20)."""
    gate = _gate(request)
    data = await gate.list_pending_async()
    return {"items": data.get("items", []), "total": data.get("total", 0), "has_more": bool(data.get("has_more"))}


@router.get("/{conversation_id}")
async def list_pending_confirmations(request: Request, conversation_id: str) -> dict:
    """Pending confirmations for one conversation (Rule 20 shape).

    Bounded by ``max_pending_per_conversation`` (default 5) — never
    paginated, the cap IS the domain bound. Hydrates from the durable store
    first (A2) so a phone approval taken in another process shows here.
    """
    gate = _gate(request)
    await gate.hydrate(conversation_id)
    items = [p.as_dict() for p in gate.pending_for(conversation_id)]
    return {"items": items, "total": len(items), "has_more": False}


@router.post("/{conversation_id}/respond")
async def respond_confirmation(request: Request, conversation_id: str) -> dict:
    """Approve or decline the conversation's pending confirmations.

    Body: ``{"action": "approve" | "decline" | "approve_always", "reason"?}``.
    404 when nothing is awaiting (already resolved, or expired on TTL — the
    UI shows the ask as stale rather than pretending the click landed).

    ``approve_always`` (A2, 2026-09-02) is the third verb: for every awaiting
    ask the gate marks always-allowable (a contract confirm-tier ask whose
    action is not in ``never_always_allow``) it moves the action's tier to
    ``allow`` in CONTRACT.md — for EVERY agent and background routine, which
    is why the response names each previous tier for Undo — then arms the
    ask like ``approve``. The tier write is a ``modify_contract`` action and
    is checked against the contract here explicitly, because this route is
    otherwise exempt from the contract middleware. ``decline`` accepts an
    optional ``reason`` (Rule 27: a decline is training data).
    """
    body = await request.json()
    action = str(body.get("action", "")).strip().lower()
    if action not in ("approve", "decline", "approve_always"):
        raise HTTPException(status_code=422, detail="action must be 'approve', 'decline' or 'approve_always'")
    gate = _gate(request)
    await gate.hydrate(conversation_id)
    tier_changes: list[dict] = []
    if action == "approve":
        affected = gate.arm_pending(conversation_id, via="api")
    elif action == "decline":
        reason = str(body.get("reason") or "").strip()[:500]
        affected = gate.void_pending(conversation_id, via="api", reason=reason)
    else:
        eligible = [p for p in gate.awaiting(conversation_id) if gate.can_always_allow(p)]
        if not eligible:
            raise HTTPException(
                status_code=409,
                detail={"reason": "not_always_allowable",
                        "message": "None of the pending actions can be granted permanently — approve once instead."},
            )
        contract, vault, writer = _tier_deps(request)
        check = contract.check("modify_contract")
        if not check.allowed:
            raise HTTPException(status_code=403, detail={"reason": "contract_blocked", "message": check.reason})
        from agntspace.security.contract_tiers import set_action_tier
        for p in eligible:
            tier_changes.append(await set_action_tier(
                vault=vault, writer=writer, contract=contract, action=p.contract_action, tier="allow",
            ))
        affected = gate.arm_pending(
            conversation_id, via="api_always", actions=[p.contract_action for p in eligible],
        )
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            try:
                activity.log(
                    category="user_override", action="contract_tier_changed",
                    summary="User granted a standing allow: " + ", ".join(c["action"] for c in tier_changes),
                    details={"conversation_id": conversation_id, "changes": tier_changes},
                    importance="high",
                )
            except Exception:
                pass
    if not affected:
        raise HTTPException(
            status_code=404,
            detail="No pending confirmation for this conversation (already resolved or expired)",
        )
    return {
        "action": action,
        "affected": [p.as_dict() for p in affected],
        "tier_changes": tier_changes,
        "takes_effect": "immediately" if action == "decline" else "next_turn",
    }


@router.post("/tier/revert")
async def revert_tier_change(request: Request, body: _TierRevert) -> dict:
    """Undo an Always-allow: move ``action`` back to ``tier`` (the previous
    tier the respond route reported). Same single writer as the contract
    editor; checked against ``modify_contract`` like the grant was."""
    from agntspace.security.contract_tiers import TIERS, set_action_tier
    tier = body.tier.strip().lower()
    if tier not in TIERS:
        raise HTTPException(status_code=422, detail=f"tier must be one of {', '.join(TIERS)}")
    contract, vault, writer = _tier_deps(request)
    check = contract.check("modify_contract")
    if not check.allowed:
        raise HTTPException(status_code=403, detail={"reason": "contract_blocked", "message": check.reason})
    change = await set_action_tier(
        vault=vault, writer=writer, contract=contract, action=body.action.strip(), tier=tier,
    )
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user_override", action="contract_tier_reverted",
                summary=f"User undid a standing allow: {change['action']} back to {tier}",
                details=change, importance="high",
            )
        except Exception:
            pass
    return {"ok": True, **change}
