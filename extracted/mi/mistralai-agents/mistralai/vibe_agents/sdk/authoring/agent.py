from __future__ import annotations

import dataclasses
import math
import warnings
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable, Iterator, Mapping, Sequence
from contextlib import AsyncExitStack, asynccontextmanager, contextmanager, nullcontext
from contextvars import ContextVar
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Literal, Protocol, Self, cast, overload
from uuid import UUID, uuid4

import temporalio.workflow
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    SerializeAsAny,
    SerializerFunctionWrapHandler,
    SkipValidation,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_serializer,
    model_validator,
)
from typing_extensions import deprecated

from mistralai.observability.otel import OperationDataTransformer
from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session import McpHttpSourceConfiguration
from mistralai.vibe.harness.app_server.session.models.common import HistoryEntryId
from mistralai.vibe.harness.runtime.capabilities.identifiers import normalize_core_tool_identifier
from mistralai.vibe.harness.runtime.completion import (
    CompletionConfig,
    CompletionProvider,
    UnsupportedCompletionProviderError,
    parse_completion_config,
)
from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.agents_client.api_models import is_reserved_agent_name, reserved_agent_name_message
from mistralai.vibe_agents.sdk.assembly import assemble
from mistralai.vibe_agents.sdk.assembly import session_inputs as session_input_assembly
from mistralai.vibe_agents.sdk.assembly import subagents as subagent_assembly
from mistralai.vibe_agents.sdk.assembly.connectors import connector_namespace
from mistralai.vibe_agents.sdk.assembly.mocked_tools import MockedTool, mocked_tool_id
from mistralai.vibe_agents.sdk.client import approval_requests, approvals, handles, sign_ins
from mistralai.vibe_agents.sdk.client.content import UserContentLike
from mistralai.vibe_agents.sdk.client.events import EventHandler
from mistralai.vibe_agents.sdk.client.records import Blocked, Busy, Running, TurnState
from mistralai.vibe_agents.sdk.client.turn_waits import WaitBudget
from mistralai.vibe_agents.sdk.transport import client_tools as client_tools_registry
from mistralai.vibe_agents.sdk.transport import local, local_session_inbounds
from mistralai.vibe_agents.sdk.transport import remote as remote_transport
from mistralai.vibe_agents.sdk.transport.session_journal import JsonFileSessionJournal
from mistralai.vibe_agents.session_workflow import SessionAgentCustomization, SubagentPolicy, settings_rules
from mistralai.vibe_agents.session_workflow.agent_settings import MAX_PROGRAM_TIMEOUT_SECONDS, changed_settings
from mistralai.vibe_agents.session_workflow.bash_timeout import BashTimeout
from mistralai.vibe_agents.session_workflow.session_inbounds import ClassInbound, StoredSessionInbound
from mistralai.vibe_agents.session_workflow.skills import RequestedSkillInput
from mistralai.vibe_agents.sessions_client import IdempotencyKey

from . import builtin_declarations, contracts, mcp_sources
from . import tool as tool_authoring
from . import types as authoring_types
from .channels.declaration import Channels
from .channels.errors import ChannelError, ChannelErrorCode, InboundError, OutboundError
from .channels.inbound import freeze_registry
from .channels.outbound import Outbound
from .errors import SdkError, UnsupportedAgentFeatureError, public_errors
from .experimental import warn_experimental
from .permissions import PermissionPolicy as AuthoringPermissionPolicy
from .permissions import always_denies
from .redaction import Redaction, resolve_redaction
from .secrets import SecretOrigin
from .skills import AllRegistrySkills, SandboxWorkspaceSkills
from .subagent import Subagent
from .tool_errors import DEFAULT_TOOL_ERRORS, ToolErrors

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk import testing
    from mistralai.vibe_agents.sdk.client.api_client import Client
    from mistralai.workflows.plugins.nuage_v2.core.environment import environment as environment_base
    from mistralai.workflows.plugins.nuage_v2.integrations.github import github_models
    from mistralai.workflows.plugins.nuage_v2.integrations.skill_state_manager import (
        skill_state_manager_models,
    )
    from mistralai.workflows.plugins.nuage_v2.models import workflow as workflow_models
    from mistralai.workflows.plugins.nuage_v2.sdk._internal import harness as sdk_harness
    from mistralai.workflows.plugins.nuage_v2.sdk._internal import session as sdk_session

type WorkflowType = Literal["chat", "session"]


class LegacySessionAgent(Protocol):
    """Agent operations required by the legacy session runtime."""

    def model_copy(self, *, update: Mapping[str, object] | None = None, deep: bool = False) -> Self: ...

    def _open_session(
        self,
        *,
        harness: sdk_harness.Harness | None = None,
        state: dict[str, object] | None = None,
        sandbox_union: environment_base.Sandbox | None = None,
        github: github_models.GitHubParams | None = None,
        control_plane: bool = False,
        platform_requested_skills: Sequence[RequestedSkillInput] = (),
        requested_skill_source: skill_state_manager_models.RequestedSkillInputSource | None = None,
        control_plane_identity: workflow_models.WorkflowIdentity | None = None,
        inherited_skill_states: sdk_session.InheritedSkillStates | None = None,
    ) -> sdk_session.Session: ...


class _LegacyResumedState(Protocol):
    harness: object
    history: object
    platform_requested_skills: Sequence[RequestedSkillInput]


# Default model for a remote deployment handle, whose real config lives on the control plane.
_DEFAULT_MODEL = "mistral-large-4"

# Sentinel Agent.name when unset: serve/deploy reject it and require an explicit workflow name.
DEFAULT_AGENT_NAME = "default_agent"

_HISTORY_ENTRIES: TypeAdapter[list[harness_session.HistoryImportEntry]] = TypeAdapter(
    list[harness_session.HistoryImportEntry]
)

_reserved_agent_name_allowed: ContextVar[bool] = ContextVar("reserved_agent_name_allowed", default=False)


@contextmanager
def allow_reserved_agent_name() -> Iterator[None]:
    """Let the platform's own agents take a reserved name.

    Not part of the public SDK. The control plane still refuses to register a reserved name, so
    this only lifts the early check for code that the platform serves itself.
    """
    token = _reserved_agent_name_allowed.set(True)
    try:
        yield
    finally:
        _reserved_agent_name_allowed.reset(token)


class _ProviderUnset:
    # `provider` defaults to LLMProvider.MISTRAL, so comparing against that default cannot tell an
    # omitted provider from an explicit provider="mistral" — and the completion/provider mutual
    # exclusion below has to reject the explicit one. Hence a sentinel default rather than a value.
    __slots__ = ()


_PROVIDER_UNSET = _ProviderUnset()
type _ProviderArgument = authoring_types.LLMProvider | str | _ProviderUnset


def _resolve_provider_argument(
    provider: _ProviderArgument, *, completion: CompletionConfig | None
) -> authoring_types.LLMProvider | str:
    """Reject provider= passed alongside completion=, then fill in the default."""

    if isinstance(provider, _ProviderUnset):
        return authoring_types.LLMProvider.MISTRAL
    if completion is not None:
        raise SdkError("Pass either provider or completion, not both")
    return provider


def _checked_keyed_instructions(keyed_instructions: Mapping[str, str] | None, *, owner: str) -> dict[str, str]:
    """``keyed_instructions`` as a dict in their order; ``SdkError`` lists each key or text the session refuses."""

    if keyed_instructions is None:
        return {}
    issues: list[str] = []
    for key, content in keyed_instructions.items():
        try:
            harness_session.KeyedInstructions(key=key, content=content)
        except ValidationError as error:
            issues.extend(f"{key!r}: {detail['loc'][0]}: {detail['msg']}" for detail in error.errors())
    if issues:
        raise SdkError(f"{owner} keyed_instructions: {'; '.join(issues)}")
    return dict(keyed_instructions)


class _AgentBundle(BaseModel):
    # The runtime-only slots an Agent carries but never serializes into a subagent snapshot: the
    # constructor harness (caller-owned, used verbatim so live state like a Permission prompter
    # survives) and a lazy control-plane deployment handle. Merged into ONE model so clone/copy carry
    # them as a unit and no loose parallel attributes drift.
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")
    harness: contracts.Harness | None = None
    remote_deployment: remote_transport.RemoteAgentDeployment | None = None
    local_runtime: local._AgentsSdkLocalRuntime | None = None
    completion_provider: CompletionProvider | None = None
    redaction: SkipValidation[tuple[OperationDataTransformer, ...] | None] = None
    # The inbounds that agents serve and agents deploy register; an in-process agent receives no event.
    channels: Channels | None = None
    # Set only on the agent of a channels.testing hub: called with the agent and the handle of each session its
    # start_session starts in-process, and True when the hub delivers that session's events.
    on_local_session_started: Callable[[Agent, handles.Session], bool] | None = None


