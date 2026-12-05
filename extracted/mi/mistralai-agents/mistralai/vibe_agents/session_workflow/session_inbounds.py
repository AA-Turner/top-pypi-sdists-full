"""The wire of a Session's own inbounds: the ones it adds while it runs, or gets when it starts.

An agent's inbounds are declared when it registers (``agents_client.api_models.ChannelsInput``). A Session can
also hold inbounds of its own: a tool or a hook adds one with the ``add_session_inbound`` Update
(``commands.ADD_SESSION_INBOUND_UPDATE_NAME``), or the start request carries them
(``SessionWorkflowStartInput.channels``). Their rule is always ``SessionScopedRuleInput``: every event goes to
the Session that holds the inbound, never to another, and never starts one.

Three forms of one inbound cross a boundary:

- the worker form, ``WorkerSessionInbound``: the inbound's class, as a key of the worker's registry, and its fields.
  The start request carries it, and the ``add_session_inbound`` Update takes it. The controller passes it
  through and never reads it; the worker builds the inbound from it, with a class from its registry only;
- the entry, ``SessionInboundInput``: what the controller needs to keep one Triggers trigger for the inbound,
  generic, with no inbound type or provider. The worker compiles it from the inbound;
- the stored form, ``StoredSessionInbound``: both, in the Session Workflow's state.

The Session Workflow owns its set and sends all of it to the controller with the ``put_session_inbounds``
procedure (``PUT_SESSION_INBOUNDS_PROCEDURE``) at every change; the controller mirrors it. Each entry of a put may
carry its worker form (``SessionInboundPutEntry.form``), which the controller stores unread and gives back only to a
revived run of the Session (``read_session_history``), so it rebuilds the inbound.
A refusal, from the controller or the Session, is a ``ChannelRefusal``: a result, never an error.

Every model a client reads ignores the fields it does not know, and reads ``code`` and ``outcome`` as strings,
so a newer controller or worker can add one.
"""

import enum
from typing import Annotated, Final, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents._internal.wire_models import ForwardCompatibleModel
from mistralai.vibe_agents.session_workflow.commands import JsonObject
from mistralai.vibe_agents.session_workflow.inbound import (
    INBOUND_ID_MAX_LENGTH,
    SESSION_INBOUND_ID_PATTERN,
    JmespathExpression,
    duplicate_inbound_ids_error,
)

# The controller procedure the Session Workflow sends its whole set of inbounds with.
PUT_SESSION_INBOUNDS_PROCEDURE: Final = "put_session_inbounds"
# The longest ``chain_id`` on a put of a Session's inbounds or outbounds: a Temporal run id is far shorter, and the
# controller stores it in 255 characters.
SESSION_INBOUNDS_CHAIN_ID_MAX_LENGTH: Final = 255
# The highest ``version`` on a put of a Session's inbounds or outbounds: the controller stores it as a 32-bit integer.
SESSION_INBOUNDS_VERSION_MAX: Final = 2**31 - 1
# The largest worker form, as JSON: the controller refuses a bigger one with ``too_large``.
SESSION_INBOUND_FORM_MAX_BYTES: Final = 8 * 1024
# The largest list of worker forms on a start request, as JSON: the controller refuses a bigger one with ``too_large``.
SESSION_START_INBOUNDS_MAX_BYTES: Final = 64 * 1024
# The same two bounds in KiB, as the refusal messages say them.
SESSION_INBOUND_FORM_MAX_KIB: Final = SESSION_INBOUND_FORM_MAX_BYTES // 1024
SESSION_START_INBOUNDS_MAX_KIB: Final = SESSION_START_INBOUNDS_MAX_BYTES // 1024


