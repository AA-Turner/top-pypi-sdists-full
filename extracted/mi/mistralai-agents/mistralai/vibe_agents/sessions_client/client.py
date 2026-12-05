"""Typed HTTP client for the vibe_agents sessions API."""

import asyncio
import contextlib
import json
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from http import HTTPMethod, HTTPStatus
from typing import TYPE_CHECKING, Any, Literal, TypeVar
from uuid import UUID, uuid4

import httpx
from pydantic import BaseModel, ValidationError

from mistralai.vibe.harness.session_values import EncryptedValue
from mistralai.vibe_agents._http import (
    APIResponseError,
    _detail_message,
    _InternalHTTPClient,
    _response_detail,
)
from mistralai.vibe_agents._internal.replay_safe_logging import get_logger
from mistralai.vibe_agents.agents_client.must_understand import (
    IGNORED_FIELDS_HEADER,
    MUST_UNDERSTAND_HEADER,
    must_understand_request,
)
from mistralai.vibe_agents.session_workflow import (
    AGENTS_SDK_COMMAND_SOURCE,
    CallbackResultPayload,
    CommandMetadata,
    ControllerInfo,
    JsonObject,
    MessageInput,
    SessionAgentCustomization,
    SessionStartChannelsInput,
    SessionWorkflowCommand,
    SessionWorkflowSubscription,
)
from mistralai.vibe_agents.sessions_client.api_models import (
    AgentSessionResponse,
    ArchiveSessionRequest,
    CancelAgentSessionRequest,
    IdempotencyKey,
    InterruptAgentSessionRequest,
    ListSessionsResult,
    ObservedControllerEventResponse,
    OwnedUploadResponse,
    ReadUploadResponse,
    RenameSessionRequest,
    RequestUploadRequest,
    RequestUploadResponse,
    RootsScopeInput,
    SessionCatalogScopeInput,
    SessionEventsHistoryResponse,
    SessionProtocol,
    StartAgentSessionRequest,
    StartAgentSessionResponse,
    SubmitAgentMessageRequest,
    SubmitAgentMessageResponse,
    SubmitCallbackResultRequest,
    SubmitCallbackResultResponse,
    UploadContentResponse,
)
from mistralai.vibe_agents.sessions_client.rendered_session_v1 import Callback, RenderedSessionV1

if TYPE_CHECKING:
    from mistralai.vibe.harness.app_server.session import (
        CallbacksTreeResponse,
        ContentBlock,
        ContextMessage,
        InitialTurn,
        InstructionsDeleteResponse,
        InstructionsUpsertResponse,
        OutputType,
        SessionModel,
    )
    from mistralai.vibe.harness.app_server.session.models.common import HistoryEntryId
    from mistralai.vibe_agents.sessions_client.api_models_v1 import MessageSendResponse

logger = get_logger(__name__)

_RETRYABLE_STATUS_CODES = [502, 503, 504]
# Reservations are idempotent, so their POSTs can be retried.
_UPLOAD_ROUTE_RETRIES = 2
# Upload content in both directions. The timeouts apply per chunk: write to the PUT body, read to
# the PUT's finalized resource link, which can take longer, and to the GET download's streamed body.
_UPLOAD_CONTENT_TIMEOUT = httpx.Timeout(60.0, connect=10.0, read=120.0)
_SSE_DATA_PREFIX = "data: "

_T_APIModel = TypeVar("_T_APIModel", bound=BaseModel)
# The Session protocol routes, ``POST /sessions/{id}/<route>``.
type ProcedureRoute = Literal[
    "message/send",
    "instructions/upsert",
    "instructions/delete",
    "turn/start",
    "turn/steer",
    "turn/interrupt",
    "cancel",
    "callback/result",
]


def _parse_sse_data_line(line: str, model: type[_T_APIModel]) -> _T_APIModel | None:
    """Return a parsed frame for ``data: <json>`` lines; ``None`` otherwise.

    The vibe_agents SSE endpoints emit one event per
    ``id: ... / event: ... / data: <json>`` triplet separated by a blank
    line. We only consume the ``data:`` line; sequence/cursor metadata
    lives inside the JSON payload.
    """
    if not line or not line.startswith(_SSE_DATA_PREFIX):
        return None
    payload = line[len(_SSE_DATA_PREFIX) :].strip()
    if not payload:
        return None
    try:
        return model.model_validate(json.loads(payload))
    except (json.JSONDecodeError, ValidationError) as error:
        # A single malformed frame must not tear down the whole stream: skip it and
        # keep folding subsequent events.
        logger.debug("Skipping malformed SSE frame", model=model.__name__, error=str(error))
        return None


