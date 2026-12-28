"""Stored workflow runs (WFL1-02): start, list, read, cancel, retry.

Every way in — this route, ``agntspace workflow run|runs|show|cancel|retry``
and the agent's run tools — calls ``WorkflowRunService``, so the page, the
command and the agent show the same figures (Rule 20).

Starting returns at once: the run is carried out by the work queue's workflow
lane, one step per job, and survives a restart. It replaces
``POST /api/orchestrator/workflow/{id}``, which held the request open for the
whole run and kept nothing.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.workflow_runs.service import RunProblem, WorkflowRunService

log = logging.getLogger(__name__)

router = APIRouter(prefix="/workflow-runs", tags=["workflow-runs"])

# arch:deterministic — HTTP status for each stable problem code.
_STATUS = {  # arch:deterministic — HTTP status per stable problem code
    "unknown_workflow": 404, "unknown_run": 404, "invalid_inputs": 422, "kind_not_runnable": 409,
    "not_cancellable": 409, "not_retryable": 409,
}


class RunStart(BaseModel):
    workflow_id: str = Field(..., description="The workflow to run (an id from GET /api/orchestrator/workflows)")
    inputs: dict[str, Any] = Field(default_factory=dict, description="Values for the workflow's declared inputs")
    context: str = Field("", description="Free text for the run: the target, the question, any instruction")
    conversation_id: str = Field("", description="A conversation to report the run's end into")


class RunRetry(BaseModel):
    step_id: str = Field("", description="The step to run again from; the failed or cancelled one when empty")


def _service(request: Request) -> WorkflowRunService:
    svc = getattr(request.app.state, "workflow_runs", None)
    if svc is None:
        raise HTTPException(status_code=503, detail={"error": "not_ready", "message": "Workflow runs are not available yet."})
    return svc


def _http(exc: RunProblem) -> HTTPException:
    return HTTPException(
        status_code=_STATUS.get(exc.code, 400),
        detail={"error": exc.code, "message": exc.message, "problems": exc.problems},
    )


@router.post("")
async def start_run(request: Request, body: RunStart) -> dict:
    """Start a run. Returns at once with the run and its steps."""
    svc = _service(request)
    try:
        return await svc.start(
            body.workflow_id, inputs=body.inputs, context=body.context, started_by="person",
            conversation_id=body.conversation_id,
        )
    except RunProblem as exc:
        if exc.code == "unknown_workflow":
            await _capability_miss(request, body.workflow_id)
        raise _http(exc) from exc


async def _capability_miss(request: Request, workflow_id: str) -> None:
    """A person asked for a workflow that does not exist: a capability miss
    and a decision row, so the gap shows in /decisions (Rule 21)."""
    from agntspace.activity.capability_miss import record_capability_miss

    catalog = getattr(request.app.state, "workflow_catalog", None)
    available = list(catalog.defs.keys()) if catalog is not None else []
    try:
        await record_capability_miss(
            getattr(request.app.state, "activity_logger", None), getattr(request.app.state, "decisions", None),
            kind="workflow", target=workflow_id, available=available, requested_by="workflow_runs_route",
            fallback_action="returned 404 to caller — no fallback",
        )
    except Exception:  # noqa: BLE001 — observability must never break the request
        log.debug("capability miss record failed", exc_info=True)


@router.get("")
async def list_runs(
    request: Request, workflow_id: str = "", status: str = "", limit: int = 50, offset: int = 0,
) -> dict:
    """Runs, newest first: ``items``, the true ``total``, ``has_more`` and a
    count per status (Rule 20)."""
    return await _service(request).list(workflow_id=workflow_id, status=status, limit=limit, offset=offset)


@router.get("/{run_id}")
async def get_run(request: Request, run_id: str) -> dict:
    """One run: its steps, attempts, events and files."""
    try:
        return await _service(request).read(run_id)
    except RunProblem as exc:
        raise _http(exc) from exc


@router.post("/{run_id}/cancel")
async def cancel_run(request: Request, run_id: str) -> dict:
    """Stop a run within the step it is in. ``cancelling`` is true while a
    running step is being stopped."""
    try:
        return await _service(request).cancel(run_id, who="person")
    except RunProblem as exc:
        raise _http(exc) from exc


@router.post("/{run_id}/retry")
async def retry_run(request: Request, run_id: str, body: RunRetry | None = None) -> dict:
    """Run an ended run again from a step, keeping the results before it."""
    try:
        return await _service(request).retry(run_id, step_id=(body.step_id if body else ""), who="person")
    except RunProblem as exc:
        raise _http(exc) from exc