class ChannelRefusalCode(enum.StrEnum):
    """Why the controller refused a Session's inbounds, outbounds or callback route. A reader keeps a code it does not
    know, as a string."""

    CHANNELS_DISABLED = "channels_disabled"
    """Channels, or Session inbounds, are turned off for the workspace."""
    CHILD_SESSION = "child_session"
    """A subagent's Session holds no inbound."""
    SHARED_WORKER = "shared_worker"
    """The Session runs on the platform's shared workers."""
    BUILTIN_AGENT = "builtin_agent"
    """The Session's agent is a platform agent."""
    USER_IDENTITY = "user_identity"
    """The agent acts as its user, and an inbound's events are no user's."""
    ENCRYPTED_SESSION = "encrypted_session"
    """The Session's content is encrypted, and its inbound events would not be."""
    NO_TRIGGER_CREATOR = "no_trigger_creator"
    """The agent has neither a service account nor a user who served or deployed it to create its triggers as."""
    WEBHOOK_UNUSABLE = "webhook_unusable"
    """The webhook is not one of the workspace's own."""
    SESSION_CAP = "session_cap"
    """The Session holds as many inbounds as it may."""
    AGENT_CAP = "agent_cap"
    """The agent's Sessions hold as many inbounds as they may."""
    RATE_LIMITED = "rate_limited"
    """The Session changed its inbounds too often."""
    SESSION_ENDED = "session_ended"
    """The Session has ended."""
    WORKER_UNSUPPORTED = "worker_unsupported"
    """The agent's worker runs an SDK that predates Session inbounds."""
    TOO_LARGE = "too_large"
    """A worker form, an origin, an interactive entry or a start request's list is larger than allowed."""
    NON_DEFAULT_VERSION = "non_default_version"
    """The Session runs a version that its agent name does not resolve to: inbounds belong to the default."""
    ROUTE_TAKEN = "route_taken"
    """Another Session, or another callback, holds an open route on the card's key."""


class PutSessionInboundsOutcome(enum.StrEnum):
    """What the controller answered a ``put_session_inbounds``. A reader keeps an outcome it does not know, as a
    string."""

    ACCEPTED = "accepted"
    """The set is stored, and every live inbound of the Session has its Triggers trigger."""
    REFUSED = "refused"
    """The set is refused: ``refusal`` says why."""
    STALE = "stale"
    """The controller holds a later version: ``current_version``."""


class WorkflowChannelRefusalCode(enum.StrEnum):
    """Why the Session Workflow itself refused a change to its inbounds or outbounds, besides the controller's
    codes."""

    UNKNOWN_CLASS = "unknown_class"
    """The inbound's or outbound's class is not in the worker's registry, or its fields do not build it."""
    INVALID_MATCH = "invalid_match"
    """The inbound's ``match`` is not a jmespath expression that parses."""
    RULE_NOT_SESSION = "rule_not_session"
    """The inbound's rule is not ``this_session()``."""
    ID_CONFLICT = "id_conflict"
    """The Session holds another inbound, or outbound, under the same id."""
    DECLARED_ID = "declared_id"
    """The agent declares an inbound, or outbound, with the same id, or one with that id started the Session."""
    SESSION_ENDING = "session_ending"
    """The Session is stopping or has ended."""
    NO_CONTROL_PLANE = "no_control_plane"
    """The worker has no controller to send the inbounds or outbounds to."""
    UNAVAILABLE = "unavailable"
    """The controller did not answer in time."""
    UNSUPPORTED = "unsupported"
    """The controller predates Session inbounds, or outbounds."""
    TOO_MANY_OUTBOUNDS = "too_many_outbounds"
    """The Session would hold more outbounds than ``session_outbounds.SESSION_OUTBOUNDS_MAX``."""


class SessionScopedRuleInput(BaseModel):
    """The rule of a Session's own inbound: every event goes to the Session that holds it.

    Not a rule an agent declares: a registration with it is refused.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    rule: Literal["session"]


class SessionInboundInput(BaseModel):
    """The entry: one inbound of a Session, as the controller keeps it, generic, with no inbound type or provider.

    The controller keeps one Triggers trigger for it, filtered by ``match``, and sends ``id`` back with every
    event it delivers to the Session (``InboundEventDelivery``).
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    id: str = Field(min_length=1, max_length=INBOUND_ID_MAX_LENGTH, pattern=SESSION_INBOUND_ID_PATTERN)
    """Unique among the Session's inbounds, chosen by the SDK."""
    webhook_id: UUID
    """The Triggers webhook the events come from."""
    match: JmespathExpression
    """A jmespath condition on the event: the filters of the inbound's Triggers trigger. One that does not parse is
    refused here, as the controller refuses it, so the Session never stores an entry the controller would refuse."""
    session: SessionScopedRuleInput


