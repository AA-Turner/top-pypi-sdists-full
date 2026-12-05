"""Command types sent into a running session workflow via submit_command.

The public workflow input surface collapses to one generic command signal.
Provider-specific signals (GitHub PR events, Slack thread events, ...) stay
runtime-private, fed by routers and subscriber mixins. The control plane
only sees normalized SessionWorkflowCommand.
"""

import base64
import binascii
import re
from collections.abc import Sequence
from enum import StrEnum
from typing import TYPE_CHECKING, Annotated, Any, Final, Generic, Literal, Self
from urllib.parse import quote
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    JsonValue,
    StrictBool,
    StrictStr,
    ValidationError,
    field_validator,
)
from typing_extensions import TypeVar

from mistralai.vibe_agents._internal.replay_safe_logging import get_logger

# Re-exported: callers import it from here.
from mistralai.vibe_agents.session_workflow.agent_settings import ReasoningEffort as ReasoningEffort
from mistralai.vibe_agents.session_workflow.toolsets import ToolsetInput

if TYPE_CHECKING:
    # Type-only: plain installs of this package import it without the Harness.
    from mistralai.vibe.harness.session_v1_wire import ContentBlock

# The standard reasoning settings, plus OpenAI's names for off (none) and low (minimal).

logger = get_logger(__name__)

type JsonObject = dict[str, JsonValue]
IntegrationEventBodyT = TypeVar("IntegrationEventBodyT", default=JsonObject)


class MessagePartText(BaseModel):
    type: Literal["text"] = "text"
    text: str


_BASE64_MARKER = ";base64,"
_HTTP_URL_SAFE_CHARACTERS = ":/?#[]@!$&'()*+,;=%"
_INVALID_PERCENT_ESCAPE_PATTERN = re.compile(r"%(?![0-9A-Fa-f]{2})")
_MIME_ATOM_PATTERN = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
_IMAGE_MEDIA_TYPE_PATTERN = re.compile(
    rf"image/{_MIME_ATOM_PATTERN}(?:;{_MIME_ATOM_PATTERN}="
    rf'(?:{_MIME_ATOM_PATTERN}|"(?:[^"\\\r\n]|\\.)*"))*'
)


