"""The wire of a Session's outbounds: where its events go, and the cards they post for its callbacks.

The Session Workflow owns its outbounds: the agent declares some, a start request
(``SessionWorkflowStartInput.channels``) or an Update replaces them, and the Workflow hands every batch of the
Session's events to each of them. Two terms recur below:

- the origin destination: where the event that opened the Session came from (a Slack thread, a GitHub issue), as the
  outbounds that reply to it captured it. Not the Session's origin, the agent inbound it was started for;
- an open callback route: the record that maps a card's key, on its webhook, to the Session and the callback the card
  shows, from when an outbound posts the card until the callback resolves.

The controller never reads an outbound; it stores three things for it:

- the worker forms of the Session's own outbounds, which of the agent's it still holds, and its origin destination,
  which the Workflow sends with the ``put_session_outbounds`` procedure (``PUT_SESSION_OUTBOUNDS_PROCEDURE``) when they
  change, so a revived run gets them back from ``read_session_history``;
- an open callback route per card an outbound posted, which the outbound's activity writes with ``put_callback_route``
  (``PUT_CALLBACK_ROUTE_PROCEDURE``) after it posts the card, and the Workflow closes with ``close_callback_route``
  (``CLOSE_CALLBACK_ROUTE_PROCEDURE``) when the callback resolves;
- the interactive entry of each open callback route, ``InteractiveInput``: what the controller needs to keep one
  Triggers trigger per agent, webhook and entry for the cards' clicks, and to compute a click's card key. Generic,
  with no provider.

A click on a card reaches the Session as the ``deliver_callback_event`` Update (``CallbackEventDelivery``).

Forms and origin destinations are opaque JSON to the controller: it stores those of a ``put_session_outbounds`` and
gives them back. A ``put_callback_route`` carries neither a form nor a card's state: the Workflow keeps each open card
(``CallbackCard``) itself.
Every model a client reads ignores the fields it does not know, and reads ``outcome`` as a string, so a newer
controller or worker can add one. A refusal is a ``session_inbounds.ChannelRefusal``, with its codes: a result, never
an error. The byte limits below, but the card state's, are the controller's to check when it serves these procedures: a
bigger form or origin destination is a ``too_large`` refusal, not an invalid request.

Forms and origin destinations must not hold a secret: the controller stores them as given, in clear for a Session that
is not encrypted. An outbound names its connector, and the connectors gateway injects the token when the worker posts.
"""

import enum
from collections.abc import Sequence
from typing import Annotated, Final, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents._internal.wire_models import ForwardCompatibleModel
from mistralai.vibe_agents.session_workflow.commands import JsonObject
from mistralai.vibe_agents.session_workflow.inbound import (
    INBOUND_ID_MAX_LENGTH,
    INBOUND_ROUTING_KEY_MAX_LENGTH,
    SESSION_INBOUND_ID_PATTERN,
    InboundDedupKey,
    InboundEventType,
    JmespathExpression,
    duplicate_ids_error,
)
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    SESSION_INBOUNDS_CHAIN_ID_MAX_LENGTH,
    SESSION_INBOUNDS_VERSION_MAX,
    ChannelRefusal,
    ClassWorkerForm,
)

# The controller procedure the Session Workflow stores its outbounds' forms and its origin with.
PUT_SESSION_OUTBOUNDS_PROCEDURE: Final = "put_session_outbounds"
# The controller procedure an outbound's activity sends after it posts a card for an open callback.
PUT_CALLBACK_ROUTE_PROCEDURE: Final = "put_callback_route"
# The controller procedure the Session Workflow sends when a callback resolves, for the routes of its cards.
CLOSE_CALLBACK_ROUTE_PROCEDURE: Final = "close_callback_route"

