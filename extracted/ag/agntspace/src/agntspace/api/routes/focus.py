"""Focus session API — the user's timer tool.

The server owns the clock (sessions persist in SQLite and keep running when
the browser closes), so every window — /focus page, pop-out — reattaches by
polling ``GET /active``. Zero LLM involvement anywhere on these paths.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/focus", tags=["focus"])


class FocusStartRequest(BaseModel):
    planned_minutes: int
    task_slug: str = ""
    project: str | None = None
    note: str = ""


class FocusStopRequest(BaseModel):
    outcome: str = "completed"  # completed | abandoned


class FocusSettingsRequest(BaseModel):
    daily_goal_minutes: int


def _svc(request: Request):  # noqa: ANN202
    svc = getattr(request.app.state, "focus_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Focus service not available")
    return svc


@router.post("/start")
async def start_session(request: Request, body: FocusStartRequest) -> dict:
    """Start a focus session. 409 when one is already active."""
    try:
        session = await _svc(request).start(
            body.planned_minutes, task_slug=body.task_slug, note=body.note,
            project=body.project,
        )
    except ValueError as exc:
        status = 409 if "already active" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    return {"session": session}


@router.get("/active")
async def get_active(request: Request) -> dict:
    """The running/paused session (server-computed elapsed/remaining), or null."""
    return {"session": await _svc(request).get_active()}


@router.post("/{session_id}/pause")
async def pause_session(request: Request, session_id: int) -> dict:
    try:
        session = await _svc(request).pause(session_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"session": session}


@router.post("/{session_id}/resume")
async def resume_session(request: Request, session_id: int) -> dict:
    try:
        session = await _svc(request).resume(session_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"session": session}


@router.post("/{session_id}/stop")
async def stop_session(
    request: Request, session_id: int, body: FocusStopRequest
) -> dict:
    """Finalize a session (completed counts toward the goal, abandoned doesn't).

    Idempotent — stopping an already-finalized session returns it unchanged,
    so a UI race against server-side auto-completion is harmless.
    """
    try:
        session = await _svc(request).stop(session_id, outcome=body.outcome)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"session": session}


@router.get("/history")
async def get_history(
    request: Request, limit: int = 20, offset: int = 0, task: str | None = None,
    project: str | None = None,
) -> dict:
    """Finalized sessions, newest first — {items, total, has_more} (Rule 20)."""
    return await _svc(request).history(limit=limit, offset=offset, task_slug=task, project=project)


@router.get("/stats")
async def get_stats(request: Request) -> dict:
    """Daily-goal dashboard: today/yesterday totals, streak, week, active session."""
    return await _svc(request).stats()


@router.get("/task/{slug}/totals")
async def get_task_totals(request: Request, slug: str, project: str | None = None) -> dict:
    """Focus effort on one task: completed sessions/seconds + abandoned count."""
    return await _svc(request).task_totals(slug, project=project)


@router.put("/settings")
async def update_settings(request: Request, body: FocusSettingsRequest) -> dict:
    """Set the daily focus goal (persisted to config.toml [focus] — non-secret)."""
    try:
        minutes = _svc(request).set_daily_goal(body.daily_goal_minutes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"daily_goal_minutes": minutes}