def _validate_image_data_uri(value: str) -> str:
    prefix, separator, body = value.partition(_BASE64_MARKER)
    media_type = prefix.removeprefix("data:")
    if not separator or _IMAGE_MEDIA_TYPE_PATTERN.fullmatch(media_type) is None:
        raise ValueError("image data URIs must have the form data:image/<type>;base64,<data>")
    if not body:
        raise ValueError("image data URI has an empty base64 body")
    try:
        base64.b64decode(body, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("image data URI has a malformed base64 body") from exc
    return value


def validate_image_url(value: str) -> str:
    """Accept an http(s) URL or a base64 ``data:image/*`` URI; reject anything else.

    A ``data:`` value is validated as an image data URI (targeting a clear error
    for non-image or malformed payloads); any other value is validated as an
    http(s) URL via ``HttpUrl``.
    """
    if value.startswith("data:"):
        return _validate_image_data_uri(value)
    value = value.strip()
    if quote(value, safe=_HTTP_URL_SAFE_CHARACTERS) != value or _INVALID_PERCENT_ESCAPE_PATTERN.search(value):
        raise ValueError("HTTP image URLs must not require escaping")
    HttpUrl(value)
    return value


class MessagePartImage(BaseModel):
    type: Literal["image"] = "image"
    image_url: str

    @field_validator("image_url")
    @classmethod
    def _validate_image_url(cls, value: str) -> str:
        return validate_image_url(value)


class MessagePartResourceLink(BaseModel):
    model_config = ConfigDict(validate_by_alias=True, validate_by_name=True)

    type: Literal["resource_link"] = "resource_link"
    uri: str
    name: str | None = None
    mime_type: str | None = Field(default=None, alias="mimeType")
    annotations: JsonObject | None = None


class MessagePartForm(BaseModel):
    type: Literal["form"] = "form"
    form_id: str
    values: dict[str, Any] = Field(default_factory=dict)


MessagePart = Annotated[
    MessagePartText | MessagePartImage | MessagePartResourceLink | MessagePartForm,
    Field(discriminator="type"),
]


MESSAGE_CONTEXT_MAX_LENGTH = 8_000


class _WireModel(BaseModel):
    """Accept both camelCase wire aliases and Python field names."""

    model_config = ConfigDict(validate_by_alias=True, validate_by_name=True)


class McpAppMessageContextEntry(_WireModel):
    tool_call_id: str = Field(min_length=1, alias="toolCallId")
    tool_name: str = Field(min_length=1, alias="toolName")
    app_name: str = Field(min_length=1, alias="appName")
    resource_uri: str = Field(min_length=6, pattern=r"^ui://", alias="resourceUri")
    integration_id: str | None = Field(default=None, min_length=1, alias="integrationId")


class McpAppMessageContextSource(BaseModel):
    type: Literal["mcp_app"] = "mcp_app"
    apps: list[McpAppMessageContextEntry] = Field(min_length=1, max_length=32)


type MessageContextSource = McpAppMessageContextSource

_RETIRED_MESSAGE_CONTEXT_SOURCE_TYPE: Final = "teleport"


class MessageContext(BaseModel):
    summary: str = Field(min_length=1, max_length=MESSAGE_CONTEXT_MAX_LENGTH)
    source: MessageContextSource | None = None

    @field_validator("source", mode="before")
    @classmethod
    def _drop_retired_source(cls, v: object) -> object:
        if not isinstance(v, dict):
            return v
        if "type" not in v:
            raise ValueError("message context source must include a type")
        if v["type"] == _RETIRED_MESSAGE_CONTEXT_SOURCE_TYPE:
            return None
        return v


class CommandObservability(BaseModel):
    dora_tracing_enabled: StrictBool
    conversation_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        exclude_if=lambda value: value is None,
    )
    traceparent: StrictStr | None = None
    tracestate: StrictStr | None = None

    @field_validator("traceparent", mode="before")
    @classmethod
    def _discard_invalid_traceparent(cls, value: object) -> str | None:
        if not isinstance(value, str):
            return None
        match = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}", value)
        if match is None or match.group(1) == "0" * 32 or match.group(2) == "0" * 16:
            return None
        return value

    @field_validator("tracestate", mode="before")
    @classmethod
    def _discard_invalid_tracestate(cls, value: object) -> str | None:
        if not isinstance(value, str) or not value or len(value) > 512:
            return None
        return value if value.isascii() and value.isprintable() else None


class CommandMetadata(BaseModel):
    idempotency_key: str | None = None
    correlation_id: str | None = None
    observability: CommandObservability | None = None

    @field_validator("observability", mode="before")
    @classmethod
    def _ignore_malformed_observability(cls, value: object) -> object:
        if value is None or isinstance(value, CommandObservability):
            return value
        try:
            return CommandObservability.model_validate(value)
        except ValidationError:
            return None


class MessageInput(BaseModel):
    role: Literal["user"] = "user"
    parts: list[MessagePart]

    @classmethod
    def from_content(cls, content: Sequence["ContentBlock"]) -> Self:
        """Translate Harness content blocks into Workflow message parts.

        A bridge for the remote transport, whose Turn start and steer still send ``type=message``
        in the Nuage message shape.

        Raises ``TypeError`` for a block kind this message contract cannot carry, and
        ``ValidationError`` for a value it refuses, such as a non-image data URI. Fields the
        Workflow message has no slot for (image alt text, resource link title, description and
        size) are dropped.
        """

        parts: list[MessagePart] = []
        for block in content:
            if block.type == "text":
                parts.append(MessagePartText(text=block.text))
            elif block.type == "image":
                parts.append(MessagePartImage(image_url=block.uri))
            elif block.type == "resource_link":
                parts.append(MessagePartResourceLink(uri=block.uri, name=block.name, mime_type=block.media_type))
            else:
                raise TypeError(f"the Session Workflow message contract cannot carry {type(block).__name__}")
        return cls(parts=parts)