class SessionInboundPutEntry(SessionInboundInput):
    """An entry of a ``put_session_inbounds`` request: the entry, and the worker form it was compiled from."""

    form: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)
    """The inbound's worker form (``WorkerSessionInbound``) as JSON, at most ``SESSION_INBOUND_FORM_MAX_BYTES``. The
    controller stores it without reading it and ``read_session_history`` gives it back, so a revived run rebuilds the
    inbound. It must not hold a secret: the controller stores it as given, in clear for a Session that is not
    encrypted. Left out when None, so an entry without it keeps its payload; a controller that predates it ignores
    it."""


class ClassWorkerForm(BaseModel):
    """The shape every class worker form shares, an inbound's or an outbound's: its class, as a key of the worker's
    registry, and its fields.

    Untrusted: the worker finds the class in its registry only, never by importing the path, and the class
    validates the fields. ``ClassInbound`` and ``session_outbounds.ClassOutbound`` stay two classes, so each union
    grows its own kinds.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    kind: Literal["class"] = "class"
    class_path: str
    """``module:QualName``, the class's key in the worker's registry."""
    fields: JsonObject
    """The channel's fields, as ``model_dump(mode="json")`` gives them: every field, so a later release that changes a
    default leaves the channel as it was added."""


class ClassInbound(ClassWorkerForm):
    """The worker form of an inbound: its class, as a key of the worker's registry, and its fields."""


# One kind in this version; a later kind joins the union under its own ``kind``.
WorkerSessionInbound = Annotated[ClassInbound, Field(discriminator="kind")]


class StoredSessionInbound(BaseModel):
    """One inbound of a Session, as its Workflow keeps it: the worker form and the entry compiled from it."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbound: WorkerSessionInbound
    entry: SessionInboundInput
    """The entry. ``inbound`` is its form, so a state kept through Continue-As-New holds each form once."""


class SessionStartChannelsInput(BaseModel):
    """The ``channels`` of a start request: the Session's own inbounds and outbounds from its start.

    Each is a worker form (``WorkerSessionInbound``, ``session_outbounds.WorkerOutbound``) as JSON: the controller
    passes them to the Session Workflow without reading them.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbounds: list[JsonObject] = Field(default_factory=list)
    outbounds: list[JsonObject] | None = Field(default=None, exclude_if=lambda value: value is None)
    """The Session's outbounds, which replace the agent's: ``[]`` for none. None, and left out, for the agent's, so a
    start with inbounds only keeps its payload and still reaches a controller that predates outbounds."""


class SessionWorkflowChannels(BaseModel):
    """The ``channels`` of a Session Workflow's start input: the inbounds and outbounds the start request gave."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbounds: list[WorkerSessionInbound] = Field(default_factory=list)
    outbounds: list[JsonObject] | None = Field(default=None, exclude_if=lambda value: value is None)
    """The Session's outbounds, which replace the agent's, as worker forms (``session_outbounds.WorkerOutbound``) the
    Workflow reads one by one: a form this Worker cannot read gives a notice instead of failing the start. ``[]`` for
    none. None, and left out, for the agent's, so a start input with inbounds only keeps its payload."""


def no_session_inbounds(channels: SessionStartChannelsInput | SessionWorkflowChannels | None) -> bool:
    """Whether a start's ``channels`` gives no inbound, so nothing of it is claimed or refused as an inbound."""
    return channels is None or not channels.inbounds


def no_session_channels(channels: SessionStartChannelsInput | SessionWorkflowChannels | None) -> bool:
    """Whether a start's ``channels`` gives no inbound and keeps the agent's outbounds, so it is left out of the wire,
    as None is. An explicit ``outbounds=[]`` asks for none: it stays."""
    return channels is None or not (channels.inbounds or channels.outbounds is not None)


class ChannelRefusal(ForwardCompatibleModel):
    """Why the controller or the Session refused a change to the Session's inbounds or outbounds."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    code: str
    """A ``ChannelRefusalCode`` or ``WorkflowChannelRefusalCode`` value; a reader keeps one it does not know."""
    message: str
    """A fixed text for the code, which names only a limit or the caller's own inbound or outbound id."""
    inbound_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """The inbound refused, when the refusal is about one."""
    outbound_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """The outbound refused, when the refusal is about one."""


