"""Pydantic boundary models for the vibe_agents sessions HTTP API.

These mirror ``vibe_agents/api/schemas/session.py`` field-for-field, but command
sources default to the SDK's origin rather than the server's VCW default. They
are intentionally separate from the workflow contract types in
``mistralai.vibe_agents.session_workflow.*``: the workflow types describe
the runtime contract a workflow implements; these describe the wire
format of the control-plane HTTP API.
"""

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    PrivateAttr,
    StringConstraints,
    ValidatorFunctionWrapHandler,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from mistralai.vibe.harness.app_server.session.file_metadata import MAX_UPLOAD_BYTES
from mistralai.vibe.harness.app_server.session.models.content import ResourceLinkContentBlock
from mistralai.vibe.harness.runtime.agents.commands import SESSION_FAILED_ERROR_CODE
from mistralai.vibe.harness.session_values import (
    EXPERIMENTAL,
    CancelledTermination,
    CompletedTermination,
    EncryptedValue,
    FailedTermination,
    ProtocolError,
    Termination,
)
from mistralai.vibe_agents._internal.replay_safe_logging import get_logger
from mistralai.vibe_agents._internal.wire_models import ForwardCompatibleModel
from mistralai.vibe_agents.agents_client.must_understand import MustUnderstand
from mistralai.vibe_agents.session_workflow import (
    AGENTS_SDK_COMMAND_SOURCE,
    CallbackResultPayload,
    CommandMetadata,
    JsonObject,
    MessageInput,
    Principal,
    SessionAgentCustomization,
    SessionStartChannelsInput,
    SessionWorkflowCommand,
    SessionWorkflowSubscription,
    ToolsetInput,
)
from mistralai.vibe_agents.session_workflow.session_inbounds import no_session_channels
from mistralai.vibe_agents.uploads import UploadName

logger = get_logger(__name__)

# Idempotency key of the control-plane requests (session start, message send), shared with the
# controller schemas. Any string is accepted, but callers should send a UUID (or a similar random value), as the IETF
# Idempotency-Key draft suggests: a predictable key can collide with the same caller's other requests.
IdempotencyKey = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=256)]


class _APIModel(ForwardCompatibleModel):
    # ``populate_by_name`` keeps validation symmetric with the server schema,
    # which uses ``serialization_alias`` (server accepts both forms). Without
    # it, a Python caller passing the snake_case kwarg for an aliased field
    # would hit a misleading ``Field required: <alias>`` error.
    model_config = ConfigDict(populate_by_name=True)


class _OpenStrEnum(StrEnum):
    """A server enum whose values a newer server may extend.

    An unknown string reads as the subclass's ``UNKNOWN`` member. A subclass without ``UNKNOWN`` refuses it.
    """

    @classmethod
    def _missing_(cls, value: object) -> Self | None:
        if not isinstance(value, str):
            return None
        logger.debug("Reading unknown enum value", enum=cls.__name__, value=value)
        return cls.__members__.get("UNKNOWN")


class SessionProtocol(StrEnum):
    """Session event format, chosen once at creation and immutable thereafter."""

    LEGACY_TASK_PROTOCOL = "legacy_task_protocol"
    SESSION_V1 = "session_v1"


