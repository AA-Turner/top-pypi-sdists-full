from __future__ import annotations

from typing import Any, Sequence

from agent_server.app import AgentServerContext
from agent_server.types.errors import ApiError


async def get_session(
    session_id: str, return_contains: Sequence[str]
) -> dict[str, Any]:
    context = AgentServerContext.get_context()
    session = await context.session_snapshot(session_id)
    if session is None:
        raise ApiError(404, "not_found", "Session does not exist.")
    runtime = context.sessions.get(session_id)
    status = runtime.harness.status.value if runtime is not None else "error"
    response: dict[str, Any] = {
        "session_id": session.session_id,
        "status": status,
        "harness_id": session.harness_id,
        "backend_session_id": session.backend_session_id,
        "message_count": len(session.history),
        "turn_count": sum(
            turn.completed_at is not None and turn.error is None
            for turn in session.turns.values()
        ),
        "created_at": session.created_at,
        "updated_at": session.updated_at,
    }
    requested = set(return_contains)
    if "history" in requested:
        response["history"] = session.history
    if "trajectory" in requested:
        response["trajectory"] = []  # TODO: connect the trajectory collector.
    if "turns" in requested:
        response["turns"] = {
            turn_id: {"completed_at": turn.completed_at, "error": turn.error is not None}
            for turn_id, turn in session.turns.items()
        }
    return response
