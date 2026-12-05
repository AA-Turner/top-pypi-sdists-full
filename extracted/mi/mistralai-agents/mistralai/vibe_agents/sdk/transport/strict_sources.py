"""``AGENTS_SDK_STRICT_SOURCES``: raise at session start when an MCP server or a connector cannot be used.

By default a Session starts without such a source, behind a notice for the developer and a context
message for the model. With the setting on, the client that starts the Session reads the start's
notices, cancels the Session and raises instead, on every host, as the setting is read where the
Session is started.
"""

from __future__ import annotations

from typing import Protocol

from pydantic import JsonValue

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session import NoticeHistoryEntry
from mistralai.vibe.harness.runtime.capabilities import TOOL_SCHEMA_NOT_OBJECT
from mistralai.vibe_agents.sdk.app.config import SessionClientSettings
from mistralai.vibe_agents.sdk.authoring.errors import SdkError

STRICT_SOURCES_ENV = "AGENTS_SDK_STRICT_SOURCES"


class SourcesLeftOutError(SdkError):
    """The started Session had no tools of a source, and ``AGENTS_SDK_STRICT_SOURCES`` is on.

    The check has already cancelled the Session, so no note on how to stop it applies.
    """


class _Requester(Protocol):
    async def request[ResultT: harness_session.SessionModel](
        self, method: str, params: harness_session.SessionModel, result_type: type[ResultT]
    ) -> ResultT: ...


def strict_sources() -> bool:
    """Whether ``AGENTS_SDK_STRICT_SOURCES`` is on."""

    return SessionClientSettings().strict_sources


def unusable_sources(state: harness_session.SessionState) -> list[str]:
    """The notice message of each MCP server or connector that ``state``'s Session started without.

    Only the start's notices count: they name no Turn and come before the first Turn's entries. A
    later tool refresh posts its notices in the Turn that refreshed, or after an earlier Turn's
    entries, so a Session that a repeated start returns is not judged by a source it lost later.
    """

    entries = state.history.items if state.history is not None else []
    first_turn_index = min((entry.index for entry in entries if entry.turn_id is not None), default=None)
    return [
        entry.message
        for entry in entries
        if isinstance(entry, NoticeHistoryEntry)
        and entry.turn_id is None
        and (first_turn_index is None or entry.index < first_turn_index)
        and _source_left_out(entry.details)
    ]


def _source_left_out(details: JsonValue) -> bool:
    match details:
        case {"source_id": str(), "reason": str(reason)} if reason == TOOL_SCHEMA_NOT_OBJECT:
            # The server and its other tools work: only some of its tools were left out.
            return False
        case {"source_id": str()}:
            # Only the notices about a capability source name one: an MCP server, a connector
            # (unavailable, or not signed in) or the connector catalog.
            return True
        case _:
            return False


def sources_left_out_error(state: harness_session.SessionState) -> SourcesLeftOutError | None:
    """The error for a Session that ``state`` shows started without a source, or None when it has them all.

    The error lists the start's notices, which name a missing credential variable but never a value.
    """

    messages = unusable_sources(state)
    if not messages:
        return None
    listed = "\n".join(f"- {message}" for message in messages)
    return SourcesLeftOutError(
        f"{STRICT_SOURCES_ENV} is on, and Session {state.session.id} started without these sources:\n{listed}\n"
        f"Fix them, or turn {STRICT_SOURCES_ENV} off to start without them."
    )


async def raise_if_sources_left_out(
    start: harness_session.SessionStartResponse, transport: _Requester, *, strict: bool
) -> None:
    """With ``strict`` (``AGENTS_SDK_STRICT_SOURCES``, read before the start), cancel the started Session and
    raise ``SourcesLeftOutError`` when it has no tools of a source.

    Only the root's sources are read: a Subagent's sources are listed when the model starts it.
    """

    if not strict:
        return
    error = sources_left_out_error(start.state)
    if error is None:
        return
    session_id = start.state.session.id
    try:
        # Cancelling also stops the first Turn the start opened, whose ID the caller never gets.
        await transport.request(
            "app_server/session/cancel",
            harness_session.SessionCancelParams(
                session_id=session_id, reason=f"{STRICT_SOURCES_ENV}: the Session started without a source"
            ),
            harness_session.SessionCancelResponse,
        )
    except Exception as cancel_error:
        error.add_note(
            f"Session {session_id} could not be cancelled: {cancel_error!r}. To end it: "
            f"await agent.session({session_id!r}).cancel()."
        )
    else:
        error.add_note(f"Session {session_id} was cancelled.")
    raise error