class SessionsAPIError(APIResponseError):
    """The Sessions API answered with an error status."""

    api_name = "Sessions API"


class SessionCommandRejectedError(RuntimeError):
    """The Session refused a compare-and-set command.

    Raised when a steer or interrupt named a Turn with ``expected_turn_id`` and the Session
    is running a different one. The command reached the Session and was deliberately not
    applied, so an unchanged retry fails the same way.
    """


def _raise_if_command_rejected(error: httpx.HTTPStatusError, *, expected_turn_id: str | None) -> None:
    """Turn a 409 on a Turn-scoped command into the typed refusal.

    Takes the raised error rather than the response because ``_request`` calls
    ``raise_for_status``: by the time a caller sees a refusal it is already an exception,
    and a check against the response would never run.

    Only a command that named a Turn can be refused for naming the wrong one. 409 also
    answers a reused ``command_id``, which is a different mistake and stays an HTTP error.
    """

    if expected_turn_id is None or error.response.status_code != HTTPStatus.CONFLICT:
        return
    detail = _detail_message(_response_detail(error.response))
    raise SessionCommandRejectedError(detail or "The Session refused the command as stale") from error


def _is_transient_stream_status(status_code: int) -> bool:
    """Statuses worth reconnecting on when opening ``/events``.

    Opening ``/events`` can transiently return 404 (session-event-projector
    read-after-write race) or 5xx (rolling deploy with no Ready replica); both
    clear on a retry within the deadline rather than being real failures.
    """
    return status_code == 404 or status_code >= 500


