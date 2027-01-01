from __future__ import annotations

from typing import Any

from agent_server.app import AgentServerContext
from agent_server.services.turn.response import turn_response
from agent_server.types.errors import ApiError


async def get_turn(session_id: str, turn_id: str) -> dict[str, Any]:
    context = AgentServerContext.get_context()
    session, turn = await context.turn_snapshot(session_id, turn_id)
    if session is None:
        raise ApiError(404, "not_found", "Session does not exist.")
    if turn is None:
        raise ApiError(404, "not_found", "Turn does not exist.")
    return turn_response(session, turn)
