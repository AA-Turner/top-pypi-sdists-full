"""Read one turn from its host and build its record.

Two requests: the session (its active turn, its open callbacks, its most recent turns and its last
event ID), then the turn's history entries. A turn older than the most recent turns costs one
``turns/list`` request per page before the history. The session's active turn costs one more: the
open callbacks of its subagents, from ``callbacks/tree``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from pydantic import BaseModel, ValidationError

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session import SessionClient as _RawSession
from mistralai.vibe_agents.sdk.authoring.errors import TurnNotFoundError
from mistralai.vibe_agents.sdk.authoring.tool import ClientTool
from mistralai.vibe_agents.sdk.client.approval_requests import NO_TOOLS, _Tool, approval_request
from mistralai.vibe_agents.sdk.client.protocol_errors import protocol_error
from mistralai.vibe_agents.sdk.client.records import (
    Blocked,
    Completed,
    Failed,
    Interrupted,
    InvalidOutput,
    OpenApproval,
    OpenCallback,
    OpenClientToolCall,
    Running,
    TurnState,
    UnknownOpenCallback,
    UnknownOutcome,
)
from mistralai.vibe_agents.sdk.client.sign_ins import open_sign_in, sign_in_requests
from mistralai.vibe_agents.sdk.client.unknown_values import read_value
from mistralai.vibe_agents.sdk.transport.client_tools import callback_turn_id, client_tool_call
from mistralai.vibe_agents.sdk.transport.results import parsed_output, turn_text, turn_tool_calls

__all__ = ["TurnRead", "open_callback", "read_turn", "read_turn_and_start"]

# The turns read with the session; an older turn is looked up with turns/list.
_RECENT_TURNS = 50
# Large pages: a deployment-backed host rebuilds the session from its events for every request.
_PAGE_LIMIT = 1000


class TurnRead(NamedTuple):
    """A read of one turn: its record, where its events start, and where the read was."""

    state: TurnState[Any]
    """The turn's record."""
    start: str | None
    """The event ID the turn's events are read after: see ``read_turn_and_start``."""
    position: str
    """The session's last event ID at the read. The host has every event up to it, the turn's
    end too when ``state`` ended."""


async def read_turn(
    raw: _RawSession,
    session_id: str,
    turn_id: str,
    *,
    tools: Mapping[str, _Tool] = NO_TOOLS,
    output_type: type[BaseModel] | None = None,
    confirmed: bool = False,
) -> TurnState[Any]:
    """Return the turn's state: as of the event that ended it, or of the session's last event ID, read first.

    ``tools`` are the agent's tool objects by tool ID, for the requests of its open approvals.
    ``output_type`` parses the output of a ``Completed`` record, as ``agent.run`` does: the record
    is then the one the caller's wait returns, ``None`` for a turn that ended early.
    ``confirmed`` says that the host confirmed the turn, as a start's or a send's answer does: a
    session that does not list it yet reads it ``Running``.

    Raises:
        TurnNotFoundError: The session has no turn with this ID, and it is not ``confirmed``.
    """
    return (
        await read_turn_and_start(raw, session_id, turn_id, tools=tools, output_type=output_type, confirmed=confirmed)
    ).state


