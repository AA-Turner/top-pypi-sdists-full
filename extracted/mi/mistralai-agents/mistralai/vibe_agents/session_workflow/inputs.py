"""Session workflow start input and related types."""

from collections.abc import Mapping
from typing import Final, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema

from mistralai.vibe.harness.app_server.session.models.common import EncryptedValue
from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.session_workflow.agent_settings import (
    SessionAgentSettingsPatch,
    session_patch_issues,
    session_refused_settings,
)
from mistralai.vibe_agents.session_workflow.commands import (
    CommandMetadata,
    JsonObject,
    SessionWorkflowCommand,
)
from mistralai.vibe_agents.session_workflow.identity import Principal
from mistralai.vibe_agents.session_workflow.inbound import InboundSessionStart
from mistralai.vibe_agents.session_workflow.providers import normalize_provider_name
from mistralai.vibe_agents.session_workflow.session_inbounds import SessionWorkflowChannels, no_session_channels
from mistralai.vibe_agents.session_workflow.skills import RequestedSkillInput
from mistralai.vibe_agents.session_workflow.toolsets import ToolsetInput

SESSION_ADDITIONAL_INSTRUCTIONS_MAX_LENGTH: Final = 8_000
# The Concurrent Child Turn Limit of a subagent policy that does not set one.
DEFAULT_CONCURRENT_CHILD_TURN_LIMIT: Final = 10
DEFAULT_MAX_SUBAGENT_DEPTH: Final = 2
# Where ``SessionWorkflowStartInput.connector_page_url`` takes a connector's id or name, percent-encoded
# (``quote(value, safe="")``).
CONNECTOR_ID_PLACEHOLDER: Final = "{connector_id}"


class SessionWorkflowSubscription(BaseModel):
    # This is the tolerant SDK boundary: routing/storage code must call
    # require_provider_name before treating a provider as supported.
    provider: str
    routing_key: str

    @field_validator("provider", mode="before")
    @classmethod
    def _normalize_provider(cls, provider: object) -> object:
        return normalize_provider_name(provider)


class SessionAgentCustomization(SessionAgentSettingsPatch):
    """Per-session overrides of an agent's settings: the ``agent=`` of ``Agent.start_session``.

    It takes the arguments of ``agents.Agent(...)`` that are data, with the same names. A setting left
    out keeps the agent's value, ``None`` and unknown keys raise a validation error, and ``agent=`` also
    takes the same keys as a dict. The top level, ``environment`` and ``builtins`` merge key by key with
    the agent's; any other value, such as a list, replaces the agent's. ``additional_instructions`` is
    appended to the instructions. The session's subagents get the same settings.

    ``model``, ``reasoning_effort`` and ``additional_instructions`` work on every agent, and are all that a local
    session takes. A Mistral platform agent (a name with a dot) also takes ``environment.header_bindings``,
    ``auto_compact_threshold``, ``connectors`` and ``skills``. Your own deployed agent takes the first three of
    these and ``instructions``, ``temperature``, ``max_iterations``, ``first_output_timeout_seconds``,
    ``bash_timeout``, ``builtins``, and the lifetime, timeouts, readiness and ``enable_light_sleep`` settings of
    ``environment``, when it runs Agents SDK 1.2.0 or later and the caller may update the agent; the sessions page
    lists them. For any other setting or agent, ``start_session`` raises ``SdkError``, whose message names the
    settings.

    A session cannot change what only the agent's code sets: ``provider``, ``tool_errors``, the author's
    guardrails (``permission_mode``, ``permission_policy``, and ``access``, ``image``, ``setup_script``,
    ``network`` and ``egress`` of ``environment``), what acts with the deployed agent's or the platform's authority
    (``environment.privileged``, ``environment.block_private_ips``, a connector that runs as the
    deployment) or ``mcps``. ``instructions`` holds at most 64,000 characters.

    The control plane stores the settings with the session, so do not put a secret in them. The settings
    apply again on each run of the session: if a redeploy makes the agent refuse them, the run fails.
    """

    # Strict on purpose: a request model the control plane validates. Clients read
    # sessions through forward-compatible models (``_internal.wire_models``) instead.
    model_config = ConfigDict(extra="forbid", frozen=False)

    additional_instructions: str = Field(default="", max_length=SESSION_ADDITIONAL_INSTRUCTIONS_MAX_LENGTH)
    """Text added after the agent's instructions, separated by a blank line. At most 8,000 characters.
    The default, ``""``, adds nothing."""

    @model_validator(mode="before")
    @classmethod
    def _refuse_what_only_the_agent_sets(cls, data: object) -> object:
        # A reason for each such setting, instead of a bare "extra inputs are not permitted".
        if isinstance(data, Mapping) and (issues := session_refused_settings(data)):
            raise ValueError("; ".join(issues))
        return data

    @model_validator(mode="after")
    def _within_session_limits(self) -> Self:
        if issues := session_patch_issues(self):
            raise ValueError("; ".join(issues))
        return self

    def apply_to_instructions(self, base: str) -> str:
        if not self.additional_instructions:
            return base
        if not base:
            return self.additional_instructions
        return f"{base}\n\n{self.additional_instructions}"


