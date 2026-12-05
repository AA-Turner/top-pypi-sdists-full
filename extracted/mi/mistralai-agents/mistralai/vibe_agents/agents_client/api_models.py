import re
from datetime import datetime
from typing import Annotated, Any, Final, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
)
from pydantic_core import PydanticCustomError

from mistralai.vibe.harness.app_server.session import PermissionPolicy, ToolModelAccess
from mistralai.vibe_agents._internal.wire_models import ForwardCompatibleModel
from mistralai.vibe_agents.agents_client.must_understand import MustUnderstand
from mistralai.vibe_agents.session_workflow.agent_settings import EgressPolicy, LlmProvider, Network, ToolErrors
from mistralai.vibe_agents.session_workflow.bash_timeout import BashTimeout
from mistralai.vibe_agents.session_workflow.inbound import (
    INBOUND_ID_MAX_LENGTH,
    INBOUND_ID_PATTERN,
    duplicate_inbound_ids_error,
)
from mistralai.vibe_agents.session_workflow.inputs import SubagentPolicy
from mistralai.vibe_agents.session_workflow.session_inbounds import SessionInboundInput, SessionScopedRuleInput
from mistralai.vibe_agents.session_workflow.settings_rules import (
    ConnectorFields,
    ConnectorSelectionFields,
    connector_declaration_error,
)

# Session input ID -> JSON Schema of the value a caller must supply.
SessionInputSchemas = dict[str, dict[str, JsonValue]]


class _APIModel(ForwardCompatibleModel):
    model_config = ConfigDict(populate_by_name=True)

    @model_serializer(mode="wrap")
    def _send_only_what_was_set_in_marked_settings(self, handler: SerializerFunctionWrapHandler) -> Any:
        # The control plane must understand everything inside a marked setting, so it does not carry values that
        # mean "not set" (None, false, empty): a nested field a later SDK adds as optional then never makes an
        # older control plane refuse the agent. Other defaults stay explicit, so the agent keeps its own values
        # whatever the control plane's defaults are.
        data = handler(self)
        if not isinstance(data, dict):
            return data
        for name, field in type(self).model_fields.items():
            marked = any(isinstance(item, MustUnderstand) for item in field.metadata)
            if name in data and marked:
                data[name] = _without_unset_values(getattr(self, name), data[name])
        return data


def _without_unset_values(value: object, dumped: Any) -> Any:
    """``dumped`` without the fields, at any depth, whose value is their default and means "not set"."""
    if isinstance(value, BaseModel) and isinstance(dumped, dict):
        kept = dict(dumped)
        for name, field in type(value).model_fields.items():
            if name not in kept:
                continue
            item = getattr(value, name)
            default = None if field.is_required() else field.get_default(call_default_factory=True)
            if not field.is_required() and _means_not_set(default) and item == default:
                del kept[name]
            else:
                kept[name] = _without_unset_values(item, kept[name])
        return kept
    if isinstance(value, list | tuple) and isinstance(dumped, list):
        return [_without_unset_values(item, dumped_item) for item, dumped_item in zip(value, dumped, strict=True)]
    return dumped


def _means_not_set(default: object) -> bool:
    return (
        default is None
        or default is False
        or (isinstance(default, list | tuple | dict | set | frozenset) and not default)
    )


def _is_none(value: object) -> bool:
    return value is None


def _is_empty(value: list[object]) -> bool:
    return not value