# Identifies commands sent by the Agents SDK, independently of application routing
# and internal-service authentication. SDK commands must not inherit the VCW source.
AGENTS_SDK_COMMAND_SOURCE: Final = "agents_sdk"

# Canonical set of MessageCommand sources. The field is still typed `str` during
# the P1.1 observation phase: any value outside this set is logged via
# `_observe_message_source` so we can spot stragglers before tightening to a
# `Literal[...]` in a follow-up PR.
CANONICAL_MESSAGE_SOURCES = frozenset(
    {
        "vibe_code_web",
        "vibe_code_cli",
        "slack",
        "slack_connector",
        "github",
        "linear",
        "notion",
        "cloud_test",
        "vibe_bot",
        AGENTS_SDK_COMMAND_SOURCE,
    }
)
_seen_message_source_violations: set[str] = set()


def require_canonical_source(source: str) -> str:
    """Refuse a ``source`` outside ``CANONICAL_MESSAGE_SOURCES`` in an HTTP request body."""

    # A new contract starts strict: tightening the accepted products later would break callers.
    if source not in CANONICAL_MESSAGE_SOURCES:
        raise ValueError(f"source must be one of {sorted(CANONICAL_MESSAGE_SOURCES)}")
    return source


# The surface that sent a message, such as ``vibe_code_web`` or ``slack``, as an HTTP request names it.
# The Harness params have no such field.
type CommandSource = Annotated[str, AfterValidator(require_canonical_source)]


class MessageCommand(BaseModel):
    type: Literal["message"] = "message"
    command_id: UUID | None = None
    source: str
    message: MessageInput
    metadata: CommandMetadata | None = None
    context: MessageContext | None = None
    expected_turn_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # The Session API ``OutputType`` as JSON, for the Turn this message starts. A plain dict,
    # because this package imports no Harness module; the worker validates it. The controller
    # refuses it together with ``expected_turn_id``.
    output_type: dict[str, JsonValue] | None = Field(default=None, exclude_if=lambda value: value is None)

    @field_validator("source", mode="before")
    @classmethod
    def _observe_message_source(cls, v: object) -> object:
        """Observation step before tightening ``source`` to a ``Literal``.

        Logs a single warning per process per out-of-canonical value seen, so
        the soak signal stays usable even when Temporal replays the same
        signal payload many times. The warning is best-effort and may still
        double-fire across worker restarts — acceptable for observation
        purposes.
        """
        if isinstance(v, str) and v not in CANONICAL_MESSAGE_SOURCES and v not in _seen_message_source_violations:
            _seen_message_source_violations.add(v)
            logger.warning(
                "message_command.source.out_of_canonical_set",
                source=v,
                canonical=sorted(CANONICAL_MESSAGE_SOURCES),
            )
        return v


class CallbackResultAnswer(BaseModel):
    question: str
    answer: str | None = None
    selected: list[str] = Field(default_factory=list)


class CallbackResultTaskOutput(BaseModel):
    status: Literal["running", "failed", "completed", "canceled"] | str = "completed"
    value: JsonValue = Field(default_factory=dict)
    error: str | None = None
    # Client tool answers only. Blocks are Session content blocks in JSON form; the worker
    # validates them. A control plane without these fields drops them and the model sees value.
    # Unset fields stay off the wire so a deployed controller sees the payload it knows.
    content: list[JsonObject] | None = Field(default=None, exclude_if=lambda value: value is None)
    is_error: bool = Field(default=False, exclude_if=lambda value: not value)
    meta: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)


class CallbackResultTaskState(BaseModel):
    id: str = ""
    input: JsonValue = Field(default_factory=dict)
    output: CallbackResultTaskOutput = Field(default_factory=CallbackResultTaskOutput)
    history: list[JsonValue] = Field(default_factory=list)


class CallbackResultEventPayload(BaseModel):
    task_id: str = ""
    result: CallbackResultTaskState = Field(default_factory=CallbackResultTaskState)


