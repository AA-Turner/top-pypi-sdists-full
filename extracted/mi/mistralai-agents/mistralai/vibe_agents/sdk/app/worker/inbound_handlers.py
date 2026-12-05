"""Run the agent's inbound handlers on its worker: one local activity per event.

A workflow that takes the router's events, a session workflow (``session_binding``) or a listen mailbox
(``listen_mailbox``), takes each with the ``deliver_inbound_event`` Update, then runs the inbound's handler here, in a
local activity: the handler is the author's code and may do I/O, so it never
runs in Workflow code. A local activity costs no Temporal round trip, and history records its result, the
prompt or the drop, so a replay does not run the handler again. Its input, which holds the provider body,
is not recorded: history keeps the body once, in the Update's arguments.

The agent's inbounds are the author's objects, so they reach the activity through a registry this process
fills when it builds the workflow, as capabilities do. The Update's errors, which both workflows raise alike, are
here too, with the mailbox's validator checks; the bookkeeping of the events is ``inbound_ledger``'s.
"""

from datetime import timedelta
from typing import Any, Final, Literal

import pydantic
import temporalio.exceptions
from pydantic import BaseModel, Field, JsonValue
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe_agents.sdk.app.worker.inbound_ledger import InboundLedger, KnownEvent
from mistralai.vibe_agents.sdk.authoring.channels.declaration import Channels
from mistralai.vibe_agents.sdk.authoring.channels.handling import (
    InboundHandlerError,
    InboundOutcome,
    run_inbound_handler_on_event,
)
from mistralai.vibe_agents.sdk.authoring.channels.inbound import Inbound, inbound_event, rebuild
from mistralai.vibe_agents.sdk.authoring.channels.rules import PerSession
from mistralai.vibe_agents.sdk.sandbox.refusal import cause_chain
from mistralai.vibe_agents.session_workflow import commands as wire
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, inbound_event_key
from mistralai.vibe_agents.session_workflow.session_inbounds import StoredSessionInbound

INBOUND_HANDLER_ACTIVITY_NAME: Final = "agents_sdk_run_inbound_handler"
DECLARED_INBOUNDS_ACTIVITY_NAME: Final = "agents_sdk_declared_inbound_ids"
# A handler runs before the Turn, and the session does nothing else meanwhile (no Turn progress, no other Update):
# it should take seconds. Three attempts bound that to about a minute.
INBOUND_HANDLER_TIMEOUT: Final = timedelta(seconds=20)
INBOUND_HANDLER_ATTEMPTS: Final = 3
# The error type of a failure no retry fixes (a body that is not of the inbound's body type, or a handler that sends
# two prompts), and the one the ``deliver_inbound_event`` Update fails with when the handler failed on every attempt.
INBOUND_EVENT_REFUSED_ERROR_TYPE: Final = wire.INBOUND_EVENT_REFUSED_ERROR_TYPE
INBOUND_HANDLER_FAILED_ERROR_TYPE: Final = wire.INBOUND_HANDLER_FAILED_ERROR_TYPE

# Filled when a session or mailbox workflow is built, before the worker runs any of its activities.
_registry: dict[str, dict[str, Inbound[Any]]] = {}
# The name of the agent each session workflow serves, which a Session's own inbounds are built again as.
_agent_names: dict[str, str] = {}


def register_inbounds(workflow_name: str, channels: Channels | None, *, agent_name: str) -> frozenset[str]:
    """Keep the agent's inbounds, and its name, for the handlers of the session workflow ``workflow_name``; return
    the inbounds' ids."""
    inbounds = {inbound.inbound_id: inbound for inbound in channels.inbounds} if channels is not None else {}
    _registry[workflow_name] = inbounds
    _agent_names[workflow_name] = agent_name
    return frozenset(inbounds)


def _registered_inbound(workflow_name: str, inbound_id: str) -> Inbound[Any] | None:
    return _registry.get(workflow_name, {}).get(inbound_id)