class HarnessConfigInput(_APIModel):
    model_name: str
    instructions: str | None = None
    # Fields marked MustUnderstand restrict the agent: a control plane that does not know them refuses the
    # request instead of storing a weaker agent.
    permission_mode: Annotated[str, MustUnderstand()] = "auto"
    # Left out when unset: older control planes refuse it as an unknown field.
    permission_policy: Annotated[PermissionPolicy | None, MustUnderstand()] = Field(default=None, exclude_if=_is_none)
    # None leaves the threshold to the model's profile. The server field is also
    # `int | None`, so the wire shape is unchanged.
    auto_compact_threshold: int | None = None
    max_iterations: int | None = None
    # Left out when unset: the control plane refuses a field it does not know, so an older one
    # still accepts a deploy that does not use them.
    temperature: float | None = Field(default=None, exclude_if=_is_none)
    thinking: str | None = Field(default=None, exclude_if=_is_none)
    first_output_timeout_seconds: float | None = Field(default=None, exclude_if=_is_none)
    bash_timeout: BashTimeout | None = Field(default=None, exclude_if=_is_none)
    # The Agent's `Builtins` as JSON; left out when the Agent keeps the defaults.
    builtins: Annotated[dict[str, JsonValue] | None, MustUnderstand()] = Field(default=None, exclude_if=_is_none)
    # Left out for "mistral" and "hide", the values every control plane implies. The worker applies both from the
    # agent's code, so a control plane that predates them may drop them.
    provider: LlmProvider | None = Field(default=None, exclude_if=_is_none)
    tool_errors: ToolErrors | None = Field(default=None, exclude_if=_is_none)
    # Left out when the Agent does not set them. The worker of an agent with code applies them from its code, so a
    # control plane that predates them may drop them; the shared worker runs them from the stored copy.
    keyed_instructions: dict[str, str] | None = Field(default=None, exclude_if=_is_none)
    max_identical_tool_failures: int | None = Field(default=None, exclude_if=_is_none)
    stream_idle_timeout_seconds: float | None = Field(default=None, exclude_if=_is_none)
    program_timeout_seconds: float | None = Field(default=None, exclude_if=_is_none)

    @field_validator("permission_policy", mode="before")
    @classmethod
    def reject_unknown_permission_policy_fields(cls, value: object) -> object:
        if value is None:
            return None

        return PermissionPolicy.model_validate(value, extra="forbid")


class SkillInput(_APIModel):
    name: str
    body: str
    description: str = ""


class ConnectorInput(_APIModel):
    connector_name: str
    run_as: Literal["auto", "deployment"] = "auto"
    auto_auth: bool = True
    credentials_name: str | None = None
    allow_mcp_ui: bool = False


# The one place the secret-binding contract is written down. The CLI parser and the
# control plane's request schema both validate against these, so a binding rejected at
# deploy time is exactly the set the platform would reject, and neither side drifts.
ENV_VAR_NAME_PATTERN = r"^[A-Za-z_][A-Za-z0-9_]*$"
ENV_VAR_NAME_MAX_LENGTH = 256
# Only the workspace scope is offered: a deployed worker runs as a service account, whose
# user scope is empty. Dots and `@version` suffixes are refused because the platform's
# renderer cannot resolve them, so they must fail here rather than at boot.
SECRET_REFERENCE_PATTERN = r"^secret:workspace:[a-zA-Z0-9_][a-zA-Z0-9_-]*$"  # noqa: S105 - a grammar, not a secret
# Keys the platform sets on every worker, or that override one it sets (MISTRAL_API_URL and
# MISTRAL_SERVER_URL win over SERVER_URL). Binding one would either collide or silently lose to the
# platform's own value, so the platform refuses them.
RESERVED_ENV_VAR_NAMES = frozenset(
    {
        "DEPLOYMENT_NAME",
        "TEMPORAL_TASK_QUEUE",
        "TEMPORAL_DEPLOYMENT_NAME",
        "TEMPORAL_WORKER_BUILD_ID",
        "SERVER_URL",
        "MISTRAL_API_URL",
        "MISTRAL_SERVER_URL",
        "DEPLOYMENT_LOCATION_K8S_CLUSTER",
        "DEPLOYMENT_LOCATION_LOCATION_TYPE",
        "MISTRAL_SA_TOKEN_PATH",
        "MISTRAL_API_KEY",
        "ENTRYPOINT",
    }
)

_ENV_VAR_NAME_RE = re.compile(ENV_VAR_NAME_PATTERN)
_SECRET_REFERENCE_RE = re.compile(SECRET_REFERENCE_PATTERN)


def env_var_name_error(env_var_name: str) -> str | None:
    """Return why this env var name cannot be bound, or None when it can.

    Returns a message rather than raising so each caller can frame it: the CLI names the
    flag, the API returns a field error.
    """
    if len(env_var_name) > ENV_VAR_NAME_MAX_LENGTH:
        return f"must be at most {ENV_VAR_NAME_MAX_LENGTH} characters"
    if _ENV_VAR_NAME_RE.fullmatch(env_var_name) is None:
        return "must be a letter or '_' followed by letters, digits, or '_'"
    if env_var_name in RESERVED_ENV_VAR_NAMES:
        return f"is reserved by the platform: {', '.join(sorted(RESERVED_ENV_VAR_NAMES))}"
    return None


