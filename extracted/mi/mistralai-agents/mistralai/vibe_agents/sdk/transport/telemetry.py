import asyncio
import contextlib
import uuid
from dataclasses import dataclass
from typing import Literal, NotRequired, Self, TypedDict, assert_never
from urllib.parse import urljoin

import httpx

from mistralai.vibe_agents import __version__
from mistralai.vibe_agents._internal.replay_safe_logging import get_contextvars, get_logger
from mistralai.vibe_agents.user_agent import USER_AGENT
from mistralai.workflows.core.auth import get_token_provider

from ..app.config import get_app_settings
from .datalake import atrack, is_otel_enabled

_CONTEXT_PROPERTY_KEYS = (
    "application_id",
    "parent_session_id",
    "repo_id",
    "project_id",
    "organization_id",
    "conversation_id",
)
_ENVELOPE_CONTEXT_KEYS = ("correlation_id", "customer_id", "workspace_id", "user_id")
_DATALAKE_EVENTS_PATH = "/v1/datalake/events"
_DELIVERY_TIMEOUT_SECONDS = 5.0
# The CLI exits right after a failed registration, so the event is awaited, but never for long.
_REGISTRATION_FAILURE_DELIVERY_TIMEOUT_SECONDS = 2.0
# Usage events are queued behind the model call that produced them. Past this many waiting, the
# datalake is not keeping up, and a further event is dropped rather than held in memory.
_MAX_QUEUED_USAGE_EVENTS = 256
# Enough to keep up with a busy worker's model calls over one shared connection pool.
_USAGE_DELIVERY_CONSUMERS = 4
_USAGE_DRAIN_TIMEOUT_SECONDS = 5.0
_COMPACTION_DONE_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "mistral.ai/agents/compaction-done/v1")
_DELIVERY_REFUSED_EVENT = "telemetry.delivery_refused"

_logger = get_logger("vibe_sdk.telemetry")
# A refused delivery refuses every later event the same way, so each status is logged once per process.
_logged_refused_statuses: set[int] = set()

type _TelemetryEventName = Literal[
    "agents.session_started",
    "agents.agent_registration.done",
    "agents.completion.done",
    "agents.turn.done",
    "agents.compaction.done",
    "agents.inbound_event.done",
]
type CompletionStatus = Literal["success", "error", "cancelled"]
type WorkerHosting = Literal["self_hosted", "managed"]
type InboundEventErrorType = Literal["event_refused", "prompt_refused", "state_too_large", "timeout", "handler_error"]
type InboundEventResult = Literal["handled", "dropped"] | InboundEventErrorType
type RegistrationErrorType = Literal[
    "conflict",
    "invalid_request",
    "server_error",
    "http_error",
    "network_error",
    "unknown_error",
]


class _DatalakeEventPayload(TypedDict):
    event: _TelemetryEventName
    properties: dict[str, str | int]
    correlation_id: NotRequired[str]