class CallbackResultPayload(BaseModel):
    type: Literal["task_result"] = "task_result"
    payload: CallbackResultEventPayload = Field(default_factory=CallbackResultEventPayload)

    @classmethod
    def completed(
        cls,
        *,
        task_id: UUID | str = "",
        value: JsonValue = None,
        input: JsonValue = None,
    ) -> "CallbackResultPayload":
        task_id_text = str(task_id) if task_id else ""
        return cls(
            payload=CallbackResultEventPayload(
                task_id=task_id_text,
                result=CallbackResultTaskState(
                    id=task_id_text,
                    input={} if input is None else input,
                    output=CallbackResultTaskOutput(
                        status="completed",
                        value={} if value is None else value,
                    ),
                    history=[],
                ),
            )
        )


class CallbackResultCommand(BaseModel):
    type: Literal["callback_result"] = "callback_result"
    command_id: UUID | None = None
    callback_id: UUID
    result: CallbackResultPayload


class IntegrationEventPayload(BaseModel, Generic[IntegrationEventBodyT]):
    integration_id: str | None = None
    external_event_id: str
    routing_keys: list[str]
    body: IntegrationEventBodyT


class IntegrationEventCommand(BaseModel, Generic[IntegrationEventBodyT]):
    type: Literal["integration_event"] = "integration_event"
    command_id: UUID | None = None
    source: str
    event: IntegrationEventPayload[IntegrationEventBodyT]


class SystemCommand(BaseModel):
    type: Literal["system"] = "system"
    command_id: UUID | None = None
    action: Literal["resume", "retry", "stop", "interrupt"]
    reason: str | None = None
    expected_turn_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # The Session limit behind a control-plane stop, such as a parent ending at its limit. A plain
    # string so an older reader still parses a cause it has no member for.
    cause: str | None = Field(default=None, exclude_if=lambda value: value is None)


class SessionCommandVerdictReason(StrEnum):
    """Why the Session answered a compare-and-set, a Start or a message or callback Update the way it did.

    Defined once, on the wire, because the Workflow sets these and the control plane routes
    on them from a separately versioned package. The field itself stays a plain string so an
    older reader still parses a reason it has no member for.

    ``admit_command`` has no verdict to answer with: it refuses with ``SESSION_CONTINUING`` or
    ``SESSION_NOT_ACCEPTING_COMMANDS`` as its error message, which the Workflows API passes on
    as the detail of its 422.
    """

    STALE_TURN = "stale_turn"
    # A Start the Session refused because a Turn is already running. Nothing was applied, and
    # ``active_turn_id`` names the Turn running when the verdict was read. A Start refused by
    # this Update is not kept for its id, so the same id may be retried once that Turn ends. A
    # legacy-protocol Session keeps the refusal of a Start it first got by signal, so that id is
    # refused again. An empty ``active_turn_id`` is not expected on Session v1, where the id is
    # read right after the refusal: on an empty one, retry with a new id, which is always safe.
    TURN_ACTIVE = "turn_active"
    ALREADY_OBSERVED = "already_observed"
    SESSION_CONTINUING = "session_continuing"
    # Only on ``send_message`` and the instructions Updates: the run closed for Continue-As-New
    # while the message or change waited, and the next run admits it. A retry with the same key
    # gets its answer.
    MESSAGE_CARRIED_OVER = "message_carried_over"
    SESSION_NOT_ACCEPTING_COMMANDS = "session_not_accepting_commands"
    INTAKE_OVERLOADED = "intake_overloaded"
    # The command alone exceeds the intake's byte budget, so no retry of it can succeed.
    MESSAGE_TOO_LARGE = "message_too_large"
    WORKFLOW_RUNTIME_DISABLED = "workflow_runtime_disabled"
    UNREADABLE_VERDICT = "unreadable_verdict"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    SESSION_BUSY = "session_busy"
    MESSAGE_REJECTED = "message_rejected"
    # Only on a message or instructions Update: the Session could not publish a history row while
    # it took the message or change. The outcome is unknown: a retry with the same command id
    # replays it and publishes the row.
    RECEIPT_UNPUBLISHED = "receipt_unpublished"
    # Only on ``submit_callback_result`` and ``deliver_callback_event``: the callback closed without
    # an answer (it timed out or was withdrawn) or with another one, so this answer changed nothing.
    CALLBACK_SETTLED = "callback_settled"
    # Only on ``submit_callback_result`` and ``deliver_callback_event``: the Session holds no
    # callback with this id.
    CALLBACK_UNKNOWN = "callback_unknown"
    # Only on ``submit_callback_result`` and ``deliver_callback_event``: the answer does not fit the
    # callback, such as an approval answered with an error, or the card's outbound does not take the
    # click as an answer. The callback stays open for another answer.
    CALLBACK_REJECTED = "callback_rejected"
    # Only on an instructions Update: the Session refused the change, such as instructions that do
    # not fit the room it gives them, and applied nothing. ``message`` carries the Harness's words.
    INSTRUCTIONS_REJECTED = "instructions_rejected"
    # Only on an instructions Update: the Session is a subagent's, which takes no instructions, as
    # it takes no client message. Same code as the Session API's 403 for a client command there.
    CHILD_SESSION_COMMAND_REFUSED = "child_session_command_refused"