class IdleStarts(BaseModel):
    """Experimental: whether a stop holds the turns the agents of the tree start on their own, at any depth.

    ``experimental.with_idle_starts`` sets it on a ``SubagentPolicy``. Which inputs start such a turn is each agent's
    ``agents.Builtins(wake_idle_on_commands=True)``.
    """

    model_config = ConfigDict(frozen=True)

    hold_after_stop: bool = False
    """After the user, an app or a parent stops an agent, that agent and every subagent below it
    start no turn on their own: each waits for its own user's or parent's next message."""


class SubagentPolicy(BaseModel):
    """Limits on the subagents of one session tree: the root session and every subagent below it.

    Pass it as ``Agent(subagent_policy=...)``. The root agent's policy applies to every subagent
    below it, and a subagent cannot raise it. An agent that has subagents and no policy gets the
    defaults below.
    """

    model_config = ConfigDict(frozen=True)

    concurrent_child_turn_limit: int = Field(default=DEFAULT_CONCURRENT_CHILD_TURN_LIMIT, ge=1)
    """How many subagent turns can run at once across the whole tree."""
    max_depth: int = Field(default=DEFAULT_MAX_SUBAGENT_DEPTH, ge=1)
    """How many levels of subagents the tree can have below the root agent. A subagent on the last
    level cannot start subagents: with ``1``, subagents cannot start their own."""
    idle_message_starts: Literal["direct_children", "none"] = "direct_children"
    """Whether a message from a parent starts a turn in its idle subagent. ``"direct_children"``,
    the default, starts one. With ``"none"``, the subagent reads the message only when its next
    turn starts."""
    experimental_idle_starts: IdleStarts = Field(
        default_factory=IdleStarts, exclude_if=lambda value: value == IdleStarts(), json_schema_extra=EXPERIMENTAL
    )
    """Experimental: which inputs start a turn in an idle agent of the tree. Set it with
    ``experimental.with_idle_starts``. Left out of the JSON while every flag is off, so such a policy
    reads the same to a worker or an Agents API that predates it."""


class WorkflowUserMessage(BaseModel):
    """A user message in a Workflow input: the Harness ``UserMessageInput`` fields, as JSON.

    Untyped so that a block this Worker cannot read refuses that message instead of failing to
    decode the whole input, and because this package's ``__init__`` imports no Harness module.
    ``session_workflow.user_message.read_user_message`` reads it.
    """

    message: list[dict[str, JsonValue]] = Field(min_length=1)
    # The model gets them with the message; history records each as a context entry.
    context_messages: list[dict[str, JsonValue]] = Field(default_factory=list)
    # Set by the control plane: the correlation id and the tracing the policy resolved.
    metadata: CommandMetadata | None = None


