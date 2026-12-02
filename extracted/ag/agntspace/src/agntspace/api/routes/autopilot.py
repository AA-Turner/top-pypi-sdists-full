"""Autopilot API — a temporary, user-declared autonomy boost.

The engine (and why this feeds the ONE Rule-18 trust gate rather than adding a
second) lives in ``automation/autopilot.py``.

The old `/digest` routes are gone. They read an in-memory notification queue
that nothing ever wrote to, so they were structurally always empty — and being
in-memory, they were also per-process and lost on restart. The "what happened
while I was away" answer now comes from the decision log — the durable,
cross-process record of what the agent actually did — and is returned by the
disable call, which is exactly when the user asks the question.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/autopilot", tags=["autopilot"])


class AutopilotToggleRequest(BaseModel):
    enabled: bool
    until: str | None = None  # YYYY-MM-DD expiry (inclusive)


@router.get("")
async def autopilot_status(request: Request) -> dict:
    """Current autopilot state.

    Reports `enabled` (the stored flag) AND `active` (the truth once expiry is
    applied). They differ exactly when a stored expiry has passed and nothing
    has asked yet; collapsing them into one boolean would be a Rule 20 lie.
    """
    return await request.app.state.autopilot.status()


@router.post("")
async def toggle_autopilot(request: Request, body: AutopilotToggleRequest) -> dict:
    """Enable or disable autopilot.

    Disabling returns the "welcome back" summary — what the agent actually did
    while it was on — because that is the moment the user wants it.
    """
    autopilot = request.app.state.autopilot
    if body.enabled:
        try:
            return await autopilot.enable(until=body.until)
        except PermissionError as exc:
            # 403, not 500: the contract withholding autopilot is a correct,
            # expected answer — and the message must say how to grant it.
            raise HTTPException(status_code=403, detail=str(exc)) from None
    return await autopilot.disable()