def is_valid_secret_reference(reference: str) -> bool:
    return _SECRET_REFERENCE_RE.fullmatch(reference) is not None


# The platform names its own agents in a dotted namespace, such as `vibe.code`: the namespace is
# the product surface that owns the agent. The Agent constructor and the control plane both refuse
# a dotted name, so a name is refused while the agent is written, and again by the platform for a
# client that skips the SDK. The namespace holds because the separator is a character no user
# agent name can contain, so it needs no list of names.
PLATFORM_AGENT_NAMESPACE_SEPARATOR = "."


def is_reserved_agent_name(agent_name: str) -> bool:
    return PLATFORM_AGENT_NAMESPACE_SEPARATOR in agent_name


def reserved_agent_name_message(agent_name: str) -> str:
    return (
        f"Agent name {agent_name!r} is reserved by the platform: "
        f"names that contain {PLATFORM_AGENT_NAMESPACE_SEPARATOR!r} belong to platform agents"
    )


# Never interpolates the rejected value: it may be a secret pasted by mistake, and this
# text reaches terminals, CI logs, and API error bodies.
SECRET_REFERENCE_ERROR = (
    "must point at a secret reference, written as 'secret:workspace:<NAME>', not at a "  # noqa: S105 - an error message, not a secret
    "secret value. <NAME> starts with a letter, digit, or '_' and continues with letters, "
    "digits, '_', or '-'; dots and '@version' suffixes are not supported. If you passed "
    "the secret's name on its own, prefix it with 'secret:workspace:'."
)


class SecretBindingInput(_APIModel):
    """One env var on the deployed worker, bound to a workspace secret.

    Only the reference crosses the wire. The platform resolves it at boot, in the pod, so
    the secret's value never reaches the control plane or this client.
    """

    env_var_name: str
    reference: str

    @field_validator("env_var_name")
    @classmethod
    def _check_env_var_name(cls, value: str) -> str:
        problem = env_var_name_error(value)
        if problem is not None:
            raise PydanticCustomError("secret_binding_env_var_name", f"env_var_name {problem}.")
        return value

    @field_validator("reference")
    @classmethod
    def _check_reference(cls, value: str) -> str:
        if not is_valid_secret_reference(value):
            raise PydanticCustomError("secret_binding_reference", f"reference {SECRET_REFERENCE_ERROR}")
        return value


class ConnectorSelectionInput(_APIModel):
    """The connector set the agent asks for when it names no connectors.

    Sent so that the deployment records what ``all_connectors()`` requests. Without it
    an administrator reading the deployment would see no connectors at all.
    """

    type: Literal["all"] = "all"
    exclude: list[str] = []
    max_connectors: int | None = None
    auto_auth: bool = True
    allow_mcp_ui: bool = False


def connectors_need_programmatic_tool_calling_error(owner: str = "Agent", *, subagent: bool = False) -> str:
    """Why connectors cannot run on an agent or Subagent whose programmatic tool calling is off."""

    # A Subagent may hold connectors only because it inherits them, so the fix is an explicit empty list.
    removal = "set connectors=[] on it" if subagent else "remove the connectors"
    return (
        f"{owner} has connectors but programmatic_tool_calling is off: the model reaches connector tools only "
        f"through search_tool_functions. Turn programmatic_tool_calling back on, or {removal}"
    )


def _declares_nothing(channels: "ChannelsInput | None") -> bool:
    return channels is None or not channels.inbounds


class PerSessionRuleInput(_APIModel):
    """One Session per value of ``key``: an event whose key no live Session holds starts one, unless
    ``create`` is false, which drops it."""

    rule: Literal["per"]
    # A jmespath expression on the event (the provider body, with ``event_type`` at its top level), evaluated by
    # the control plane before any agent code runs.
    key: str = Field(min_length=1)
    create: bool = True


class NewSessionRuleInput(_APIModel):
    """Every event starts a new Session."""

    rule: Literal["new_session"]


InboundSessionRuleInput = Annotated[PerSessionRuleInput | NewSessionRuleInput, Field(discriminator="rule")]