def registered_agent_name(workflow_name: str) -> str:
    """The name of the agent the session workflow ``workflow_name`` serves.

    Raises:
        LookupError: when this worker registered no such workflow.
    """
    try:
        return _agent_names[workflow_name]
    except KeyError:
        raise LookupError(f"This worker serves no session workflow {workflow_name!r}") from None


def _session_inbound(stored: StoredSessionInbound, workflow_name: str) -> Inbound[Any]:
    # Built as the Session built it when it added it; a release that moved or changed its class refuses its events.
    try:
        return rebuild(stored.inbound, agent_name=registered_agent_name(workflow_name))
    except Exception as error:  # noqa: BLE001 - the author's validators may raise anything; no attempt changes it
        raise ApplicationError(
            f"This worker cannot build the session's inbound {stored.entry.id!r} from {stored.inbound.class_path!r}: "
            f"{type(error).__name__}: {error}",
            type=INBOUND_EVENT_REFUSED_ERROR_TYPE,
            non_retryable=True,
        ) from error


class InboundHandlerInput(BaseModel):
    """The input of the handler activity: one event, and what the session knows that the handler reads."""

    workflow_name: str
    delivery: InboundEventDelivery
    state: dict[str, JsonValue] | None = None
    starts_session: bool = False
    # For one of the Session's own inbounds, which the agent does not declare: the inbound, as the Session holds it.
    stored: StoredSessionInbound | None = Field(default=None, exclude_if=lambda value: value is None)


@workflows.activity(
    name=INBOUND_HANDLER_ACTIVITY_NAME,
    start_to_close_timeout=INBOUND_HANDLER_TIMEOUT,
    retry_policy_max_attempts=INBOUND_HANDLER_ATTEMPTS,
)
async def run_inbound_handler_activity(request: InboundHandlerInput) -> InboundOutcome:
    """Run the handler of the inbound the event is for, and return its prompt or drop."""
    inbound = (
        _session_inbound(request.stored, request.workflow_name)
        if request.stored is not None
        else _registered_inbound(request.workflow_name, request.delivery.inbound_id)
    )
    if inbound is None:
        # The Workflow refused ids it does not hold, so this worker was built without the agent's inbounds.
        raise ApplicationError(
            f"This worker has no inbound {request.delivery.inbound_id!r} for {request.workflow_name!r}",
            type=INBOUND_EVENT_REFUSED_ERROR_TYPE,
            non_retryable=True,
        )
    if request.starts_session and isinstance(inbound.session, PerSession) and not inbound.session.create:
        # The router starts a Session only for a rule that creates one. So this event reached a Session whose
        # opening event was dropped: drop it, as the router does when no Session holds the key. The check runs in
        # the activity because only the activity resolves the Inbound and its rule.
        return InboundOutcome()
    try:
        # Parsed apart from the handler, so that a ValidationError the handler raises itself is retried.
        event = inbound_event(type(inbound), request.delivery)
    except pydantic.ValidationError as error:
        raise ApplicationError(
            f"Inbound {request.delivery.inbound_id!r} refused the event: its body is not of the inbound's body "
            f"type: {error}",
            type=INBOUND_EVENT_REFUSED_ERROR_TYPE,
            non_retryable=True,
        ) from error
    try:
        return await run_inbound_handler_on_event(
            inbound, event, state=request.state, starts_session=request.starts_session
        )
    except InboundHandlerError as error:
        raise ApplicationError(
            f"Inbound {request.delivery.inbound_id!r} refused the event: {error}",
            type=INBOUND_EVENT_REFUSED_ERROR_TYPE,
            non_retryable=True,
        ) from error


@workflows.activity(
    name=DECLARED_INBOUNDS_ACTIVITY_NAME,
    start_to_close_timeout=timedelta(seconds=10),
    retry_policy_max_attempts=3,
)
async def declared_inbound_ids_activity(workflow_name: str) -> list[str]:
    """The ids of the inbounds the agent of the session workflow ``workflow_name`` declares, in this worker's code."""
    return sorted(_registry.get(workflow_name, {}))


