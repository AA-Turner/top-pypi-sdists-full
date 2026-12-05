"""Per-Session model token usage for the datalake.

Two paths attribute a model call's tokens to its Agents SDK Session:

- The completion request's ``metadata`` carries the Session ids, so a call that reaches the Mistral
  completion API lands them on the gateway's own usage event (``quota.request_done``).
- ``ModelUsageSink`` runs in the completion activity and emits ``agents.completion.done``
  with the usage the Harness measured, for every provider, including those the gateway never sees.

``agents.completion.done`` is the source of truth for per-Session token usage. Do not rely on it for
billing: delivery is best effort, so events can be dropped. ``metadata.session_id`` on the gateway's
event is a join key to billing, not a second count to add to it.

Both read the attribution the Session binding builds with ``completion_attribution``, which local Sessions
share (``transport.completion_attribution``): it travels to the activity in the Harness
``ObservationContext``, which is why every value is a short string.
"""

import contextlib
from collections.abc import AsyncIterator

from mistralai.vibe.harness.runtime.hosts.workflows import (
    add_workflow_activity_sink,
    workflow_is_replaying,
)
from mistralai.vibe.harness.runtime.observability import (
    ContextCompactionFinished,
    HarnessApiCause,
    HarnessApiOutcome,
    ModelAttemptFinished,
    ObservabilityEvent,
    TurnFinished,
)
from mistralai.vibe_agents.sdk.app.worker.session_bootstrap import SessionBootstrap
from mistralai.vibe_agents.sdk.transport import telemetry
from mistralai.vibe_agents.sdk.transport.completion_attribution import CompletionAttribution, completion_attribution
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, inbound_event_key

__all__ = [
    "CompletionAttribution",
    "InboundEventReporter",
    "ModelUsageSink",
    "SessionTelemetrySink",
    "completion_attribution",
    "worker_usage_telemetry",
]


class ModelUsageSink:
    """Emit one ``agents.completion.done`` per model attempt a Session's completion activity makes.

    Added process-wide, so it holds no per-Session state: the Session is read from each event's
    context. Delivery runs in the background, so no datalake request sits on the Turn. An activity
    retry is a second call to the model, so it is reported as a second attempt. A retry inside the
    activity is not: the attempt's one event sums the usage of each model call it made.
    """

    def emit(self, event: ObservabilityEvent) -> None:
        if isinstance(event, ModelAttemptFinished):
            _completion_done(event)


def _completion_done(observation: ModelAttemptFinished) -> None:
    attributes = observation.context.attributes
    session_id = attributes.get("session_id")
    if session_id is None:
        # Not a Session this binding attributed; there is nothing to aggregate it under.
        return
    usage = observation.usage
    telemetry.completion_done(
        telemetry.CompletionDone(
            session_id=session_id,
            parent_session_id=attributes.get("parent_session_id"),
            agent_id=attributes.get("agent_id"),
            turn_id=observation.turn_id,
            action_id=observation.action_id,
            model=observation.model,
            provider=observation.provider,
            purpose=observation.purpose,
            call_type=observation.call_type,
            status=_status(observation),
            error_type=observation.error_type,
            duration_ms=int(observation.duration_seconds * 1_000),
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            cache_write_tokens=usage.cache_write_tokens,
            reasoning_tokens=usage.reasoning_tokens,
            total_tokens=usage.total_tokens,
            correlation_id=attributes.get("correlation_id"),
            customer_id=attributes.get("customer_id"),
            workspace_id=attributes.get("workspace_id"),
            user_id=attributes.get("user_id"),
        )
    )