class AgentAuthoring(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    model: str
    instructions: str | None = None
    # By key, in delivery order. Only Session start reads them; a Subagent's Session starts with none.
    keyed_instructions: dict[harness_session.InstructionsKey, harness_session.InstructionsContent] = Field(
        default_factory=dict
    )
    provider: authoring_types.LLMProvider = authoring_types.LLMProvider.MISTRAL
    completion: SerializeAsAny[CompletionConfig] | None = None
    name: str = DEFAULT_AGENT_NAME
    max_iterations: Annotated[int | None, Field(gt=0)] = None
    first_output_timeout_seconds: Annotated[float | None, Field(gt=0)] = None
    # None runs the host's bash timeouts.
    bash_timeout: BashTimeout | None = Field(default=None, json_schema_extra=EXPERIMENTAL)
    builtins: authoring_types.Builtins = Field(default_factory=authoring_types.Builtins)
    permission_mode: authoring_types.PermissionMode = "auto"
    permission_policy: AuthoringPermissionPolicy | None = None
    # None leaves the threshold to the model's profile; compaction is always on.
    auto_compact_threshold: Annotated[int | None, Field(gt=0)] = None
    description: str | None = None
    reasoning_effort: authoring_types.ReasoningEffort | None = None
    temperature: float | None = None
    # The final answer of every Turn must match this model. A Subagent never inherits it.
    output_type: type[BaseModel] | None = None
    # An agents.Subagent carries live functions, so it stays authored here and is compiled into a
    # SubagentConfig by _to_agent_config.
    subagents: list[Subagent] = Field(default_factory=list)
    subagent_policy: SubagentPolicy | None = None
    # What the model sees when a tool, a client tool's answer or on_client_tool raises anything but
    # agents.ToolError: a generic message ("hide"), "<type>: <message>" ("show"), or the turn fails
    # ("raise"). It covers the agent's whole tree and the client tools of its Sessions.
    tool_errors: ToolErrors = DEFAULT_TOOL_ERRORS

    _bundle: _AgentBundle = PrivateAttr(default_factory=_AgentBundle)
    # Agent(...) keywords only, not AgentAuthoring fields: settings patches and AgentAuthoring.model_validate
    # never see them. Set only by the experimental max_identical_tool_failures= keyword.
    _max_identical_tool_failures: int | None = PrivateAttr(default=None)
    # Set only by the experimental compaction_completion= keyword of Agent(...), for the same reason.
    _compaction_completion: CompletionConfig | None = PrivateAttr(default=None)
    # Set only by the experimental stream_idle_timeout_seconds= keyword of Agent(...), for the same reason.
    _stream_idle_timeout_seconds: float | None = PrivateAttr(default=None)
    # Set only by the experimental program_timeout_seconds= keyword of Agent(...), for the same reason.
    _program_timeout_seconds: float | None = PrivateAttr(default=None)

    @model_validator(mode="after")
    def _validate_completion_model(self) -> Self:
        if self.completion is not None and self.completion.model != self.model:
            raise ValueError(f"completion.model {self.completion.model!r} must match Agent.model {self.model!r}")
        return self

    @model_validator(mode="after")
    def _validate_permission_configuration(self) -> Self:
        settings_rules.check_permissions(self.permission_mode, has_policy=self.permission_policy is not None)
        return self

    @field_validator("permission_policy", mode="before")
    @classmethod
    def _reject_unknown_permission_policy_fields(cls, value: object) -> object:
        if value is None or isinstance(value, AuthoringPermissionPolicy):
            return value

        if isinstance(value, harness_session.PermissionPolicy):
            raise ValueError("Session permission policies cannot be used for authoring; use agents.PermissionPolicy")

        return AuthoringPermissionPolicy.model_validate(value)

    @model_serializer(mode="wrap")
    def _serialize_without_a_redundant_provider(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        # A completion= config replaces provider entirely, so the field holds nothing but its own
        # default. Emitting it would make every snapshot look like the caller passed provider AND
        # completion, which __init__ rejects, so the agent could never be restored.
        payload = handler(self)
        if self.completion is not None:
            payload.pop("provider", None)
        return payload

    def __init__(
        self,
        *,
        model: str,
        instructions: str | None = None,
        provider: _ProviderArgument = _PROVIDER_UNSET,
        completion: CompletionConfig | None = None,
        name: str = DEFAULT_AGENT_NAME,
        max_iterations: int | None = None,
        first_output_timeout_seconds: float | None = None,
        bash_timeout: Annotated[BashTimeout | None, EXPERIMENTAL] = None,
        builtins: authoring_types.Builtins | None = None,
        permission_mode: authoring_types.PermissionMode = "auto",
        permission_policy: AuthoringPermissionPolicy | None = None,
        auto_compact_threshold: int | None = None,
        description: str | None = None,
        reasoning_effort: authoring_types.ReasoningEffort | None = None,
        temperature: float | None = None,
        output_type: type[BaseModel] | None = None,
        subagents: Sequence[Subagent] = (),
        subagent_policy: SubagentPolicy | None = None,
        tool_errors: ToolErrors = DEFAULT_TOOL_ERRORS,
        tools: object = None,
        keyed_instructions: Mapping[str, str] | None = None,
    ) -> None:
        """Hold the Session configuration an Agent builds from its keywords.

        Args:
            bash_timeout: Experimental; how long a bash command may run, as ``Agent(bash_timeout=)``. Passing it
                warns ``ExperimentalWarning`` once per process.
        """
        # Tools are capabilities, which Agent holds apart from this configuration; accepting the kwarg
        # rejects it with a clear error instead of an opaque "unexpected keyword".
        if tools is not None:
            raise SdkError("AgentAuthoring takes no tools; pass them to Agent(tools=[...]).")
        if bash_timeout is not None:
            warn_experimental("bash_timeout=", stacklevel=2)
        if is_reserved_agent_name(name) and not _reserved_agent_name_allowed.get():
            raise SdkError(f"{reserved_agent_name_message(name)}. Choose another name.")
        if max_iterations is not None and max_iterations <= 0:
            raise SdkError("Agent max_iterations must be greater than 0; omit it for no limit")
        if auto_compact_threshold is not None and auto_compact_threshold <= 0:
            raise SdkError("Agent auto_compact_threshold must be greater than 0; omit it to use the model's default")
        authoring_types.check_temperature(temperature, owner=f"Agent {name!r}")
        # completion carries a full custom Completion Provider config; it replaces
        # provider entirely, so the two are mutually exclusive.
        super().__init__(
            model=model,
            instructions=instructions,
            keyed_instructions=_checked_keyed_instructions(keyed_instructions, owner=f"Agent {name!r}"),
            provider=_resolve_provider_argument(provider, completion=completion),
            completion=completion,
            name=name,
            max_iterations=max_iterations,
            first_output_timeout_seconds=first_output_timeout_seconds,
            bash_timeout=bash_timeout,
            builtins=authoring_types.Builtins() if builtins is None else builtins,
            permission_mode=permission_mode,
            permission_policy=permission_policy,
            auto_compact_threshold=auto_compact_threshold,
            description=description,
            reasoning_effort=reasoning_effort,
            temperature=temperature,
            output_type=output_type,
            subagents=list(subagents),
            subagent_policy=subagent_policy,
            tool_errors=tool_errors,
        )
        builtin_declarations.refuse_subagents_without_their_builtins(
            self.name, self.builtins, self.subagents, self.subagent_policy
        )
        if (
            self.subagents
            and self.permission_policy is not None
            and always_denies(self.permission_policy, "agents.spawn")
        ):
            warnings.warn(
                "This agent declares subagents, but its permission policy denies 'agents.spawn', so the "
                "model cannot start them. Put a PermissionRule that allows or asks for 'agents.spawn' before "
                "the first rule that matches it, or change that rule; if no rule matches, change the policy "
                "default from 'deny'.",
                stacklevel=2,
            )

    def _start_instructions(self) -> tuple[harness_session.KeyedInstructions, ...]:
        """The instructions a root Session of this agent starts with: a Session start parameter, not configuration.

        Its own ``keyed_instructions``, then those its inbounds need, such as how to mark what it writes on GitHub,
        under keys of their own: a key of its own wins.
        """

        channels = self._channels()
        from_channels = {} if channels is None else channels._instructions()
        merged = {**from_channels, **self.keyed_instructions}
        return tuple(harness_session.KeyedInstructions(key=key, content=content) for key, content in merged.items())

    def _to_agent_config(self, *, output_type: type[BaseModel] | None = None) -> harness_session.AgentConfig:
        """Compile this Agent into the portable Harness Agent Configuration.

        ``output_type`` overrides the Agent's own ``output_type`` for this configuration only.
        """

        config = assemble.build_agent_config(
            model=self.model,
            provider=str(self.provider),
            completion=self.completion,
            name=self.name,
            instructions=self.instructions,
            max_iterations=self.max_iterations,
            max_identical_tool_failures=self._max_identical_tool_failures,
            compaction_completion=self._compaction_completion,
            first_output_timeout_seconds=self.first_output_timeout_seconds,
            stream_idle_timeout_seconds=self._stream_idle_timeout_seconds,
            program_timeout_seconds=self._program_timeout_seconds,
            bash_timeout=self.bash_timeout,
            permission_policy=self.permission_policy,
            builtins=authoring_types.builtins_to_config(self.builtins),
            auto_compact_threshold=self.auto_compact_threshold,
            response_format=output_type if output_type is not None else self.output_type,
            reasoning_effort=self.reasoning_effort,
            temperature=self.temperature,
        )
        if not self.subagents and self.subagent_policy is None:
            return config
        return config.model_copy(
            update=subagent_assembly.compile_subagents(config, self.subagents, policy=self.subagent_policy),
            deep=True,
        )

    def model_copy(self, *, update: Mapping[str, object] | None = None, deep: bool = False) -> Self:
        # Carry the runtime-only bundle (a PrivateAttr, which pydantic's copy does not touch).
        copied = super().model_copy(update=dict(update) if update is not None else None, deep=deep)
        copied._bundle = self._bundle.model_copy(deep=deep)
        return cast(Self, copied)

    def _channels(self) -> Channels | None:
        """The channels the agent declares, each inbound as this agent's (``Inbound._for_agent``), or None."""
        channels = self._bundle.channels
        return None if channels is None else channels._for_agent(self.name)


_USER_IDENTITY_REMEDY = (
    "Give each connector run_as='deployment', in the agent and its subagents, name the connectors and skills you "
    "need instead of all_connectors() and all_registry_skills(), and drop the features that need a user."
)


def refuse_inbounds_for_user_identity(
    name: str, harness: contracts.Harness | None, subagents: Sequence[Subagent]
) -> None:
    """Refuse inbounds on an agent that acts as the session's user: a session an inbound starts has none."""
    features = contracts.user_identity_features(harness, subagents)
    if not features:
        return
    raise SdkError(
        f"Agent {name!r} declares inbounds, but it acts as the session's user through {'; '.join(features)}, "
        f"and a session an inbound starts runs as the agent's service account, with no user. {_USER_IDENTITY_REMEDY}"
    )


def refuse_session_inbounds_for_user_identity(harness: contracts.Harness | None, subagents: Sequence[Subagent]) -> None:
    """Refuse a session's own inbounds on an agent that acts as the session's user.

    An event would prompt the session with that user's credentials. For ``start_session(channels=...)``, and for
    ``ctx.session.channels.inbounds.add`` wherever the agent is known.

    Raises:
        ChannelError: ``user_identity``, naming what borrows the user's identity.
    """
    features = contracts.user_identity_features(harness, subagents)
    if not features:
        return
    raise InboundError(
        ChannelErrorCode.USER_IDENTITY,
        f"This agent acts as the session's user through {'; '.join(features)}, so its sessions cannot have "
        f"inbounds: anyone who can send an event would prompt the session with that user's credentials. "
        f"{_USER_IDENTITY_REMEDY}",
    )


def _check_agent_inbounds(channels: Channels) -> None:
    """Refuse a session's own rule in an agent's inbounds, and compile them, so a duplicate id fails here."""
    channels._to_input()


# Outbounds are declared and checked, but no runtime sends a session's events to them yet: Agent() refuses them after
# its checks, rather than serve or deploy an agent whose outbounds post nothing. Tests set it to reach what follows.
_OUTBOUNDS_RUN = False


def _check_agent_outbounds(channels: Channels) -> None:
    """Build each outbound's worker form, so a class the worker cannot rebuild, or a form too large, fails here rather
    than when the outbound first posts a card.

    Raises:
        SdkError: naming the outbound and why, as for every input ``Agent()`` refuses.
    """
    # Against the classes imported by now, not an earlier copy: the worker and an in-process start_session take their
    # copy after this, so a class defined after an earlier in-process session (a notebook cell run again) passes. A
    # check leaves the copy as it is, so a worker's own copy never changes after it took it.
    try:
        channels._to_session_outbound_forms(frozen=False)
    except (OutboundError, ValueError) as exc:
        raise SdkError(str(exc)) from exc


def refuse_interactive_outbounds_for_user_identity(
    name: str, outbounds: Sequence[Outbound], harness: contracts.Harness | None, subagents: Sequence[Subagent]
) -> None:
    """Refuse interactive outbounds on an agent that acts as the session's user.

    Anyone who can see one of their cards can click it, so a click would approve a tool that runs with that user's
    credentials. Plain outbounds stay allowed: they post, and take no click.
    """
    interactive = [outbound.outbound_id for outbound in outbounds if type(outbound).interactive is not None]
    features = contracts.user_identity_features(harness, subagents) if interactive else []
    if not features:
        return
    raise SdkError(
        f"Agent {name!r} declares the interactive outbound(s) {', '.join(map(repr, interactive))}, but it acts as the "
        f"session's user through {'; '.join(features)}: anyone who sees their cards could approve a tool that runs "
        f"with that user's credentials. Declare outbounds without interactive, or: {_USER_IDENTITY_REMEDY}"
    )


def _check_mcp_sources(harness: contracts.Harness, builtins: authoring_types.Builtins | None) -> None:
    """Refuse the agent's MCP sources, by the rules assembly applies, once ``harness`` has validated its arguments."""

    builtins_config = authoring_types.builtins_to_config(builtins or authoring_types.Builtins())
    mcp_sources.check_mcp_sources(harness.mcps, programmatic=builtins_config.programmatic_enabled)
    # The same tools assembly checks: the agent's own, then those its guardrails and hooks carry.
    authored_tools = [
        *harness.tools,
        *(tool for hook in [*harness.guardrails, *harness.hooks] for tool in hook.tools),
    ]
    mcp_sources.refuse_tool_namespaces(authored_tools, harness.mcps)


def check_agent(agent: AgentAuthoring, harness: contracts.Harness | None) -> None:
    """Run the checks of ``Agent(...)`` that span its arguments.

    ``Agent(...)`` runs them on its arguments, and ``to_authoring`` on an agent that settings describe, so both
    refuse the same agents.
    """

    authoring_types.check_temperature(agent.temperature, owner=f"Agent {agent.name!r}")
    if harness is not None:
        if harness.mcps:
            _check_mcp_sources(harness, agent.builtins)
        builtin_declarations.refuse_skills_without_their_builtin(agent.name, agent.builtins, harness)
    builtin_declarations.refuse_connectors_without_programmatic_tool_calling(
        authoring_types.builtins_to_config(agent.builtins),
        has_connectors=harness is not None and (bool(harness.connectors) or harness.connector_discovery is not None),
        subagents=agent.subagents,
    )


class Agent(AgentAuthoring):
    """An agent: a model and its instructions, with the tools, sandbox, connectors, MCP servers, skills,
    hooks and subagents it can use.

    ``Agent.run()`` runs one turn in a new session, ``Agent.start_session()`` starts a session for many
    turns, and ``Agent.session(session_id)`` binds a handle to a session that exists. ``Agent.load_from()``
    reaches an agent you deployed.

    Args:
        model: The model, such as ``"mistral-large-4"``.
        instructions: Your instructions to the model, added to the agent loop's default system prompt.
        keyed_instructions: Standing instructions each session starts with, by key, such as
            ``{"repository": "Repository: acme/web."}``. The model reads them, in this order, before the first
            user message, and keeps each once after a compaction. Change them in a running session with
            ``session.upsert_instructions`` and ``session.delete_instructions``. A key is 1 to 128 letters,
            digits, ``.``, ``_``, ``:`` or ``-``, not starting with ``core.`` or ``core:`` in any letter case,
            and the model sees it. A blank text, or a key outside these rules, raises ``SdkError``. A subagent's
            session starts with none.
        provider: The built-in completion provider: ``"mistral"``, the default, ``"openai"`` or ``"anthropic"``.
            It tries a model call up to 5 times when the call fails with a rate limit, a server error such
            as a 503, or a network error, and waits as long as a ``Retry-After`` header asks.
        completion: A completion configuration, built-in or your own, used instead of ``provider``.
        name: The agent's name. ``agents serve`` and ``agents deploy`` register the agent under it, and
            your app loads it by it. A name with a dot is reserved for Mistral's own agents.
        max_iterations: The most steps of the agent loop in one turn. ``None`` sets no limit.
        first_output_timeout_seconds: How long one model call waits for its first output. Defaults to 720
            seconds. A call stopped this way is retried once. So is a call silent for ``stream_idle_timeout_seconds``
            once its output started, unless part of its answer was already shown.
        bash_timeout: Experimental; how long a bash command may run: ``default_seconds`` when the call gives no
            timeout, and at most ``max_seconds``. Defaults to 120 seconds, at most 300. Passing it warns
            ``ExperimentalWarning`` once per process.
        builtins: The built-in features to turn off, such as subagents or background processes.
        permission_mode: Which tool calls need an approval: ``"auto"`` runs every call that
            ``permission_policy`` allows (every call without one), ``"ask"`` opens an approval for each call,
            and ``"deny"`` refuses them.
        permission_policy: Rules that decide per tool, and per argument, whether a call runs, asks or is
            refused. It needs ``permission_mode="auto"``.
        auto_compact_threshold: The number of tokens at which the loop summarizes older turns. Defaults to
            a value set from the model's context window.
        description: What the agent does, in a sentence. A deployed agent shows it, and its traces record it.
        reasoning_effort: How much the model reasons, from ``"off"`` to ``"max"``. Defaults to the model's
            own.
        temperature: The sampling temperature, from ``0`` to ``2``. Defaults to the model's own. The
            ``"anthropic"`` provider and ``AnthropicCompletionConfig`` take none: a run, serve or deploy of an
            agent that sets it with either raises ``UnsupportedAgentFeatureError``.
        output_type: A Pydantic model that the final answer of every turn must match.
        subagents: The child agents that the agent can start, each an ``agents.Subagent``.
        subagent_policy: Limits on the subagents of a session tree: how many turns run at once and how
            deep the tree goes.
        tool_errors: What the model reads when a tool raises an unexpected error: ``"hide"``, the
            default, a generic message, ``"show"`` the exception's type and message, and ``"raise"``
            fails the turn; for a client tool, with ``"raise"``, the exception raises in your program
            instead, and the call stays open.
        tools: Your functions, each a plain or ``@agents.tool`` function, and client tools.
        environment: The sandbox where the agent runs shell commands and edits files. Defaults to
            ``NoSandbox()``: no shell and no files.
        connectors: The connectors your workspace set up in Studio, each with ``agents.connector(name)``.
        mcps: MCP servers that are not Studio connectors, by name.
        skills: Instructions that the agent loads only when it needs them.
        hooks: Code that runs before a turn, around model and tool calls, or after the answer.
        guardrails: Hooks for safety checks, which run before ``hooks`` at every hook point.
        secrets: The credentials that the agent reads, by name, each with where its value comes from.
        redaction: How the agent's traces mask secrets and personal data: a redaction policy, a
            ``(key, value)`` function, or a list of them, applied in order. ``[]`` turns redaction off.
            A deployed agent and ``agents serve`` apply it; a local run's traces go through the Observability SDK
            you configure, such as ``observability.configure_mistral(...)``, instead.
        channels: Experimental. The events the agent receives from webhooks, as
            ``experimental.channels.Channels(inbounds=[...])``. ``agents serve`` and ``agents deploy`` register
            them, and each event starts or continues a session as the agent's service account. So with inbounds,
            neither the agent nor its subagents may act as the session's user: each connector uses
            ``run_as="deployment"``. An agent run in-process receives no event. ``Channels(outbounds=[...])``
            declares where each session's events go; ``Agent()`` checks them, then refuses them with the code
            ``unsupported``. Passing it warns ``ExperimentalWarning`` once per process.
        file_uploads: Experimental; whether a deployed agent can copy files uploaded to its sessions
            into its sandbox. Passing ``True`` warns ``ExperimentalWarning`` once per process. With
            ``environment=agents.MistralSandbox()``, the deployed agent gets the ``materialize_resource``
            tool and reads uploads on behalf of the session user. ``agents deploy`` and ``agents serve``
            refuse the agent without a ``MistralSandbox``. ``agents deploy`` also needs a hardened
            deployment, and deploys the agent with its code. A local run gets no tool. Anything but a ``bool``
            raises ``SdkError``. Defaults to ``False``.
        max_identical_tool_failures: Experimental; the most times in a row that the same tool call,
            with the same arguments, may fail the same way before the turn returns ``Completed`` with
            stop reason ``repeated_tool_failure``, and the session takes a new message. Each call
            counts, also when one model reply makes several, and the calls of a reply all run before
            the turn stops. Passing it warns ``ExperimentalWarning`` once per process. Anything but an
            ``int`` greater than 0 raises ``SdkError``. Subagents inherit it. Defaults to ``None``: no
            such limit.
        compaction_completion: Experimental; the model that writes each context compaction summary,
            as ``completion=`` takes it: a built-in config such as ``MistralCompletionConfig``, or a
            registered custom config. Every other call keeps the agent's model, and the summary request
            is sized to that model's context window. Passing it warns ``ExperimentalWarning`` once per
            process. Anything but a completion config raises ``SdkError``. Subagents inherit it, and
            ``agents deploy`` deploys the agent with its code. Defaults to ``None``: the agent's model.
        stream_idle_timeout_seconds: Experimental; how long a model call may stay silent after its first
            output before it is stopped as stalled. A stalled call is retried once only when none of its
            output was shown yet, so a call that streamed part of its answer fails. It does not change how
            long a call waits for its first output (``first_output_timeout_seconds``). Passing it warns
            ``ExperimentalWarning`` once per process. Anything but a finite number greater than 0, or a
            bool, raises ``SdkError``. Subagents inherit it. Session start fails when the value is above
            the host's maximum, or, on a deployed agent, 1080 seconds or more (the limit for one model
            call). An agent that ``agents deploy`` runs without its code takes at most 600 seconds. Defaults
            to ``None``: 300 seconds.
        program_timeout_seconds: Experimental; how long each program the model runs with ``run_typescript`` may
            run, the calls it makes to your tools included. A tool call fails with ``tool_timeout`` once it has
            run for the whole budget, counted from its own start. In a deployed agent and under ``agents serve``,
            one tool call still ends after 29 minutes, and a message that steers the turn waits until the program
            ends. Passing it warns ``ExperimentalWarning`` once per process. Anything but a finite number greater
            than 0 and at most 14400 (4 hours), or a bool, raises ``SdkError``. It takes precedence over
            ``agents.local_runtime(program_timeout_seconds=)``, which stays the budget of local agents that set
            none. Subagents inherit it. An agent that ``agents deploy`` runs without its code takes at most 600
            seconds. Defaults to ``None``: the runtime's budget, 60 seconds unless
            ``agents.local_runtime(program_timeout_seconds=)`` sets another.
    """

    def __init__(
        self,
        *,
        model: str,
        instructions: str | None = None,
        keyed_instructions: Mapping[str, str] | None = None,
        provider: _ProviderArgument = _PROVIDER_UNSET,
        completion: CompletionConfig | None = None,
        name: str = DEFAULT_AGENT_NAME,
        max_iterations: int | None = None,
        first_output_timeout_seconds: float | None = None,
        bash_timeout: Annotated[BashTimeout | None, EXPERIMENTAL] = None,
        builtins: authoring_types.Builtins | None = None,
        permission_mode: contracts.PermissionMode = "auto",
        permission_policy: AuthoringPermissionPolicy | None = None,
        auto_compact_threshold: int | None = None,
        description: str | None = None,
        reasoning_effort: authoring_types.ReasoningEffort | None = None,
        temperature: float | None = None,
        output_type: type[BaseModel] | None = None,
        subagents: Sequence[Subagent] = (),
        subagent_policy: SubagentPolicy | None = None,
        tool_errors: ToolErrors = DEFAULT_TOOL_ERRORS,
        tools: contracts.HarnessTools | None = None,
        environment: contracts.Sandbox | None = None,
        connectors: Sequence[contracts.HarnessConnector] | None = None,
        mcps: dict[str, McpHttpSourceConfiguration] | None = None,
        skills: Sequence[contracts.HarnessSkill | SandboxWorkspaceSkills | AllRegistrySkills] | None = None,
        hooks: Sequence[contracts.Hook] | None = None,
        guardrails: Sequence[contracts.Hook] | None = None,
        secrets: Mapping[str, SecretOrigin] | None = None,
        redaction: Redaction | None = None,
        channels: Annotated[Channels | None, EXPERIMENTAL] = None,
        file_uploads: Annotated[bool, EXPERIMENTAL] = False,
        max_identical_tool_failures: Annotated[int | None, EXPERIMENTAL] = None,
        compaction_completion: Annotated[CompletionConfig | None, EXPERIMENTAL] = None,
        stream_idle_timeout_seconds: Annotated[float | None, EXPERIMENTAL] = None,
        program_timeout_seconds: Annotated[float | None, EXPERIMENTAL] = None,
    ) -> None:
        if channels is not None:
            if not isinstance(channels, Channels):
                raise SdkError(
                    f"Agent channels= takes an experimental.channels.Channels, not {type(channels).__name__}"
                )
            warn_experimental("channels=", stacklevel=2)
        if not isinstance(file_uploads, bool):
            raise SdkError(f"Agent file_uploads must be a bool, not {type(file_uploads).__name__}")
        if file_uploads:
            warn_experimental("file_uploads=", stacklevel=2)
        if max_identical_tool_failures is not None:
            if isinstance(max_identical_tool_failures, bool) or not isinstance(max_identical_tool_failures, int):
                raise SdkError(
                    "Agent max_identical_tool_failures must be an int, not "
                    f"{type(max_identical_tool_failures).__name__}"
                )
            if max_identical_tool_failures <= 0:
                raise SdkError("Agent max_identical_tool_failures must be greater than 0; omit it for no limit")
            warn_experimental("max_identical_tool_failures=", stacklevel=2)
        if bash_timeout is not None:
            warn_experimental("bash_timeout=", stacklevel=2)
        parsed_compaction_completion: CompletionConfig | None = None
        if compaction_completion is not None:
            parsed_compaction_completion = _parse_compaction_completion(compaction_completion)
            warn_experimental("compaction_completion=", stacklevel=2)
        if stream_idle_timeout_seconds is not None:
            if (
                isinstance(stream_idle_timeout_seconds, bool)
                or not isinstance(stream_idle_timeout_seconds, int | float)
                or not math.isfinite(stream_idle_timeout_seconds)
                or stream_idle_timeout_seconds <= 0
            ):
                raise SdkError(
                    "Agent stream_idle_timeout_seconds must be a finite number of seconds greater than 0; "
                    "omit it for the default"
                )
            warn_experimental("stream_idle_timeout_seconds=", stacklevel=2)
        if program_timeout_seconds is not None:
            if (
                isinstance(program_timeout_seconds, bool)
                or not isinstance(program_timeout_seconds, int | float)
                or not 0 < program_timeout_seconds <= MAX_PROGRAM_TIMEOUT_SECONDS
            ):
                raise SdkError(
                    "Agent program_timeout_seconds must be a finite number of seconds greater than 0 and at most "
                    f"{MAX_PROGRAM_TIMEOUT_SECONDS} (4 hours); omit it for the default"
                )
            warn_experimental("program_timeout_seconds=", stacklevel=2)
        super().__init__(
            model=model,
            instructions=instructions,
            keyed_instructions=keyed_instructions,
            provider=provider,
            completion=completion,
            name=name,
            max_iterations=max_iterations,
            first_output_timeout_seconds=first_output_timeout_seconds,
            bash_timeout=bash_timeout,
            builtins=builtins,
            permission_mode=permission_mode,
            permission_policy=permission_policy,
            auto_compact_threshold=auto_compact_threshold,
            description=description,
            reasoning_effort=reasoning_effort,
            temperature=temperature,
            output_type=output_type,
            subagents=subagents,
            subagent_policy=subagent_policy,
            tool_errors=tool_errors,
        )
        if file_uploads or any(
            value is not None for value in (tools, environment, connectors, mcps, skills, hooks, guardrails, secrets)
        ):
            # file_uploads lives on the harness, so an agent with no other capability still needs one to carry it.
            self._bundle.harness = contracts.Harness(
                tools=tools,
                sandbox=environment,
                connectors=connectors,
                mcps=mcps,
                skills=skills,
                hooks=hooks,
                guardrails=guardrails,
                secrets=secrets,
                file_uploads=file_uploads,
            )
        if max_identical_tool_failures is not None:
            self._max_identical_tool_failures = max_identical_tool_failures
        if parsed_compaction_completion is not None:
            self._compaction_completion = parsed_compaction_completion
        if stream_idle_timeout_seconds is not None:
            self._stream_idle_timeout_seconds = stream_idle_timeout_seconds
        if program_timeout_seconds is not None:
            self._program_timeout_seconds = program_timeout_seconds
        check_agent(self, self._bundle.harness)
        if redaction is not None:
            self._bundle.redaction = resolve_redaction(redaction)
        if channels is not None:
            if channels.inbounds:
                _check_agent_inbounds(channels)
                refuse_inbounds_for_user_identity(self.name, self._bundle.harness, self.subagents)
            if channels.outbounds:
                _check_agent_outbounds(channels)
                refuse_interactive_outbounds_for_user_identity(
                    self.name, channels.outbounds, self._bundle.harness, self.subagents
                )
                if not _OUTBOUNDS_RUN:
                    raise OutboundError(
                        ChannelErrorCode.UNSUPPORTED,
                        "Outbounds are not supported yet: this SDK checks them, but does not send a session's events "
                        "to them. Declare the agent without outbounds for now.",
                    )
            self._bundle.channels = channels

    @overload
    async def run[T: BaseModel](
        self,
        content: UserContentLike,
        *,
        output_type: type[T],
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
        on_event: EventHandler | None = None,
        idempotency_key: None = None,
        timeout: float | None = None,
    ) -> TurnState[T]: ...

    # With a key, a server older than MAIS 2026.11 can return Busy.
    @overload
    async def run[T: BaseModel](
        self,
        content: UserContentLike,
        *,
        output_type: type[T],
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
        on_event: EventHandler | None = None,
        idempotency_key: str,
        timeout: float | None = None,
    ) -> TurnState[T] | Busy: ...

    # Without the argument, the Agent's own output_type may apply, so the output type is unknown.
    @overload
    async def run(
        self,
        content: UserContentLike,
        *,
        output_type: None = None,
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
        on_event: EventHandler | None = None,
        idempotency_key: None = None,
        timeout: float | None = None,
    ) -> TurnState[Any]: ...

    @overload
    async def run(
        self,
        content: UserContentLike,
        *,
        output_type: None = None,
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
        on_event: EventHandler | None = None,
        idempotency_key: str,
        timeout: float | None = None,
    ) -> TurnState[Any] | Busy: ...

    @public_errors
    async def run(
        self,
        content: UserContentLike,
        *,
        output_type: type[BaseModel] | None = None,
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
        on_event: EventHandler | None = None,
        idempotency_key: str | None = None,
        timeout: float | None = None,
    ) -> TurnState[Any] | Busy:
        """Start a session, run one turn in it, and return the turn's record.

        The record is a value, never raised: ``Completed``, ``Blocked``, ``Interrupted``, ``Failed``,
        ``Running``, or ``UnknownOutcome`` for an outcome added after your SDK version. With ``output_type=T``, it is
        a ``TurnState[T]``. Its ``session_id`` and ``turn_id`` reach the session and the turn again, as in
        ``agent.session(state.session_id)``.

        The model of this turn answers in ``output_type``'s format, on a deployed agent too. ``output`` is
        ``InvalidOutput`` when the answer does not validate, and ``None`` when the turn ended early. A
        custom completion provider gets the format only if its config sets
        ``adapter_capabilities.structured_output=True``; otherwise its answer is only validated.

        A callback with no handler for it, or one whose handler returns ``KeepCallbackOpen()``, makes
        the run return ``Blocked``. Answer it with
        ``agent.session(state.session_id).turn(state.turn_id).answer(cb.id, ...)``. An approval or
        sign-in handler that raises makes the run raise its error. An approval handler that returns
        anything else, ``None`` included, raises ``SdkError``. A sign-in handler that returns ``None``,
        or an answer that leaves a source out, raises ``SdkError``. A client
        tool answer that cannot be sent raises ``ClientToolAnswerError``. In each case the callback
        stays open and the turn keeps running. A client tool answer or ``on_client_tool`` handler
        that raises follows the agent's ``tool_errors``: by default the model reads that the call
        failed and the run continues. With ``"raise"``, the run raises the error and the call stays
        open: the turn stays blocked on it, and the session takes no new turn, until the callback
        times out (one hour by default). A message the session refuses, such as one with an image URI it
        does not take, one too large for a deployed agent, or one that links an expired or unknown upload,
        raises ``agents.SessionMessageRejectedError``; nothing was applied.

        Args:
            content: The user's message: a string, or a list of content blocks.
            output_type: A Pydantic model that this run's answer must match, instead of the agent's own
                ``output_type``; ``Completed.output`` is validated against it. Anything else, such as
                ``list[str]``, raises ``SdkError`` before a session starts.
            on_approval: A plain or async function that answers each approval of the session and its
                subagents with ``AllowApproval`` or ``DenyApproval``, or leaves it open with
                ``KeepCallbackOpen()``, so that the run returns ``Blocked``.
            on_sign_in: A function that answers each connector sign-in of the session and its subagents
                with a ``SignInAnswer``, or ``KeepCallbackOpen()``.
            on_client_tool: A function that answers each client tool call of the session and its
                subagents, or an ``agents.ClientToolAnswers``.
            on_event: A function that gets each event of the turn as it comes. When the turn has ended,
                the last event is ``TurnEnded``.
            idempotency_key: A key of 1 to 256 characters that makes the run safe to retry: a second run with
                the same key returns the same turn's record, even once the turn has ended. A key names one
                request and is not compared with it: the same key with another message or other agent
                settings gets an unspecified result. Generate it once per request, for example as a UUID.
                A run with a key can return ``Busy`` while another turn runs.
            timeout: How long the run waits for the turn, in seconds. An ``on_approval`` or ``on_sign_in``
                handler's time counts; your client-tool code does not. Then the run returns ``Running`` or
                ``Blocked``, and the turn keeps running. ``None`` waits until the turn ends or waits on you.
        """

        # An empty message, or an output type that is not a model, raises ``SdkError`` before a Session
        # opens, as on a session handle.
        initial_turn = harness_session.InitialTurn(message=handles.checked_message(content))
        handles.checked_output_type(output_type)
        key = handles.checked_idempotency_key(idempotency_key)
        output_format = output_type if output_type is not None else self.output_type
        # Bad client tool answers fail before a session starts.
        client_tool_registry = self._client_tool_registry(on_client_tool)
        # The start carries the message as the session's initial turn: one request starts both. A run
        # with its own output type starts the session idle, then starts the turn with that output type,
        # so it applies to that turn only.
        start_turn = initial_turn if output_type is None else None
        if self._bundle.remote_deployment is None and key is None:
            run_runtime: local._AgentsSdkLocalRuntime | None = None
            if (
                on_approval is None
                and on_sign_in is None
                and self._bundle.local_runtime is None
                and self._to_agent_config().effective_subagent_policy() is None
            ):
                # Its record is all the caller gets, so its session ends with its turn.
                run_runtime = local._process_runtime()
            # The attached client keeps the session, and answers its client tools, while the handle
            # waits on its turn; once both are gone and the tree is idle, the local runtime closes it.
            with handles.noting_a_left_start("agent.run", "the session may have started", "that session's", key):
                created = await self._create_session(initial_turn=start_turn, client_tools=client_tool_registry)
            async with created as client:
                if run_runtime is not None:
                    run_runtime.close_after_turns(client.session_id)
                session = self.session(client.session_id, on_approval=on_approval, on_sign_in=on_sign_in)
                turns = client.state.turns.items if client.state.turns is not None else []
                turn_id = turns[0].id if turns else None
                async with client_tools_registry.raising_answer_failures(client):
                    with handles.host_wait_budget(client, timeout) as budget:
                        # With tool_errors="raise", a client tool's exception raises here; its call stays open.
                        state = await _raising_from_client_tools(
                            client,
                            _run_initial_turn(
                                session,
                                turn_id,
                                content,
                                output_format,
                                None,
                                budget,
                                on_event,
                                client_tool_registry,
                                turn_output_type=output_type,
                            ),
                        )
                    state = await _raising_from_client_tools(
                        client,
                        handles.with_running_answers_sent(
                            client,
                            self.session(session.id),
                            state,
                            output_format,
                            on_event,
                            client_tool_registry,
                        ),
                    )
            if run_runtime is not None and not isinstance(state, Running | Blocked):
                # Ended before the record is returned, sandbox included.
                await run_runtime.end_finished_tree(client.session_id)
            return state
        # A deployed start notes where it was itself: before its request was sent, it adds none.
        with (
            handles.noting_a_left_start("agent.run", "the session may have started", "that session's", key)
            if self._bundle.remote_deployment is None
            else nullcontext()
        ):
            session, turn_id = await self._start_session(
                idempotency_key=key,
                on_approval=on_approval,
                on_sign_in=on_sign_in,
                initial_turn=start_turn,
                for_run=True,
            )
        async with AsyncExitStack() as attached:
            with handles.noting_a_left_session(session.id, turn_id):
                answering = await attached.enter_async_context(
                    self._answering_client_tools(session.id, client_tool_registry)
                )
                await attached.enter_async_context(client_tools_registry.raising_answer_failures(answering))
                if turn_id is None and key is not None and start_turn is not None:
                    # A repeated key: the session's first turn is the one its first start began.
                    turn_id = await _first_turn_id(session)
            with handles.host_wait_budget(answering, timeout) as budget:
                # With tool_errors="raise", a client tool's exception raises here; its call stays open.
                state = await _raising_from_client_tools(
                    answering,
                    _run_initial_turn(
                        session,
                        turn_id,
                        content,
                        output_format,
                        # A run with its own output type starts its turn with the key, so a repeated key
                        # gets the same turn back, whatever its message or output type (ADR 0049).
                        key,
                        budget,
                        on_event,
                        client_tool_registry,
                        turn_output_type=output_type,
                    ),
                )
            return await _raising_from_client_tools(
                answering,
                handles.with_running_answers_sent(
                    answering, self.session(session.id), state, output_format, on_event, client_tool_registry
                ),
            )

    @deprecated(
        "Agent.local_runtime() is deprecated; agent.run(), agent.start_session() and agent.session(id) use "
        "the event loop's local runtime. Set program_timeout_seconds= with "
        "async with agents.local_runtime(program_timeout_seconds=...), and the experimental "
        "event_log_directory= with async with agents.local_runtime(event_log_directory=...).",
        category=DeprecationWarning,
    )
    @asynccontextmanager
    async def local_runtime(
        self,
        *,
        program_timeout_seconds: float | None = None,
        event_log_directory: Path | str | None = None,
        journal_factory: Annotated[Callable[[str], JsonFileSessionJournal] | None, EXPERIMENTAL] = None,
    ) -> AsyncIterator[Agent]:
        """Bind an Agent to application-owned local Sessions until context exit.

        Deprecated: ``agent.run``, ``agent.start_session`` and ``agent.session(id)`` use the event
        loop's local runtime. This method still works as before, but warns. Set
        ``program_timeout_seconds`` for every local session of the event loop whose agent sets none with
        ``async with agents.local_runtime(program_timeout_seconds=...)``, and ``event_log_directory``, an
        experimental keyword there, with ``async with agents.local_runtime(event_log_directory=...)``.

        Closing an attached client only detaches it. Context exit shuts down
        all workers, then their shared root workspace. Each Session Tree takes its
        subagent policy from the root agent's ``subagent_policy``.

        ``program_timeout_seconds`` sets the time budget of each program, the code the model runs
        with ``run_typescript``, in every Session of this runtime, unless the agent sets its own
        ``program_timeout_seconds``. It defaults to 60 seconds. The
        budget applies to the whole program, not to each tool call. Once the budget is used up, the
        program stops before its next step and the model gets a ``ProgramBudgetExceeded`` error. If a
        call to one of your tools is still running after the whole budget, the runtime stops waiting
        for it and the call fails with ``tool_timeout``. An ``async def`` tool is cancelled; a ``def``
        tool keeps running in its thread until it returns. Time spent waiting for approvals and hooks
        does not count. It must be greater than 0 and at most 4 hours (14400 seconds).

        ``event_log_directory`` keeps an audit log of each Session, its subagents included: every
        committed event is appended as one JSON line to ``<event_log_directory>/<session id>/events.jsonl``,
        and the file stays after the process stops. Without it, no file is written.

        Args:
            journal_factory: Experimental; see ``agents.local_runtime``.
        """
        if journal_factory is not None:
            # The body runs in the block's __aenter__, which the caller's async with line awaits.
            warn_experimental("journal_factory=", stacklevel=3)
        runtime = local._AgentsSdkLocalRuntime(
            completion_provider=self._bundle.completion_provider,
            program_policy=local._program_policy(program_timeout_seconds),
            event_log_directory=event_log_directory,
            journal_factory=journal_factory,
        )
        async with self._bind_local_runtime(runtime) as bound:
            yield bound

    @asynccontextmanager
    async def _bind_local_runtime(self, runtime: local._AgentsSdkLocalRuntime) -> AsyncIterator[Agent]:
        if self._bundle.remote_deployment is not None or self._bundle.local_runtime is not None:
            await runtime.close()
            raise SdkError("local_runtime requires an unbound local Agent")
        bound = self.model_copy()
        bound._bundle.local_runtime = runtime
        try:
            yield bound
        finally:
            await runtime.close()

    def override(self, *, model: testing.ScriptedModel) -> Self:
        """Return a copy of this agent that sends its model calls to ``model``. This agent is unchanged.

        Call it on a local agent: on a deployed agent, it raises ``SdkError``.

        Args:
            model: The scripted model that answers the copy's model calls, in tests.
        """
        if self._bundle.remote_deployment is not None:
            raise SdkError("Agent.override works only on a local Agent, not on a deployment handle")
        if self._bundle.local_runtime is not None:
            raise SdkError("Call Agent.override before local_runtime(), then call local_runtime() on the copy")
        overridden = self.model_copy()
        overridden._bundle.completion_provider = model
        return overridden

    def _require_real_model(self) -> None:
        if self._bundle.completion_provider is not None:
            raise UnsupportedAgentFeatureError(
                "testing.ScriptedModel",
                "it answers model calls only in the test process. agents serve, agents deploy and "
                "to_workflow() need a real model. Use override() in tests only.",
            )

    def _require_real_tools(self) -> None:
        # A mocked copy keeps the agent's name, so a deployment of it would replace the real agent's.
        if self._bundle.harness is not None and self._bundle.harness._mocked_tools:
            raise UnsupportedAgentFeatureError(
                "experimental.with_mocked_tools",
                "its mocks are for tests and evaluations in your process. agents serve, agents deploy, agents chat, "
                "run_worker() and to_workflow() need the agent's real tools. Use with_mocked_tools() in tests and "
                "evaluations only.",
            )

    @deprecated(
        "Agent.get_session() is deprecated; use agent.session(session_id), which returns an agents.Session "
        "handle, then session_protocol.attach(session) from mistralai.agents.experimental for the raw client.",
        category=DeprecationWarning,
    )
    @public_errors
    async def get_session(
        self,
        session_id: str,
        *,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
    ) -> harness_session.SessionClient:
        """Attach by Session ID to a local Session that is still known in this process.

        Deprecated: use ``agent.session(session_id)``. This method still works as before and
        returns the raw Session client, but warns, and so does the client's ``run_turn``.

        That is a Session of an Agent with subagents, one of its children, or a Session started
        in the bound `async with agent.local_runtime()`. A Session that an earlier process saved
        through that runtime's ``journal_factory`` is reopened from its journal. It keeps the
        configuration it was created with, including the ``create_session`` options such as
        ``permission_mode``; this Agent must have the same tools, hooks, MCP servers, connectors
        and sandbox. Bind a handle to a deployment-backed Session with
        `Agent.load_from(agent_name=...).session(session_id)`.

        ``on_client_tool`` answers the Session's client tools, as in ``create_session``.
        """
        if self._bundle.remote_deployment is not None:
            raise SdkError(
                "Agent.get_session attaches only to local Sessions; "
                "bind a handle to a deployment-backed Session with "
                "Agent.load_from(agent_name=...).session(session_id)"
            )
        runtime = self._bundle.local_runtime
        if runtime is None:
            if self._to_agent_config().effective_subagent_policy() is None:
                raise SdkError(
                    "Agent.get_session attaches only to the Sessions of an Agent with subagents; "
                    "use agent.session(session_id) for a local Session of an Agent without subagents"
                )
            local._refuse_if_freed_by_block_exit(session_id)
            runtime = local._process_runtime()
        runtime.check_mocked_tools(session_id, self._resolve_harness(None)._mocked_tools)
        return _deprecated_run_turn(
            await runtime.get_session(
                session_id,
                client_tools=self._client_tool_registry(on_client_tool),
                reassemble=lambda: self._reassemble_local_root(runtime, session_id),
            )
        )

    @public_errors
    async def start_session(
        self,
        *,
        history: Sequence[harness_session.HistoryImportEntry] | None = None,
        session_inputs: Mapping[str, contracts.SessionInput] | None = None,
        agent: SessionAgentCustomization | Mapping[str, object] | None = None,
        idempotency_key: IdempotencyKey | None = None,
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
        channels: Annotated[Channels | None, EXPERIMENTAL] = None,
    ) -> handles.Session:
        """Start a session and return its handle.

        A local session runs in this process until its event loop shuts down, and its handle binds
        again only inside that event loop. A session of a deployed agent is kept by Mistral, and its
        handle binds again from any process.

        A second call with the same ``idempotency_key`` returns the same session, even once it is
        running a turn or has ended. A key names one request, and its options are not compared: the
        same key with other options gets an unspecified result. Generate the key once per request,
        for example as a UUID, and reuse it only on that request's retries.

        The handlers stay in this process: they are not part of the start, so the same
        ``idempotency_key`` takes other ones. An answer to a stub that is not a tool of this agent, of
        its guardrails and hooks, or of its subagents raises ``SdkError`` before the start.

        The handle keeps this agent's ``output_type``: ``session.run()``, ``turn.get()`` and
        ``turn.result()`` parse a ``Completed`` output with it when given none.

        With ``channels``, the session starts holding those inbounds as its own, as if a tool had added
        each with ``ctx.session.channels.inbounds.add``. A repeated ``idempotency_key`` returns the first
        session with its inbounds: give a repeat the same ``channels``.

        Args:
            history: Existing entries that seed the session's history. Only a local session takes it.
            session_inputs: The session inputs, keyed by each value's ``input_id``. They are fixed for the
                session's lifetime and delivered only to the tools, hooks and sandbox hooks that declare
                them with ``agents.Depends()``.
            agent: Changes to this agent for this session only, as an ``agents.SessionAgentCustomization``
                or the same keys as a dict: ``additional_instructions`` append to its instructions, and
                ``model`` and ``reasoning_effort`` override its completion defaults. The other settings, such
                as ``temperature``, ``environment`` or ``connectors``, take the names of the ``Agent`` arguments.
                A platform agent, such as ``vibe.code``, takes ``environment.header_bindings``,
                ``auto_compact_threshold``, ``connectors`` and ``skills``. Your own deployed agent takes the
                first three of these and ``instructions``, ``temperature``, ``max_iterations``,
                ``first_output_timeout_seconds``, ``bash_timeout``, ``builtins`` and the sandbox's lifetime,
                timeouts, readiness and ``enable_light_sleep`` settings, when its workers run this release or
                later and the caller may update the agent. For the others, the start raises ``SdkError``. A
                deployment keeps its saved agent unchanged.
            idempotency_key: A key of 1 to 256 characters that makes the start safe to retry.
            on_approval: Answers approvals while a call waits on the handle (see ``Session``).
            on_sign_in: Answers sign-ins while a call waits on the handle, as on ``run``.
            on_client_tool: Answers client tool calls while a call waits on the handle, as on ``run``.
            channels: Experimental. The inbounds the session holds from its start, as
                ``experimental.channels.Channels(inbounds=[...])``, each with
                ``session=channels.this_session()``. A local session gets their events only when it is a
                session of the agent of a ``channels.testing.hub``: ``hub.agent.start_session(...)``. Passing it
                warns ``ExperimentalWarning`` once per process.

        Raises:
            ChannelError: An inbound of ``channels`` cannot be the session's own: its ``code`` says why. For a
                deployed agent, also an inbound class defined in the script you run (``unknown_class``), which
                an agent run in-process accepts. ``channels`` with outbounds is refused with ``unsupported``: a
                session starts with the agent's. A start the deployed agent refuses after the session started
                leaves a failed session that keeps the ``idempotency_key``: start again with another key.
        """
        if channels is not None:
            if not isinstance(channels, Channels):
                raise TypeError(
                    f"start_session channels= takes an experimental.channels.Channels, not {type(channels).__name__}"
                )
            # Past public_errors' wrapper too, so it names the caller's line.
            warn_experimental("channels=", stacklevel=3)
        session, _turn_id = await self._start_session(
            history=history,
            session_inputs=session_inputs,
            agent=agent,
            idempotency_key=idempotency_key,
            on_approval=on_approval,
            on_sign_in=on_sign_in,
            client_tools=self._client_tool_registry(on_client_tool),
            channels=channels,
        )
        return session

    async def _start_session(
        self,
        *,
        history: Sequence[harness_session.HistoryImportEntry] | None = None,
        session_inputs: Mapping[str, contracts.SessionInput] | None = None,
        agent: SessionAgentCustomization | Mapping[str, object] | None = None,
        idempotency_key: str | None = None,
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        client_tools: client_tools_registry.ClientToolRegistry = client_tools_registry.NO_CLIENT_TOOLS,
        initial_turn: harness_session.InitialTurn | None = None,
        for_run: bool = False,
        channels: Channels | None = None,
    ) -> tuple[handles.Session, str | None]:
        # start_session, plus what ``run`` needs: ``initial_turn`` started in the same request, and with
        # ``for_run``, the notes of a deployed start that ``run`` left. Returns the session and the ID of
        # its initial turn when the start names it. The handle's waits answer ``client_tools``.
        key = handles.checked_idempotency_key(idempotency_key)
        if channels is not None:
            # The copy of the registry that the forms are checked against, and a local session's inbounds built
            # from: every class imported by now, also one imported after an earlier in-process session took its copy.
            freeze_registry()
            if channels.outbounds:
                # A start's own outbounds would replace the agent's, and no runtime applies them: refused rather than
                # dropped, as the agents control plane refuses them.
                raise OutboundError(
                    ChannelErrorCode.UNSUPPORTED, "A session cannot start with outbounds of its own yet."
                )
        # The session's own inbounds as the start carries them, checked before anything is created.
        forms = channels._to_session_forms() if channels is not None else []
        customization = SessionAgentCustomization.model_validate(agent) if agent is not None else None
        deployment = self._bundle.remote_deployment
        if deployment is not None:
            if history:
                raise remote_transport.RemoteSessionProcedureUnsupportedError(
                    method="Agent.start_session(history=...)",
                    backend="vibe_agents",
                    reason="the current Agents API start contract cannot import canonical history",
                )
            for inbound in channels.inbounds if channels is not None else ():
                if type(inbound).__module__ == "__main__":
                    raise InboundError(
                        ChannelErrorCode.UNKNOWN_CLASS,
                        f"Inbound class {type(inbound).__qualname__} is defined in the script you run, which the "
                        "agent's worker cannot import: define it in a module the agent's code imports.",
                        inbound_id=inbound.inbound_id,
                    )
            session_id, turn_id = await remote_transport._start_remote_run(
                deployment,
                idempotency_key=key,
                agent=customization,
                session_inputs=session_input_assembly.serialize_session_inputs(session_inputs) or None,
                initial_turn=initial_turn,
                for_run=for_run,
                channels=forms,
            )
            return (
                self._session(session_id, on_approval=on_approval, on_sign_in=on_sign_in, client_tools=client_tools),
                turn_id,
            )
        runtime = self._bundle.local_runtime or local._process_runtime()
        agent_config = self._to_agent_config()
        history_entries = _HISTORY_ENTRIES.validate_python(list(history or ()))

        async def start() -> tuple[str, str | None]:
            # Checked and compiled before the session exists, as the session workflow does: a refusal starts nothing,
            # and leaves the idempotency key free. A repeated key returns the first session without them.
            session_inbounds = self._local_start_inbounds(forms)
            session_id = str(uuid4())
            assembly = self._local_root_assembly(
                runtime,
                session_id,
                agent_config,
                permission_mode=self.permission_mode,
                customization=customization,
            )
            turn_id = await runtime.start_kept_session(
                assembly,
                session_id=session_id,
                history=history_entries,
                session_inputs=session_inputs,
                completion_provider=self._bundle.completion_provider,
                initial_turn=initial_turn,
                session_inbounds=session_inbounds,
            )
            return session_id, turn_id

        if key is None:
            session_id, turn_id = await start()
        else:
            # A repeated key returns the first start's session and initial turn (ADR 0049).
            session_id, turn_id = await runtime.start_once(key, start)
        session = self._session(session_id, on_approval=on_approval, on_sign_in=on_sign_in, client_tools=client_tools)
        # The agent of a test hub: the hub delivers the events of the sessions start_session starts, not run's.
        started = self._bundle.on_local_session_started
        routed = started is not None and not for_run and started(self, session)
        if forms and not routed:
            # From the caller of start_session: this method, start_session, then its public_errors.
            local_session_inbounds.warn_no_events(stacklevel=4)
        return session, turn_id

    def _local_start_inbounds(self, forms: Sequence[ClassInbound]) -> list[StoredSessionInbound]:
        """The inbounds a local session starts holding, compiled as its tools' ``add`` compiles them.

        Raises:
            ChannelError: ``user_identity`` for an agent that acts as its user, or the code the session workflow
                refuses a start's inbound with.
        """
        if not forms:
            return []
        refuse_session_inbounds_for_user_identity(self._resolve_harness(None), self.subagents)
        return local_session_inbounds.compile_start(
            forms, self._declared_inbound_ids(), agent_name=self.name, session_id=None
        )

    def _declared_inbound_ids(self) -> frozenset[str]:
        declared = self._channels()
        return frozenset(inbound.inbound_id for inbound in declared.inbounds) if declared is not None else frozenset()

    @asynccontextmanager
    async def _answering_client_tools(
        self, session_id: str, client_tools: client_tools_registry.ClientToolRegistry
    ) -> AsyncIterator[harness_session.SessionClient | None]:
        """Answer the client tools of a started session from this process until context exit.

        Yields the client that answers them, or ``None`` without client tools.
        """

        if not client_tools:
            yield None
            return
        deployment = self._bundle.remote_deployment
        if deployment is not None:
            client = await remote_transport._get_remote_session(deployment, session_id, client_tools=client_tools)
        else:
            runtime = self._bundle.local_runtime or local._process_runtime()
            client = await runtime.get_session(session_id, client_tools=client_tools)
        async with client:
            yield client

    def session(
        self,
        session_id: str,
        *,
        on_approval: approvals.ApprovalHandler | None = None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
    ) -> handles.Session:
        """Return the handle of one of this agent's sessions by its ID. Sends no request.

        For a deployed agent, an ID that is not a UUID raises ``SdkError`` at once. An unknown ID
        binds too: the first request through the handle raises ``SessionNotFoundError``. The handle
        keeps this agent's ``output_type``, as ``start_session()``'s does. An answer to a stub that
        is not a tool of this agent, of its guardrails and hooks, or of its subagents raises
        ``SdkError`` here.

        In an ``async with agents.local_runtime(journal_factory=...)`` block, a local session that
        an earlier process saved there reopens on the handle's first request, and keeps running in
        this process until the block exits. It must be a session of this agent: one with other
        tools, hooks, MCP servers, connectors or sandbox raises ``SessionConfigMismatchError``,
        and one that another process holds open raises ``SessionInUseError``.

        Args:
            session_id: The ID of the session.
            on_approval: Answers approvals while a call waits on the handle (see ``Session``).
            on_sign_in: Answers sign-ins while a call waits on the handle, as on ``run``.
            on_client_tool: Answers client tool calls while a call waits on the handle, as on ``run``.
        """
        return self._session(
            session_id,
            on_approval=on_approval,
            on_sign_in=on_sign_in,
            client_tools=self._client_tool_registry(on_client_tool),
        )

    def _client_tool_registry(
        self, on_client_tool: client_tools_registry.OnClientTool | None
    ) -> client_tools_registry.ClientToolRegistry:
        """``on_client_tool`` checked against this Agent's tools, as the session answers it."""
        if self._bundle.remote_deployment is None and isinstance(
            on_client_tool, client_tools_registry.ClientToolAnswers
        ):
            # A deployment-backed Agent has no tool objects: its tools are on the deployment.
            client_tools_registry.check_answered_tools(on_client_tool, self._tool_objects())
        return client_tools_registry.build_client_tool_registry(on_client_tool, tool_errors=self.tool_errors)

    def _session(
        self,
        session_id: str,
        *,
        on_approval: approvals.ApprovalHandler | None,
        on_sign_in: sign_ins._SignInHandler | None = None,
        client_tools: client_tools_registry.ClientToolRegistry = client_tools_registry.NO_CLIENT_TOOLS,
    ) -> handles.Session:
        """``session(session_id)``, whose waits answer ``client_tools``."""
        handler = self._with_tools(on_approval)
        tools = approval_requests.tools_by_id(self._tool_objects())
        if self._bundle.remote_deployment is not None:
            return handles.remote_session(
                self._bundle.remote_deployment,
                session_id,
                on_approval=handler,
                on_sign_in=on_sign_in,
                output_type=self.output_type,
                tools=tools,
                client_tools=client_tools,
            )
        return handles.local_session(
            self._bundle.local_runtime,
            session_id,
            on_approval=handler,
            on_sign_in=on_sign_in,
            output_type=self.output_type,
            tools=tools,
            client_tools=client_tools,
            reassemble=self._reassemble_local_root,
            completion_provider=self._bundle.completion_provider,
            mocked_tools=self._resolve_harness(None)._mocked_tools,
        )

    def _with_tools(self, handler: approvals.ApprovalHandler | None) -> approvals.ApprovalHandler | None:
        """``handler``, whose requests carry the tool objects of this Agent, of its guardrails and
        hooks, and of its subagents, at any depth."""
        return approvals.with_tools(handler, self._tool_objects())

    def _tool_objects(self) -> list[approval_requests._Tool]:
        """The tool objects the model can call in a session of this Agent: its own, its guardrails'
        and hooks', and those of its subagents, at any depth."""
        harness = self._bundle.harness
        tools: list[contracts.HarnessTool] = []
        if harness is not None:
            tools.extend(harness.tools)
            tools.extend(tool for hook in [*harness.guardrails, *harness.hooks] for tool in hook.tools)
        pending = list(self.subagents)
        while pending:
            subagent = pending.pop()
            tools.extend(subagent.tools or ())
            tools.extend(tool for hook in subagent.hooks or () for tool in hook.tools)
            pending.extend(subagent.subagents or ())
        return [tool_authoring.author_tool(tool) for tool in tools]

    def _reassemble_local_root(self, runtime: local._AgentsSdkLocalRuntime, session_id: str) -> assemble.AgentAssembly:
        # A saved Session keeps the configuration it was saved with; this builds the resources
        # that this process supplies again, which must match the saved ones.
        return self._local_root_assembly(
            runtime, session_id, self._to_agent_config(), permission_mode=self.permission_mode
        )

    def _local_root_assembly(
        self,
        runtime: local._AgentsSdkLocalRuntime,
        session_id: str,
        agent_config: harness_session.AgentConfig,
        *,
        permission_mode: authoring_types.PermissionMode,
        customization: SessionAgentCustomization | None = None,
    ) -> assemble.AgentAssembly:
        if customization is not None and (changed := changed_settings(customization)):
            raise SdkError(
                f"agent= settings {', '.join(sorted(changed))} apply only to a Session of a deployed agent; a local "
                "Session takes model, reasoning_effort and additional_instructions"
            )
        harness = self._resolve_harness(None)
        if harness._mocked_tools and runtime.journals is not None:
            raise SdkError(
                "experimental.with_mocked_tools(): a mocked copy runs no session that a local runtime saves "
                "(journal_factory): a reopened session would not keep its mocks. Run it on a runtime without "
                "journal_factory"
            )
        # Children are rebuilt from the durable definition, so their worker callables must be
        # resolvable through the runtime's resolver under this Session's provider ID.
        harness = self._resolve_harness(None)
        assembly = assemble.assemble_agent(
            agent_config,
            harness,
            permission_mode=permission_mode,
            subagents=self.subagents,
            session_id=session_id,
            capability_provider_id=session_id,
            capability_resolver=runtime.capability_resolver,
            customization=customization,
            tool_errors=self.tool_errors,
        )
        try:
            refuse_session_inbounds_for_user_identity(harness, self.subagents)
            session_inbounds_refused = None
        except ChannelError as refused:
            session_inbounds_refused = refused
        return dataclasses.replace(
            assembly,
            agent_description=self.description,
            start_instructions=self._start_instructions(),
            declared_inbound_ids=self._declared_inbound_ids(),
            agent_name=self.name,
            session_inbounds_refused=session_inbounds_refused,
        )

    def to_workflow(
        self,
        name: str | None = None,
        *,
        type: WorkflowType = "session",
    ) -> type:
        """The workflow class that runs this agent's sessions, to register on a Workflows worker you run yourself.

        `agents deploy`, `agents serve` and `run_worker()` build it for you. The workflow calls the
        Agents API with the credential the worker runs with.

        Args:
            name: The workflow's name. Defaults to the agent's `name`; an agent without a name needs it.
            type: The kind of workflow: only `"session"`. `"chat"` raises `UnsupportedAgentFeatureError`.
        """
        # The builders are imported lazily to avoid an agent<->app import cycle.
        # The Workflow calls the Agents API with the worker's own credential, so its Sessions can run
        # the subagents their start input allows.
        from mistralai.vibe_agents.sdk.app import deployment  # noqa: PLC0415
        from mistralai.vibe_agents.sdk.app.worker.control_plane import (  # noqa: PLC0415
            WorkflowSessionControlPlaneBinding,
        )
        from mistralai.vibe_agents.sdk.assembly.workflow import build_workflow  # noqa: PLC0415

        # A worker run with mistralai.workflows.run_worker() reads only SERVER_URL. Apply MISTRAL_API_URL,
        # as agents serve and Agent.run_worker() do, so a self-hosted install is not left on the SaaS default.
        deployment.use_mistral_api_url()
        return build_workflow(
            self,
            name=name,
            harness=None,
            type=type,
            session_control_plane=WorkflowSessionControlPlaneBinding.from_worker_credential(),
        )

    async def run_worker(
        self,
        *,
        workflow_name: str | None = None,
        deployment_name: str | None = None,
    ) -> None:
        """Run this agent as a durable worker until cancelled, without registering it.

        Something else must route sessions to the worker: `agents deploy`, `agents serve`, or the
        platform that runs it. The worker polls the task queue named by `deployment_name`, else by
        `DEPLOYMENT_NAME`, else the queue the control plane registered for the agent's name.

        The workflow takes the agent name unless `workflow_name` is given, for a platform that
        dispatches sessions to another workflow name.

        The worker logs as any Workflows worker does: at `LOG_LEVEL` (default `INFO`) in `LOG_FORMAT`
        (default `console`). A logging setup the program made before the call wins.

        Args:
            workflow_name: The name the workflow registers under. Defaults to the agent's name.
            deployment_name: The task queue to poll. Defaults to `DEPLOYMENT_NAME`, else the queue the
                control plane registered for the agent's name.

        Raises:
            ValueError: The task queue's name holds a character other than letters, digits, `-`, `_` and `.`,
                or no task queue is named and no agent is registered under the agent's name.
        """
        from mistralai.vibe_agents.sdk.app.worker import runner  # noqa: PLC0415

        await runner.run_worker(self, workflow_name=workflow_name, deployment_name=deployment_name)

    def _resolve_harness(self, harness: contracts.Harness | None) -> contracts.Harness:
        # Resolution order: a per-call session harness= wins, then the agent's constructor harness,
        # else the default.
        if harness is not None:
            return harness
        if self._bundle.harness is not None:
            return self._bundle.harness
        return _default_harness()

    def _resolve_nuage_harness(self, harness: object | None) -> object:
        from mistralai.workflows.plugins.nuage_v2.sdk._internal import harness as sdk_harness  # noqa: PLC0415

        if harness is None and self._bundle.harness is not None:
            harness = self._bundle.harness
        if harness is None:
            return sdk_harness.Harness()
        if isinstance(harness, sdk_harness.Harness):
            return harness
        raise SdkError("the legacy session runtime accepts only its legacy Harness authoring")

    def _open_session(
        self,
        *,
        harness: sdk_harness.Harness | None = None,
        state: dict[str, object] | None = None,
        sandbox_union: environment_base.Sandbox | None = None,
        github: github_models.GitHubParams | None = None,
        control_plane: bool = False,
        platform_requested_skills: Sequence[RequestedSkillInput] = (),
        requested_skill_source: skill_state_manager_models.RequestedSkillInputSource | None = None,
        control_plane_identity: workflow_models.WorkflowIdentity | None = None,
        inherited_skill_states: sdk_session.InheritedSkillStates | None = None,
    ) -> sdk_session.Session:
        # Retained Nuage-only factory: build its legacy Session or resume it from a continue-as-new
        # snapshot. Public start_session()/run() use the Harness Session Protocol instead.
        from mistralai.workflows.plugins.nuage_v2.sdk._internal import session as sdk_session  # noqa: PLC0415

        _require_unsandboxed_workflow()
        if self.builtins != authoring_types.Builtins():
            raise SdkError("the legacy session runtime cannot turn off builtins")
        if self.output_type is not None:
            raise SdkError("the legacy session runtime does not support output_type")
        if state is not None:
            resumed = _resume_from_state(state)
            resolved, history = resumed.harness, resumed.history
            platform_requested_skills = [*resumed.platform_requested_skills, *platform_requested_skills]
        else:
            resolved = self._resolve_nuage_harness(harness)
            history = None
        session = sdk_session.Session._create_for_agent(
            self,
            harness=resolved,
            github=github,
            control_plane=control_plane,
            platform_requested_skills=platform_requested_skills,
            requested_skill_source=requested_skill_source,
            control_plane_identity=control_plane_identity,
            inherited_skill_states=inherited_skill_states,
            history=history,
            # This session takes 0 for "not set".
            auto_compact_threshold=self.auto_compact_threshold or 0,
            sandbox_union=sandbox_union,
        )
        remote = self._bundle.remote_deployment
        session._deployment_id = (
            str(remote.agent_deployment_id or remote.agent_deployment_name) if remote is not None else None
        )
        return session

    @classmethod
    def load_from(
        cls,
        *,
        agent_name: str | None = None,
        agent_id: str | None = None,
        server_url: str | None = None,
        api_key: str | None = None,
        client: Client | None = None,
    ) -> Agent:
        """Build a lazy handle to a deployed agent, by its name or its ID.

        Pass exactly one of ``agent_name`` or ``agent_id``, of an agent deployed with Studio
        (self-hosted or Mistral-managed). To continue a session, bind a handle to it with ``.session(session_id)``.

        Without ``client``, ``server_url`` and ``api_key`` build one with no shared connection pool:
        each session then opens its own, which closes with the session and serves the event loop
        that opened it. Pass either ``client`` or them, not both.

        Args:
            agent_name: The name the agent was deployed under.
            agent_id: The ID of one version of the deployed agent, a UUID, such as the one `agents serve
                --no-default` or `agents deploy --no-default` prints. Each session runs that version, even when the
                agent's name resolves to another one; starting a version that is not the default needs the right to
                update the workspace's agents. Once that version is shut down, for example when a redeploy replaces
                the default, a start raises ``RemoteAgentDeploymentNotFoundError``: load the agent by name to follow
                its redeploys. A patched agent's ID also works: each session then starts on the version it was patched
                from, with the patched settings. A patch of the default version starts by the name, so it follows the
                name's redeploys.
            server_url: The Mistral API root, as ``agents.Client`` takes it.
            api_key: The API key, as ``agents.Client`` takes it.
            client: The client that the agent and its sessions send their requests through.
        """
        if (agent_name is None) == (agent_id is None):
            raise SdkError("Pass exactly one of agent_name or agent_id")
        try:
            parsed_agent_id = UUID(agent_id) if agent_id is not None else None
        except ValueError as error:
            raise SdkError("agent_id must be a UUID") from error
        control_plane = _control_plane_client(client, server_url=server_url, api_key=api_key)
        # A handle only addresses an agent the control plane already serves, so it may name a builtin.
        with allow_reserved_agent_name():
            agent = cls(model=_DEFAULT_MODEL, name=agent_name or DEFAULT_AGENT_NAME)
        agent._bundle.remote_deployment = control_plane._agent_deployment(
            agent_deployment_id=parsed_agent_id, agent_deployment_name=agent_name
        )
        return agent

    @deprecated(
        "Agent.create_session() is deprecated; use Agent.start_session(), which takes the same history=, "
        "session_inputs= and agent= options and returns an agents.Session handle.",
        category=DeprecationWarning,
    )
    @public_errors
    async def create_session(
        self,
        *,
        permission_mode: authoring_types.PermissionMode | None = None,
        history: list[harness_session.HistoryImportEntry] | None = None,
        output_type: type[BaseModel] | None = None,
        agent: SessionAgentCustomization | dict[str, str] | None = None,
        session_inputs: Mapping[str, contracts.SessionInput] | None = None,
        idempotency_key: IdempotencyKey | None = None,
        initial_turn: harness_session.InitialTurn | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
    ) -> harness_session.SessionClient:
        """Create an attached local or deployment-backed Harness Session.

        Deprecated: use ``Agent.start_session``. This method still works as before and returns the
        raw Session client, but warns, and so does the client's ``run_turn``. ``permission_mode``
        overrides the agent's permission mode for a local session and is deprecated too: set
        ``permission_mode=`` or ``permission_policy=`` on the Agent.

        A deployment-backed Session speaks the Session v1 stream, which serves history entries,
        turns, session status and callbacks, but no ``notice`` or ``error`` event.

        ``agent`` customizes the saved Agent for this Session only, leaving the deployment unchanged:
        ``additional_instructions`` append to the base instructions, and ``model`` and
        ``reasoning_effort`` override the saved completion defaults. A custom completion provider rejects
        the ``model`` and ``reasoning_effort`` overrides; configure that provider directly instead.

        ``session_inputs`` supplies the Session inputs keyed by each value's ``input_id``;
        they are fixed for the Session's lifetime and delivered only to the tools, hooks and
        sandbox hooks that declare them with ``agents.Depends()``.

        ``idempotency_key`` (1 to 256 characters) makes a deployment-backed start safe to retry:
        a retry by the same caller with the same key returns the original Session. A key names one
        request and is not compared with it: the same key with another request gets an unspecified
        result. Use a UUID (or a similar random value) generated once per
        request and reused on each retry.
        A retry that reaches a Session already in a turn waits for that turn to end; one that
        reaches an ended Session fails. An in-process Session lives only in this process, so the
        key has no effect there.

        ``initial_turn`` starts the Session with that message as its first Turn, which the client
        state holds once this returns. A deployment-backed Session needs Session v1. A control plane
        or an Agent that predates ``initial_turn`` starts the Session idle, with no Turn.

        ``on_client_tool`` answers the agent's client tools for every turn run with ``run_turn``, its
        subagents' included. A function takes an ``agents.ClientToolCall`` and returns the result
        the model reads, synchronously or not. ``agents.ClientToolAnswers`` holds one answer per
        tool, each bound with ``<tool>.answer(function)``, and a ``default`` function for every other
        call. If an answer raises, the model gets a failed tool call. Neither gets a sign-in: it opens as
        an ``agents.OpenSignIn``, answered with ``agents.SignInAnswer``.
        """
        if permission_mode is not None:
            warnings.warn(
                "Agent.create_session(permission_mode=...) is deprecated: a Session cannot override the "
                "Agent's permissions. Set permission_mode= or permission_policy= on the Agent instead.",
                DeprecationWarning,
                # The caller's line: past this method and its ``public_errors`` wrapper.
                stacklevel=3,
            )
        client = await self._create_session(
            permission_mode=permission_mode,
            history=history,
            output_type=output_type,
            agent=agent,
            session_inputs=session_inputs,
            idempotency_key=idempotency_key,
            initial_turn=initial_turn,
            client_tools=self._client_tool_registry(on_client_tool),
        )
        return _deprecated_run_turn(client)

    async def _create_session(
        self,
        *,
        permission_mode: authoring_types.PermissionMode | None = None,
        history: list[harness_session.HistoryImportEntry] | None = None,
        output_type: type[BaseModel] | None = None,
        agent: SessionAgentCustomization | dict[str, str] | None = None,
        session_inputs: Mapping[str, contracts.SessionInput] | None = None,
        idempotency_key: IdempotencyKey | None = None,
        initial_turn: harness_session.InitialTurn | None = None,
        client_tools: client_tools_registry.ClientToolRegistry = client_tools_registry.NO_CLIENT_TOOLS,
    ) -> harness_session.SessionClient:
        # create_session without its deprecation warnings, for the SDK's own callers. Closing the
        # client of a local session that has no work left ends it before the close returns, as when
        # it ran in a runtime of its own.
        # The session's client answers ``client_tools``.
        if self.permission_policy is not None and permission_mode not in (None, "auto"):
            raise SdkError("permission_mode cannot override an Agent custom permission policy")
        client_tool_registry = client_tools
        selected_permission_mode = permission_mode if permission_mode is not None else self.permission_mode
        if selected_permission_mode not in ("auto", "ask", "deny"):
            raise SdkError(f"invalid permission_mode {selected_permission_mode!r}; expected 'auto', 'ask', or 'deny'")
        # Checked in both run modes, so a key that a deployment would refuse also fails in-process.
        handles.checked_idempotency_key(idempotency_key)
        customization = SessionAgentCustomization.model_validate(agent) if agent is not None else None
        if self._bundle.remote_deployment is not None:
            if permission_mode is not None:
                raise remote_transport.RemoteSessionProcedureUnsupportedError(
                    method="Agent.create_session(permission_mode=...)",
                    backend="vibe_agents",
                    reason=(
                        "a deployment-backed Session uses the permission mode pinned in its "
                        "deployed Agent configuration"
                    ),
                )
            if output_type is not None:
                raise remote_transport.RemoteSessionProcedureUnsupportedError(
                    method="Agent.create_session(output_type=...)",
                    backend="vibe_agents",
                    reason="a deployment-backed Session uses the completion config pinned in its deployed Agent",
                )
            serialized_inputs = session_input_assembly.serialize_session_inputs(session_inputs) or None
            if customization is None:
                return await remote_transport._create_remote_session(
                    self._bundle.remote_deployment,
                    history=history,
                    idempotency_key=idempotency_key,
                    session_inputs=serialized_inputs,
                    initial_turn=initial_turn,
                    client_tools=client_tool_registry,
                )
            return await remote_transport._create_remote_session(
                self._bundle.remote_deployment,
                history=history,
                idempotency_key=idempotency_key,
                agent=customization,
                session_inputs=serialized_inputs,
                initial_turn=initial_turn,
                client_tools=client_tool_registry,
            )
        session_id = str(uuid4())
        agent_config = self._to_agent_config(output_type=output_type)
        # Without a bound runtime, the session runs in the event loop's runtime, as every local session
        # does: it is listed, agent.session(id) reaches it, and an agents.local_runtime() block's exit
        # stops it. Closing the client detaches it; the runtime ends the tree once it is idle.
        local_runtime = self._bundle.local_runtime or local._process_runtime()
        bound_assembly = self._local_root_assembly(
            local_runtime,
            session_id,
            agent_config,
            permission_mode=selected_permission_mode,
            customization=customization,
        )
        return await local_runtime.create_session(
            bound_assembly,
            history=history,
            session_id=session_id,
            session_inputs=session_inputs,
            completion_provider=self._bundle.completion_provider,
            initial_turn=initial_turn,
            client_tools=client_tool_registry,
            end_idle_tree_on_close=True,
        )

    @classmethod
    @deprecated(
        "Agent.load_session() is deprecated; use Agent.load_from(agent_name=...).session(session_id), which "
        "returns an agents.Session handle, then session_protocol.attach(session) from "
        "mistralai.agents.experimental for the raw client.",
        category=DeprecationWarning,
    )
    @public_errors
    async def load_session(
        cls,
        session_id: str,
        *,
        server_url: str | None = None,
        api_key: str | None = None,
        client: Client | None = None,
        on_client_tool: client_tools_registry.OnClientTool | None = None,
    ) -> harness_session.SessionClient:
        """Reattach to a durable session by its ID alone, without the agent's code or name.

        Deprecated: use ``Agent.load_from(agent_name=...).session(session_id)``. This method still
        works as before and returns the raw Session client, but warns, and so does the client's
        ``run_turn``.

        ``on_client_tool`` answers the Session's client tools, as in ``create_session``.

        ``client``, ``server_url`` and ``api_key`` are those of ``Agent.load_from``.
        """
        control_plane = _control_plane_client(client, server_url=server_url, api_key=api_key)
        return _deprecated_run_turn(
            await remote_transport._get_remote_session(
                control_plane._agent_deployment(),
                session_id,
                # No agent here: its client tools take the default tool_errors.
                client_tools=client_tools_registry.build_client_tool_registry(on_client_tool),
            )
        )

    def _redaction(self) -> tuple[OperationDataTransformer, ...] | None:
        """The policies a worker applies to this Agent's telemetry, or ``None`` for the worker's default."""

        return self._bundle.redaction


class _DeprecatedRunTurnClient(client_tools_registry.ClientToolSessionClient):
    """The raw Session client of the deprecated Agent methods: its ``run_turn`` warns.

    ``agent.run`` and ``agents chat`` keep the plain client, so they do not warn.
    """

    @deprecated(
        "SessionClient.run_turn() is deprecated; use agents.Session: session.run() runs a turn and "
        "turn.iter_events() gives its events.",
        category=DeprecationWarning,
    )
    def run_turn(
        self,
        message: list[harness_session.ContentBlock],
        *,
        message_entry_id: HistoryEntryId | None = None,
        idempotency_key: str | None = None,
        context_messages: list[harness_session.ContextMessage] | None = None,
        output_type: type[BaseModel] | harness_session.OutputType | None = None,
    ) -> AsyncGenerator[harness_session.ClientEvent]:
        return super().run_turn(
            message,
            message_entry_id=message_entry_id,
            idempotency_key=idempotency_key,
            context_messages=context_messages,
            output_type=output_type,
        )


def _deprecated_run_turn(client: harness_session.SessionClient) -> harness_session.SessionClient:
    # The client is built deep in the transports, which also serve the SDK's own callers; its class
    # is swapped here instead. It adds no state, so the swap keeps the client as it is.
    if type(client) is client_tools_registry.ClientToolSessionClient:
        client.__class__ = _DeprecatedRunTurnClient
    return client


def _control_plane_client(client: Client | None, *, server_url: str | None, api_key: str | None) -> Client:
    """The ``agents.Client`` of ``load_from`` and ``load_session``: ``client``, else one without a pool
    built from ``server_url`` and ``api_key``."""
    from mistralai.vibe_agents.sdk.client.api_client import Client  # noqa: PLC0415

    if client is None:
        return Client._per_call(api_key=api_key, server_url=server_url)
    if not isinstance(client, Client):
        raise SdkError(f"client must be an agents.Client or None, got {type(client).__name__}")
    if server_url is not None or api_key is not None:
        raise SdkError("Pass client= or server_url= and api_key=, not both: the client has its own")
    return client


def _require_unsandboxed_workflow(error_type: type[Exception] = SdkError) -> None:
    # Fail fast instead of hanging. An agent does legit non-deterministic work (env reads, asyncio tasks)
    # in the workflow thread; under Temporal's determinism sandbox that work wedges silently before the
    # agent loop, so a worker workflow that forgot enforce_determinism=False just times out with no
    # signal. Local runs and activities return False here, so this only fires on a misconfigured worker.
    if temporalio.workflow.unsafe.in_sandbox():
        raise error_type(
            "The Agents SDK is running inside Temporal's determinism sandbox, which blocks the agent "
            "runtime and will hang. Define the workflow with enforce_determinism=False, e.g. "
            "@workflows.workflow.define(name=..., enforce_determinism=False). See the worker docs."
        )


def _parse_compaction_completion(completion: object) -> CompletionConfig:
    not_a_config = f"Agent compaction_completion takes a completion config, not {type(completion).__name__}"
    if not isinstance(completion, BaseModel):
        raise SdkError(not_a_config)
    try:
        return parse_completion_config(completion)
    except (UnsupportedCompletionProviderError, ValidationError) as error:
        raise SdkError(not_a_config) from error


def with_mocked_tools(agent: Agent, mocks: Mapping[str, MockedTool]) -> Agent:
    """Return a copy of ``agent`` whose MCP and connector tools in ``mocks`` return a mock's result.

    Use it to test or evaluate an agent whose tools act for real, such as one that sends emails. A mocked
    tool's server is never called: the mock gets the call's arguments and returns the tool's result. The
    model still gets the server's tool list, and reads the mock's result as the server's. Every other tool
    runs for real. The mocks apply to the agent's subagents too. ``agent`` is unchanged.

    A mock is a plain or async function; a plain one runs in a thread. It returns the tool's text as a
    ``str``, its structured content as a ``dict``, or an ``agents.ToolResult``, for example
    ``agents.ToolResult.error(...)``. An ``Exception`` it raises, or its own ``asyncio.CancelledError``, follows
    ``Agent(tool_errors=...)``, as a Python tool's does: ``agents.ToolError`` keeps its message, and ``"raise"``
    fails the turn. Anything else it raises, such as ``pytest.fail``, ends the Session that called the mock with
    that error. A mock that outlasts
    the server's ``tool_timeout_seconds`` fails the call, as a server does. The call's history entry gets the
    annotation ``"mocked": true``, and its tool span the attribute ``mistral.tool.mocked``; both are
    experimental, as this function is.

    A misspelled mock never lets the real tool run. A Session of the copy checks each mock against the tool
    list of its MCP server: when the server does not list a mocked tool, the Session calls no tool of that
    server, and its tools are unavailable to the model. A connector mock must name a connector of the agent
    or its subagents. When every agent of the tree that has connectors uses ``agents.all_connectors()``, it can
    also name a connector of the user: a Session whose user has no such connector fails to start with
    ``agents.MistralConnectorNotFoundError``.
    The mocks are for tests and evaluations in your process: ``agents serve``, ``agents deploy`` and
    ``to_workflow()`` refuse the copy, which keeps the agent's name. A session keeps the mocks it started
    with: a handle of an agent with other mocks, or none, raises ``SdkError`` on a live session of the copy, and
    the copy raises it on one it did not start. The copy runs no session that a local runtime saves
    (``journal_factory``), since a reopened session would not keep its mocks.

    Args:
        agent: The agent to mock tools of, built with ``agents.Agent(...)``.
        mocks: Each mock by tool ID: ``<namespace>.<name>``, as ``agents.hook.PreToolCall.tool_id`` gives it,
            such as ``linear.create_issue`` for an MCP server or ``connector_gmail.send_email`` for the
            connector ``gmail``. A connector's namespace is ``connector_`` then its name, with the same case;
            any character other than a letter, a digit or ``_`` is written ``_``.

    Raises:
        TypeError: ``agent`` is not an ``agents.Agent``, a tool ID is not a ``str``, or a mock is not callable.
        SdkError: ``agent`` is a deployment handle or is bound to a local runtime, a tool ID is not
            ``<namespace>.<name>``, names a Python tool of the agent or its subagents, or names an MCP server
            or a connector that neither the agent nor its subagents have.
    """

    if not isinstance(agent, Agent):
        raise TypeError(f"experimental.with_mocked_tools() takes an agents.Agent, not a {type(agent).__name__}")
    if agent._bundle.remote_deployment is not None:
        raise SdkError(
            "experimental.with_mocked_tools() works only on an agent you define in code, not on a deployment handle"
        )
    if agent._bundle.local_runtime is not None:
        raise SdkError(
            "experimental.with_mocked_tools() takes an agent that is not bound to a local runtime yet: mock the "
            "agent first, then bind the copy"
        )
    harness = agent._resolve_harness(None)
    known = _MockableNamespaces.of_tree(harness, agent.subagents)
    for tool_id, mock in mocks.items():
        _check_mocked_tool(tool_id, mock, known)
    copied = agent.model_copy()
    copied._bundle.harness = harness._with_mocked_tools(mocks)
    return copied


@dataclasses.dataclass(frozen=True, slots=True)
class _MockableNamespaces:
    """The tool namespaces of the MCP servers and connectors an agent tree declares."""

    mcps: frozenset[str]
    connectors: frozenset[str]
    python_tools: frozenset[str]
    """The IDs of the tree's Python and client tools: those of its agents, guardrails and hooks."""
    checks_undeclared_connectors: bool
    """Whether a Session checks a connector mock that no agent of the tree declares.

    Only a listing of every connector of the user, from ``all_connectors()``, can check such a mock. So every
    agent of the tree that has connectors must use ``all_connectors()``: a listing of declared connectors only
    would mount the real connector that a misspelled mock was meant for.
    """

    @classmethod
    def of_tree(cls, harness: contracts.Harness, subagents: Sequence[Subagent]) -> _MockableNamespaces:
        layers = [layer for _path, layer in subagent_assembly.authored_subagent_layers(subagents)]
        slots = [*harness.connectors, *(slot for layer in layers for slot in layer.connectors or ())]
        # A subagent that leaves connectors unset inherits its parent's, so it adds no layer of its own.
        connector_layers = [
            (tuple(harness.connectors), harness.connector_discovery),
            *((tuple(layer.connectors), layer.connector_discovery) for layer in layers if layer.connectors is not None),
        ]
        tools = [
            *harness.tools,
            *(tool for hook in (*harness.guardrails, *harness.hooks) for tool in hook.tools),
            *(tool for layer in layers for tool in layer.tools or ()),
            *(tool for layer in layers for hook in layer.hooks or () for tool in hook.tools),
        ]
        return cls(
            python_tools=frozenset(tool_authoring.tool_id(tool) for tool in tools),
            mcps=frozenset(
                normalize_core_tool_identifier(source.namespace or key)
                for _path, sources in subagent_assembly.authored_mcp_layers(harness.mcps, subagents)
                for key, source in sources.items()
            ),
            connectors=frozenset(
                normalize_core_tool_identifier(connector_namespace(slot.connector_name)) for slot in slots
            ),
            checks_undeclared_connectors=any(discovery is not None for _slots, discovery in connector_layers)
            and not any(declared and discovery is None for declared, discovery in connector_layers),
        )


def _check_mocked_tool(tool_id: object, mock: object, known: _MockableNamespaces) -> None:
    if not isinstance(tool_id, str):
        raise TypeError(f"experimental.with_mocked_tools() takes tool IDs as str, not {type(tool_id).__name__}")
    if not callable(mock):
        raise TypeError(f"experimental.with_mocked_tools(): the mock of {tool_id!r} is not callable")
    namespace, _, name = tool_id.partition(".")
    if not namespace or not name or mocked_tool_id(namespace, name) != tool_id:
        raise SdkError(
            f"experimental.with_mocked_tools(): {tool_id!r} is not a tool ID; write <namespace>.<name>, "
            "as agents.hook.PreToolCall.tool_id gives it"
            + (f", here {mocked_tool_id(namespace, name)!r}" if namespace and name else "")
        )
    if tool_id in known.python_tools:
        raise SdkError(
            f"experimental.with_mocked_tools() mocks MCP and connector tools; {tool_id!r} is a Python tool of the "
            "agent or a subagent: build the agent with another function instead"
        )
    if namespace in known.mcps or namespace in known.connectors:
        return
    if namespace.startswith("connector_"):
        # A connector of all_connectors() is known only when a Session lists the user's connectors, which checks it.
        if known.checks_undeclared_connectors:
            return
        raise SdkError(
            f"experimental.with_mocked_tools(): the agent and its subagents declare no connector with namespace "
            f"{namespace!r} (their connector namespaces: {_names(known.connectors)}); a connector's namespace is "
            "connector_ then its name, with the same case. To mock a connector of all_connectors() in a tree where an "
            "agent declares its connectors without all_connectors(), declare that connector too"
        )
    raise SdkError(
        "experimental.with_mocked_tools(): the agent and its subagents have no MCP server with namespace "
        f"{namespace!r} (their MCP namespaces: {_names(known.mcps)}); a connector's namespace is connector_<name>"
    )


def _names(namespaces: frozenset[str]) -> str:
    return ", ".join(repr(namespace) for namespace in sorted(namespaces)) or "none"


def _default_harness() -> contracts.Harness:
    return contracts.Harness()


def _resume_from_state(state: dict[str, object]) -> _LegacyResumedState:
    from mistralai.workflows.plugins.nuage_v2.sdk._internal import session as sdk_session  # noqa: PLC0415

    return cast(_LegacyResumedState, sdk_session.Session.from_state_parts(state))


async def _first_turn_id(session: handles.Session) -> str | None:
    async with session._connect() as raw:
        page = (
            await raw.request(
                "app_server/session/turns/list",
                harness_session.SessionTurnsListParams(
                    session_id=session.id, page=harness_session.PageRequest(direction="forward", limit=1)
                ),
                harness_session.SessionTurnsListResponse,
            )
        ).page
    return page.items[0].id if page.items else None


async def _raising_from_client_tools[T](client: harness_session.SessionClient | None, waiting: Awaitable[T]) -> T:
    """Await ``waiting``, unless a client tool answer raises first with tool_errors="raise"."""

    if client is None:
        return await waiting
    return await client_tools_registry.raise_from_client_tools(client, waiting)


async def _run_initial_turn(
    session: handles.Session,
    turn_id: str | None,
    content: UserContentLike,
    output_type: type[BaseModel] | None,
    idempotency_key: str | None,
    timeout: WaitBudget,
    on_event: EventHandler | None,
    client_tools: client_tools_registry.ClientToolRegistry,
    *,
    turn_output_type: type[BaseModel] | None = None,
) -> TurnState[Any] | Busy:
    """Wait for the session's initial turn, or start the turn when the session started without one.

    A call of ``client_tools``, which the caller answers meanwhile, is not a reason to return ``Blocked``.
    A turn started here answers in ``turn_output_type``'s format.
    """
    if turn_id is not None:
        return await session.turn(turn_id)._result(
            after=None,
            timeout=timeout,
            on_event=on_event,
            start=None,
            output_type=output_type,
            client_tools=client_tools,
        )
    # A run with its own output type starts the session idle, so that output type stays on its turn.
    # A control plane or an Agent that predates initial_turn also starts the session idle.
    # FIXME: once MAIS 2026.11 is released and the control plane's minimum Agents SDK version runs
    # initial_turn, only a run with its own output type gets here.
    return await session._run(
        content,
        output_type=output_type,
        idempotency_key=idempotency_key,
        timeout=timeout,
        on_event=on_event,
        client_tools=client_tools,
        turn_output_type=turn_output_type,
    )