class SessionsClient(_InternalHTTPClient):
    """Typed client for the vibe_agents sessions HTTP API."""

    async def create_session(
        self,
        *,
        initial_command: SessionWorkflowCommand | None = None,
        agent_name: str | None = None,
        agent: SessionAgentCustomization | dict[str, str] | None = None,
        app_context: JsonObject | None = None,
        agent_id: UUID | None = None,
        initial_subscriptions: tuple[SessionWorkflowSubscription, ...] = (),
        idempotency_key: IdempotencyKey | None = None,
        session_inputs: JsonObject | None = None,
        initial_turn: "InitialTurn | None" = None,
        content_encrypted: bool = False,
        encrypted_session_inputs: EncryptedValue | None = None,
        encrypted_additional_instructions: EncryptedValue | None = None,
        channels: SessionStartChannelsInput | None = None,
    ) -> StartAgentSessionResponse:
        """Create a session.

        ``idempotency_key`` (1 to 256 characters) names the create call for
        retries: a later call by the same caller with the same key returns the
        first call's session, whatever its other arguments; no request is
        compared. Defaults to a fresh key per call, so every call starts a new
        session: if your call site retries, pass a UUID generated once per
        request, never one reused for another request.

        The session runs on Session v1, the event protocol the UI traces are
        built from.

        ``session_inputs`` carries the Session inputs keyed by input ID,
        fixed for the Session's lifetime.

        ``initial_turn`` starts the Session with its first Turn, whose ID the
        response's ``initial_turn`` names. It needs a Unified Harness Session
        on Session v1. A control plane that predates it answers 422.

        ``content_encrypted`` starts an encrypted Session (experimental): its content travels
        sealed with a key the control plane does not hold, and ``encrypted_session_inputs`` and
        ``encrypted_additional_instructions`` are sent instead of ``session_inputs`` and
        ``agent.additional_instructions``.

        ``channels`` gives the Session its own inbounds from its start (experimental), as worker forms. It is
        marked must-understand: a control plane that does not know it refuses the start. Left out when it has
        no inbound.

        ``agent_id`` starts the Session on that agent version instead of the one ``agent_name`` resolves to. Send it
        only to a control plane that lists ``non_default_agents``: an older one ignores it.
        """
        if idempotency_key is None:
            # One key per call. The call sends its request once, even on 502/503/504, so only a caller that
            # retries with its own key gets the same session back.
            idempotency_key = str(uuid4())
        initial_turn_json: JsonObject | None = None
        if initial_turn is not None:
            initial_turn_json = initial_turn.model_dump(mode="json", exclude_none=True)
        body = StartAgentSessionRequest(
            idempotency_key=idempotency_key,
            agent_name=agent_name,
            agent_id=agent_id,
            agent=SessionAgentCustomization.model_validate(agent) if agent is not None else None,
            initial_command=initial_command,
            app_context=app_context,
            initial_subscriptions=list(initial_subscriptions),
            session_protocol=SessionProtocol.SESSION_V1,
            session_inputs=session_inputs,
            initial_turn=initial_turn_json,
            content_encrypted=content_encrypted,
            encrypted_session_inputs=encrypted_session_inputs,
            encrypted_additional_instructions=encrypted_additional_instructions,
            channels=channels,
        )
        # The header goes even when empty, as on the protocol routes (`_post_procedure`): a control plane that
        # reads it drops a start field it does not know instead of refusing the start.
        payload, headers = must_understand_request(body)
        # No ignored-fields warning: the public start route ignores the internal-only fields this request
        # always sends empty, so the warning would fire on every encrypted start.
        response = await self._request(HTTPMethod.POST, "/sessions", json=payload, headers=headers)
        return StartAgentSessionResponse.model_validate(response.json())

    async def get_controller_info(self) -> ControllerInfo | None:
        """The control plane's build and the features it supports, or None for one older than the route (a 404)."""

        response = await self.make_request(HTTPMethod.GET, "/controller", retries_codes=_RETRYABLE_STATUS_CODES)
        if response.status_code == httpx.codes.NOT_FOUND:
            return None
        await SessionsAPIError.raise_for_status(response)
        return ControllerInfo.model_validate(response.json())

    async def get_session(
        self,
        *,
        agent_session_id: UUID,
    ) -> AgentSessionResponse:
        response = await self._request(
            HTTPMethod.GET,
            f"/sessions/{agent_session_id}",
        )
        return AgentSessionResponse.model_validate(response.json())

    async def list_sessions(
        self,
        *,
        scope: SessionCatalogScopeInput | None = None,
        include_archived: bool = False,
        limit: int = 50,
        cursor: str | None = None,
    ) -> ListSessionsResult:
        params = (scope or RootsScopeInput()).model_dump(mode="json")
        params.update({"include_archived": str(include_archived).lower(), "limit": limit})
        if cursor is not None:
            params["cursor"] = cursor
        response = await self._request(HTTPMethod.GET, "/sessions", params=params)
        return ListSessionsResult.model_validate(response.json())

    async def rename_session(self, *, agent_session_id: UUID, title: str | None) -> AgentSessionResponse:
        body = RenameSessionRequest(title=title)
        response = await self._request(
            HTTPMethod.POST, f"/sessions/{agent_session_id}/rename", json=body.model_dump(mode="json")
        )
        return AgentSessionResponse.model_validate(response.json())

    async def archive_session(self, *, agent_session_id: UUID, archived: bool = True) -> AgentSessionResponse:
        body = ArchiveSessionRequest(archived=archived)
        response = await self._request(
            HTTPMethod.POST, f"/sessions/{agent_session_id}/archive", json=body.model_dump(mode="json")
        )
        return AgentSessionResponse.model_validate(response.json())

    async def submit_message(
        self,
        *,
        agent_session_id: UUID,
        message: MessageInput,
        source: str = AGENTS_SDK_COMMAND_SOURCE,
        command_id: UUID | None = None,
        metadata: CommandMetadata | None = None,
        expected_turn_id: str | None = None,
        output_type: "OutputType | None" = None,
    ) -> SubmitAgentMessageResponse:
        """Submit a follow-up user message to an existing session.

        ``command_id`` is the client-owned message-submission identity;
        retries that reuse the same id are deduplicated by the server.
        Defaults to ``uuid4()`` when ``None``, fine for one-shot calls
        but defeats caller-level retry — pass an explicit value if your
        call site retries on transient errors the SDK does not auto-retry.
        Reusing the same ``command_id`` for a different message is a
        client contract violation per the server schema.
        ``output_type`` applies to the Turn the message starts; the
        server refuses it together with ``expected_turn_id``.
        """
        body = SubmitAgentMessageRequest(
            command_id=command_id if command_id is not None else uuid4(),
            source=source,
            message=message,
            metadata=metadata,
            expected_turn_id=expected_turn_id,
            output_type=output_type.model_dump(mode="json") if output_type is not None else None,
        )
        try:
            response = await self._request(
                HTTPMethod.POST,
                f"/sessions/{agent_session_id}/commands",
                json=body.model_dump(mode="json"),
            )
        except httpx.HTTPStatusError as error:
            _raise_if_command_rejected(error, expected_turn_id=expected_turn_id)
            raise
        return SubmitAgentMessageResponse.model_validate(response.json())

    async def send_message(
        self,
        *,
        agent_session_id: UUID,
        message: "Sequence[ContentBlock] | None",
        idempotency_key: IdempotencyKey,
        context_messages: "Sequence[ContextMessage]" = (),
        message_entry_id: "HistoryEntryId | None" = None,
        source: str = AGENTS_SDK_COMMAND_SOURCE,
        output_type: "OutputType | None" = None,
    ) -> "MessageSendResponse":
        """Harness ``app_server/session/message/send``: start a Turn or steer the running one.

        A retry with the same ``idempotency_key`` returns the original receipt, whatever its
        message, ``message_entry_id``, ``context_messages`` or ``output_type``.
        ``message_entry_id`` names the user message entry; without it, the Session derives one
        from the key. The model gets each of ``context_messages`` in a ``<Context>`` block at the
        start of the message; history records each as a ``context`` entry of kind ``input`` after
        the user message.
        With ``message=None``, it sends ``context_messages`` only, and no ``with_idle_starts`` flag
        gates them: they start a Turn when none runs and steer the running one otherwise. History
        records them only for a Turn they start, as its first entries, before the Turn starts; the
        receipt names no entry and names the Turn they started or steered. ``source`` names the calling
        product, as on the other commands. ``output_type`` applies to the Turn the message
        starts; a steer takes only the running Turn's format.
        Refusals stay ``httpx.HTTPStatusError``: 429 when the Session applied nothing yet (retry;
        ``detail.code`` is ``session_busy``, ``intake_overloaded`` or ``session_continuing``),
        409 with ``detail.code`` ``idempotency_conflict`` from a Session on an older worker, 410 for
        a Session that takes no more messages, 422 for a message it never takes, 501 when it cannot
        serve this procedure, and 503 for an unknown outcome.
        """

        # TODO(remove when no workflow on a pre-0049 build remains): the 409
        # ``idempotency_conflict`` in the docstring above.
        # Loaded on first use, so importing sessions_client does not load the Harness.
        from mistralai.vibe_agents.sessions_client import api_models_v1  # noqa: PLC0415

        return await self._post_procedure(
            agent_session_id=agent_session_id,
            route="message/send",
            body=api_models_v1.MessageSendRequest(
                idempotency_key=idempotency_key,
                message=None if message is None else list(message),
                context_messages=list(context_messages),
                message_entry_id=message_entry_id,
                source=source,
                output_type=output_type,
            ),
            response_type=api_models_v1.MessageSendResponse,
            # A control plane that predates context messages refuses the key, even empty.
            exclude=None if context_messages else {"context_messages"},
        )

    async def upsert_instructions(
        self,
        *,
        agent_session_id: UUID,
        key: str,
        content: "str | EncryptedValue",
        idempotency_key: IdempotencyKey,
        source: str = AGENTS_SDK_COMMAND_SOURCE,
    ) -> "InstructionsUpsertResponse":
        """Harness ``app_server/session/instructions/upsert``: set the instructions held under ``key``.

        A repeat of the ``idempotency_key`` returns the first answer without applying a change
        again, whatever the change. ``source``
        names the calling surface. Refusals stay ``httpx.HTTPStatusError``: 422 with ``detail.code``
        ``instructions_rejected`` when the Session refused the change and applied nothing, 429 when
        it applied nothing yet (retry; ``detail.code`` as for ``send_message``), 410 for a Session
        that takes no more commands, 501 when it cannot serve this procedure, and 503 for an
        unknown outcome.
        """

        from mistralai.vibe.harness.app_server.session import InstructionsUpsertResponse  # noqa: PLC0415
        from mistralai.vibe_agents.sessions_client import api_models_v1  # noqa: PLC0415

        return await self._post_procedure(
            agent_session_id=agent_session_id,
            route="instructions/upsert",
            body=api_models_v1.InstructionsUpsertRequest(
                idempotency_key=idempotency_key, key=key, content=content, source=source
            ),
            response_type=InstructionsUpsertResponse,
        )

    async def delete_instructions(
        self,
        *,
        agent_session_id: UUID,
        key: str,
        idempotency_key: IdempotencyKey,
        source: str = AGENTS_SDK_COMMAND_SOURCE,
    ) -> "InstructionsDeleteResponse":
        """Harness ``app_server/session/instructions/delete``: remove the instructions held under ``key``.

        Answers as ``upsert_instructions``; a key that holds no instructions changes nothing.
        """

        from mistralai.vibe.harness.app_server.session import InstructionsDeleteResponse  # noqa: PLC0415
        from mistralai.vibe_agents.sessions_client import api_models_v1  # noqa: PLC0415

        return await self._post_procedure(
            agent_session_id=agent_session_id,
            route="instructions/delete",
            body=api_models_v1.InstructionsDeleteRequest(idempotency_key=idempotency_key, key=key, source=source),
            response_type=InstructionsDeleteResponse,
        )

    async def _post_procedure[ResponseT: "SessionModel"](
        self,
        *,
        agent_session_id: UUID,
        route: ProcedureRoute,
        body: "SessionModel",
        response_type: type[ResponseT],
        exclude: set[str] | None = None,
    ) -> ResponseT:
        """Call a Session protocol route; the remote transport owns its retries and fallback.

        Private to the SDK while the transport falls back to ``/commands`` on a control plane
        without the route. Refusals stay ``httpx.HTTPStatusError``.

        The must-understand header goes empty. A control plane that reads it drops a field it does not
        know instead of refusing the call, and names it in ``X-Mistral-Ignored-Fields``, which the SDK logs.
        A control plane that predates the header ignores it. These bodies carry no ``MustUnderstand``
        field, so the header lists no path: a new field that restricts the Session on these routes needs
        a ``ControllerFeature`` member, because a nested object that refuses it is dropped too. The control
        plane itself refuses to drop anything in the message, its context messages, ``output_type``,
        instructions content and a callback result.
        """
        response = await self._request(
            HTTPMethod.POST,
            f"/sessions/{agent_session_id}/{route}",
            json=body.model_dump(mode="json", exclude_none=True, exclude=exclude),
            headers={MUST_UNDERSTAND_HEADER: ""},
        )
        if ignored := response.headers.get(IGNORED_FIELDS_HEADER):
            logger.warning(
                "The control plane ignored fields of a Session call it does not know",
                route=route,
                agent_session_id=str(agent_session_id),
                ignored_fields=ignored,
            )
        procedure_response: ResponseT = response_type.model_validate(response.json())
        return procedure_response

    async def interrupt_session(
        self,
        *,
        agent_session_id: UUID,
        expected_turn_id: str,
        source: str = AGENTS_SDK_COMMAND_SOURCE,
        reason: str = "interrupt requested",
        command_id: UUID | None = None,
    ) -> SubmitAgentMessageResponse:
        body = InterruptAgentSessionRequest(
            command_id=command_id if command_id is not None else uuid4(),
            source=source,
            expected_turn_id=expected_turn_id,
            reason=reason,
        )
        try:
            response = await self._request(
                HTTPMethod.POST,
                f"/sessions/{agent_session_id}/commands",
                json=body.model_dump(mode="json"),
            )
        except httpx.HTTPStatusError as error:
            _raise_if_command_rejected(error, expected_turn_id=expected_turn_id)
            raise
        return SubmitAgentMessageResponse.model_validate(response.json())

    async def submit_callback_result(
        self,
        *,
        agent_session_id: UUID,
        callback_id: UUID,
        result: CallbackResultPayload,
    ) -> SubmitCallbackResultResponse:
        body = SubmitCallbackResultRequest(result=result)
        response = await self._request(
            HTTPMethod.POST,
            f"/sessions/{agent_session_id}/callbacks/{callback_id}",
            json=body.model_dump(mode="json"),
        )
        return SubmitCallbackResultResponse.model_validate(response.json())

    async def read_session_events_history(
        self,
        *,
        agent_session_id: UUID,
        limit: int,
        cursor: str | None = None,
    ) -> SessionEventsHistoryResponse:
        """Read finite projected event history at ``/events/history``."""
        params: dict[str, str] = {"limit": str(limit)}
        if cursor is not None:
            params["cursor"] = cursor

        response = await self._request(
            HTTPMethod.GET,
            f"/sessions/{agent_session_id}/events/history",
            params=params,
        )
        return SessionEventsHistoryResponse.model_validate(response.json())

    async def stream_session_events(
        self,
        *,
        agent_session_id: UUID,
        cursor: str | None = None,
        on_open: Callable[[], None] | None = None,
        on_activity: Callable[[], None] | None = None,
    ) -> AsyncIterator[ObservedControllerEventResponse]:
        """Tail the controller-compatible session stream at ``/events``.

        ``on_open`` is called when the server accepts the stream, before the first event.
        ``on_activity`` is called for each line the server sends, heartbeat comments included. An
        open stream can stay quiet for minutes, but the server sends a heartbeat every 15 seconds,
        so activity shows that a reconnected stream works.
        """
        params: dict[str, str] = {}
        if cursor is not None:
            params["cursor"] = cursor

        stream_ctx = await self.stream(
            HTTPMethod.GET,
            f"/sessions/{agent_session_id}/events",
            params=params,
        )
        async with stream_ctx as response:
            await SessionsAPIError.raise_for_status(response)
            if on_open is not None:
                on_open()
            async for line in response.aiter_lines():
                if on_activity is not None:
                    on_activity()
                event = _parse_sse_data_line(line, ObservedControllerEventResponse)
                if event is not None:
                    yield event

    async def read_session_callbacks(self, *, agent_session_id: UUID) -> "CallbacksTreeResponse":
        """Read the open callbacks of a Session and its descendants at ``/callbacks``."""

        # Loaded on first use, so importing sessions_client does not load the Harness.
        from mistralai.vibe_agents.sessions_client import api_models_v1  # noqa: PLC0415

        response = await self._request(HTTPMethod.GET, f"/sessions/{agent_session_id}/callbacks")
        callbacks: CallbacksTreeResponse = api_models_v1._SessionCallbacksResponse.model_validate(response.json())
        return callbacks

    async def stream_session_callbacks(
        self,
        *,
        agent_session_id: UUID,
        on_open: Callable[[], None] | None = None,
        on_activity: Callable[[], None] | None = None,
    ) -> AsyncIterator["CallbacksTreeResponse"]:
        """Follow ``/callbacks/stream``: the full list of open callbacks, again on each change.

        ``on_open`` and ``on_activity`` work as on ``stream_session_events``.
        """

        from mistralai.vibe_agents.sessions_client import api_models_v1  # noqa: PLC0415

        stream_ctx = await self.stream(HTTPMethod.GET, f"/sessions/{agent_session_id}/callbacks/stream")
        async with stream_ctx as response:
            await SessionsAPIError.raise_for_status(response)
            if on_open is not None:
                on_open()
            async for line in response.aiter_lines():
                if on_activity is not None:
                    on_activity()
                frame = _parse_sse_data_line(line, api_models_v1._SessionCallbacksResponse)
                if frame is not None:
                    yield frame

    async def stream_until(
        self,
        *,
        agent_session_id: UUID,
        until: Callable[[RenderedSessionV1], bool],
        timeout_seconds: float = 120.0,
        reconnect_delay_seconds: float = 1.0,
        renderer: RenderedSessionV1 | None = None,
    ) -> RenderedSessionV1:
        """Fold ``/events`` into a rendered session until ``until`` holds.

        Observation only: the stream stays open between events, so this reads
        frames as they arrive and returns as soon as ``until`` is satisfied. To
        drive a session and answer its callbacks, use ``stream_until_waiting``.
        On a transient stream error within the deadline it reconnects, resuming
        the same rendered session from the last cursor.

        Pass ``renderer`` to keep folding into a session rendered earlier;
        a fresh ``RenderedSessionV1`` otherwise.
        """
        deadline = time.monotonic() + timeout_seconds
        rendered = renderer if renderer is not None else RenderedSessionV1()
        cursor: str | None = None
        while time.monotonic() < deadline:
            try:
                async for observed in self.stream_session_events(agent_session_id=agent_session_id, cursor=cursor):
                    cursor = observed.sequence
                    rendered.apply_public_session_event(observed.event)
                    if until(rendered):
                        return rendered
                    if time.monotonic() >= deadline:
                        break
            except httpx.TransportError:
                pass
            except httpx.HTTPStatusError as error:
                # SessionsAPIError.raise_for_status fires inside stream_session_events; reconnect
                # on a transient open, surface anything else (e.g. 401/403).
                if not _is_transient_stream_status(error.response.status_code):
                    raise
            await asyncio.sleep(reconnect_delay_seconds)
        raise TimeoutError(f"session {agent_session_id} did not reach the awaited state within {timeout_seconds:g}s")

    async def stream_until_waiting(
        self,
        *,
        agent_session_id: UUID,
        on_callback: Callable[[Callback], Awaitable[CallbackResultPayload | None]] | None = None,
        timeout_seconds: float = 120.0,
        reconnect_delay_seconds: float = 1.0,
        renderer: RenderedSessionV1 | None = None,
    ) -> RenderedSessionV1:
        """Drive the session until it is waiting for user input.

        Returns once the session is blocked on the user, which is signaled two
        ways:

        - the agent handed control back: a waiting session status or a terminated
          turn, surfaced as ``waiting_for_input`` on the renderer. This is the
          ordinary between-turn wait; the next turn is delivered as a message via
          ``submit_message``.
        - an unanswered ``user_input``, ``approval`` or ``client_tool`` callback,
          which does not flip the status, so the callback itself is the only
          signal. ``on_callback`` (when given) is offered each actionable callback
          and may answer it via the callback API; the wait returns once a waiting
          callback is left unanswered (``on_callback`` is absent or returned
          ``None``).

        Pass ``renderer`` to keep folding into a session rendered earlier;
        a fresh ``RenderedSessionV1`` otherwise.
        """
        deadline = time.monotonic() + timeout_seconds
        rendered = renderer if renderer is not None else RenderedSessionV1()
        cursor: str | None = None
        answered: set[UUID] = set()
        while time.monotonic() < deadline:
            try:
                async for observed in self.stream_session_events(agent_session_id=agent_session_id, cursor=cursor):
                    cursor = observed.sequence
                    rendered.apply_public_session_event(observed.event)
                    await self._answer_callback(
                        agent_session_id=agent_session_id,
                        event=observed.event,
                        renderer=rendered,
                        on_callback=on_callback,
                        answered=answered,
                    )
                    if rendered.waiting_for_input:
                        return rendered
                    if time.monotonic() >= deadline:
                        break
            except httpx.TransportError:
                pass
            except httpx.HTTPStatusError as error:
                # SessionsAPIError.raise_for_status fires inside stream_session_events; reconnect
                # on a transient open, surface anything else (e.g. 401/403).
                if not _is_transient_stream_status(error.response.status_code):
                    raise
            await asyncio.sleep(reconnect_delay_seconds)
        raise TimeoutError(f"session {agent_session_id} was not waiting for input within {timeout_seconds:g}s")

    async def _answer_callback(
        self,
        *,
        agent_session_id: UUID,
        event: dict[str, Any],
        renderer: RenderedSessionV1,
        on_callback: Callable[[Callback], Awaitable[CallbackResultPayload | None]] | None,
        answered: set[UUID],
    ) -> None:
        """Offer the event's callback (if any) to ``on_callback`` and submit a result."""
        callback = renderer.callback_from_event(event)
        if callback is None or on_callback is None or callback.id in answered:
            return
        result = await on_callback(callback)
        if result is not None:
            await self.submit_callback_result(
                agent_session_id=agent_session_id,
                callback_id=callback.id,
                result=result,
            )
            answered.add(callback.id)
            # The renderer is re-read for ``waiting_for_input`` right after this
            # returns, so an answered callback has to stop counting as blocking.
            renderer.resolve_callback(callback.id)

    async def request_upload(
        self,
        *,
        name: str,
        mime_type: str,
        size_bytes: int,
        idempotency_key: IdempotencyKey,
    ) -> RequestUploadResponse:
        """Reserve a file upload; send its bytes through ``upload_content``.

        The upload belongs to the caller, not to a Session: a message that sends its resource link
        attaches it to that Session. An upload no message sends expires 24 hours after this call.

        The ``idempotency_key`` names the reservation: a request that repeats it returns the
        first upload id and draft expiry, whatever its name, type and size, so use a fresh key
        for each file. Refusals stay
        ``SessionsAPIError``: 403 ``file_upload_disabled`` when uploads are off for the caller,
        or ``upload_caller_unsupported`` for workspace-only keys and service accounts,
        413 ``upload_too_large``, 422 ``unsupported_media_type`` and 503
        ``upload_storage_unavailable``.
        """
        body = RequestUploadRequest(
            name=name, mime_type=mime_type, size_bytes=size_bytes, idempotency_key=idempotency_key
        )
        response = await self._request(
            HTTPMethod.POST,
            "/uploads",
            json=body.model_dump(mode="json"),
            retries=_UPLOAD_ROUTE_RETRIES,
        )
        return RequestUploadResponse.model_validate(response.json())

    async def upload_content(
        self,
        *,
        upload_id: UUID,
        content: AsyncIterator[bytes],
        mime_type: str,
        size_bytes: int,
    ) -> UploadContentResponse:
        """Stream reserved bytes to the Agents API and return the confirmed resource link.

        Sends one PUT with this client's normal authentication and connection pool. The
        caller owns body replay and retries; an already confirmed upload returns its current
        result without overwriting its stored content. Redirects are never followed.
        """
        response = await self._request(
            HTTPMethod.PUT,
            f"/uploads/{upload_id}/content",
            content=content,
            headers={"Content-Type": mime_type, "Content-Length": str(size_bytes)},
            timeout=_UPLOAD_CONTENT_TIMEOUT,
            follow_redirects=False,
            retries=0,
        )
        return UploadContentResponse.model_validate(response.json())

    async def read_upload(self, *, session_id: UUID, upload_id: UUID) -> ReadUploadResponse:
        """Read metadata for an upload attached to this user's Session tree.

        Unattached uploads answer 404. Unconfirmed, pending, blocked or failed scans answer
        409. Reads remain available when new uploads or public writes are disabled.
        """

        response = await self._request(HTTPMethod.GET, f"/sessions/{session_id}/uploads/{upload_id}")
        return ReadUploadResponse.model_validate(response.json())

    async def read_owned_upload(self, *, upload_id: UUID) -> OwnedUploadResponse:
        """Read the caller's own upload, before or after a message attached it to a Session.

        Use it to check your own upload before you send its link to another Session: ``read_upload``
        answers 404 until a message attaches it. ``status`` says whether a message may link it.
        Call it with the user credential that made the upload. Refusals stay ``SessionsAPIError``:
        403 ``upload_caller_unsupported`` for workspace-only keys and service accounts, and 404
        ``upload_not_found`` for an unknown upload, another caller's upload or an expired draft.
        """

        response = await self._request(HTTPMethod.GET, f"/uploads/{upload_id}")
        return OwnedUploadResponse.model_validate(response.json())

    @contextlib.asynccontextmanager
    async def download_upload(self, *, session_id: UUID, upload_id: UUID) -> AsyncIterator[AsyncIterator[bytes]]:
        """Stream a Session upload through the authenticated Agents API.

        Use ``async with`` and consume the yielded iterator. Closing the context closes the
        response, including when iteration ends early. The caller owns retries after bytes arrive.
        """

        async with await self.stream(
            HTTPMethod.GET,
            f"/sessions/{session_id}/uploads/{upload_id}/content",
            timeout=_UPLOAD_CONTENT_TIMEOUT,
            follow_redirects=False,
        ) as response:
            await SessionsAPIError.raise_for_status(response)
            yield response.aiter_bytes()

    async def cancel_session(
        self,
        *,
        agent_session_id: UUID,
        source: str = AGENTS_SDK_COMMAND_SOURCE,
        reason: str = "cancel requested",
        command_id: UUID | None = None,
    ) -> SubmitAgentMessageResponse:
        """Terminally cancel a Session and return its durable command receipt."""

        body = CancelAgentSessionRequest(
            command_id=command_id if command_id is not None else uuid4(),
            source=source,
            reason=reason,
        )
        response = await self._request(
            HTTPMethod.POST,
            f"/sessions/{agent_session_id}/commands",
            json=body.model_dump(mode="json"),
        )
        return SubmitAgentMessageResponse.model_validate(response.json())

    async def _request(
        self,
        method: HTTPMethod,
        path: str,
        **kwargs: Any,
    ) -> httpx.Response:
        response = await self.make_request(
            method,
            path,
            retries_codes=_RETRYABLE_STATUS_CODES,
            **kwargs,
        )
        await SessionsAPIError.raise_for_status(response)
        return response


__all__ = [
    "SessionCommandRejectedError",
    "SessionsAPIError",
    "SessionsClient",
]
