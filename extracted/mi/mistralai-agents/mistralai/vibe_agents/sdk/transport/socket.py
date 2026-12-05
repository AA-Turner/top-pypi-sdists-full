"""Session API transport for an agent another process serves with `agents app-server`."""

import asyncio
import contextlib
from collections.abc import AsyncIterator, Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, JsonValue, StrictBool, ValidationError
from pydantic.alias_generators import to_camel

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe_agents.session_workflow.inputs import SessionAgentCustomization

from . import unix_jsonrpc

CREATE_SESSION_METHOD = "agents/session/create"
EVENTS_READ_METHOD = "app_server/session/events/read"
# How long one events/read waits on the server before answering an empty batch.
_EVENTS_WAIT_SECONDS = 15.0
# The margin past that wait before the client gives up on the reply.
_EVENTS_REPLY_GRACE_SECONDS = 15.0

WIRE_ERRORS: tuple[type[Exception], ...] = (
    harness_session.SessionTurnConflictError,
    harness_session.SessionTerminatedError,
    harness_session.SessionTurnActiveError,
    harness_session.SessionBusyError,
    harness_session.SessionCallbackSettledError,
    harness_session.SessionCallbackRejectedError,
    harness_session.SessionMessageRejectedError,
    harness_session.SessionConfigRejectedError,
    harness_session.SessionInstructionsRejectedError,
    harness_session.SessionEncryptionMismatchError,
)
"""The Session API errors a served procedure reports by name, raised again on the client side.

A host's own subclass, such as the local runtime's ``LocalSessionBusyError``, is reported as the
most specific of these it is (`wire_error_name`). ``SessionTurnActiveError`` also carries
``activeTurnId``, and ``SessionConfigRejectedError`` its ``code`` and ``fields``.
"""
_WIRE_ERRORS: dict[str, type[Exception]] = {error.__name__: error for error in WIRE_ERRORS}


def wire_error_name(error: BaseException) -> str | None:
    """The name ``error`` is reported by: the first of `WIRE_ERRORS` in its class's MRO."""

    return next((cls.__name__ for cls in type(error).__mro__ if cls in WIRE_ERRORS), None)


DEFAULT_REQUEST_TIMEOUT_SECONDS = 300.0
"""How long a procedure may take to answer, so a hung server fails the call instead of holding it.
Pass ``request_timeout_seconds=None`` to wait without bound."""