class StartAgentSessionRequest(_APIModel):
    # FIXME(slack-legacy): mirrors the server-owned workflow binding while
    # legacy Slack and Slack Connector coexist. Public SDK calls intentionally
    # omit it, and generated request schemas should not advertise it.
    initial_command_workflow_integration_id: SkipJsonSchema[None] = Field(default=None, exclude=True)
    idempotency_key: IdempotencyKey
    agent_name: str | None = None
    # The agent version to start on, instead of the one ``agent_name`` resolves to. Sent only to a controller that
    # lists ``non_default_agents``. Marked: a controller that checks must-understand refuses it; one that predates
    # must-understand drops it, gets no ``agent_name``, and starts the application's default agent.
    agent_id: Annotated[UUID | None, MustUnderstand()] = Field(default=None, exclude_if=lambda value: value is None)
    agent: SessionAgentCustomization | None = Field(default=None, exclude_if=lambda value: value is None)
    initial_command: SessionWorkflowCommand | None = None
    app_context: JsonObject | None = None
    initial_subscriptions: list[SessionWorkflowSubscription] = Field(default_factory=list)
    # Read only by the Vibe Code web Workflow; SDK Sessions take their idle limit from worker
    # configuration. Kept off the generated schema so the SDK does not advertise it.
    inactive_timeout_seconds: SkipJsonSchema[float | None] = Field(
        default=None, gt=0.0, exclude_if=lambda value: value is None
    )
    toolsets: list[ToolsetInput] = Field(default_factory=list)
    session_protocol: SessionProtocol | None = None
    # Harness Session inputs keyed by input ID: fixed for the Session
    # lifetime, delivered only to declared tool/hook consumers, never visible
    # to the model.
    session_inputs: JsonObject | None = None
    # Harness ``InitialTurn`` as JSON at the control-plane boundary. Left out when unset:
    # a control plane that predates the field refuses it.
    initial_turn: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)
    # Experimental: the Session's own inbounds and outbounds from its start, as worker forms the control plane passes
    # to the Session without reading them. Marked: a control plane that drops them would start a Session that never
    # gets their events, or never posts to them. Left out when None or when it lists neither, so every other start
    # keeps its body and its fingerprint.
    # The mark only protects a start sent through ``must_understand_request``, as ``create_session`` sends it.
    channels: Annotated[SessionStartChannelsInput | None, MustUnderstand()] = Field(
        default=None, exclude_if=no_session_channels
    )
    # Encrypted Sessions (experimental). Left out when unset. Marked: a control plane that predates them ignores
    # the field and would start a plain Session. The two sealed fields below go only with it, so one mark covers them.
    content_encrypted: Annotated[bool, MustUnderstand()] = Field(
        default=False, exclude_if=lambda value: not value, json_schema_extra=EXPERIMENTAL
    )
    encrypted_session_inputs: EncryptedValue | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )
    encrypted_additional_instructions: EncryptedValue | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )


class AgentSessionStatus(_OpenStrEnum):
    """A session's product status, as the server reports it.

    ``UNKNOWN`` stands for a status a newer server reports and this SDK does not know.
    Readers treat it as a live session unless its row carries a ``termination``; a non-string status is
    still rejected.
    """

    STARTING = "starting"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    TERMINATED = "terminated"
    UNKNOWN = "unknown"


class SessionToolset(_APIModel):
    """A toolset as a session response reports it.

    The read-side counterpart of ``ToolsetInput``, which stays strict because it checks
    what a client sends. ``type`` is ``"connector"`` today and is kept as a plain string,
    so a toolset type or field from a newer server does not fail the response.
    """

    type: str
    id: UUID | None = None
    name: str | None = None


class SessionAgentConfiguration(_APIModel):
    """The agent configuration a session response reports.

    The read-side counterpart of ``AgentConfiguration``. ``reasoning_effort`` is kept as
    a plain string for the same reason as ``SessionToolset.type``.
    """

    toolsets: list[SessionToolset] = Field(default_factory=list)
    additional_instructions: str = ""
    model: str | None = None
    reasoning_effort: str | None = None