class InboundInput(_APIModel):
    """One inbound, as the control plane receives it: generic, with no inbound type or provider.

    The control plane keeps one Triggers trigger per inbound, filtered by ``match``, and sends ``id`` back
    with every event it delivers (``session_workflow.InboundEventDelivery``).
    """

    # Stable and unique per agent, chosen by the SDK: the same inbound keeps its id across restarts and
    # redeploys.
    id: str = Field(min_length=1, max_length=INBOUND_ID_MAX_LENGTH, pattern=INBOUND_ID_PATTERN)
    # The Triggers webhook the events come from.
    webhook_id: UUID
    # A jmespath condition on the provider body, with Triggers' event type at its top level as ``event_type``
    # (such as Slack's ``app_mentioned`` or GitHub's ``pull_request``): the trigger's filters.
    match: str = Field(min_length=1)
    session: InboundSessionRuleInput


class ChannelsInput(_APIModel):
    """The agent's channels: where its events come from. Outbounds join in a later version."""

    inbounds: list[InboundInput] = []
    """The agent's inbounds, in declaration order. Each has its own Triggers trigger, filtered by its ``match``
    alone, so an event that matches several inbounds reaches each of them (``channel_routing.matching_inbounds``)."""

    @field_validator("inbounds")
    @classmethod
    def _refuse_duplicate_ids(cls, inbounds: list[InboundInput]) -> list[InboundInput]:
        problem = duplicate_inbound_ids_error(entry.id for entry in inbounds)
        if problem is not None:
            raise ValueError(problem)
        return inbounds


class AgentConfigurationRequest(_APIModel):
    """The agent's configuration, the same fields in a deploy and in a registration.

    Each field is left out when unused, so a request that does not use it reaches an older control
    plane, which refuses a field it does not know.
    """

    description: str | None = Field(default=None, exclude_if=_is_none)
    harness_config: HarnessConfigInput | None = Field(default=None, exclude_if=_is_none)
    sandbox_config: "SandboxConfigInput | None" = Field(default=None, exclude_if=_is_none)
    skills: list[SkillInput] = Field(default=[], exclude_if=_is_empty)
    connectors: Annotated[list[ConnectorInput], MustUnderstand()] = Field(default=[], exclude_if=_is_empty)
    connector_selection: Annotated[ConnectorSelectionInput | None, MustUnderstand()] = Field(
        default=None, exclude_if=_is_none
    )
    mcp_servers: list["PlainMCPServerInput"] = Field(default=[], exclude_if=_is_empty)
    # Marked: the control plane acts on it (one trigger per inbound), and a control plane that drops it
    # registers an agent that never gets its events. Left out when it declares no inbound, which means no
    # channels as None does, so an agent without inbounds reaches a control plane that predates the field.
    channels: Annotated[ChannelsInput | None, MustUnderstand()] = Field(default=None, exclude_if=_declares_nothing)


class CreateManagedAgentRequest(AgentConfigurationRequest):
    agent_name: str
    workflow_name: str
    # None when the project cannot be built: only an Agent without code can deploy then.
    github_url: str | None = None
    revision: str | None = None
    working_dir: str | None = None
    dockerfile_path: str | None = None
    is_hardened: bool = True
    secret_bindings: Annotated[list[SecretBindingInput], MustUnderstand()] = []
    session_input_schemas: Annotated[SessionInputSchemas | None, MustUnderstand()] = None
    # The policy of a Session that starts without its own; None leaves such Sessions without
    # subagents. Left out when None, so an agent without subagents deploys to an older control plane.
    default_subagent_policy: Annotated[SubagentPolicy | None, MustUnderstand()] = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The Agents SDK release the image installs, from the project's uv.lock: the one the deployed agent runs,
    # whatever release runs `agents deploy`. Left out when unknown.
    sdk_version: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # False when the configuration above is the whole Agent, so it can run without a build. Left out when
    # True, so an agent with code deploys to an older control plane. Marked: a control plane that drops it
    # would build a repository for an agent that has no code.
    has_code: Annotated[bool, MustUnderstand()] = Field(default=True, exclude_if=lambda value: value)
    # False publishes a version the agent name does not resolve to: callers reach it by its agent_id only. Left out
    # when true; send false only to a controller that lists `non_default_agents`: a controller without the field
    # refuses it as must-understand, and one older than must-understand ignores it.
    default: Annotated[bool, MustUnderstand()] = Field(default=True, exclude_if=lambda value: value)