class _EventsRead(BaseModel):
    """An ``events/read`` result: both fields are required, and ``streamEnded`` is a real boolean."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    batch: harness_session.ClientEventBatch
    stream_ended: StrictBool


class SocketSessionError(RuntimeError):
    """The served agent failed a procedure for a reason with no Session API error of its own."""


class SocketSessionTransport(harness_session.SessionTransport):
    """Drive the Sessions of an agent served on a Unix socket by `agents app-server`.

    ``create_socket_session`` starts a Session and attaches a `SessionClient` to it.

    Args:
        path: The session socket the app server listens on, its ``--session-socket``.
        request_timeout_seconds: How long a procedure may take to answer before the call fails. ``None``
            waits without bound. Reading events uses its own, shorter bound.
    """

    def __init__(
        self, path: str | Path, *, request_timeout_seconds: float | None = DEFAULT_REQUEST_TIMEOUT_SECONDS
    ) -> None:
        self._path = Path(path)
        self._request_timeout_seconds = request_timeout_seconds
        self._closed = False

    @property
    def path(self) -> Path:
        return self._path

    async def request[ResultT: harness_session.SessionModel](
        self, method: str, params: harness_session.SessionModel, result_type: type[ResultT]
    ) -> ResultT:
        result = await self.call(method, params.model_dump(mode="json", by_alias=True))
        return result_type.model_validate(result)

    async def read_events(
        self, params: harness_session.EventsReadParams
    ) -> AsyncIterator[harness_session.ClientTransportStreamItem]:
        yield harness_session.TransportStreamStarted()
        after_event_id = params.after_event_id
        while not self._closed:
            request: dict[str, JsonValue] = {
                **params.model_dump(mode="json", by_alias=True),
                "afterEventId": after_event_id,
                "waitSeconds": _EVENTS_WAIT_SECONDS,
            }
            result = await self.call(
                EVENTS_READ_METHOD, request, timeout_seconds=_EVENTS_WAIT_SECONDS + _EVENTS_REPLY_GRACE_SECONDS
            )
            try:
                read = _EventsRead.model_validate(result)
            except ValidationError as error:
                raise SocketSessionError(f"{self._path} sent a malformed events/read result: {error}") from error
            batch = read.batch
            if batch.events:
                after_event_id = batch.events[-1].event_id
                yield batch
            if read.stream_ended:
                yield harness_session.TransportStreamEnded(reason="server_closed", latest_event_id=after_event_id)
                return
            if not batch.events:
                yield harness_session.TransportHeartbeat(latest_event_id=after_event_id)

    async def close(self) -> None:
        # Closing only detaches: the Session keeps running in the served process.
        self._closed = True

    async def call(self, method: str, params: JsonValue, *, timeout_seconds: float | None = None) -> JsonValue:
        """Send one raw procedure, raising the Session API error the server names."""

        try:
            return await unix_jsonrpc.call(
                self._path,
                method,
                params,
                timeout_seconds=timeout_seconds if timeout_seconds is not None else self._request_timeout_seconds,
            )
        except unix_jsonrpc.JsonRpcError as error:
            raise _session_error(method, error) from error


async def create_socket_session(
    path: str | Path,
    *,
    history: list[harness_session.HistoryImportEntry] | None = None,
    agent: SessionAgentCustomization | None = None,
    session_inputs: Mapping[str, JsonValue] | None = None,
) -> harness_session.SessionClient:
    """Start a Session of the agent served at ``path`` and return a client attached to it.

    Args:
        path: The session socket the app server listens on, its ``--session-socket``.
        history: Entries the Session starts with, as if they had already happened.
        agent: Changes to the served agent for this Session only, such as extra instructions or
            another model.
        session_inputs: The serialized Session inputs, keyed by input ID. The served agent validates
            them against the inputs it declares.
    """

    transport = SocketSessionTransport(path)
    params: dict[str, JsonValue] = {
        "history": [entry.model_dump(mode="json", by_alias=True) for entry in history or ()],
        "sessionInputs": dict(session_inputs or {}),
    }
    if agent is not None:
        params["agent"] = agent.model_dump(mode="json")
    created = await transport.call(CREATE_SESSION_METHOD, params)
    client = harness_session.SessionClient(transport)
    try:
        response = harness_session.SessionStartResponse.model_validate(created)
        await client.adopt_session_snapshot(response.state, response.last_event_id)
    except BaseException:
        # Shielded, so a caller cancelled meanwhile still ends the Session and closes its client.
        await asyncio.shield(_abandon_created_session(transport, client, created))
        raise
    return client


async def _abandon_created_session(
    transport: SocketSessionTransport, client: harness_session.SessionClient, created: JsonValue
) -> None:
    """End a Session the caller gets no client for, so no handle to end it with, then close the client.

    A reply this SDK cannot parse, from another SDK version for instance, still names its Session.
    """

    session_id = _created_session_id(created)
    if session_id is not None:
        with contextlib.suppress(Exception):
            await transport.call(
                "app_server/session/cancel",
                {"sessionId": session_id, "reason": "the client could not attach to it"},
            )
    with contextlib.suppress(Exception):
        await client.close()


def _created_session_id(created: JsonValue) -> str | None:
    """The Session ID in an ``agents/session/create`` result, read without parsing the whole of it."""

    state = created.get("state") if isinstance(created, dict) else None
    session = state.get("session") if isinstance(state, dict) else None
    session_id = session.get("id") if isinstance(session, dict) else None
    return session_id if isinstance(session_id, str) else None


async def wait_until_served(path: str | Path, *, timeout_seconds: float) -> None:
    """Wait until the server at ``path`` answers ``app_server/info``."""

    async with asyncio.timeout(timeout_seconds):
        while True:
            try:
                await unix_jsonrpc.call(path, "app_server/info", {}, timeout_seconds=timeout_seconds)
                return
            except OSError:
                await asyncio.sleep(0.05)


def _session_error(method: str, error: unix_jsonrpc.JsonRpcError) -> Exception:
    data = error.data if isinstance(error.data, dict) else {}
    name = data.get("error")
    if name == "UnsupportedSessionProcedureError":
        return harness_session.UnsupportedSessionProcedureError(
            method=str(data.get("method", method)),
            backend=str(data.get("backend", "agents-app-server")),
            reason=str(data.get("reason", error.message)),
        )
    if name == "SessionIdempotencyConflictError" and isinstance(data.get("idempotencyKey"), str):
        return harness_session.SessionIdempotencyConflictError(idempotency_key=str(data["idempotencyKey"]))
    if name == "SessionTurnActiveError" and isinstance(data.get("activeTurnId"), str):
        return harness_session.SessionTurnActiveError(error.message, active_turn_id=str(data["activeTurnId"]))
    if name == "SessionMessageRejectedError":
        # Producer: LocalSessionServer.handle adds the refusal payload when it has a code or upload.
        try:
            rejection = harness_session.SessionMessageRejection.model_validate(data)
        except ValidationError:
            # An uncoded refusal carries no payload, and a malformed one is dropped: it is still a refusal.
            return harness_session.SessionMessageRejectedError(error.message)
        return harness_session.SessionMessageRejectedError.from_rejection(rejection)
    if name == "SessionConfigRejectedError":
        # Producer: LocalSessionServer.handle adds the message, the code and the fields. A missing or
        # malformed one is dropped: it is still a refusal that applied nothing, as is an unknown code.
        message, code, fields = data.get("message"), data.get("code"), data.get("fields")
        field_names = tuple(field for field in fields if isinstance(field, str)) if isinstance(fields, list) else ()
        return harness_session.SessionConfigRejectedError(
            message if isinstance(message, str) else error.message,
            code=code if isinstance(code, str) and code else "unknown",
            fields=field_names,
        )
    if name == "SessionInstructionsRejectedError":
        # Producer: LocalSessionServer.handle adds the Session's words and its code, when it has one.
        message, code = data.get("message"), data.get("code")
        return harness_session.SessionInstructionsRejectedError(
            message if isinstance(message, str) else error.message, code=code if isinstance(code, str) else None
        )
    if isinstance(name, str) and name in _WIRE_ERRORS and name != "SessionTurnActiveError":
        return _WIRE_ERRORS[name](error.message)
    return SocketSessionError(f"{method} failed: {error.message} ({error.code})")


__all__ = [
    "CREATE_SESSION_METHOD",
    "DEFAULT_REQUEST_TIMEOUT_SECONDS",
    "EVENTS_READ_METHOD",
    "WIRE_ERRORS",
    "wire_error_name",
    "SocketSessionError",
    "SocketSessionTransport",
    "create_socket_session",
    "wait_until_served",
]
