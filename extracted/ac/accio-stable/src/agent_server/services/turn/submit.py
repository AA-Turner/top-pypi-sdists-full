from __future__ import annotations

import asyncio
import json
from typing import Any, Mapping
from uuid import uuid4

from agent_server.app import AgentServerContext
from agent_server.services.turn.common import (
    finish_turn,
    make_ledger_room,
    request_fingerprint,
)
from agent_server.services.turn.execute import execute_turn
from agent_server.services.turn.response import (
    raise_terminal_error,
    submit_response,
)
from agent_server.types.errors import ApiError, ErrorCode
from agent_server.types import harness as HarnessType
from agent_server.types.runtime import TurnExecution
from agent_server.types import state as AgentServerState
from agent_server.utils.time import utcnow


async def submit_turn(  # pylint: disable=too-many-locals,too-many-branches,too-many-statements
    payload: Mapping[str, Any],
) -> tuple[dict[str, Any], int]:
    context = AgentServerContext.get_context()
    session_id = str(payload["session_id"])
    mode = str(payload.get("mode", "async"))
    turn_id = payload.get("turn_id")
    if turn_id is None:
        if mode == "async":
            raise ApiError(400, ErrorCode.REQUEST_ERROR.value, "turn_id is required in async mode.")
        turn_id = "turn-%s" % uuid4().hex
    turn_input = HarnessType.HarnessInput(
        prompt=str(payload["prompt"]),
        attachments=tuple(
            HarnessType.ImageAttachment("path", item["path"]) if "path" in item
            else HarnessType.ImageAttachment("url", item["url"])
            for item in payload.get("attachments", ())
        ),
    )
    metadata = json.loads(json.dumps(payload.get("metadata") or {}))
    if {"source_id", "rollout_id"}.intersection(metadata):
        raise ApiError(400, ErrorCode.REQUEST_ERROR.value, "source_id and rollout_id belong to immutable run metadata")
    fingerprint = request_fingerprint(session_id, turn_id, turn_input, metadata)
    replay = False

    async with context.state.locks.turn:
        if (
            context.state.server_status
            is AgentServerState.ServerStatus.SHUTTING_DOWN
        ):
            raise ApiError(503, "service_unavailable", "Server is shutting down.")
        session = context.state.sessions.get(session_id)
        if session is None:
            raise ApiError(404, "not_found", "Session does not exist.")
        runtime = context.sessions.get(session_id)
        record = session.turns.get(turn_id)
        if record is not None:
            if record.request_fingerprint != fingerprint:
                raise ApiError(
                    409,
                    "conflict",
                    "turn_id was already used with a different request.",
                )
            replay = True
            event = context.turn_events.setdefault(
                (session_id, turn_id), asyncio.Event()
            )
            if record.completed_at is not None:
                event.set()
        else:
            if runtime is None or runtime.harness.closed:
                raise ApiError(
                    409,
                    "conflict",
                    "Session does not accept new Turns.",
                    {"status": "closed"},
                )
            if session.cleanup.status is not AgentServerState.CleanupStatus.NOT_STARTED:
                raise ApiError(409, "conflict", "Session does not accept new Turns.", {"status": "closed"})
            if turn_input.attachments and not runtime.harness.supports_attachments(turn_input):
                raise ApiError(
                    400, ErrorCode.REQUEST_ERROR.value,
                    f"{runtime.harness.id} does not support these attachments for this Turn.",
                )
            if session.active_turn_id is not None:
                raise ApiError(
                    409,
                    "conflict",
                    "Another Turn is already active for this Session.",
                    {"active_turn_id": session.active_turn_id},
                )
            make_ledger_room(session)
            now = utcnow()
            record = AgentServerState.TurnRecord(
                turn_id=turn_id,
                request_fingerprint=fingerprint,
                input=turn_input,
                metadata=metadata,
                outputs=None,
                usage=None,
                backend_session_id=None,
                error=None,
                stop_requested_at=None,
                created_at=now,
                updated_at=now,
            )
            session.turns[turn_id] = record
            session.active_turn_id = turn_id
            session.updated_at = now
            event = asyncio.Event()
            context.turn_events[(session_id, turn_id)] = event
            try:
                runtime.execution = TurnExecution(turn_id)
                runtime.turn_task = context.supervisor.spawn(
                    execute_turn(session_id, turn_id, runtime)
                )
            except RuntimeError as exc:
                record.error = AgentServerState.ErrorInfo(
                    "service_unavailable", str(exc)
                )
                runtime.harness.status = HarnessType.HarnessStatus.ERROR
                finish_turn(session, record)
                raise ApiError(
                    503, "service_unavailable", "Turn could not be dispatched."
                ) from exc

    if mode == "async":
        return submit_response(session, record, replay), 202

    # Admission selected this record. The ledger may evict it after settlement
    # while this request is still waiting to send its response.
    await event.wait()
    if record.error is not None:
        raise_terminal_error(record)
    return submit_response(session, record, replay), 200
