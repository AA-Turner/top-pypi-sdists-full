from __future__ import annotations

import asyncio
import hashlib
import json
from typing import Any, Mapping

from agent_server.app import AgentServerContext
from agent_server.types.errors import ApiError
from agent_server.types.harness import HarnessInput
from agent_server.types import state as AgentServerState
from agent_server.utils.time import utcnow


def request_fingerprint(
    session_id: str,
    turn_id: str,
    turn_input: HarnessInput,
    metadata: Mapping[str, Any],
) -> str:
    request: dict[str, Any] = {
        "session_id": session_id,
        "turn_id": turn_id,
        "prompt": turn_input.prompt,
        "metadata": metadata,
    }
    if turn_input.attachments:
        # Valid workspace paths and HTTP(S) URLs are disjoint. Preserve existing path fingerprints.
        request["attachments"] = [item.value for item in turn_input.attachments]
    body = json.dumps(
        request,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def make_ledger_room(session: AgentServerState.SessionRecord) -> None:
    context = AgentServerContext.get_context()
    while len(session.turns) >= context.config.max_turn_records:
        terminal = [
            item
            for item in session.turns.values()
            if item.completed_at is not None
        ]
        if not terminal:
            raise ApiError(
                429,
                "too_many_requests",
                "Turn ledger is full and has no terminal record to evict.",
            )
        oldest = min(terminal, key=lambda item: item.created_at)
        session.turns.pop(oldest.turn_id, None)
        context.turn_events.pop((session.session_id, oldest.turn_id), None)


def finish_turn(
    session: AgentServerState.SessionRecord,
    record: AgentServerState.TurnRecord,
) -> None:
    context = AgentServerContext.get_context()
    record.updated_at = utcnow()
    record.completed_at = record.updated_at
    session.updated_at = record.updated_at
    if session.active_turn_id == record.turn_id:
        session.active_turn_id = None
    event = context.turn_events.setdefault(
        (session.session_id, record.turn_id), asyncio.Event()
    )
    event.set()