class PutSessionInboundsRequest(BaseModel):
    """The ``put_session_inbounds`` procedure's request: the Session's whole set of inbounds, versioned.

    ``session_id`` and ``chain_id`` say which Session chain a put claims to come from, not who sends it. The
    controller serves the procedure with the caller check of the procedures a Session sends to itself (its
    ``session_control_plane`` routes): on the public mount, only the managed deployment's service account.
    """

    model_config = ConfigDict(extra="forbid", json_schema_extra=EXPERIMENTAL)

    session_id: UUID
    """The calling root Session, which is its own Workflow id."""
    # Any character but NUL, which the controller cannot store.
    chain_id: str = Field(min_length=1, max_length=SESSION_INBOUNDS_CHAIN_ID_MAX_LENGTH, pattern=r"^[^\x00]+$")
    """The Workflow's ``first_execution_run_id``, as the worker's ``_chain_id()``: the same in every run of the chain,
    reset included, and new for each revival. Not a credential: every Workflow event carries it, and the history any
    key of the workspace can read holds it."""
    version: int = Field(ge=1, le=SESSION_INBOUNDS_VERSION_MAX)
    """One more than the last ``put`` the Workflow sent, accepted or not."""
    inbounds: list[SessionInboundPutEntry]
    """Every inbound the Session holds, the origin left out: the controller removes the others."""
    origin_released: bool
    """Whether the Session removed the agent inbound it was started for (its origin). Once a ``put`` with it set is
    accepted, the controller deletes the route the Session holds, so the next event on that route's key, from any agent
    inbound that gives the key, starts a new Session. One-way: the Session never sends it back to false."""

    @field_validator("inbounds")
    @classmethod
    def _refuse_duplicate_ids(cls, inbounds: list[SessionInboundPutEntry]) -> list[SessionInboundPutEntry]:
        problem = duplicate_inbound_ids_error(entry.id for entry in inbounds)
        if problem is not None:
            raise ValueError(problem)
        return inbounds


class PutSessionInboundsResult(ForwardCompatibleModel):
    """The ``put_session_inbounds`` procedure's answer."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    outcome: str
    """A ``PutSessionInboundsOutcome``, read as a string. ``accepted`` means the set is stored and every live
    inbound of the Session has its Triggers trigger: when one is still missing, the controller answers 503 instead."""
    refusal: ChannelRefusal | None = None
    """Set when refused."""
    current_version: int | None = None
    """Set when stale: the version the controller holds."""


class RemoveSessionInboundInput(BaseModel):
    """The input of the ``remove_session_inbound`` Update."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbound_id: str = Field(min_length=1, max_length=INBOUND_ID_MAX_LENGTH, pattern=SESSION_INBOUND_ID_PATTERN)
    """The Session's own inbound, or its origin's agent inbound id."""


class AddSessionInboundResult(ForwardCompatibleModel):
    """The result of the ``add_session_inbound`` Update: the inbound's id, or a refusal."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbound_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    refusal: ChannelRefusal | None = Field(default=None, exclude_if=lambda value: value is None)


class RemoveSessionInboundResult(ForwardCompatibleModel):
    """The result of the ``remove_session_inbound`` Update: whether the Session held the inbound, or a refusal."""

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    removed: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    refusal: ChannelRefusal | None = Field(default=None, exclude_if=lambda value: value is None)


__all__ = [
    "PUT_SESSION_INBOUNDS_PROCEDURE",
    "SESSION_INBOUND_FORM_MAX_BYTES",
    "SESSION_INBOUND_FORM_MAX_KIB",
    "SESSION_INBOUNDS_CHAIN_ID_MAX_LENGTH",
    "SESSION_INBOUNDS_VERSION_MAX",
    "SESSION_START_INBOUNDS_MAX_BYTES",
    "SESSION_START_INBOUNDS_MAX_KIB",
    "AddSessionInboundResult",
    "ChannelRefusal",
    "ChannelRefusalCode",
    "ClassInbound",
    "ClassWorkerForm",
    "PutSessionInboundsOutcome",
    "PutSessionInboundsRequest",
    "PutSessionInboundsResult",
    "RemoveSessionInboundInput",
    "RemoveSessionInboundResult",
    "SessionInboundInput",
    "SessionInboundPutEntry",
    "SessionScopedRuleInput",
    "SessionStartChannelsInput",
    "SessionWorkflowChannels",
    "StoredSessionInbound",
    "WorkerSessionInbound",
    "WorkflowChannelRefusalCode",
    "no_session_channels",
    "no_session_inbounds",
]
