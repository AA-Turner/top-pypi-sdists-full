"""``POST /api/coding-prompt`` — the prompt behind "Copy prompt for coding agent".

Every ``code`` remedy that came from a catalog carries a ``prompt_ref``
(``automation/remediation.py:with_prompt_ref``) naming its catalog entry: a
failure rule (``source: remediation``) or a proposal kind with the pending
row's id (``source: proposal``). The page sends that reference back, plus the
error text it showed and its own address. This route rebuilds the prompt from
the server's catalog and, for a proposal, from the row itself, so the copied
text says exactly what the catalog and the detector recorded (Rule 16).

It changes nothing in AgntSpace. It records one low-importance activity event
(Rule 13) so the agent knows a code gap was handed to a coding agent.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.automation.coding_prompt import (
    PromptConfigError,
    PromptInput,
    build_prompt,
    load_config,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/coding-prompt", tags=["coding-prompt"])

# Input bounds, not policy: the prompt's own limits (prompt.yaml) cut further.
_MAX_EVIDENCE_CHARS = 20000  # arch:deterministic — request size bound
_MAX_PAGE_CHARS = 300  # arch:deterministic — request size bound


class PromptRef(BaseModel):
    source: str
    id: str
    signal: str = ""
    proposal_id: str = ""


class CodingPromptRequest(BaseModel):
    ref: PromptRef
    evidence: str = Field(default="", max_length=_MAX_EVIDENCE_CHARS)
    page: str = Field(default="", max_length=_MAX_PAGE_CHARS)


def _refuse(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _code_remedies(remedies: Any) -> list[dict[str, Any]]:
    return [r.as_dict() for r in remedies or () if getattr(r, "kind", "") == "code"]


async def _from_remediation(request: Request, body: CodingPromptRequest) -> PromptInput:
    catalog = getattr(request.app.state, "remediation_catalog", None)
    if catalog is None:
        raise _refuse(503, "service_unavailable", "The failure catalog is not loaded in this process.")
    result = catalog.render_rule(body.ref.id, body.ref.signal, body.evidence)
    if result is None:
        raise _refuse(
            404,
            "catalog_entry_gone",
            f"The failure catalog has no rule named {body.ref.id!r} any more. "
            "Reload the page to get the current explanation.",
        )
    return PromptInput(
        source="remediation",
        entry_id=result.rule_id,
        cause=result.cause,
        code_remedies=_code_remedies(result.remedies),
        evidence=body.evidence,
        page=body.page,
    )


async def _from_proposal(request: Request, body: CodingPromptRequest) -> PromptInput:
    semantics = getattr(request.app.state, "proposal_semantics", None)
    if semantics is None:
        raise _refuse(503, "service_unavailable", "The proposal catalog is not loaded in this process.")
    found = semantics.for_kind(body.ref.id)
    if found is None:
        raise _refuse(
            404,
            "catalog_entry_gone",
            f"The proposal catalog has no kind named {body.ref.id!r} any more. "
            "Reload the page to get the current explanation.",
        )
    if not body.ref.proposal_id:
        raise _refuse(400, "proposal_id_required", "Name the proposal the prompt is for.")

    # Uncapped (no semantics catalog), so a proposal past a kind's inbox cap is
    # still found. Same aggregation the inbox, the agent tool and the ambient
    # block read, so the row here is the row the card showed.
    from agntspace.api.routes.proposals import aggregate_pending_proposals

    feed = await aggregate_pending_proposals(
        vault=getattr(request.app.state, "vault", None),
        graph=getattr(request.app.state, "knowledge_graph", None),
        dispatch_state=getattr(request.app.state, "dispatch_state", None),
        research_store=getattr(request.app.state, "research_proposal_store", None),
    )
    row = next((r for r in feed.get("items", []) if r.get("id") == body.ref.proposal_id), None)
    if row is None:
        raise _refuse(
            404,
            "proposal_gone",
            "That proposal is no longer pending. It may have been decided already. "
            "Refresh to see what is left.",
        )
    summary = str(row.get("summary") or "")
    return PromptInput(
        source="proposal",
        entry_id=found.kind,
        cause=str(row.get("cause") or "") or summary,
        code_remedies=_code_remedies(found.remedies),
        title=str(row.get("title") or ""),
        summary=summary,
        facts=row.get("payload"),
        page=body.page,
    )


@router.post("")
async def coding_prompt(request: Request, body: CodingPromptRequest) -> dict[str, Any]:
    """``{prompt, source, entry_id, title}`` for the ``code`` remedy ``ref`` names."""
    try:
        cfg = load_config(getattr(request.app.state, "skills", None))
    except PromptConfigError as exc:
        raise _refuse(503, "prompt_config_unavailable", f"The coding-agent-prompt skill is not usable: {exc}") from exc

    if body.ref.source == "remediation":
        data = await _from_remediation(request, body)
    elif body.ref.source == "proposal":
        data = await _from_proposal(request, body)
    else:
        raise _refuse(400, "unknown_source", f"Unknown prompt source {body.ref.source!r}.")

    if not data.code_remedies:
        raise _refuse(
            409,
            "no_code_remedy",
            f"The catalog entry {data.entry_id!r} no longer lists a code change, "
            "so there is nothing to hand to a coding agent.",
        )

    prompt = build_prompt(cfg, data)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="coding_prompt_generated",
                summary=f"User generated a coding-agent prompt for {data.source} entry {data.entry_id!r}",
                importance="low",
                details={
                    "source": data.source,
                    "entry_id": data.entry_id,
                    "proposal_id": body.ref.proposal_id or None,
                    "page": body.page or None,
                    "remedies": [r.get("label", "") for r in data.code_remedies],
                },
            )
            request.state.activity_recorded = True  # this event names the entry; the generic row would not
        except Exception:  # noqa: BLE001 — the prompt is still correct without the event
            log.debug("coding prompt activity event failed", exc_info=True)

    return {
        "prompt": prompt,
        "source": data.source,
        "entry_id": data.entry_id,
        "title": data.title,
    }