class SessionWorkflowInitialTurn(WorkflowUserMessage):
    """The first user message of a Session, which the Workflow runs as the first Turn."""

    # Chosen by the control plane, so it can return the ID before the Workflow runs.
    turn_id: str = Field(min_length=1)
    # The ID of the user message entry, as the caller named it. None names it after the Turn. Omitted
    # when None, so a start without it keeps its old input; a Worker that predates it ignores it.
    message_entry_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class SessionStartIntent(BaseModel):
    # Caller-asserted: anyone allowed to start the Workflow chooses it. The Agents SDK worker never
    # trusts it and takes the caller from the execution's attested identity instead.
    principal: Principal
    initial_command: SessionWorkflowCommand | None = None
    # Selects the event protocol for this session. None or "legacy_task_protocol"
    # uses the existing SessionEventChannel; "session_v1" uses the new
    # SessionProtocolChannel emitting canonical session_protocol events.
    # Once set, the protocol is immutable for the session's lifetime.
    session_protocol: Literal["session_v1", "legacy_task_protocol"] | None = None
    # TODO: Keep app_context as app-specific extension data only. Shared Nuage
    # runtime controls should move to typed first-class workflow input fields or
    # a dedicated Nuage runtime input model, not accrete inside the generic
    # vibe_agents <-> Nuage contract.
    app_context: object | None = None
    # The Harness continuation state a continue-as-new carries (the Agents SDK's
    # WorkflowContinuationState, Harness ADR 0044). It is the Session's own data, not app-specific,
    # so it sits here and not in app_context. Left out when None, so every other start input keeps
    # its payload. A payload that carries it under app_context["continue_as_new"] is read as the
    # version before this field.
    continuation_state: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)
    # Caller-supplied Harness Session inputs keyed by input ID, fixed
    # for the Session lifetime and delivered only to declared tool/hook
    # consumers. Never model-visible; carried verbatim to the Workflow host.
    session_inputs: JsonObject | None = None
    # Runtime-specific durable binding for the initial command. Nuage uses this
    # to replay Slack starts with the same legacy/connector integration selected
    # at ingress time.
    initial_command_workflow_integration_id: str | None = None
    initial_subscriptions: list[SessionWorkflowSubscription] = Field(default_factory=list)
    # Optional per-session business timeout for inactivity between user inputs, read only by the
    # Vibe Code web (nuage_v2) Workflow. SDK Sessions ignore it: their idle limit is worker
    # configuration (`AGENTS_SDK_IDLE_TIMEOUT_SECONDS`). When set, the nuage_v2 workflow uses this
    # value as its multi-turn idle timeout instead of the runtime default. When None, it falls
    # back to the nuage runtime setting.
    #
    # Owned by the workflow on purpose: hitting this timer must exit the
    # workflow cleanly so the SDK interceptor publishes a terminal event and
    # the workflow's finally blocks release sandbox and quota. Temporal's
    # execution_timeout stays in place strictly as a last-resort fallback.
    inactive_timeout_seconds: float | None = Field(default=None, gt=0.0)
    toolsets: list[ToolsetInput] = Field(default_factory=list)
    requested_skills: list[RequestedSkillInput] = Field(default_factory=list)
    agent: SessionAgentCustomization | None = None
    # Whether the Session's content is sealed with a key that the control plane does not hold, as the
    # Harness ``Session.content_encrypted``. Set at creation; a child Session has its root's value. Left
    # out when false, so every other start input keeps its payload.
    content_encrypted: bool = Field(default=False, exclude_if=lambda value: not value, json_schema_extra=EXPERIMENTAL)
    # In an encrypted Session, ``session_inputs`` and ``agent.additional_instructions`` travel here instead,
    # each an ``EncryptedValue`` that holds the JSON of the plain value. Left out when unset. These three
    # fields are experimental: a minor release can change them without a compatibility path.
    encrypted_session_inputs: EncryptedValue | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )
    encrypted_additional_instructions: EncryptedValue | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )
    # In an encrypted Session, ``continuation_state`` travels here instead, sealed as the Session's
    # continue-as-new state. Left out when unset.
    encrypted_continuation_state: EncryptedValue | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )


