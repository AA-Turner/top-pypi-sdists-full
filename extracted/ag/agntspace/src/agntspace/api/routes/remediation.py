"""Explain a failure the page saw itself (Rule 26).

Failure rows the server produces are annotated where they are produced
(``annotate_remediation``). A request the page could not complete has no
row: the page holds only a status, sometimes an error code, and a message.
``GET /api/remediation/explain`` runs that through the same catalog, so the
page can show why it failed and what to do instead of the bare message.

The page derives ``reason`` deterministically (``request:http:<status>``,
``request:network``, ``request:failed`` — ``ui/src/lib/requestFailure.ts``);
the catalog's ``request:`` rules decide the words. Read-only: nothing is
recorded, so there is no Rule 13 event and no contract action.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from agntspace.automation.remediation import annotate_remediation

router = APIRouter(prefix="/remediation", tags=["remediation"])

# The catalog reads the start of the message; a longer one is cut, never refused.
_MAX_ERROR_CHARS = 2000  # arch:deterministic — input size bound, not a policy


@router.get("/explain")
async def explain(request: Request, reason: str = "", error: str = "") -> dict:
    """``{cause, remedies, remediation_rule}`` for one failure signal."""
    catalog = getattr(request.app.state, "remediation_catalog", None)
    if catalog is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "The failure catalog is not loaded in this process"},
        )
    row = {"reason": reason.strip()[:200], "error": error[:_MAX_ERROR_CHARS]}
    annotate_remediation([row], catalog, signal_keys=("reason",), error_keys=("error",))
    return {
        "cause": row.get("cause", ""),
        "remedies": row.get("remedies", []),
        "remediation_rule": row.get("remediation_rule", ""),
    }