class InboundTriggerResponse(_APIModel):
    """The Triggers trigger the control plane keeps for one inbound of the agent."""

    inbound_id: str
    # None when the control plane could not create the trigger yet: the inbound gets no event until it does, and an
    # agent with no user or service account to create it as may never get one.
    trigger_id: UUID | None = None
    webhook_id: UUID
    # The URL its provider must send events to.
    webhook_url: str | None = None


class ChannelsResponse(_APIModel):
    """The agent's channels, as a register or a deploy left them. A control plane that predates them sends none."""

    triggers: list[InboundTriggerResponse] = []


class ManagedAgentResponse(_APIModel):
    agent_id: UUID
    agent_name: str
    # Where the control plane chose to run the Agent. Only a managed deployment has a service.
    hosting: Literal["managed", "shared_worker"] = "managed"
    service_id: str | None = None
    chat_url: str | None = None
    console_url: str | None = None
    channels: ChannelsResponse | None = None
    # Whether the agent name resolves to this version (older controllers omit it: every version is the default).
    is_default: bool = True


class SandboxImageInput(_APIModel):
    image: str | None = None
    instance_type: str | None = None
    region: str | None = None
    name_prefix: str | None = None


class BashkitNetworkInput(_APIModel):
    allow: list[str] = []
    allow_all: bool = False


class GitHubProxyInput(_APIModel):
    type: Literal["github"] = "github"
    repo_whitelist: list[str] = []
    all_accessible_repos: bool = False
    ttl_seconds: int = 3600
    host: str = "github.com"


class HeaderBindingProxyInput(_APIModel):
    type: Literal["header_binding"] = "header_binding"
    host: str
    path_prefix: str = "/"
    header: str
    prefix: str = ""
    suffix: str = ""
    secret_ref: str


class MistralApiProxyInput(_APIModel):
    type: Literal["mistral_api"] = "mistral_api"
    run_as: Literal["auto"] = "auto"
    ttl_seconds: int = 3600


class WorkspaceHeaderBindingsProxyInput(_APIModel):
    type: Literal["workspace_header_bindings"] = "workspace_header_bindings"


SandboxProxyEntryInput = (
    GitHubProxyInput | HeaderBindingProxyInput | MistralApiProxyInput | WorkspaceHeaderBindingsProxyInput
)


class SandboxProxyInput(_APIModel):
    integrations: list[Annotated[SandboxProxyEntryInput, Field(discriminator="type")]]


class SandboxConfigInput(_APIModel):
    """The Agent's sandbox. Unset values take the defaults of the worker that makes the sandbox."""

    # Left out at their defaults: an older control plane refuses a field it does not know.
    # Marked: a control plane that does not know the kind drops the sandbox configuration, and the default
    # sandbox can be more open than the one asked for.
    kind: Annotated[Literal["mistral", "bashkit", "blokhus"], MustUnderstand()] = Field(
        default="mistral", exclude_if=lambda kind: kind == "mistral"
    )
    image: SandboxImageInput | None = None
    pre_provisioned_sandbox_id: str | None = None
    privileged: bool | None = None
    docker_daemon_enabled: bool | None = None
    docker_daemon_network_mode: str | None = None
    ttl_seconds: int | None = None
    idle_timeout_seconds: int | None = None
    default_exec_timeout_seconds: int | None = None
    enable_light_sleep: bool | None = None
    setup_script: str | None = None
    setup_script_timeout_seconds: int | None = None
    readiness_max_retries: int | None = None
    readiness_interval_seconds: float | None = None
    readiness_probe_timeout_seconds: float | None = None
    wait_ready_timeout_seconds: float | None = None
    enable_mesh: bool | None = None
    sandbox_proxy: Annotated[SandboxProxyInput | None, MustUnderstand()] = Field(default=None, exclude_if=_is_none)
    bashkit_network: Annotated[BashkitNetworkInput | None, MustUnderstand()] = Field(default=None, exclude_if=_is_none)
    access: Annotated[Literal["none", "files", "full"] | None, MustUnderstand()] = Field(
        default=None, exclude_if=_is_none
    )
    # Left out when not set. The worker applies them from the agent's code, so a control plane that predates them
    # may drop them: its copy then shows the values every sandbox had before, such as no network.
    network: Network | None = Field(default=None, exclude_if=_is_none)
    egress: EgressPolicy | None = Field(default=None, exclude_if=_is_none)
    supports_background_processes: bool | None = Field(default=None, exclude_if=_is_none)
    bashkit_instance_id: str | None = Field(default=None, exclude_if=_is_none)
    bashkit_block_private_ips: bool | None = Field(default=None, exclude_if=_is_none)


