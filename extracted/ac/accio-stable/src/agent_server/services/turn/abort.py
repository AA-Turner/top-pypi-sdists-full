from __future__ import annotations

import asyncio
from typing import Any, Optional

from agent_server.app import AgentServerContext
from agent_server.services.turn.common import finish_turn
from agent_server.services.turn.response import abort_response
from agent_server.types import harness as HarnessType
from agent_server.types.errors import ApiError
from agent_server.types.runtime import SessionRuntime
from agent_server.types import state as AgentServerState
from agent_server.utils.time import utcnow


async def abort_turn(session_id: str, turn_id: str) -> dict[str, Any]:
    context = AgentServerContext.get_context()
    runtime: Optional[SessionRuntime]
    async with context.state.locks.turn:
        session = context.state.sessions.get(session_id)
        if session is None:
            raise ApiError(404, "not_found", "Session does not exist.")
        record = session.turns.get(turn_id)
        if record is None:
            raise ApiError(404, "not_found", "Turn does not exist.")
        runtime = context.sessions.get(session_id)
        if record.completed_at is not None:
            return abort_response(session, record)
        if runtime is None:
            record.error = AgentServerState.ErrorInfo(
                "runtime_missing", "Session runtime is unavailable."
            )
            finish_turn(session, record)
            return abort_response(session, record)

        assert runtime.execution is not None and runtime.execution.turn_id == turn_id
        if not runtime.execution.outcome_decided:
            record.stop_requested_at = utcnow()
            record.updated_at = record.stop_requested_at
            runtime.execution.stop_requested.set()
            runtime.harness.status = HarnessType.HarnessStatus.ERROR
        task = runtime.turn_task

    if task is not None:
        await asyncio.shield(task)
    return abort_response(session, record)