async def read_turn_and_start(
    raw: _RawSession,
    session_id: str,
    turn_id: str,
    *,
    tools: Mapping[str, _Tool] = NO_TOOLS,
    output_type: type[BaseModel] | None = None,
    confirmed: bool = False,
) -> TurnRead:
    """Return what ``read_turn`` does, the event ID the turn's events are read after, and the read's.

    It is the previous turn's start, which the host records: the events that name no turn
    since the previous turn's end are this turn's too. It is ``None`` for the session's first turn, and
    when the host does not record it, or has not reported the turn yet: the events are then read
    from the session's start.

    A deployment answers a start or a send before its session read lists the turn: the read is
    rebuilt from the events the control plane has projected so far. A ``confirmed`` turn it does
    not list yet reads ``Running`` at the session's last event ID; its events come after it.

    A turn the host ended is read at the event that ended it, which the host records: every read
    of it, and its ``TurnEnded``, give the same record. A host that ended the session without
    reporting the turn's end records no such event: the turn is then read at the session's last event ID.
    When the Agent Controller ends a remote session mid-turn, it records the turn's end too. A session
    that an older Agent Controller ended has no such event: the transport ends the turn at an ID of its
    own, and the session's next terminal update ends it again.

    Raises:
        TurnNotFoundError: The session has no turn with this ID, and it is not ``confirmed``.
    """
    read = await raw.request(
        "app_server/session/read",
        harness_session.SessionReadParams(
            session_id=session_id,
            # Only the most recent turns; the history is read per turn below.
            history=harness_session.PageRequest(limit=1),
            turns=harness_session.PageRequest(limit=_RECENT_TURNS, direction="backward"),
        ),
        harness_session.SessionReadResponse,
    )
    state = read.state
    # Newest first: the turn before this one comes after it, on this page or a later one.
    listed, more = (state.turns.items, state.turns.next_cursor is not None) if state.turns is not None else ([], True)
    index = next((index for index, found in enumerate(listed) if found.id == turn_id), None)
    turn = previous = None
    if index is not None and (index + 1 < len(listed) or not more):
        turn, previous = listed[index], listed[index + 1] if index + 1 < len(listed) else None
    elif index is not None or state.active_turn_id != turn_id:
        if index is not None or more:
            turn, previous = await _find_turn(raw, session_id, turn_id)
        if turn is None and not confirmed:
            raise TurnNotFoundError(session_id, turn_id)
    entries = await _turn_entries(raw, session_id, turn_id)
    start = None if previous is None else previous.started_after_event_id
    record = await _turn_record(raw, state, session_id, turn_id, turn, entries, read.last_event_id, tools, output_type)
    return TurnRead(record, start, read.last_event_id)


async def _turn_record(
    raw: _RawSession,
    state: harness_session.SessionState,
    session_id: str,
    turn_id: str,
    turn: harness_session.TurnState | None,
    entries: list[harness_session.HistoryEntry],
    position: str,
    tools: Mapping[str, _Tool],
    output_type: type[BaseModel] | None,
) -> TurnState[Any]:
    """The record of ``turn`` (``None`` when the session does not list it yet), read at ``position``."""
    session = state.session
    base = {"session_id": session_id, "turn_id": turn_id, "cursor": position}

    if turn is not None and turn.status == "terminated" and turn.termination is not None:
        if turn.terminated_event_id is not None:
            # The turn's state no longer changes after its end: reads give it at that event (but see
            # the docstring for a turn whose end an older Agent Controller did not record).
            base["cursor"] = turn.terminated_event_id
        termination = turn.termination
        ended_with_session = (
            session.status == "terminated" and turn.completed_at is not None and turn.completed_at >= session.updated_at
        )
    elif session.status == "terminated":
        # The host never reported how the turn ended, so it ended with its session, as the v1
        # projection records it: no turn of an ended session reads Running.
        termination = session.termination or harness_session.CancelledTermination()
        ended_with_session = True
    else:
        # The runtime never sets the turn status "blocked": an open callback says it.
        callbacks = await _blocking_callbacks(raw, state, session_id, turn_id, tools)
        text = turn_text(None, entries)
        if callbacks:
            return Blocked(**base, text=text, callbacks=callbacks)
        return Running(**base, text=text)

    match termination:
        case harness_session.CompletedTermination():
            text = turn_text(termination, entries)
            stop_reason = read_value(termination.stop_reason, "Completed.stop_reason")
            if output_type is None:
                output: object = text or ""
            else:
                output = _parsed(output_type, stop_reason, text or "")
            return Completed[Any](
                **base,
                text=text,
                output=output,
                stop_reason=stop_reason,
                tool_calls=turn_tool_calls(entries),
            )
        case harness_session.CancelledTermination():
            # The hosts name the cause of a cancel or a limit. Without one, as from an older host,
            # a turn that ended with its session was cancelled with it, any other was interrupted.
            cause = termination.cause or ("cancelled" if ended_with_session else "interrupted")
            return Interrupted(**base, text=turn_text(termination, entries), cause=cause)
        case harness_session.FailedTermination():
            return Failed(**base, text=turn_text(None, entries), error=protocol_error(termination.error))
        case _:
            return UnknownOutcome(
                **base, text=turn_text(None, entries), outcome=termination.original_outcome, raw=termination.raw
            )


def _parsed(output_type: type[BaseModel], stop_reason: object, text: str) -> BaseModel | InvalidOutput | None:
    """The output of a ``Completed`` record with ``output_type``: ``text`` parsed, ``InvalidOutput`` with
    the text in ``raw`` when it does not validate, or ``None`` when the turn did not end ``"completed"``."""
    try:
        return parsed_output(output_type, None if stop_reason is None else str(stop_reason), text)
    except ValidationError as error:
        return InvalidOutput(raw=text, error=str(error))


