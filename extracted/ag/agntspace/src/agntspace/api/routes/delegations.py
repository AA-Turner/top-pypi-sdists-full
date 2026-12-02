"""Background delegations API — status + cancel for detached subagent dispatches.

Read side serves the /agents Delegations panel and the CLI; the cancel
route is the one human mutation (Rule 24 UI surface: AgentsPage
delegations tab; Rule 19 workflow test:
tests/e2e/workflows/test_delegations_cancel.py).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request

log = logging.getLogger(__name__)

router = APIRouter(prefix="/delegations", tags=["delegations"])


def _service(request: Request):
    svc = getattr(request.app.state, "background_delegations", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Background delegation service not initialized")
    return svc


@router.get("")
async def list_delegations(
    request: Request, status: str | None = None, limit: int = 50, offset: int = 0
) -> dict:
    """List background delegations.

    Returns ``{items, total, has_more, counts, running_now}`` per Rule 20 —
    ``total`` is a true COUNT over the filtered set.
    """
    svc = _service(request)
    return await svc.list_delegations(status=status, limit=limit, offset=offset)


@router.get("/{task_id}")
async def get_delegation(request: Request, task_id: str) -> dict:
    """One delegation with its full (untruncated) result."""
    svc = _service(request)
    row = await svc.get(task_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Unknown delegation: {task_id}")
    return row


@router.post("/{task_id}/cancel")
async def cancel_delegation(request: Request, task_id: str) -> dict:
    """Cancel a pending/running background delegation."""
    svc = _service(request)
    result = await svc.cancel(task_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result
