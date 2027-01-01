from __future__ import annotations

import asyncio
import traceback
from typing import Any, Optional

from model_proxy.diagnostics import sanitize, secret_values

from agent_server.app import AgentServerContext
from agent_server.artifacts import close_run
from agent_server.services.turn import abort_turn
from agent_server.types import harness as HarnessType
from agent_server.types.errors import ApiError, ErrorCode
from agent_server.types.runtime import SessionRuntime
from agent_server.types import state as AgentServerState
from agent_server.utils.time import utcnow


async def abort_session(
    session_id: str, *, deadline: Optional[float] = None,
) -> dict[str, Any]:
    context = AgentServerContext.get_context()
    if deadline is None:
        deadline = asyncio.get_running_loop().time() + context.config.timeouts.shutdown_seconds
    async with context.state.locks.turn:
        session = context.state.sessions.get(session_id)
        if session is None:
            raise ApiError(404, ErrorCode.NOT_FOUND.value, "Session does not exist.")
        runtime = context.sessions.get(session_id)
        if session.cleanup.status is AgentServerState.CleanupStatus.COMPLETED:
            return {
                "session_id": session_id,
                "action": "abort",
                "status": runtime.harness.status.value if runtime is not None else "error",
                "mode": "noop",
            }
        if runtime is not None:
            runtime.harness.status = HarnessType.HarnessStatus.ERROR
        session.updated_at = utcnow()
        if runtime is not None and runtime.execution is not None:
            runtime.execution.stop_requested.set()
        if session.cleanup.status is AgentServerState.CleanupStatus.NOT_STARTED:
            session.cleanup.status = AgentServerState.CleanupStatus.RUNNING
            session.cleanup.started_at = utcnow()
            if runtime is not None:
                runtime.cleanup_task = context.supervisor.spawn(
                    _cleanup_session(session_id, runtime, deadline)
                )
    # The shared cleanup owns settlement even if an HTTP waiter disconnects.
    # A successful response is a barrier before the caller releases the sandbox.
    if runtime is not None and runtime.cleanup_task is not None:
        await asyncio.shield(runtime.cleanup_task)
    if session.cleanup.status is not AgentServerState.CleanupStatus.COMPLETED:
        raise ApiError(502, ErrorCode.CLEANUP_FAILED.value, "Session cleanup or artifact persistence failed.",
                       dict(session.cleanup.error.details) if session.cleanup.error else None)
    return {
        "session_id": session_id,
        "action": "abort",
        "status": runtime.harness.status.value if runtime is not None else "error",
        "mode": "best_effort",
    }


async def _cleanup_session(
    session_id: str, runtime: SessionRuntime, deadline: float,
) -> None:
    context = AgentServerContext.get_context()
    failures = []
    diagnostics = []
    secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
    if runtime.execution is not None:
        stop = abort_turn(session_id, runtime.execution.turn_id)
    else:
        stop = runtime.harness.stop()
    operations = (
        ("stop", stop),
        ("harness_close", runtime.harness.close()),
        ("proxy_close", runtime.model_proxy.close(
            timeout=context.config.timeouts.shutdown_seconds)),
    )
    for phase, operation in operations:
        try:
            remaining = max(0, deadline - asyncio.get_running_loop().time())
            if phase == "stop" and runtime.execution is None:
                remaining = min(remaining, context.config.timeouts.stop_seconds)
            result = await context.supervisor.wait(operation, remaining)
            if phase == "stop" and (
                isinstance(result, HarnessType.HarnessStopResult)
                and result.status is not HarnessType.HarnessStopStatus.STOPPED
                or isinstance(result, dict) and result.get("status") == "unknown"
            ):
                failures.append(phase)
        except (Exception, asyncio.CancelledError) as exc:
            failures.append(phase)
            diagnostics.append(sanitize({
                "component": "agent_server", "operation": phase,
                "exception_type": type(exc).__name__, "exception_message": str(exc),
                "traceback": traceback.format_exc(),
            }, secrets))
    async with context.state.locks.turn:
        session = context.state.sessions.get(session_id)
        if session is None:
            return
        if runtime.trajectory_write_failed or any(turn.completed_at is None for turn in session.turns.values()):
            failures.append("trajectory")
        session.cleanup.finished_at = utcnow()
        if not failures:
            session.cleanup.status = AgentServerState.CleanupStatus.COMPLETED
        else:
            session.cleanup.status = AgentServerState.CleanupStatus.FAILED
            session.cleanup.error = AgentServerState.ErrorInfo(
                ErrorCode.CLEANUP_FAILED.value, "Session resource cleanup failed.",
                {"component": "agent_server", "operation": "session.cleanup", "session_id": session_id,
                 "phases": failures, "cleanup_errors": diagnostics},
            )

    await close_run(runtime, failures, diagnostics)