async def declared_inbound_ids_locally(workflow_name: str) -> frozenset[str]:
    """From Workflow code: the declared ids as history recorded them, so a later deploy that declares or drops an
    inbound replays the Session as it ran."""
    with workflows.run_activities_locally():
        return frozenset(await declared_inbound_ids_activity(workflow_name))


def inbound_handler_failed() -> ApplicationError:
    """The failure of a ``deliver_inbound_event`` Update whose handler failed on every attempt: not retried."""
    return ApplicationError(wire.INBOUND_HANDLER_FAILED, type=INBOUND_HANDLER_FAILED_ERROR_TYPE, non_retryable=True)


def inbound_not_declared() -> ApplicationError:
    """The refusal of an event for an inbound the agent does not declare: not retried."""
    return ApplicationError(wire.INBOUND_NOT_DECLARED, type=INBOUND_EVENT_REFUSED_ERROR_TYPE, non_retryable=True)


def refuse_known_delivery(raw: object, *, inbound_ids: frozenset[str], ledger: InboundLedger) -> None:
    """The listen mailbox's ``deliver_inbound_event`` validator checks before its own: an event the mailbox already
    handled, then an undeclared inbound. As in a session workflow (``session_binding``), a handled event is refused as
    handled even when the worker no longer declares its inbound: it was delivered.

    Temporal checks that the validator's parameters are the Update's, but passes the payload as the Workflow SDK's
    wrapper takes it, JSON: ``raw`` is read as either.
    """
    inbound_id = raw.get("inbound_id") if isinstance(raw, dict) else getattr(raw, "inbound_id", None)
    dedup_key = raw.get("dedup_key") if isinstance(raw, dict) else getattr(raw, "dedup_key", None)
    if not isinstance(inbound_id, str):
        raise inbound_not_declared()
    if isinstance(dedup_key, str):
        refuse_handled_event(ledger.known(inbound_event_key(inbound_id, dedup_key)))
    if inbound_id not in inbound_ids:
        raise inbound_not_declared()


def refuse_handled_event(known: KnownEvent) -> None:
    """Refuse an event the workflow already handled, before its phase checks: it was delivered, whatever the
    workflow does now. One whose handler failed fails again: the router may have cut the first delivery's call before
    it answered, and must read this one as the failure, not as delivered."""
    if known == "failed":
        raise inbound_handler_failed()
    if known == "handled":
        raise ApplicationError(
            wire.INBOUND_EVENT_ALREADY_HANDLED, type=INBOUND_EVENT_REFUSED_ERROR_TYPE, non_retryable=True
        )


def inbound_handler_failure_result(
    error: temporalio.exceptions.FailureError,
) -> Literal["event_refused", "timeout", "handler_error"]:
    """What a handler that failed did to its event: refused it, timed out, or raised on every attempt.

    Read along the failure's causes: the local activity fails with the handler's error itself, or with an
    activity error around it.
    """
    for cause in cause_chain(error):
        if isinstance(cause, ApplicationError) and cause.type == INBOUND_EVENT_REFUSED_ERROR_TYPE:
            return "event_refused"
        if isinstance(cause, temporalio.exceptions.TimeoutError):
            return "timeout"
    return "handler_error"


async def run_handler_locally(request: InboundHandlerInput) -> InboundOutcome:
    """From Workflow code: run the handler in a local activity, and return what history recorded."""
    with workflows.run_activities_locally():
        return await run_inbound_handler_activity(request)


__all__ = [
    "registered_agent_name",
    "DECLARED_INBOUNDS_ACTIVITY_NAME",
    "INBOUND_EVENT_REFUSED_ERROR_TYPE",
    "INBOUND_HANDLER_FAILED_ERROR_TYPE",
    "INBOUND_HANDLER_ACTIVITY_NAME",
    "InboundHandlerInput",
    "declared_inbound_ids_activity",
    "declared_inbound_ids_locally",
    "inbound_handler_failed",
    "inbound_handler_failure_result",
    "inbound_not_declared",
    "refuse_handled_event",
    "refuse_known_delivery",
    "register_inbounds",
    "run_handler_locally",
    "run_inbound_handler_activity",
]