class AgentSessionResponse(_APIModel):
    agent_session_id: UUID
    parent_session_id: UUID | None = None
    root_session_id: UUID | None = None
    agent_path: str | None = None
    config_name: str | None = None
    application_id: UUID
    application_name: str
    agent_id: UUID
    # The patched agent the Session runs when its `agent=` changes its agent's settings; `agent_id` stays the agent
    # it started on. `Agent.load_from(agent_id=...)` takes it.
    patched_agent_id: UUID | None = None
    agent_name: str
    agent_configuration: SessionAgentConfiguration = Field(default_factory=SessionAgentConfiguration)
    status: AgentSessionStatus
    error: str | None = None
    generated_title: str | None = Field(default=None, max_length=255)
    title: str | None = Field(default=None, max_length=255)
    archived_at: datetime | None = None
    principal: Principal
    workflow_name: str
    deployment_name: str
    app_context: JsonObject | None = None
    # The control plane's record of how the Session ended; `cause` names the Session limit that
    # stopped it.
    terminal_output: JsonObject | None = None
    # How the Session ended, as the control plane's `session_updated` events carry it, or read from the
    # status for a row from an older control plane; an outcome this SDK does not know reads as an
    # `UnknownTermination`. None while the Session runs.
    termination: Termination | None = None
    # Defaulted, not required: a control plane older than this field still answers without it, and
    # every session it knows about predates Session v1.
    session_protocol: SessionProtocol = SessionProtocol.LEGACY_TASK_PROTOCOL
    content_encrypted: bool = Field(default=False, json_schema_extra=EXPERIMENTAL)
    last_event_insert_seq: int
    created_at: datetime
    updated_at: datetime
    _status_text: str | None = PrivateAttr(default=None)

    @property
    def has_ended(self) -> bool:
        """True once the row carries a ``termination``, whatever its status, a status this SDK does not know included.

        A row from a control plane older than that field gets its termination from its status when parsed.
        """
        return self.termination is not None

    @property
    def status_text(self) -> str:
        """The status as the server sent it: for ``UNKNOWN``, the status this SDK does not know."""
        if self.status is AgentSessionStatus.UNKNOWN and self._status_text is not None:
            return self._status_text
        return self.status.value

    @model_validator(mode="wrap")
    @classmethod
    def _keep_status_text(cls, value: Any, handler: ValidatorFunctionWrapHandler) -> "AgentSessionResponse":
        response: AgentSessionResponse = handler(value)
        status = value.get("status") if isinstance(value, dict) else None
        if response.status is AgentSessionStatus.UNKNOWN and isinstance(status, str):
            response._status_text = status
        return response

    @model_validator(mode="after")
    def _termination_from_an_older_controller(self) -> Self:
        # TODO: delete when Mistral AI Suite 2026.11 support ends; every control plane still
        # supported then sends `termination`. An older one sends only the status, so read its outcome from it.
        # Filled when parsed, not on each read: every reader of `termination` gets one value, whichever
        # control plane sent the row.
        if self.termination is None:
            self.termination = _termination_from_status(self)
        return self


def _termination_from_status(row: AgentSessionResponse) -> Termination | None:
    match row.status:
        case AgentSessionStatus.COMPLETED:
            return CompletedTermination()
        case AgentSessionStatus.FAILED:
            return FailedTermination(
                error=ProtocolError(code=SESSION_FAILED_ERROR_CODE, message=row.error or "Session failed")
            )
        case AgentSessionStatus.TERMINATED:
            cause = (row.terminal_output or {}).get("cause")
            return CancelledTermination(reason=row.error, cause=cause if isinstance(cause, str) else None)
        case _:
            return None


class _CatalogScopeInput(_APIModel):
    # The client builds a scope and sends it as query parameters; it never reads one.
    model_config = ConfigDict(extra="forbid")


class RootsScopeInput(_CatalogScopeInput):
    scope: Literal["roots"] = "roots"


class DirectChildrenScopeInput(_CatalogScopeInput):
    scope: Literal["direct_children"] = "direct_children"
    parent_session_id: UUID


class TreeScopeInput(_CatalogScopeInput):
    scope: Literal["tree"] = "tree"
    root_session_id: UUID


type SessionCatalogScopeInput = Annotated[
    RootsScopeInput | DirectChildrenScopeInput | TreeScopeInput, Field(discriminator="scope")
]


class ListSessionsResult(_APIModel):
    items: list[AgentSessionResponse]
    next_cursor: str | None = Field(default=None, alias="next")


class RenameSessionRequest(_APIModel):
    title: str | None = Field(max_length=255)


class ArchiveSessionRequest(_APIModel):
    archived: bool


class InitialTurnResponse(_APIModel):
    """A start's initial Turn, only its ID, chosen by the control plane."""

    id: str


class StartAgentSessionResponse(_APIModel):
    agent_session: AgentSessionResponse
    # Present only when the start carried initial_turn.
    initial_turn: InitialTurnResponse | None = None


class ObservedControllerEventResponse(_APIModel):
    sequence: str
    event: dict[str, Any]


class SessionEventsHistoryResponse(_APIModel):
    events: list[ObservedControllerEventResponse]
    next_cursor: str | None = Field(alias="nextCursor")