class SessionWorkflowStartInput(SessionStartIntent):
    # validate_by_name so the control plane can set the resurrection marker by its
    # Python name while its wire key stays the explicit __-prefixed alias (see the
    # field below), the same convention nuage's app-context carriers use.
    model_config = ConfigDict(validate_by_name=True)

    session_id: UUID
    application_id: UUID
    application_name: str
    agent_id: UUID
    agent_name: str
    correlation_id: str | None = None
    created_at: str
    # Trusted Session-control-plane creation only; not part of public SessionStartIntent.
    child_session: dict[str, JsonValue] | None = None
    # The Session Tree's subagent policy, resolved by the control plane: the Agent's default for
    # a root; children get the root's value. None means this Session cannot create subagents. A
    # worker honours it, and ``child_session``, only for an Agent that declares subagents.
    subagent_policy: SubagentPolicy | None = None
    # Marks a fresh workflow execution as a resurrection of a Session whose prior
    # execution died (see the nuage session_rehydration module). Server-owned: only the
    # control plane (vibe_agents) sets it, when it rebuilds a start input from a durable
    # session row for a send that found the prior execution dead. No client-reachable
    # model carries it - SessionStartIntent is the base of StartAgentSessionInput, and
    # the transport-side boundary (vibe_agents start API schemas) never exposes this
    # field. SkipJsonSchema only hides it from generated schemas; the actual protection
    # is that no public start request model has the field. The __-prefixed serialization
    # alias mirrors nuage's other server-owned wire keys (``__temporary_session_state``).
    is_session_resurrection: SkipJsonSchema[bool] = Field(
        default=False,
        alias="__is_session_resurrection",
    )
    # The ``AgentSettings`` a shared worker runs for this Session, as JSON. Server-owned: the control
    # plane builds them from the Agent the Session was started on, so the Session keeps that
    # definition across continue-as-new and resurrection even after the Agent is redeployed.
    # Untyped here so that settings this worker cannot read fail the Session when the worker
    # validates them, instead of failing to decode the whole input. None for every Agent whose
    # definition lives in its worker's code.
    shared_worker_agent: SkipJsonSchema[dict[str, JsonValue] | None] = None
    # A Worker that predates this field ignores it and starts idle. The control plane never sets
    # it together with initial_command.
    initial_turn: SessionWorkflowInitialTurn | None = None
    # Set by the control plane's router on a Session it starts for an inbound event; it then delivers
    # the event with the ``deliver_inbound_event`` Update. Left out when None, so every other start
    # input keeps its payload, and a Worker that predates the field ignores it. Experimental, as every Channels shape.
    inbound_start: InboundSessionStart | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )
    # The Session's own inbounds and outbounds from its start request (``start_session(channels=...)``), which the
    # control plane passes through without reading. Left out when None or empty, so every other start input keeps its
    # payload. A Worker that predates the field, or its outbounds, ignores them: the control plane refuses such a
    # start for an older Worker. Experimental, as every Channels shape.
    channels: SessionWorkflowChannels | None = Field(
        default=None, exclude_if=no_session_channels, json_schema_extra=EXPERIMENTAL
    )
    # The Session was started on its agent version by ID (``POST /sessions`` with ``agent_id``), not by name: it keeps
    # running that version, so a worker that holds the agent's code moves it to no other build. Left out when false,
    # so every other start input keeps its payload, and a Worker that predates the field ignores it.
    started_by_agent_id: bool = Field(default=False, exclude_if=lambda value: not value)
    # A page where a person sets up a connector of the agent's workspace, with ``CONNECTOR_ID_PLACEHOLDER`` for the
    # connector's id or name. None for a builtin agent, so its Sessions keep their payload, without a console, or
    # after a Worker that predates the field continued the Session as new (it drops the field).
    connector_page_url: str | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )


__all__ = [
    "CONNECTOR_ID_PLACEHOLDER",
    "DEFAULT_CONCURRENT_CHILD_TURN_LIMIT",
    "DEFAULT_MAX_SUBAGENT_DEPTH",
    "IdleStarts",
    "SESSION_ADDITIONAL_INSTRUCTIONS_MAX_LENGTH",
    "SessionAgentCustomization",
    "RequestedSkillInput",
    "SessionStartIntent",
    "SubagentPolicy",
    "SessionWorkflowInitialTurn",
    "SessionWorkflowStartInput",
    "SessionWorkflowSubscription",
    "ToolsetInput",
    "WorkflowUserMessage",
]
