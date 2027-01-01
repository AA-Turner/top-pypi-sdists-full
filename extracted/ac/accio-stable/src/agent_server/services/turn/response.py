from __future__ import annotations

from typing import Any

from agent_server.types.errors import ApiError, ErrorCode
from agent_server.types.harness import HarnessStatus
from agent_server.types import state as AgentServerState


def _turn_status(turn: AgentServerState.TurnRecord) -> str:
    if turn.completed_at is None:
        return HarnessStatus.RUNNING.value
    return HarnessStatus.ERROR.value if turn.error is not None else HarnessStatus.COMPLETED.value


def submit_response(
    session: AgentServerState.SessionRecord,
    turn: AgentServerState.TurnRecord,
    replay: bool,
) -> dict[str, Any]:
    return {
        "session_id": session.session_id,
        "turn_id": turn.turn_id,
        "status": _turn_status(turn),
        "idempotent_replay": replay,
    }


def turn_response(
    session: AgentServerState.SessionRecord,
    turn: AgentServerState.TurnRecord,
) -> dict[str, Any]:
    response = {
        "session_id": session.session_id,
        "turn_id": turn.turn_id,
        "status": _turn_status(turn),
        "outputs": turn.outputs,
        "usage": turn.usage,
        "backend": None,
        "error": None,
        "created_at": turn.created_at,
        "updated_at": turn.updated_at,
    }
    if turn.backend_session_id is not None:
        response["backend"] = {
            "type": session.harness_id,
            "backend_session_id": turn.backend_session_id,
        }
    if turn.error is not None:
        response["error"] = {
            "code": turn.error.code,
            "message": turn.error.message,
            "details": dict(turn.error.details),
        }
    return response


def abort_response(
    session: AgentServerState.SessionRecord,
    turn: AgentServerState.TurnRecord,
) -> dict[str, Any]:
    return {
        "session_id": session.session_id,
        "turn_id": turn.turn_id,
        "status": _turn_status(turn),
    }


def raise_terminal_error(turn: AgentServerState.TurnRecord) -> None:
    error = turn.error
    if error is not None and error.code == ErrorCode.CANCELLED.value:
        raise ApiError(409, "conflict", error.message, dict(error.details))
    if error is not None and error.code == ErrorCode.BACKEND_TIMEOUT.value:
        raise ApiError(504, ErrorCode.BACKEND_TIMEOUT.value, error.message, dict(error.details))
    raise ApiError(
        502,
        ErrorCode.BACKEND_ERROR.value,
        error.message if error is not None else (
            "Turn failure has no recorded error: turn_id=%s" % turn.turn_id
        ),
        {**error.details, "reason": error.code} if error else {},
    )