class SessionTelemetrySink:
    """Emit a Session's ``agents.turn.done`` per Turn and ``agents.compaction.done`` per automatic compaction.

    Both come from the Session's Workflow code. The Runtime reports each once, also across a continue-as-new,
    and the Workflows host drops its events while Workflow code replays.
    """

    def __init__(self, attribution: CompletionAttribution, *, agent_name: str, bootstrap: SessionBootstrap) -> None:
        attributes = attribution.observation_context.attributes
        self._scope = telemetry.TelemetrySessionScope(
            session_id=attributes["session_id"],
            parent_session_id=attributes.get("parent_session_id"),
            root_session_id=attributes.get("root_session_id"),
            agent_id=attributes.get("agent_id"),
            agent_name=agent_name,
            application_id=attributes.get("application_id"),
            customer_id=attributes.get("customer_id"),
            workspace_id=attributes.get("workspace_id"),
            user_id=attributes.get("user_id"),
        )
        self._correlation_id = attributes.get("correlation_id")
        self._bootstrap = bootstrap

    def emit(self, event: ObservabilityEvent) -> None:
        match event:
            case TurnFinished():
                self._turn_done(event)
            case ContextCompactionFinished():
                self._compaction_done(event)
            case _:
                pass

    def _turn_done(self, event: TurnFinished) -> None:
        telemetry.turn_done(
            telemetry.TurnDone(
                scope=self._scope,
                turn_id=event.turn_id,
                status=_turn_status(event.outcome),
                cause=_turn_cause(event.cause),
                code=event.code,
                duration_ms=int(event.duration_seconds * 1_000),
                turn_started_timestamp_ms=event.started_at_unix_ms,
                session_bootstrap_ms=self._bootstrap.duration_ms(event.turn_id),
                correlation_id=self._correlation_id,
            )
        )

    def _compaction_done(self, event: ContextCompactionFinished) -> None:
        telemetry.compaction_done(
            telemetry.CompactionDone(
                scope=self._scope,
                turn_id=event.turn_id,
                compaction_id=event.compaction_id,
                status="success" if event.outcome == "compacted" else "error",
                code=event.code,
                reason=event.reason,
                compaction_threshold=event.compaction_threshold,
            )
        )


class InboundEventReporter:
    """Emit one ``agents.inbound_event.done`` per event of the agent's inbounds a Session handles, from Workflow code.

    Nothing is reported while Workflow code replays: the first run reported the event.
    """

    def __init__(self, attribution: CompletionAttribution, *, agent_name: str) -> None:
        self._attributes = attribution.observation_context.attributes
        self._agent_name = agent_name

    def report(
        self,
        delivery: InboundEventDelivery,
        *,
        is_session_opener: bool,
        result: telemetry.InboundEventResult,
        turn_id: str | None = None,
    ) -> None:
        if workflow_is_replaying():
            return
        attributes = self._attributes
        telemetry.inbound_event_done(
            telemetry.InboundEventDone(
                session_id=attributes["session_id"],
                agent_id=attributes.get("agent_id"),
                agent_name=self._agent_name,
                application_id=attributes.get("application_id"),
                inbound_id=delivery.inbound_id,
                # The digest the Session dedups the event by: the dedup key itself is never sent.
                inbound_event_id=inbound_event_key(delivery.inbound_id, delivery.dedup_key),
                is_session_opener=is_session_opener,
                result=result,
                turn_id=turn_id,
                correlation_id=attributes.get("correlation_id"),
                customer_id=attributes.get("customer_id"),
                workspace_id=attributes.get("workspace_id"),
                user_id=attributes.get("user_id"),
            )
        )


@contextlib.asynccontextmanager
async def worker_usage_telemetry() -> AsyncIterator[None]:
    """Report this worker's model usage for as long as it serves; wrap every worker entrypoint in it.

    Adds the usage sink to the completion activities next to any sink already installed (the same
    sink is added once), starts the delivery before the worker serves, and drains it on exit.
    With telemetry turned off it does nothing.
    """
    if not telemetry.telemetry_enabled():
        yield
        return
    add_workflow_activity_sink(_SINK)
    telemetry.start_background_deliveries()
    try:
        yield
    finally:
        await telemetry.drain_background_deliveries()


def _status(observation: ModelAttemptFinished) -> telemetry.CompletionStatus:
    # A stream that finished but failed to close still consumed its tokens.
    match observation.outcome:
        case "completed" | "completed_close_failed":
            return "success"
        case "cancelled":
            return "cancelled"
        case "failed":
            return "error"


def _turn_status(outcome: HarnessApiOutcome) -> telemetry.CompletionStatus:
    match outcome:
        case "success":
            return "success"
        case "cancelled":
            return "cancelled"
        case "client_error" | "failure":
            return "error"


# `agents.turn.done` keeps the causes it was released with, so datalake queries read one vocabulary;
# the Harness API metric names the failing part, and the event's `code` tells the same apart.
_RELEASED_TURN_CAUSES: dict[HarnessApiCause, str] = {
    "model_unavailable": "provider",
    "model_rejected": "provider",
    "context_overflow": "internal",
    "hook_contract": "internal",
    "runtime_error": "internal",
}


def _turn_cause(cause: HarnessApiCause) -> str:
    return _RELEASED_TURN_CAUSES.get(cause, cause)


_SINK = ModelUsageSink()