# The most outbounds a Session holds, the agent's included. An Update beyond it is refused with
# ``too_many_outbounds``; a start or a put beyond it is an invalid request (a 422), and the Workflow never sends
# such a put.
SESSION_OUTBOUNDS_MAX: Final = 10
# The longest outbound id, as an inbound's.
OUTBOUND_ID_MAX_LENGTH: Final = INBOUND_ID_MAX_LENGTH
# An outbound id: plain, or the SDK's default ``<type>#<hash>``, as a Session's own inbound id.
OUTBOUND_ID_PATTERN: Final = SESSION_INBOUND_ID_PATTERN
# The largest worker form, as JSON: the controller refuses a bigger one with ``too_large``.
SESSION_OUTBOUND_FORM_MAX_BYTES: Final = 8 * 1024
# The largest list of outbound worker forms on a start request, as JSON: the controller refuses a bigger one with
# ``too_large``.
SESSION_START_OUTBOUNDS_MAX_BYTES: Final = 64 * 1024
# The largest origin destination, as JSON: the controller refuses a bigger one with ``too_large``.
SESSION_ORIGIN_MAX_BYTES: Final = 8 * 1024
# The longest card key: the router computes it from a click with the interactive entry's ``key``, and the controller
# stores it with the route, as it stores an inbound's routing key.
CALLBACK_ROUTE_KEY_MAX_LENGTH: Final = INBOUND_ROUTING_KEY_MAX_LENGTH
# The largest card state, as JSON: ``CallbackCard`` refuses a bigger one. The Workflow keeps it; the controller never
# sees it.
CALLBACK_CARD_STATE_MAX_BYTES: Final = 4 * 1024


class ClassOutbound(ClassWorkerForm):
    """The worker form of an outbound: its class, as a key of the worker's registry, and its fields.

    Stored by the controller and given back in clear, so its fields name a credential (a connector, a secret's name),
    never hold one.
    """


# One kind in this version; a later kind joins the union under its own ``kind``.
WorkerOutbound = Annotated[ClassOutbound, Field(discriminator="kind")]

# An outbound id, on every model that names one.
OutboundId = Annotated[str, Field(min_length=1, max_length=OUTBOUND_ID_MAX_LENGTH, pattern=OUTBOUND_ID_PATTERN)]


class InteractiveInput(BaseModel):
    """The interactive entry of an outbound whose class sets ``interactive``: how the controller finds the card a
    click is on.

    Generic, with no provider: the worker compiles it from the outbound's ``interactive``. The controller keeps one
    Triggers trigger per agent, webhook and entry, filtered by ``match``, and computes each click's card key with
    ``key``.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    webhook_id: UUID
    """The Triggers webhook the clicks come from."""
    match: JmespathExpression
    """A jmespath condition on the provider's interactive payload: the filters of the interactive trigger."""
    key: JmespathExpression
    """A jmespath expression on the same payload: the card's key, the value ``put_callback_route`` gives as
    ``route_key`` for the card."""


class PutSessionOutboundsOutcome(enum.StrEnum):
    """What the controller answered a ``put_session_outbounds``. A reader keeps an outcome it does not know, as a
    string."""

    ACCEPTED = "accepted"
    """The forms and the origin are stored."""
    REFUSED = "refused"
    """They are refused: ``refusal`` says why."""
    STALE = "stale"
    """The controller holds a later version: ``current_version``."""


def session_outbounds_error(outbounds_count: int, declared_ids: Sequence[str] | None) -> str | None:
    """Why a ``put_session_outbounds`` of ``outbounds_count`` own outbounds and these declared ids is refused, or None.

    The worker's model and the control plane's both ask it, so the rule and ``SESSION_OUTBOUNDS_MAX`` stay one.
    """
    if outbounds_count > 0 and declared_ids is None:
        return (
            "a session with outbounds of its own must set declared_outbound_ids: the ids of the agent's declared "
            "outbounds it still holds, [] for none"
        )
    if outbounds_count + len(declared_ids or ()) > SESSION_OUTBOUNDS_MAX:
        return f"a session holds at most {SESSION_OUTBOUNDS_MAX} outbounds, the agent's included"
    return None