class SessionCommandVerdict(BaseModel):
    """Whether the Session accepted one compare-and-set command, one Start, one callback answer, or
    one instructions change.

    Returned by the ``submit_command_for_verdict``, ``submit_callback_result`` and instructions
    Updates. A command carrying an ``expected_turn_id`` names the Turn the caller believes is
    running, and a Start (a message naming no Turn) claims that none is; the Session is the only
    authority on that, so it answers here rather than through an event. ``accepted`` is a real boolean: an unaccepted
    command was never applied.
    """

    accepted: bool
    reason: str | None = None
    active_turn_id: str | None = None
    # Only with ``CALLBACK_REJECTED`` or ``INSTRUCTIONS_REJECTED``: why the answer or change does
    # not fit, in the Harness's words, for the caller. None from a worker older than this field.
    message: str | None = None


# Workflow Update that starts a Turn or steers the running one with an ``update_inputs.SendMessageInput``.
SEND_MESSAGE_UPDATE_NAME: Final = "send_message"
# Workflow Update that starts a Turn, only while none runs, with an ``update_inputs.StartTurnInput``.
START_TURN_UPDATE_NAME: Final = "start_turn"
# Workflow Update that steers the named Turn, only while it is active, with an ``update_inputs.SteerTurnInput``.
STEER_TURN_UPDATE_NAME: Final = "steer_turn"
# Workflow Update that sets the instructions held under one key with an
# ``update_inputs.UpsertInstructionsInput``, and returns a ``SessionCommandVerdict``.
UPSERT_INSTRUCTIONS_UPDATE_NAME: Final = "upsert_instructions"
# Workflow Update that removes the instructions held under one key with an
# ``update_inputs.DeleteInstructionsInput``, and returns a ``SessionCommandVerdict``.
DELETE_INSTRUCTIONS_UPDATE_NAME: Final = "delete_instructions"
# Workflow Update that answers one callback with a Harness Session ``CallbackResult``, whose
# ``callback_id`` is the public callback id, and returns a ``SessionCommandVerdict``.
SUBMIT_CALLBACK_RESULT_UPDATE_NAME: Final = "submit_callback_result"
# Workflow Update that delivers one event to one of the agent's inbounds with an
# ``inbound.InboundEventDelivery``, and returns nothing once the inbound's handler ran and the prompt it sent
# was admitted, or the event dropped (see ``inbound``). It fails with ``INBOUND_HANDLER_FAILED`` when the
# handler failed on every attempt. The agents controller's router sends it to the Session
# that holds the event's key, after starting that Session when none does. It refuses an ``inbound_id`` the Session
# does not hold (neither declared by its agent nor one of its own) with ``INBOUND_NOT_DECLARED``, from its validator,
# or from its handler while a run starts, and its validator refuses an event the Session already handled with
# ``INBOUND_EVENT_ALREADY_HANDLED``. Each refusal or failure is an ``ApplicationError`` whose
# message is one of the constants below, or a ``SessionCommandVerdictReason`` for an event to deliver again later,
# and whose type is ``INBOUND_EVENT_REFUSED`` (the validator's refusals), ``INBOUND_HANDLER_FAILED`` or
# ``COMMAND_UPDATE_REFUSED`` (the reasons). The Workflows API answers each with a 422 (WF_1002) whose validation
# error's ``msg`` is the type, a colon and a space, then the message, such as
# ``"INBOUND_EVENT_REFUSED: inbound_event_already_handled"``: read the message after the type.
DELIVER_INBOUND_EVENT_UPDATE_NAME: Final = "deliver_inbound_event"
# The message ``deliver_inbound_event`` refuses an event with when the Session holds no inbound with its
# ``inbound_id``, such as a Session run by the old worker of a redeploy that added the inbound, or one that removed its
# own inbound. The validator runs before the Update is accepted, so the event stays out of the Session's history;
# while a run starts, the handler refuses it instead, once accepted. The
# Workflows API answers the refusal with a 422 (WF_1002) whose validation error's ``msg`` is
# ``"INBOUND_EVENT_REFUSED: inbound_not_declared"``. The controller only routes the inbounds the agent's last serve
# or deploy declared, so it reads the refusal as a worker older than that declaration (the old worker of a redeploy)
# and delivers the event again later, within the event's delivery budget.
INBOUND_NOT_DECLARED: Final = "inbound_not_declared"
# The message the ``deliver_inbound_event`` validator refuses an event with when the Session already handled the
# same ``(inbound_id, dedup_key)`` and its handler did not fail, such as a second delivery after the first outlasted
# its call: the event was delivered, and the refusal keeps the second delivery's body out of the Session's history.
# The Workflows API answers it with a 422 (WF_1002) whose ``msg`` is
# ``"INBOUND_EVENT_REFUSED: inbound_event_already_handled"``: the controller reads it as delivered.
INBOUND_EVENT_ALREADY_HANDLED: Final = "inbound_event_already_handled"
# The message the ``deliver_inbound_event`` Update fails with, after it was accepted, when the inbound's handler
# raised or timed out on every attempt, or refused the event, such as a body that is not of its body type. The
# event counts as handled, and the router reads the failure as permanent: nothing retries it. A later delivery of
# the event, or one that waited for the first, fails with it too, since the router may have cut the first one's
# call before it answered. The Workflows API answers it with a 422 (WF_1002) whose ``msg`` is
# ``"INBOUND_HANDLER_FAILED: inbound_handler_failed"``. A handler that returns without a prompt drops its event,
# and the Update answers.
INBOUND_HANDLER_FAILED: Final = "inbound_handler_failed"
# The ``ApplicationError`` types of the Session's answers above, which the Workflows API puts before the message:
# ``INBOUND_EVENT_REFUSED`` for a refusal no retry fixes (``INBOUND_NOT_DECLARED``, ``INBOUND_EVENT_ALREADY_HANDLED``,
# a body that is not of the inbound's body type), ``INBOUND_HANDLER_FAILED`` for ``INBOUND_HANDLER_FAILED``, and
# ``COMMAND_UPDATE_REFUSED`` for an Update the Session refuses for its state, whose message is the
# ``SessionCommandVerdictReason`` value. The worker raises them and the controller reads them.
INBOUND_EVENT_REFUSED_ERROR_TYPE: Final = "INBOUND_EVENT_REFUSED"
INBOUND_HANDLER_FAILED_ERROR_TYPE: Final = "INBOUND_HANDLER_FAILED"
COMMAND_UPDATE_REFUSED_ERROR_TYPE: Final = "COMMAND_UPDATE_REFUSED"
# Workflow Update that adds one inbound to the Session's own, with a ``session_inbounds.WorkerSessionInbound``, and
# returns a ``session_inbounds.AddSessionInboundResult``: the inbound's id, or a refusal. A tool or a hook of the
# Session sends it to its own Workflow.
ADD_SESSION_INBOUND_UPDATE_NAME: Final = "add_session_inbound"
# Workflow Update that removes one of the Session's own inbounds, or the agent inbound it was started for, with a
# ``session_inbounds.RemoveSessionInboundInput``, and returns a ``session_inbounds.RemoveSessionInboundResult``.
REMOVE_SESSION_INBOUND_UPDATE_NAME: Final = "remove_session_inbound"
# Workflow query that takes nothing and returns the ids of the Session's inbounds as a ``list[str]``: the agent
# inbound it was started for first, unless it removed it, then its own in the order it added them.
LIST_SESSION_INBOUNDS_QUERY_NAME: Final = "list_session_inbounds"
# Workflow Update that adds one outbound to the Session's, with a ``session_outbounds.WorkerOutbound``, and returns a
# ``session_outbounds.AddSessionOutboundResult``: the outbound's id, or a refusal. A tool or a hook of the Session sends
# it to its own Workflow, as it sends ``remove_session_outbound`` and ``set_session_outbounds``.
ADD_SESSION_OUTBOUND_UPDATE_NAME: Final = "add_session_outbound"
# Workflow Update that removes one of the Session's outbounds, the agent's included, with a
# ``session_outbounds.RemoveSessionOutboundInput``, and returns a ``session_outbounds.RemoveSessionOutboundResult``.
REMOVE_SESSION_OUTBOUND_UPDATE_NAME: Final = "remove_session_outbound"
# Workflow Update that replaces the Session's outbounds, with a ``session_outbounds.SetSessionOutboundsInput``, and
# returns a ``session_outbounds.SetSessionOutboundsResult``.
SET_SESSION_OUTBOUNDS_UPDATE_NAME: Final = "set_session_outbounds"
# Workflow query that takes nothing and returns the Session's outbounds as a
# ``list[session_outbounds.SessionOutboundListing]``, in order.
LIST_SESSION_OUTBOUNDS_QUERY_NAME: Final = "list_session_outbounds"
# Workflow Update the controller's router sends with a click on a card an outbound posted, with a
# ``session_outbounds.CallbackEventDelivery``, and that returns a ``SessionCommandVerdict``.
DELIVER_CALLBACK_EVENT_UPDATE_NAME: Final = "deliver_callback_event"
# How long the Update holds a message while the Session is busy before answering busy, under the
# Workflows API's 20 s Update RPC timeout. Startup and queueing behind earlier messages are not
# bounded: a caller that times out retries the same idempotency key, and its receipt answers.
# Remote clients size their busy cut-off on their own copy, so the Worker and the client should
# change it together.
SEND_MESSAGE_BUSY_WAIT_SECONDS: Final = 10.0