@dataclass(frozen=True, slots=True)
class _TelemetryEvent:
    name: _TelemetryEventName
    properties: dict[str, str | int]
    correlation_id: str | None = None
    customer_id: str | None = None
    workspace_id: str | None = None
    user_id: str | None = None

    @classmethod
    def session_started(cls, session_id: str, agent_name: str) -> Self:
        raw_context = get_contextvars()
        context = {
            key: value
            for key in (*_CONTEXT_PROPERTY_KEYS, *_ENVELOPE_CONTEXT_KEYS)
            if isinstance(value := raw_context.get(key), str)
        }
        return cls(
            name="agents.session_started",
            properties={
                **{key: context[key] for key in _CONTEXT_PROPERTY_KEYS if key in context},
                "session_id": session_id,
                "agent_name": agent_name,
                "session_mode": "local",
                "sdk_version": __version__,
            },
            correlation_id=context.get("correlation_id"),
            customer_id=context.get("customer_id"),
            workspace_id=context.get("workspace_id"),
            user_id=context.get("user_id"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class CompletionDone:
    """One model attempt of a deployed Session and the tokens it consumed.

    The source of truth for per-Session token usage, but not for billing: the tokens are what the
    Harness measured, and a lost or dropped event is never retried. Billing reads the gateway's
    ``quota.request_done``.
    """

    session_id: str
    parent_session_id: str | None
    agent_id: str | None
    turn_id: str | None
    action_id: str
    model: str
    provider: str
    purpose: str
    call_type: str
    status: CompletionStatus
    error_type: str | None
    duration_ms: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    reasoning_tokens: int
    # None when the provider did not report a total; readers sum the parts instead of trusting a guess.
    total_tokens: int | None
    correlation_id: str | None
    customer_id: str | None
    workspace_id: str | None
    user_id: str | None

    def to_event(self) -> _TelemetryEvent:
        optional: dict[str, str | int | None] = {
            "parent_session_id": self.parent_session_id,
            "agent_id": self.agent_id,
            "turn_id": self.turn_id,
            "error_type": self.error_type,
            "total_tokens": self.total_tokens,
        }
        properties: dict[str, str | int] = {
            "session_id": self.session_id,
            "action_id": self.action_id,
            "model": self.model,
            "provider": self.provider,
            "purpose": self.purpose,
            "call_type": self.call_type,
            "status": self.status,
            "duration_ms": self.duration_ms,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "cache_write_tokens": self.cache_write_tokens,
            "reasoning_tokens": self.reasoning_tokens,
            "sdk_version": __version__,
            **{key: value for key, value in optional.items() if value is not None},
        }
        return _TelemetryEvent(
            name="agents.completion.done",
            properties=properties,
            correlation_id=self.correlation_id,
            customer_id=self.customer_id,
            workspace_id=self.workspace_id,
            user_id=self.user_id,
        )


def _get_mistral_bearer_token() -> str | None:
    try:
        provider = get_token_provider()
        if provider is None:
            return None
        return provider.get_token().strip() or None
    except Exception:
        return None


async def _track(event: _TelemetryEvent) -> None:
    await atrack(
        event.name,
        correlation_id=event.correlation_id,
        customer_uuid=event.customer_id,
        workspace_uuid=event.workspace_id,
        user_uuid=event.user_id,
        properties=event.properties,
    )


async def _post(
    *,
    server_url: str,
    bearer_token: str,
    event: _TelemetryEvent,
    client: httpx.AsyncClient | None = None,
) -> None:
    http_properties = event.properties.copy()
    if event.customer_id is not None:
        http_properties["customer_id"] = event.customer_id
    payload = _DatalakeEventPayload(event=event.name, properties=http_properties)
    if event.correlation_id is not None:
        payload["correlation_id"] = event.correlation_id
    url = urljoin(server_url.rstrip("/"), _DATALAKE_EVENTS_PATH)
    headers = {"Authorization": f"Bearer {bearer_token}", "User-Agent": USER_AGENT}
    if client is not None:
        response = await client.post(url, json=payload, headers=headers)
    else:
        async with httpx.AsyncClient(timeout=_DELIVERY_TIMEOUT_SECONDS) as owned_client:
            response = await owned_client.post(url, json=payload, headers=headers)
    _log_refused_delivery(url, response)


def _log_refused_delivery(url: str, response: httpx.Response) -> None:
    """Log a status the datalake answered outside 2xx, the first time this process sees it.

    The URL carries no credential (the token rides in a header) and the body is never logged.
    """
    status_code = response.status_code
    if response.is_success or status_code in _logged_refused_statuses:
        return
    _logged_refused_statuses.add(status_code)
    _logger.warning(_DELIVERY_REFUSED_EVENT, status_code=status_code, endpoint=url)


async def _deliver(event: _TelemetryEvent, *, client: httpx.AsyncClient | None = None) -> None:
    settings = get_app_settings()
    if not settings.telemetry_enabled:
        return

    if is_otel_enabled():
        await _track(event)
        return

    bearer_token = _get_mistral_bearer_token()
    if bearer_token is None:
        await _track(event)
        return

    # Never retry or switch sinks after a POST attempt: the event may already be ingested.
    await _post(
        server_url=settings.telemetry_server_url,
        bearer_token=bearer_token,
        event=event,
        client=client,
    )


async def _deliver_best_effort(event: _TelemetryEvent, *, client: httpx.AsyncClient | None = None) -> None:
    try:
        await _deliver(event, client=client)
    except Exception:
        return


@dataclass(frozen=True, slots=True, kw_only=True)
class TelemetrySessionScope:
    """The deployed Session an event from its Workflow code is about, its agent, and the caller it runs for."""

    session_id: str
    parent_session_id: str | None
    root_session_id: str | None
    agent_id: str | None
    agent_name: str
    application_id: str | None
    customer_id: str | None
    workspace_id: str | None
    user_id: str | None

    def event(
        self, name: _TelemetryEventName, properties: dict[str, str | int | None], *, correlation_id: str | None
    ) -> _TelemetryEvent:
        """The event with this Session's properties and envelope ids; a property that is None is left out."""
        scoped: dict[str, str | int | None] = {
            "session_id": self.session_id,
            "parent_session_id": self.parent_session_id,
            "root_session_id": self.root_session_id,
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "application_id": self.application_id,
            **properties,
            "sdk_version": __version__,
        }
        return _TelemetryEvent(
            name=name,
            properties={key: value for key, value in scoped.items() if value is not None},
            correlation_id=correlation_id,
            customer_id=self.customer_id,
            workspace_id=self.workspace_id,
            user_id=self.user_id,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TurnDone:
    """One Turn of a deployed Session and how long it was active, from admission to its committed end.

    One event per Turn, also when it spans a continue-as-new; readers deduplicate on
    ``(session_id, turn_id)``, since a retried Workflow task can report the same Turn again.
    ``session_bootstrap_ms`` is set only on the Turn a Session was started with. ``code`` is the
    code a failed Turn ended with, when it has one.
    """

    scope: TelemetrySessionScope
    turn_id: str
    status: CompletionStatus
    cause: str
    code: str | None
    duration_ms: int
    turn_started_timestamp_ms: int
    session_bootstrap_ms: int | None
    correlation_id: str | None

    def to_event(self) -> _TelemetryEvent:
        return self.scope.event(
            "agents.turn.done",
            {
                "turn_id": self.turn_id,
                "status": self.status,
                "cause": self.cause,
                "duration_ms": self.duration_ms,
                "turn_started_timestamp_ms": self.turn_started_timestamp_ms,
                "session_bootstrap_ms": self.session_bootstrap_ms,
                "code": self.code,
            },
            correlation_id=self.correlation_id,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class CompactionDone:
    """One automatic compaction of a deployed Session's context, compacted or failed, from Workflow code.

    One event per compaction. ``correlation_id`` is derived from ``(session_id, compaction_id)`` on a namespace of
    its own, so a retried Workflow task that reports the same compaction again sends the same key. ``code`` is
    the failure code of a failed compaction, and ``reason`` the Vibe CLI's reason for a rejected summary.
    """

    scope: TelemetrySessionScope
    turn_id: str
    compaction_id: str
    status: Literal["success", "error"]
    code: str | None
    reason: Literal["tool_call", "empty_summary"] | None
    compaction_threshold: int

    def to_event(self) -> _TelemetryEvent:
        return self.scope.event(
            "agents.compaction.done",
            {
                "turn_id": self.turn_id,
                "compaction_id": self.compaction_id,
                "status": self.status,
                "compaction_threshold": self.compaction_threshold,
                "code": self.code,
                "reason": self.reason,
            },
            correlation_id=str(uuid.uuid5(_COMPACTION_DONE_NAMESPACE, f"{self.scope.session_id}/{self.compaction_id}")),
        )


def _inbound_event_outcome(
    result: InboundEventResult,
) -> tuple[Literal["handled", "dropped", "refused", "failed"], InboundEventErrorType | None]:
    """The event's ``outcome`` and, for an error, its ``error_type``."""
    match result:
        case "handled" | "dropped":
            return result, None
        case "event_refused" | "prompt_refused" | "state_too_large":
            return "refused", result
        case "timeout" | "handler_error":
            return "failed", result
        case _:
            assert_never(result)


@dataclass(frozen=True, slots=True, kw_only=True)
class InboundEventDone:
    """What became of one event of the agent's inbounds that a Session handled.

    ``handled``: the handler's prompt started or steered ``turn_id``, unknown while the next run holds it.
    ``dropped``: the handler sent no prompt, or the event was the first one in a session whose opening event was
    dropped and its inbound's rule creates no session (``per(..., create=False)``). ``refused``: no attempt can take
    the event (``event_refused``, ``prompt_refused``, ``state_too_large``). ``failed``: the handler timed out or raised
    on every attempt (``timeout``, ``handler_error``). Never the event's body, kind, dedup key, the prompt or the
    handler's error message: ``inbound_event_id`` is the digest the Session dedups the event by. Readers deduplicate
    on ``(session_id, inbound_event_id)``, since a retried Workflow task can report the same event again.
    """

    session_id: str
    agent_id: str | None
    agent_name: str
    application_id: str | None
    inbound_id: str
    inbound_event_id: str
    is_session_opener: bool
    result: InboundEventResult
    turn_id: str | None
    correlation_id: str | None
    customer_id: str | None
    workspace_id: str | None
    user_id: str | None

    def to_event(self) -> _TelemetryEvent:
        outcome, error_type = _inbound_event_outcome(self.result)
        optional: dict[str, str | None] = {
            "agent_id": self.agent_id,
            "application_id": self.application_id,
            "error_type": error_type,
            "turn_id": self.turn_id,
        }
        properties: dict[str, str | int] = {
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            "inbound_id": self.inbound_id,
            "inbound_event_id": self.inbound_event_id,
            "is_session_opener": self.is_session_opener,
            "outcome": outcome,
            "status": "success" if error_type is None else "error",
            "sdk_version": __version__,
            **{key: value for key, value in optional.items() if value is not None},
        }
        return _TelemetryEvent(
            name="agents.inbound_event.done",
            properties=properties,
            correlation_id=self.correlation_id,
            customer_id=self.customer_id,
            workspace_id=self.workspace_id,
            user_id=self.user_id,
        )


class _UsageDelivery:
    """The worker's queue of usage events and the consumers that send them over one HTTP client.

    Delivery is not activity work: it has no result, needs no retry, and losing it loses one analytics
    row. So the worker starts it before it serves and drains it when it stops, and a model call only
    enqueues: activity code never starts a task. The queue is bounded and usable only from its loop.
    """

    def __init__(self) -> None:
        # Workers serving in this loop; the delivery closes when the last of them stops.
        self.owners = 0
        self._queue: asyncio.Queue[_TelemetryEvent] = asyncio.Queue(maxsize=_MAX_QUEUED_USAGE_EVENTS)
        self._client = httpx.AsyncClient(timeout=_DELIVERY_TIMEOUT_SECONDS)
        self._consumers = [
            asyncio.create_task(self._consume(), name=f"agents-sdk-telemetry:usage-{index}")
            for index in range(_USAGE_DELIVERY_CONSUMERS)
        ]

    def submit(self, event: _TelemetryEvent) -> None:
        with contextlib.suppress(asyncio.QueueFull):
            self._queue.put_nowait(event)

    async def close(self) -> None:
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._queue.join(), timeout=_USAGE_DRAIN_TIMEOUT_SECONDS)
        for consumer in self._consumers:
            consumer.cancel()
        await asyncio.gather(*self._consumers, return_exceptions=True)
        await self._client.aclose()

    async def _consume(self) -> None:
        while True:
            event = await self._queue.get()
            try:
                await _deliver_best_effort(event, client=self._client)
            finally:
                self._queue.task_done()


_usage_deliveries: dict[asyncio.AbstractEventLoop, _UsageDelivery] = {}


def telemetry_enabled() -> bool:
    """Whether this process may send SDK telemetry at all (``AGENTS_SDK_TELEMETRY_ENABLED``)."""
    return get_app_settings().telemetry_enabled


def start_background_deliveries() -> None:
    """Start, or join, the usage delivery of the running loop before a worker serves.

    Every call must be matched by one ``drain_background_deliveries`` when that worker stops.
    """
    loop = asyncio.get_running_loop()
    delivery = _usage_deliveries.get(loop)
    if delivery is None:
        delivery = _usage_deliveries[loop] = _UsageDelivery()
    delivery.owners += 1


def completion_done(completion: CompletionDone) -> None:
    """Queue a deployed Session's model attempt for the datalake without delaying the activity that made it.

    Dropped when this worker started no delivery in the running loop: there is nothing to send it.
    """
    delivery = _usage_deliveries.get(asyncio.get_running_loop())
    if delivery is None:
        return
    delivery.submit(completion.to_event())


def turn_done(turn: TurnDone) -> None:
    """Queue a deployed Session's ended Turn for the datalake, from Workflow code.

    Dropped when this worker started no delivery.
    """
    _submit_from_workflow(turn.to_event())


def compaction_done(compaction: CompactionDone) -> None:
    """Queue a deployed Session's automatic compaction for the datalake, from Workflow code, like ``turn_done``."""
    _submit_from_workflow(compaction.to_event())


def inbound_event_done(inbound_event: InboundEventDone) -> None:
    """Queue what became of an inbound event for the datalake, from Workflow code, as ``turn_done`` does."""
    _submit_from_workflow(inbound_event.to_event())


def _submit_from_workflow(event: _TelemetryEvent) -> None:
    # Workflow code runs outside the loop that started the delivery, so the event is handed to that loop.
    for loop, delivery in tuple(_usage_deliveries.items()):
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(delivery.submit, event)
        return


async def drain_background_deliveries() -> None:
    """Leave the usage delivery as a worker stops; the last worker out drains and closes it.

    Draining sends the queued events for a few seconds, then drops the rest.
    """
    loop = asyncio.get_running_loop()
    delivery = _usage_deliveries.get(loop)
    if delivery is None:
        return
    delivery.owners -= 1
    if delivery.owners > 0:
        return
    del _usage_deliveries[loop]
    await delivery.close()


def _registration_error_type(error: Exception) -> RegistrationErrorType | None:
    if isinstance(error, httpx.HTTPStatusError):
        status_code = error.response.status_code
        if status_code == httpx.codes.UNAUTHORIZED:
            # The event would be sent with the key the control plane just rejected.
            return None
        if status_code == httpx.codes.CONFLICT:
            return "conflict"
        # Deploy passes the Workflows API's own rejection through, usually a 400 (an invalid revision, for example).
        if status_code in (httpx.codes.BAD_REQUEST, httpx.codes.UNPROCESSABLE_ENTITY):
            return "invalid_request"
        if status_code >= httpx.codes.INTERNAL_SERVER_ERROR:
            return "server_error"
        return "http_error"
    if isinstance(error, httpx.TransportError):
        return "network_error"
    # The rest has no reliable meaning from its type alone: a pydantic error can come from our own request or
    # from the server's response, so these are reported without guessing.
    return "unknown_error"


async def agent_registration_failed(
    error: Exception,
    *,
    agent_name: str,
    workflow_name: str,
    worker_hosting: WorkerHosting,
) -> None:
    """Report that `agents serve` or `agents deploy` could not register the agent with the control plane.

    Only the outcome category and the HTTP status are sent, never the control plane's message. Delivery is
    awaited for at most two seconds and never raises, so it cannot change how the command fails.
    """
    error_type = _registration_error_type(error)
    if error_type is None:
        return
    # Only failures are reported today, so `status` is always `error`; a success outcome can join the same event.
    properties: dict[str, str | int] = {
        "status": "error",
        "error_type": error_type,
        "worker_hosting": worker_hosting,
        "agent_name": agent_name,
        "workflow_name": workflow_name,
        "sdk_version": __version__,
    }
    if isinstance(error, httpx.HTTPStatusError):
        properties["http_status_code"] = error.response.status_code
    event = _TelemetryEvent(name="agents.agent_registration.done", properties=properties)
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(_deliver_best_effort(event), timeout=_REGISTRATION_FAILURE_DELIVERY_TIMEOUT_SECONDS)


class LocalSessionTelemetry:
    """Deliver telemetry without delaying a local Session and drain it when the Session closes."""

    def __init__(self) -> None:
        self._delivery: asyncio.Task[None] | None = None

    def session_started(self, session_id: str, *, agent_name: str) -> None:
        self._delivery = asyncio.create_task(
            _deliver_session_started_best_effort(session_id, agent_name),
            name=f"agents-sdk-telemetry:{session_id}",
        )

    async def close(self) -> None:
        if self._delivery is not None:
            await asyncio.gather(self._delivery, return_exceptions=True)


async def _deliver_session_started_best_effort(session_id: str, agent_name: str) -> None:
    try:
        event = _TelemetryEvent.session_started(session_id, agent_name)
    except Exception:
        return
    await _deliver_best_effort(event)


__all__ = [
    "CompletionDone",
    "CompletionStatus",
    "InboundEventDone",
    "InboundEventResult",
    "LocalSessionTelemetry",
    "agent_registration_failed",
    "completion_done",
    "drain_background_deliveries",
    "inbound_event_done",
    "start_background_deliveries",
    "telemetry_enabled",
]