class PutSessionOutboundsRequest(BaseModel):
    """The ``put_session_outbounds`` procedure's request: the Session's outbounds and origin, versioned.

    Sent when either changes, never per batch. Versioned as ``put_session_inbounds``, with its own counter: a new
    ``chain_id`` applies whatever its version, and the same version with the same content is a retry. Served with the
    caller check of the procedures a Session sends to itself (``PutSessionInboundsRequest``'s).
    """

    model_config = ConfigDict(extra="forbid", json_schema_extra=EXPERIMENTAL)

    session_id: UUID
    """The calling root Session, which is its own Workflow id."""
    chain_id: str = Field(min_length=1, max_length=SESSION_INBOUNDS_CHAIN_ID_MAX_LENGTH, pattern=r"^[^\x00]+$")
    """The Workflow's ``first_execution_run_id``, as in ``put_session_inbounds``."""
    version: int = Field(ge=1, le=SESSION_INBOUNDS_VERSION_MAX)
    """One more than the last ``put_session_outbounds`` the Workflow sent, accepted or not."""
    outbounds: list[WorkerOutbound] = Field(max_length=SESSION_OUTBOUNDS_MAX)
    """The Session's outbounds the agent does not declare, each at most ``SESSION_OUTBOUND_FORM_MAX_BYTES``: those
    its start or an Update gave. The controller replaces what it holds with them."""
    declared_outbound_ids: list[OutboundId] | None = Field(
        default=None, max_length=SESSION_OUTBOUNDS_MAX, exclude_if=lambda value: value is None
    )
    """The agent's declared outbounds the Session still holds, by id, each once.

    None while the Session holds the agent's outbounds and none of its own: a revived run then holds the outbounds the
    agent declares in that run's build. Once the Session holds outbounds of its own, or removed a declared one, the
    Workflow names here the declared ones it holds, ``[]`` for none. A revived run then holds exactly those, so a later
    build's new or renamed declared outbound does not join it and does not take it past ``SESSION_OUTBOUNDS_MAX``. An
    outbound of a set whose id is a declared one's is that declared outbound: it is named here, not in ``outbounds``.

    For example, an agent declares ``thread`` and ``audit``, and the Session removes ``audit`` and adds ``pager``: the
    put carries ``declared_outbound_ids=["thread"]`` and ``pager``'s form in ``outbounds``.
    """
    origin: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)
    """The Session's origin destination, at most ``SESSION_ORIGIN_MAX_BYTES``. None, and left out, when the Session
    has none."""

    @field_validator("declared_outbound_ids")
    @classmethod
    def refuse_duplicate_declared_ids(cls, ids: list[OutboundId] | None) -> list[OutboundId] | None:
        problem = duplicate_ids_error("outbound", ids or ())
        if problem:
            raise ValueError(problem)
        return ids

    @model_validator(mode="after")
    def refuse_more_than_a_session_holds(self) -> Self:
        problem = session_outbounds_error(len(self.outbounds), self.declared_outbound_ids)
        if problem is not None:
            raise ValueError(problem)
        return self


class PutSessionOutboundsResult(ForwardCompatibleModel):
    """The ``put_session_outbounds`` procedure's answer."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outcome: str
    """A ``PutSessionOutboundsOutcome``, read as a string."""
    refusal: ChannelRefusal | None = None
    """Set when refused."""
    current_version: int | None = None
    """Set when stale: the version the controller holds."""


class PutCallbackRouteOutcome(enum.StrEnum):
    """What the controller answered a ``put_callback_route``. A reader keeps an outcome it does not know, as a
    string."""

    ACCEPTED = "accepted"
    """The open callback route is stored, and the agent's interactive trigger for the entry exists."""
    REFUSED = "refused"
    """No route opens: ``refusal`` says why."""
    CLOSED = "closed"
    """The Session closed the callback before the put arrived: no route opens, and the outbound shows the card as
    resolved."""