class SessionMessageVerdict(BaseModel):
    """Whether the Session accepted one message, and which Turn it joined.

    Returned by the ``send_message``, ``start_turn`` and ``steer_turn`` Updates. An accepted
    message started or steered the Turn named by ``turn_id``, and ``message_entry_id`` names its
    history entry. A refused message was not applied. A message the Session admitted stays
    accepted while the Session stops, with the Turn that it started or joined.
    ``reason`` carries a ``SessionCommandVerdictReason`` value. ``session_busy`` means the
    same message can be retried later; ``message_rejected`` means the Session refused this
    message and will refuse it again. A start refused with ``turn_active`` names the running
    Turn in ``active_turn_id``. A ``message_rejected`` verdict for a Turn format the Session
    refused carries the Harness rejection code in ``code`` (``output_type_mismatch``) and its
    words in ``message``; an older Worker leaves both out.
    ``steered`` is True when an accepted message joined the running Turn and False when it
    started its Turn. An older Worker leaves it out. An accepted message of context only names
    no entry, and names the Turn it started or steered; it names none when it waits for the
    next Turn.
    """

    accepted: bool
    message_entry_id: str | None = None
    turn_id: str | None = None
    reason: str | None = None
    steered: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    active_turn_id: str | None = None
    code: str | None = Field(default=None, exclude_if=lambda value: value is None)
    message: str | None = Field(default=None, exclude_if=lambda value: value is None)