class SubmitAgentMessageRequest(_APIModel):
    type: Literal["message"] = "message"
    command_id: UUID
    source: str = AGENTS_SDK_COMMAND_SOURCE
    message: MessageInput
    metadata: CommandMetadata | None = None
    expected_turn_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # The Session API ``OutputType`` as JSON, for the Turn this message starts. A plain dict,
    # because importing this module must not import the Harness. Omitted when None, so a request
    # without an output type is the same as before this field.
    output_type: dict[str, JsonValue] | None = Field(default=None, exclude_if=lambda value: value is None)


class InterruptAgentSessionRequest(_APIModel):
    type: Literal["interrupt_session"] = "interrupt_session"
    command_id: UUID
    source: str = AGENTS_SDK_COMMAND_SOURCE
    reason: str = "interrupt requested"
    expected_turn_id: str


class CancelAgentSessionRequest(_APIModel):
    type: Literal["cancel_session"] = "cancel_session"
    command_id: UUID
    source: str = AGENTS_SDK_COMMAND_SOURCE
    reason: str = "cancel requested"


class SubmitAgentMessageResponse(_APIModel):
    agent_session_id: UUID
    command_id: UUID


class SubmitCallbackResultRequest(_APIModel):
    result: CallbackResultPayload


class SubmitCallbackResultResponse(_APIModel):
    agent_session_id: UUID
    callback_id: UUID


class RequestUploadRequest(_APIModel):
    """Reserve an upload of one file; its bytes follow in a content PUT.

    The upload belongs to the caller until a message attaches it to a Session. The
    ``idempotency_key`` names the upload: a repeated key returns the first reservation, whatever
    its name, type and size.
    """

    name: UploadName
    mime_type: str = Field(min_length=1, max_length=255)
    size_bytes: int = Field(ge=1, le=MAX_UPLOAD_BYTES)
    idempotency_key: IdempotencyKey


class RequestUploadResponse(_APIModel):
    """The upload reservation and its draft expiry; bytes go through this Agents API."""

    upload_id: UUID
    expires_at: datetime


class UploadScanStatus(_OpenStrEnum):
    """The content scan of an upload. ``UNKNOWN`` stands for a status a newer server reports."""

    PENDING = "pending"
    CLEARED = "cleared"
    FLAGGED = "flagged"
    ERROR = "error"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class UploadContentResponse(_APIModel):
    upload_id: UUID
    scan_status: UploadScanStatus
    resource_link: ResourceLinkContentBlock


class ReadUploadResponse(_APIModel):
    """Metadata for a readable upload attached to the requested Session tree."""

    upload_id: UUID
    name: str
    mime_type: str
    size_bytes: int = Field(ge=0)


class OwnedUploadStatus(_OpenStrEnum):
    """Whether a message may link the caller's own upload.

    ``UNKNOWN`` stands for a status added after this SDK version.
    """

    AWAITING_CONTENT = "awaiting_content"
    """The upload was requested, but its bytes are not stored yet."""
    ATTACHABLE = "attachable"
    """A message may link it, also while its scan is pending. Until the scan clears, the recipient's
    ``read_upload`` and ``download_upload`` answer 409 ``upload_scan_pending``, and the recipient retries later."""
    REJECTED = "rejected"
    """Its scan flagged it or failed: no message may link it."""
    UNKNOWN = "unknown"


class OwnedUploadResponse(_APIModel):
    """The caller's own upload, before or after a message attached it to a Session."""

    upload_id: UUID
    name: str
    mime_type: str
    size_bytes: int = Field(ge=0)
    status: OwnedUploadStatus


__all__ = [
    "ReadUploadResponse",
    "AgentSessionResponse",
    "AgentSessionStatus",
    "CancelAgentSessionRequest",
    "UploadContentResponse",
    "InterruptAgentSessionRequest",
    "MAX_UPLOAD_BYTES",
    "ObservedControllerEventResponse",
    "OwnedUploadResponse",
    "OwnedUploadStatus",
    "SessionAgentConfiguration",
    "SessionEventsHistoryResponse",
    "SessionProtocol",
    "RequestUploadRequest",
    "RequestUploadResponse",
    "SessionToolset",
    "StartAgentSessionRequest",
    "StartAgentSessionResponse",
    "SubmitAgentMessageRequest",
    "SubmitAgentMessageResponse",
    "SubmitCallbackResultRequest",
    "SubmitCallbackResultResponse",
    "UploadScanStatus",
]