class PutCallbackRouteRequest(BaseModel):
    """The ``put_callback_route`` procedure's request: one card an outbound posted for an open callback.

    One open callback route per (``interactive.webhook_id``, ``route_key``), held by one Session:

    - a put of the key the same Session holds for the same callback is a retry, a no-op;
    - a put of a key another Session or callback holds is refused with ``route_taken``;
    - a put for a callback one of whose routes the Session already closed with ``close_callback_route``, such as an
      activity's retry that lands after the callback resolved, opens nothing and is answered ``closed``;
    - a put whose ``interactive.webhook_id`` is not a webhook of the Session's workspace is refused with
      ``webhook_unusable``, as an inbound's is: routes are keyed across workspaces;
    - a put from a Session whose agent acts as its user is refused with ``user_identity``, and from an encrypted Session
      with ``encrypted_session``: a click names no verified clicker (``CallbackEventDelivery``), and its body would
      reach the Session in clear;
    - a put past the Session's open cards is refused with ``session_cap``, and one that needs a new interactive entry
      past the agent's with ``agent_cap``, or once the Session's cards used their entries a minute with
      ``rate_limited``; the controller sets these caps;
    - a put whose interactive entry (``match`` and ``key``) is past the controller's limit is refused with
      ``too_large``;
    - a put from a Session that can't hold inbounds is refused as its ``put_session_inbounds`` would be, such as with
      ``session_ended``, ``child_session``, ``shared_worker`` or ``channels_disabled``: ``ChannelRefusalCode`` lists
      the codes.

    Served with the caller check of the procedures a Session sends to itself.
    """

    model_config = ConfigDict(extra="forbid", json_schema_extra=EXPERIMENTAL)

    session_id: UUID
    """The calling root Session, which is its own Workflow id."""
    interactive: InteractiveInput
    """How the card's clicks reach the controller, and how it computes their key."""
    route_key: str = Field(min_length=1, max_length=CALLBACK_ROUTE_KEY_MAX_LENGTH, pattern=r"^[^\x00]+$")
    """The card's key, as the outbound computed it from the posted card: the value ``interactive.key`` gives on a
    click on it."""
    callback_id: UUID
    """The callback the card shows, by its public id: the one ``submit_callback_result`` takes."""
    outbound_id: OutboundId
    """The outbound that posted the card, and reads its clicks."""


class PutCallbackRouteResult(ForwardCompatibleModel):
    """The ``put_callback_route`` procedure's answer."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outcome: str
    """A ``PutCallbackRouteOutcome``, read as a string."""
    refusal: ChannelRefusal | None = None
    """Set when refused."""


class CloseCallbackRouteRequest(BaseModel):
    """The ``close_callback_route`` procedure's request: a callback resolved, so its cards take no more clicks.

    Closes every open callback route of the callback that ``session_id`` holds, never another Session's, and keeps
    the callback closed for that Session once one of its routes closed: a later ``put_callback_route`` for it opens
    nothing and is answered ``closed``. A close before any route of the callback stores nothing: a put that arrives
    after it, such as an activity's retry, still opens a route, and the Session closes it again when that put answers
    ``accepted`` for a callback it already resolved. Idempotent, and served whether Channels is on or off. Served with
    the caller check of the procedures a Session sends to itself.
    """

    model_config = ConfigDict(extra="forbid", json_schema_extra=EXPERIMENTAL)

    session_id: UUID
    """The calling root Session, which is its own Workflow id."""
    callback_id: UUID
    """The callback, by its public id."""


class CloseCallbackRouteResult(ForwardCompatibleModel):
    """The ``close_callback_route`` procedure's answer."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    closed: int = 0
    """How many open callback routes it closed: 0 for a retry, or for a callback none of whose cards had a route
    yet."""