# The authored `MistralSandbox` settings that `SandboxConfigInput` stores under their own name, `image` and its fields
# included. The other fields of `SandboxConfigInput` are not authored settings of that name: each has its own code.
MISTRAL_SANDBOX_SETTINGS_BY_NAME: Final = frozenset(
    {
        "pre_provisioned_sandbox_id",
        "privileged",
        "docker_daemon_enabled",
        "docker_daemon_network_mode",
        "ttl_seconds",
        "idle_timeout_seconds",
        "default_exec_timeout_seconds",
        "enable_light_sleep",
        "setup_script",
        "setup_script_timeout_seconds",
        "readiness_max_retries",
        "readiness_interval_seconds",
        "readiness_probe_timeout_seconds",
        "wait_ready_timeout_seconds",
        "enable_mesh",
        "supports_background_processes",
        "image",
        "instance_type",
        "region",
        "name_prefix",
    }
)


class PlainMCPServerInput(_APIModel):
    """A remote MCP server."""

    name: str
    url: str
    disabled_tools: list[str] = []
    startup_timeout_sec: float
    tool_timeout_sec: float
    # No auth header field: not even the names of the variables that hold an MCP credential leave the worker.
    # Left out when not set; the worker applies them from the agent's code.
    model_access: ToolModelAccess | None = Field(default=None, exclude_if=_is_none)
    namespace: str | None = Field(default=None, exclude_if=_is_none)
    source_id: str | None = Field(default=None, exclude_if=_is_none)
    display_name: str | None = Field(default=None, exclude_if=_is_none)


class AgentDetailResponse(_APIModel):
    """One catalog agent plus the live status of its deployment.

    ``is_active`` means a worker is polling the deployment. The rollout and build
    fields are only populated for deployments built from a repository, and the
    server resolves them fail-open, so ``None`` means "not known" rather than
    "not happening".
    """

    agent_id: UUID
    agent_name: str
    deployment_name: str
    source: Literal["workspace", "builtin"] = "workspace"
    is_active: bool
    managed: bool
    shared_worker: bool = False
    rollout_status: str | None = None
    message: str | None = None
    build_phase: str | None = None
    build_message: str | None = None
    build_commit_sha: str | None = None
    build_started_at: datetime | None = None
    chat_url: str | None = None
    console_url: str | None = None
    # None means the worker never reported its declarations.
    session_input_schemas: SessionInputSchemas | None = None
    # The declared inputs a session cannot start without; the others may be omitted.
    required_session_input_ids: list[str] = []
    # The managed deployment's Mistral Cloud service, whose logs the Runtime API serves. Only
    # `GET /agents/{agent_id}` returns it; the by-name lookup leaves it None.
    service_id: str | None = None
    # Set on a patched agent: the agent a Session started on and changed with its `agent=`, and the
    # changes as that Session sent them. Only `GET /agents/{agent_id}` returns them, to the patch's author.
    base_agent_id: UUID | None = None
    settings_patch: dict[str, Any] | None = None
    # Whether the agent name resolves to this version; a non-default version is started by agent_id only (older
    # controllers omit it: every version is the default).
    is_default: bool = True