async def _find_turn(
    raw: _RawSession, session_id: str, turn_id: str
) -> tuple[harness_session.TurnState | None, harness_session.TurnState | None]:
    """The turn, and the one before it, if any; ``(None, None)`` when the session does not list the turn."""
    turn: harness_session.TurnState | None = None
    cursor: str | None = None
    while True:
        page = (
            await raw.request(
                "app_server/session/turns/list",
                harness_session.SessionTurnsListParams(
                    session_id=session_id,
                    page=harness_session.PageRequest(cursor=cursor, limit=_PAGE_LIMIT, direction="backward"),
                ),
                harness_session.SessionTurnsListResponse,
            )
        ).page
        for found in page.items:
            if turn is not None:
                return turn, found
            if found.id == turn_id:
                turn = found
        if page.next_cursor is None:
            return turn, None
        cursor = page.next_cursor


async def _turn_entries(raw: _RawSession, session_id: str, turn_id: str) -> list[harness_session.HistoryEntry]:
    entries: list[harness_session.HistoryEntry] = []
    cursor: str | None = None
    while True:
        page = (
            await raw.request(
                "app_server/session/history/list",
                harness_session.SessionHistoryListParams(
                    session_id=session_id,
                    turn_id=turn_id,
                    page=harness_session.PageRequest(cursor=cursor, limit=_PAGE_LIMIT, direction="forward"),
                ),
                harness_session.SessionHistoryListResponse,
            )
        ).page
        entries.extend(page.items)
        if page.next_cursor is None:
            return entries
        cursor = page.next_cursor


async def _blocking_callbacks(
    raw: _RawSession,
    state: harness_session.SessionState,
    session_id: str,
    turn_id: str,
    tools: Mapping[str, _Tool],
) -> tuple[OpenCallback, ...]:
    """Return the open callbacks the turn waits on: its own, then its subagents'.

    Every open callback of a subagent, at any depth, blocks the session's active turn, whichever
    turn started the subagent: the subagent's result joins the active turn. Each callback names the
    session and the turn that opened it: a subagent's callback names the subagent's own turn. A
    host that cannot list the session tree, such as a control plane older than its callbacks route,
    gives the turn's own callbacks only.
    """
    # callback_turn_id raises on a callback that names no turn, rather than leaving it out.
    own = tuple(
        open_callback(callback, session_id, tools)
        for callback in state.active_callbacks
        if callback_turn_id(callback) == turn_id
    )
    if state.active_turn_id != turn_id:
        return own
    try:
        tree = await raw.request(
            "app_server/session/callbacks/tree",
            harness_session.CallbacksTreeParams(session_id=session_id),
            harness_session.CallbacksTreeResponse,
        )
    except harness_session.UnsupportedSessionProcedureError:
        return own
    return own + tuple(
        open_callback(item.callback, item.session_id, tools) for item in tree.callbacks if item.session_id != session_id
    )


def open_callback(
    callback: harness_session.SessionCallback, session_id: str, tools: Mapping[str, _Tool] = NO_TOOLS
) -> OpenCallback:
    """The record of ``callback``: an approval's carries its request, with its tool object from
    ``tools``; a sign-in's, the sources it asks for; a client tool call's, the call
    ``on_client_tool`` gets."""
    turn_id = callback_turn_id(callback)
    if (requests := sign_in_requests(callback)) is not None:
        return open_sign_in(callback, requests, session_id, turn_id)
    if isinstance(callback, harness_session.ApprovalCallback):
        return OpenApproval(
            id=callback.id,
            session_id=session_id,
            turn_id=turn_id,
            kind=callback.kind,
            title=callback.title,
            request=approval_request(callback, tools),
        )
    if isinstance(callback, harness_session.ClientToolCallback):
        return OpenClientToolCall(
            id=callback.id,
            session_id=session_id,
            turn_id=turn_id,
            kind=callback.kind,
            title=None,
            call=client_tool_call(callback),
            _tool=stub if isinstance(stub := tools.get(callback.name), ClientTool) else None,
        )
    return UnknownOpenCallback(
        id=callback.id,
        session_id=session_id,
        turn_id=turn_id,
        kind=callback.kind,
        title=None,
        raw=callback.model_dump(mode="json", by_alias=True),
    )
