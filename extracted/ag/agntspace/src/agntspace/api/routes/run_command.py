"""``POST /api/run-command`` — the human twin of the ``run_command`` agent tool (bots B1, 2026-09-03).

Same engine, same confinement, same caps, same audit row. The caller is a
person (the dock's Files panel "Run in workspace" box, or ``agntspace run``),
so the request itself is the approval: the contract middleware classifies it
as ``run_command`` (confirm tier — a user-initiated HTTP call satisfies a
confirm), and the decision row records ``triggered_by=user``.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.terminal.run_command import SCRATCH_LOGICAL, RunCommandError, render_argv

log = logging.getLogger(__name__)

router = APIRouter(prefix="/run-command", tags=["run-command"])


class RunCommandRequest(BaseModel):
    argv: list[str] = Field(..., description="One element per argument; never a shell string")
    project: str = ""
    timeout_seconds: int | None = None


def _cwd_for(request: Request, project: str) -> str:
    if not project.strip():
        return SCRATCH_LOGICAL
    ws = getattr(request.app.state, "workspace", None)
    if ws is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "Workspaces are not available in this process."})
    try:
        slug = ws.normalize_slug(project)
    except Exception as exc:
        raise HTTPException(status_code=422, detail={"error": "project_invalid", "message": str(exc)}) from exc
    if not ws.project_exists(slug):
        raise HTTPException(status_code=404, detail={"error": "unknown_project", "message": f"No project {slug!r}."})
    return ws.area_logical(slug, "workspace")


async def _audit(request: Request, argv: list[str], cwd: str, result: dict | None, refused: str = "") -> None:
    """Decision + activity row per command (plan-dock §4.4) — the same two
    rows the agent tool writes, with ``triggered_by=user``."""
    decisions = getattr(request.app.state, "decisions", None)
    activity = getattr(request.app.state, "activity_logger", None)
    command = render_argv(argv)
    exit_code = (result or {}).get("exit_code")
    outcome = f"refused:{refused}" if refused else ("ok" if (result or {}).get("ok") else f"exit {exit_code}")
    if decisions is not None:
        try:
            await decisions.record(
                actor="user", action_type="run_command", action_target=command,
                contract_action="run_command",
                contract_result="failed" if refused else "allowed",
                triggered_by="user",
                rationale=f"cwd={cwd} outcome={outcome}",
            )
        except Exception:
            log.debug("run_command decision row failed", exc_info=True)
    if activity is not None:
        try:
            activity.log(
                category="user", action="command_ran" if not refused else "command_refused",
                summary=f"User ran `{command}` in {cwd} ({outcome})",
                details={"argv": argv, "cwd": cwd, "exit_code": exit_code, "refused": refused,
                         "duration_ms": (result or {}).get("duration_ms"), "truncated": (result or {}).get("truncated")},
                importance="high",
            )
        except Exception:
            log.debug("run_command activity row failed", exc_info=True)


@router.post("")
async def run_command_route(request: Request, body: RunCommandRequest) -> dict:
    """Run ONE command in a project's workspace (or the scratch dir) and
    return the literal result. A refusal (bad argv, missing program,
    escaped cwd) is a 4xx with a stable ``error`` code; a command that ran
    and failed is a 200 with ``ok: false`` and its exit code."""
    engine = getattr(request.app.state, "run_command", None)
    if engine is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "run_command is not available in this process."})
    cwd = _cwd_for(request, body.project)
    try:
        result = await engine.run(body.argv, cwd, timeout_seconds=body.timeout_seconds)
    except RunCommandError as exc:
        await _audit(request, body.argv, cwd, None, refused=exc.code)
        status = 404 if exc.code == "executable_not_found" else 422
        raise HTTPException(status_code=status, detail={"error": exc.code, "message": exc.detail}) from exc
    payload = result.as_dict()
    await _audit(request, body.argv, cwd, payload)
    return payload