class AgentConfiguration(BaseModel):
    """What a Session's start request set for its agent, as the control plane stores it with the Session.

    A row outlives the code that wrote it, and a control plane of another release reads it: the Session's
    ``agent`` is kept as the caller sent it, and only a resurrection parses it. The settings that every
    release reads are also written flat, for a control plane that predates ``agent``.
    """

    # Deprecated: only Nuage reads it. A Session of an Agents SDK agent sets `agent.connectors`. Remove with Nuage.
    toolsets: list[ToolsetInput]
    agent: dict[str, JsonValue] | None = Field(default=None, exclude_if=lambda value: value is None)
    """The Session's ``agent`` as its caller sent it."""
    additional_instructions: str = Field(default="", exclude_if=lambda value: value == "")
    model: str | None = Field(default=None, exclude_if=lambda value: value is None)
    reasoning_effort: ReasoningEffort | None = Field(default=None, exclude_if=lambda value: value is None)
    environment: dict[str, JsonValue] | None = Field(default=None, exclude_if=lambda value: value is None)
    """``agent.environment``, written only when it holds nothing but ``header_bindings``."""

    @classmethod
    def unspecified(cls) -> Self:
        return cls(toolsets=[])


SessionWorkflowCommand = Annotated[
    MessageCommand | CallbackResultCommand | IntegrationEventCommand | SystemCommand,
    Field(discriminator="type"),
]