class CallbackEventDelivery(BaseModel):
    """The input of the ``deliver_callback_event`` Update: a click on a card, for the outbound that posted it.

    The router found the card's open callback route by its key. The Session gives the event to the outbound, whose
    answer answers the callback; it returns a ``commands.SessionCommandVerdict``. As ``inbound.InboundEventDelivery``,
    the sender checks the encoded size before it sends. Who clicked is in ``body`` only, as the provider sends it, and
    nothing here verifies it: the outbound decides whose click answers. So the controller opens no route for an agent
    that acts as its user, or for an encrypted Session (``PutCallbackRouteRequest``).

    The controller sends a click again, with the same ``dedup_key``, when it did not get the verdict, even once the
    card's route is closed: the Session answers a click it already took as ``accepted``. It reads the verdict so:

    - ``accepted``: the click answered; not sent again.
    - ``callback_settled``, ``callback_unknown``: the click fails, as the card's callback is closed; not sent again.
    - ``callback_rejected``: the outbound decided whose click answers; routed, not sent again.
    - ``session_busy``, ``intake_overloaded``, ``session_continuing``: sent again later.
    - ``session_not_accepting_commands``: the click fails if the Session ended, else is sent again later.
    - ``child_session_command_refused``: the click fails, as a subagent's Session takes no channel event.
    - a reason the controller does not know: sent again later, as for every Session Update.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    callback_id: UUID
    """The callback the card shows, by its public id."""
    outbound_id: OutboundId
    """The outbound that posted the card."""
    event_type: InboundEventType | None = Field(default=None, exclude_if=lambda value: value is None)
    """Triggers' event type for the click, as on ``InboundEventDelivery``. None when the webhook names no kind."""
    dedup_key: InboundDedupKey
    """The click's dedup key, as on ``InboundEventDelivery``: the same for every delivery of that click, so the
    Session reads it once."""
    body: JsonObject
    """The provider's interactive payload, decoded as Triggers decodes it, with ``event_type`` at its top level."""


class AddSessionOutboundResult(ForwardCompatibleModel):
    """The result of the ``add_session_outbound`` Update: the outbound's id, or a refusal."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outbound_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    refusal: ChannelRefusal | None = Field(default=None, exclude_if=lambda value: value is None)


class RemoveSessionOutboundInput(BaseModel):
    """The input of the ``remove_session_outbound`` Update."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outbound_id: OutboundId


class RemoveSessionOutboundResult(ForwardCompatibleModel):
    """The result of the ``remove_session_outbound`` Update: whether the Session held the outbound, or a refusal."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    removed: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    refusal: ChannelRefusal | None = Field(default=None, exclude_if=lambda value: value is None)


class SetSessionOutboundsInput(BaseModel):
    """The input of the ``set_session_outbounds`` Update: the Session's whole list of outbounds."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outbounds: list[WorkerOutbound]
    """Replaces the Session's outbounds, the agent's included. Empty: none. Beyond ``SESSION_OUTBOUNDS_MAX``, the
    Session refuses it with ``too_many_outbounds``."""


class SetSessionOutboundsResult(ForwardCompatibleModel):
    """The result of the ``set_session_outbounds`` Update: the outbounds' ids, or a refusal."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outbound_ids: list[str] | None = Field(default=None, exclude_if=lambda value: value is None)
    refusal: ChannelRefusal | None = Field(default=None, exclude_if=lambda value: value is None)


class SessionOutboundListing(ForwardCompatibleModel):
    """One outbound of the Session, as the ``list_session_outbounds`` query gives it."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outbound_id: str
    outbound: JsonObject
    """Its worker form."""


__all__ = [
    "CALLBACK_CARD_STATE_MAX_BYTES",
    "CALLBACK_ROUTE_KEY_MAX_LENGTH",
    "CLOSE_CALLBACK_ROUTE_PROCEDURE",
    "OUTBOUND_ID_MAX_LENGTH",
    "OUTBOUND_ID_PATTERN",
    "PUT_CALLBACK_ROUTE_PROCEDURE",
    "PUT_SESSION_OUTBOUNDS_PROCEDURE",
    "SESSION_ORIGIN_MAX_BYTES",
    "SESSION_OUTBOUNDS_MAX",
    "SESSION_OUTBOUND_FORM_MAX_BYTES",
    "SESSION_START_OUTBOUNDS_MAX_BYTES",
    "AddSessionOutboundResult",
    "CallbackEventDelivery",
    "ClassOutbound",
    "CloseCallbackRouteRequest",
    "CloseCallbackRouteResult",
    "InteractiveInput",
    "OutboundId",
    "PutCallbackRouteOutcome",
    "PutCallbackRouteRequest",
    "PutCallbackRouteResult",
    "PutSessionOutboundsOutcome",
    "PutSessionOutboundsRequest",
    "PutSessionOutboundsResult",
    "RemoveSessionOutboundInput",
    "RemoveSessionOutboundResult",
    "SessionOutboundListing",
    "SetSessionOutboundsInput",
    "SetSessionOutboundsResult",
    "WorkerOutbound",
    "session_outbounds_error",
]