class RegisterAgentRequest(AgentConfigurationRequest):
    agent_name: str
    workflow_name: str
    # None lets the control plane choose the task queue, and the response carries its choice.
    deployment_name: str | None = None
    session_input_schemas: Annotated[SessionInputSchemas | None, MustUnderstand()] = None
    # The policy of a Session that starts without its own; None leaves such Sessions without
    # subagents. Left out when None, so an agent without subagents registers with an older control plane.
    default_subagent_policy: Annotated[SubagentPolicy | None, MustUnderstand()] = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The worker makes its own sandbox from its code, so the control plane makes none from the sandbox
    # configuration it stores. Left out when false, so a registration without configuration still
    # reaches an older control plane, which refuses the field as unknown.
    makes_own_sandbox: Annotated[bool, MustUnderstand()] = Field(default=False, exclude_if=lambda value: not value)
    # `partial` when the worker holds the Session key: the control plane then starts encrypted Sessions for
    # this agent. Left out when None, so a worker without the key still reaches an older control plane.
    # Experimental.
    content_encryption: Annotated[Literal["partial"] | None, MustUnderstand()] = Field(
        default=None, exclude_if=_is_none
    )
    # The code that declares the configuration: a restart with the same configuration and code version
    # keeps its agent. Left out when unknown, so a registration reaches a control plane that predates it.
    code_version: str | None = Field(default=None, exclude_if=_is_none)
    code_version_source: Literal["explicit", "computed"] | None = Field(default=None, exclude_if=_is_none)
    # False publishes a version the agent name does not resolve to: callers reach it by its agent_id only. Left out
    # when true; send false only to a controller that lists `non_default_agents`: a controller without the field
    # refuses it as must-understand, and one older than must-understand ignores it.
    default: Annotated[bool, MustUnderstand()] = Field(default=True, exclude_if=lambda value: value)


class AgentResponse(_APIModel):
    """An agent with its task queue, and links to it in the public UIs when the control plane has them."""

    agent_id: UUID
    agent_name: str
    workflow_name: str
    deployment_name: str
    # A plain string: a source a newer control plane adds must not fail the whole list page.
    source: str = "workspace"
    is_active: bool
    managed: bool
    chat_url: str | None = None
    console_url: str | None = None
    # Only true when the listing asked for shut-down agents (include_shutdown); a shut-down
    # agent can still have open sessions holding the user's quota.
    shutdown: bool = False
    # A shutdown is ending the agent's sessions, or failed to and can be retried: no session
    # starts on it, and it is not shut down yet (older controllers omit the field).
    shutting_down: bool = False
    # The caller's open quota slots on this agent; null when the listing did not ask for
    # shut-down agents (older controllers omit the field entirely).
    active_session_count: int | None = None
    # Whether the agent name resolves to this version; a non-default version is started by agent_id only (older
    # controllers omit it: every version is the default).
    is_default: bool = True


class RegisterAgentResponse(AgentResponse):
    """The agent a register bound, with the triggers of its inbounds."""

    # The triggers of the declared inbounds; None when the agent declares none, or the control plane predates them.
    channels: ChannelsResponse | None = None


class ListAgentsResponse(_APIModel):
    items: list[AgentResponse]
    next_cursor: str | None = Field(default=None, validation_alias="nextCursor")


# Resolve the forward references to `SandboxConfigInput` and `PlainMCPServerInput`,
# defined after the models that use them.
AgentConfigurationRequest.model_rebuild()
CreateManagedAgentRequest.model_rebuild()

__all__ = [
    "MISTRAL_SANDBOX_SETTINGS_BY_NAME",
    "AgentDetailResponse",
    "AgentResponse",
    "BashkitNetworkInput",
    "ChannelsInput",
    "ChannelsResponse",
    "ConnectorFields",
    "ConnectorInput",
    "ConnectorSelectionFields",
    "CreateManagedAgentRequest",
    "GitHubProxyInput",
    "HeaderBindingProxyInput",
    "HarnessConfigInput",
    "InboundInput",
    "InboundTriggerResponse",
    "InboundSessionRuleInput",
    "ListAgentsResponse",
    "ManagedAgentResponse",
    "NewSessionRuleInput",
    "PerSessionRuleInput",
    "RegisterAgentResponse",
    "PlainMCPServerInput",
    "PLATFORM_AGENT_NAMESPACE_SEPARATOR",
    "RegisterAgentRequest",
    "SandboxConfigInput",
    "SandboxImageInput",
    "SandboxProxyEntryInput",
    "SandboxProxyInput",
    "SecretBindingInput",
    "SessionInboundInput",
    "SessionInputSchemas",
    "SessionScopedRuleInput",
    "SECRET_REFERENCE_PATTERN",
    "ENV_VAR_NAME_PATTERN",
    "SkillInput",
    "connector_declaration_error",
    "connectors_need_programmatic_tool_calling_error",
    "duplicate_inbound_ids_error",
    "is_reserved_agent_name",
    "reserved_agent_name_message",
]
