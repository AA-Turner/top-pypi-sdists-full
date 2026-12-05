"""What the agents controller sends a Session for an inbound event.

An agent declares its inbounds when it registers (``channels`` in ``agents_client.api_models``). For each
event that matches one, the controller's router picks the Session, starting one when none holds the event's
key, then delivers the event with the ``deliver_inbound_event`` Update
(``commands.DELIVER_INBOUND_EVENT_UPDATE_NAME``). A Session the router starts carries ``InboundSessionStart``
in its start input. The Update returns nothing. The Session runs the inbound's handler on the Worker, in a
local activity, and answers once the prompt it sent started a Turn or joined the running one, or once the
event was dropped. A handler that raises or times out on every attempt, or refuses the event, fails the Update
with the message ``commands.INBOUND_HANDLER_FAILED``, which the router reads as a permanent failure: the event
counts as handled and is not retried, and every later delivery of it fails so too, since the router may have cut
the first one's call before it answered. A prompt or a handler state the Session can never take, such as one over
its size limit, drops the event. A Session the router started whose first event, the one it was started for, is
dropped, with nothing else to do, ends as completed. Every delivery is its own Update: the Workflows API takes no
Update ID. The Update's validator refuses an event the Session already handled, the same
``(inbound_id, dedup_key)``, and whose handler did not fail, with the message
``commands.INBOUND_EVENT_ALREADY_HANDLED``, before the Update is accepted, so the body is not in history twice: the
router reads it as delivered. A second delivery while the first is still handled, such as when the first outlasts
the Update's RPC timeout, reaches the Session once the handler's result is recorded, and is refused so; or, when
the worker takes it while the handler runs or the first waits for the Session to take its prompt, is accepted,
waits for the first, and answers as it did without running the handler.
Refused after it was accepted, the Update fails with one of these ``SessionCommandVerdictReason`` values as its
message, and the router delivers the event again: ``session_continuing`` (to the next run),
``session_not_accepting_commands`` (the Session is ending), ``intake_overloaded``, ``session_busy`` (a pre-agent Hook
outlasted two waits) or ``receipt_unpublished`` (later, to the same Session). The handler then runs again, from the
state it had. Any other refusal of the handler's prompt
drops the event. An ``inbound_id`` the Session does not hold (one its agent declares, or one of its own, see
``session_inbounds``) is refused with the message ``commands.INBOUND_NOT_DECLARED``: by the validator, before the
Update is accepted, so the event stays out of the Session's history; while a run starts, the validator cannot see the
Session's own inbounds yet, so the Update is accepted and the handler refuses it once the run started. An event for an
own inbound still being added is refused with ``session_continuing``, so the router delivers it again.

The wire knows no inbound type, provider or handler: an inbound is its ``id``, opaque to the controller.
Every model ignores the fields it does not know, so fields can be added later without breaking a pinned
Worker.
"""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterable
from functools import lru_cache
from typing import Annotated, Final, Literal

import jmespath
import jmespath.parser
from jmespath.exceptions import JMESPathError
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.session_workflow.commands import JsonObject

# The longest inbound id, in a declaration and on this wire.
INBOUND_ID_MAX_LENGTH: Final = 255
# An inbound id is short and plain: the controller joins ids with control characters to build its keys.
INBOUND_ID_PATTERN: Final = r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$"
# A Session's own inbound id: an agent's, or one with ``#``, as the SDK's default ``<type>#<hash>``. It takes every
# agent inbound id, so an input that may name either, such as a removal, checks this one.
SESSION_INBOUND_ID_PATTERN: Final = r"^[A-Za-z0-9][A-Za-z0-9_.:#-]*$"
# Triggers' bound on a dedup key.
INBOUND_DEDUP_KEY_MAX_LENGTH: Final = 512
# The longest routing key: the router stores the key of each Session it starts.
INBOUND_ROUTING_KEY_MAX_LENGTH: Final = 512

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


@lru_cache(maxsize=1024)
def compiled_jmespath(expression: str) -> jmespath.parser.ParsedResult:
    """``expression`` compiled, cached: the parser the controller's router and Triggers evaluate it with."""
    return jmespath.compile(expression)


def check_expression(expression: str) -> None:
    """Raise ``ValueError`` with jmespath's message when ``expression`` does not parse, or when it holds a NUL
    character, which the controller cannot store."""
    if "\x00" in expression:
        raise ValueError("Invalid jmespath expression: it holds a NUL character")
    try:
        compiled_jmespath(expression)
    except JMESPathError as error:
        raise ValueError(f"Invalid jmespath expression {expression!r}: {error}") from error


def _parsed_jmespath(expression: str) -> str:
    # So a typo fails where it is written.
    check_expression(expression)
    return expression


# A non-empty jmespath expression that parses.
JmespathExpression = Annotated[str, Field(min_length=1), AfterValidator(_parsed_jmespath)]