__all__ = [
    "ADD_SESSION_INBOUND_UPDATE_NAME",
    "ADD_SESSION_OUTBOUND_UPDATE_NAME",
    "AGENTS_SDK_COMMAND_SOURCE",
    "AgentConfiguration",
    "CANONICAL_MESSAGE_SOURCES",
    "DELETE_INSTRUCTIONS_UPDATE_NAME",
    "DELIVER_CALLBACK_EVENT_UPDATE_NAME",
    "DELIVER_INBOUND_EVENT_UPDATE_NAME",
    "INBOUND_EVENT_ALREADY_HANDLED",
    "INBOUND_HANDLER_FAILED",
    "INBOUND_HANDLER_FAILED_ERROR_TYPE",
    "INBOUND_EVENT_REFUSED_ERROR_TYPE",
    "COMMAND_UPDATE_REFUSED_ERROR_TYPE",
    "INBOUND_NOT_DECLARED",
    "LIST_SESSION_INBOUNDS_QUERY_NAME",
    "LIST_SESSION_OUTBOUNDS_QUERY_NAME",
    "MESSAGE_CONTEXT_MAX_LENGTH",
    "REMOVE_SESSION_INBOUND_UPDATE_NAME",
    "REMOVE_SESSION_OUTBOUND_UPDATE_NAME",
    "SEND_MESSAGE_BUSY_WAIT_SECONDS",
    "SEND_MESSAGE_UPDATE_NAME",
    "SET_SESSION_OUTBOUNDS_UPDATE_NAME",
    "START_TURN_UPDATE_NAME",
    "STEER_TURN_UPDATE_NAME",
    "SUBMIT_CALLBACK_RESULT_UPDATE_NAME",
    "UPSERT_INSTRUCTIONS_UPDATE_NAME",
    "CallbackResultAnswer",
    "CallbackResultCommand",
    "CallbackResultEventPayload",
    "CallbackResultPayload",
    "CallbackResultTaskOutput",
    "CallbackResultTaskState",
    "CommandMetadata",
    "CommandObservability",
    "CommandSource",
    "IntegrationEventCommand",
    "IntegrationEventPayload",
    "JsonObject",
    "McpAppMessageContextEntry",
    "McpAppMessageContextSource",
    "MessageCommand",
    "MessageContext",
    "MessageContextSource",
    "MessageInput",
    "MessagePart",
    "MessagePartForm",
    "MessagePartImage",
    "MessagePartResourceLink",
    "MessagePartText",
    "SessionCommandVerdict",
    "SessionCommandVerdictReason",
    "SessionMessageVerdict",
    "SessionWorkflowCommand",
    "SystemCommand",
    "require_canonical_source",
]