def duplicate_ids_error(noun: Literal["inbound", "outbound"], ids: Iterable[str]) -> str | None:
    """Why channels with these ids cannot be given together, or None: each id names one ``noun``."""
    duplicates = sorted(id_ for id_, count in Counter(ids).items() if count > 1)
    if not duplicates:
        return None
    return (
        f"channels declare the {noun} ids {', '.join(map(repr, duplicates))} more than once; "
        f"give each {noun} its own id"
    )


def duplicate_inbound_ids_error(ids: Iterable[str]) -> str | None:
    """Why inbounds with these ids cannot be declared together, or None: each id names one inbound of the agent."""
    return duplicate_ids_error("inbound", ids)


def _refuse_blank_or_control(value: str) -> str:
    # As Triggers' dedup key rule: such a key never reaches a Session.
    if not value.strip():
        raise ValueError("must not be blank")
    if _CONTROL_CHARACTERS.search(value):
        raise ValueError("must not contain a control character, such as NUL or a newline")
    return value


# Triggers' event type for an event: a kind from the provider contracts, never empty.
InboundEventType = Annotated[str, Field(min_length=1)]
# A provider event's dedup key, bounded and checked as Triggers checks it.
InboundDedupKey = Annotated[
    str, Field(min_length=1, max_length=INBOUND_DEDUP_KEY_MAX_LENGTH), AfterValidator(_refuse_blank_or_control)
]


class InboundSessionStart(BaseModel):
    """Marks a Session the router started for an inbound event: ``SessionWorkflowStartInput.inbound_start``.

    The router starts the Session, then delivers the event with the ``deliver_inbound_event`` Update.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbound_id: str = Field(min_length=1, max_length=INBOUND_ID_MAX_LENGTH)
    """The ``id`` of the inbound whose event started the Session, as the agent declared it."""
    routing_key: str | None = Field(
        default=None, min_length=1, max_length=INBOUND_ROUTING_KEY_MAX_LENGTH, exclude_if=lambda value: value is None
    )
    """The value of the inbound's session key for that event: later events with the same value reach this
    Session. None for an inbound whose rule starts a new Session for every event."""
    dedup_key: InboundDedupKey | None = Field(default=None, exclude_if=lambda value: value is None)
    """The dedup key of the event the router started the Session for. Its handler gets ``ctx.starts_session``. When
    the handler drops or fails on the event, the Session ends once nothing else runs in it. Until then, the next
    event's handler also gets ``ctx.starts_session`` if no Turn ran (see ``InboundContext.starts_session``). None from
    a router that names none: the first event of ``inbound_id`` the Session handles is taken as that event."""


class InboundEventDelivery(BaseModel):
    """The input of the ``deliver_inbound_event`` Update: one event, for one inbound of the agent.

    Only what the handler needs, with the provider body once.

    Temporal refuses a payload over 2 MB, and an Update the Worker cannot accept stalls the Session's
    Workflow Task until the call times out: the sender checks the encoded size before it sends.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbound_id: str = Field(min_length=1, max_length=INBOUND_ID_MAX_LENGTH)
    """The ``id`` of the inbound the event is for, as the agent declared it: the Worker runs its handler."""
    event_type: InboundEventType | None = Field(default=None, exclude_if=lambda value: value is None)
    """Triggers' event type for the event (``TriggeredEvent.event.event_type``, which ``match`` reads as
    ``event_type``): a kind from the provider contracts, such as Slack's ``app_mentioned`` or
    ``message_posted``, or GitHub's ``X-GitHub-Event`` header, such as ``pull_request``. None when the
    webhook names no kind."""
    dedup_key: InboundDedupKey
    """The provider event's dedup key (``TriggeredEvent.event.dedup_key``, not the trigger-prefixed
    ``TriggeredEvent.dedup_key``): the same for every delivery of that event, whichever trigger matched it,
    so the Session can handle it once."""
    body: JsonObject
    """The provider's payload, as the object Triggers evaluates the inbound's ``match`` on, and the
    controller its session key on: the body decoded from JSON (Slack's slash commands and interactions
    from their form), with ``event_type`` added at its top level when the body has none."""


def inbound_event_key(inbound_id: str, dedup_key: str) -> str:
    """The key a Session deduplicates inbound events by: a digest of ``(inbound_id, dedup_key)``.

    The Session handles each event of an inbound once.

    The Worker names the message a handler's prompt becomes ``f"inbound:{inbound_event_key(...)}"``, its
    idempotency key, so a retry of its admission is the same message.
    """
    canonical = json.dumps([inbound_id, dedup_key], separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:32]


__all__ = [
    "INBOUND_ID_MAX_LENGTH",
    "INBOUND_ID_PATTERN",
    "SESSION_INBOUND_ID_PATTERN",
    "InboundDedupKey",
    "InboundEventDelivery",
    "InboundEventType",
    "InboundSessionStart",
    "duplicate_ids_error",
    "inbound_event_key",
]
