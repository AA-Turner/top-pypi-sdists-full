"""The settings that the Agents shared worker runs for an authored Agent, and how the worker compiles them.

The shared worker runs the Agents of every workspace without any of their code, so a shared-worker
Agent is its ``AgentSettings``: the same JSON that ``Agent(...)``, the Agents API and the Session API use.
``has_code`` tells whether an Agent is more than its settings: tools, Hooks, Sandbox Hooks, custom
Sandboxes, custom completion configurations, and a few settings that only the agent's own worker runs.

The worker is a platform process shared across tenants, so it also refuses settings that would act with
its own authority: ``shared_worker_settings_issues`` lists them, and the worker checks the sandbox as built
again, since a ``MistralSandbox`` fills the values that the settings leave out from the worker's own.
Skills are not supported yet: the shared worker will take AI Registry skill references.
"""

from collections.abc import Iterator, Sequence

from mistralai.vibe.harness.app_server.session import McpHttpSourceConfiguration
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import WorkflowHarnessDefinition
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.agents_client.api_models import MISTRAL_SANDBOX_SETTINGS_BY_NAME
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring import types as authoring_types
from mistralai.vibe_agents.sdk.authoring.agent import AgentAuthoring
from mistralai.vibe_agents.sdk.authoring.errors import SdkError
from mistralai.vibe_agents.sdk.authoring.secrets import SecretOrigin
from mistralai.vibe_agents.sdk.authoring.tool_errors import DEFAULT_TOOL_ERRORS

from . import agent_settings as settings_assembly
from . import assemble

_SUPPORTED_SANDBOXES: tuple[type[contracts.Sandbox], ...] = (
    contracts.NoSandbox,
    contracts.MistralSandbox,
    contracts.BashkitSandbox,
)
# The control plane stores supports_background_processes, but only the agent's own worker runs it: an agent that sets
# it needs its own worker.
_SETTINGS_FOR_ITS_OWN_WORKER = frozenset({"supports_background_processes"})
# The authored MistralSandbox settings that the control plane's sandbox config stores: `access` has its own field.
_STORED_SANDBOX_SETTINGS = MISTRAL_SANDBOX_SETTINGS_BY_NAME | {"access"}
_DEFAULT_MCP = McpHttpSourceConfiguration(url="https://default.invalid")
# Compiling only to validate or to read derived properties binds no code, so any provider id works.
_CHECK_CAPABILITY_PROVIDER_ID = "shared-worker-check"


class SharedWorkerAgentError(SdkError):
    """Raised when an Agent cannot run on the shared worker. Lists every reason at once."""

    def __init__(self, issues: Sequence[str]) -> None:
        self.issues = tuple(issues)
        super().__init__("; ".join(self.issues))


def build_shared_worker_settings(agent: AgentAuthoring, harness: contracts.Harness) -> wire.AgentSettings:
    """The settings that the shared worker runs for an authored Agent, or every reason it cannot run it."""

    if issues := [*_uncarried_issues(agent, harness), *_built_sandbox_issues(harness.sandbox)]:
        raise SharedWorkerAgentError(issues)
    settings = settings_assembly.agent_settings(agent, harness)
    compile_shared_worker_settings(
        settings, agent_name=agent.name, capability_provider_id=_CHECK_CAPABILITY_PROVIDER_ID
    )
    return settings


def compile_shared_worker_settings(
    settings: wire.AgentSettings,
    *,
    agent_name: str,
    capability_provider_id: str,
) -> tuple[WorkflowHarnessDefinition, contracts.Sandbox]:
    """Compile the settings with the same compiler as a code-defined Agent, in the calling process."""

    if issues := wire.shared_worker_settings_issues(settings):
        raise SharedWorkerAgentError(issues)
    try:
        agent, harness = settings_assembly.to_authoring(settings, agent_name=agent_name)
    except ValueError as error:
        # The settings' own values, refused by the authoring types: the Agent's fault, not the worker's.
        raise SharedWorkerAgentError([str(error)]) from error
    # A MistralSandbox fills every value the settings leave out from this process's settings, and on the shared
    # worker this process serves every tenant: check the sandbox as built, not only the settings.
    if issues := list(_built_sandbox_issues(harness.sandbox)):
        raise SharedWorkerAgentError(issues)
    definition = assemble.compile_harness_definition(
        agent._to_agent_config(),
        harness,
        permission_mode=agent.permission_mode,
        capability_provider_id=capability_provider_id,
    )
    # The settings have no field that could name code; this keeps that true if the compiler ever
    # learns to produce a code-backed capability from data.
    if code_backed := [c.binding_id for c in definition.capabilities if c.kind in ("tool", "hook")]:
        raise SharedWorkerAgentError([f"the compiled Agent binds code capabilities {code_backed}"])
    return definition, harness.sandbox


def has_code(agent: AgentAuthoring, harness: contracts.Harness) -> bool:
    """Whether the Agent needs more than the control plane's typed configuration to run.

    True for the author's code (tools, Hooks, guardrails, subagents, a response format, a custom
    Sandbox, a trace redaction policy), files (skills), and settings that configuration cannot carry (a
    custom completion, another provider, Bashkit credentials, an MCP server's auth environment variables,
    a secret that the worker reads, the file-upload opt-in, a compaction model). Also true for
    ``tool_errors``, a Mistral sandbox's ``egress`` and ``supports_background_processes``, which only the
    agent's own worker runs. Settings it carries but the shared worker refuses, such as a privileged
    Sandbox, are the control plane's to check.
    """
    return any(_uncarried_issues(agent, harness))


def _uncarried_issues(agent: AgentAuthoring, harness: contracts.Harness) -> Iterator[str]:
    if harness.tools:
        yield "custom tools need the author's code; expose them through a remote MCP server instead"
    if harness.hooks:
        yield "Hooks need the author's code"
    if harness.guardrails:
        yield "guardrails need the author's code"
    if agent.subagents or agent.subagent_policy is not None:
        yield "subagents need the author's code"
    if agent.output_type is not None:
        yield "output_type needs the author's code"
    channels = agent._channels()
    if channels is not None and channels.inbounds:
        # Their handlers are the author's code, which runs in the session on the agent's own worker.
        yield "inbounds (channels=) need the agent's own worker to run their handlers"
    if channels is not None and channels.outbounds:
        # Their methods are the author's code too, run in the session's activities on the agent's own worker.
        yield "outbounds (channels=) need the agent's own worker to run their methods"
    if harness.file_uploads:
        # The settings have no field for it: a shared worker would rebuild the Agent without materialize_resource.
        yield "Agent(file_uploads=True) needs the agent's own worker"
    if agent._compaction_completion is not None:
        # The control plane's configuration has no field for it, so a shared worker would compact with the agent's.
        yield "Agent(compaction_completion=...) needs the agent's own worker"
    if agent._bundle.redaction is not None:
        # The agent's own worker applies it to its traces; the shared worker would record them unmasked.
        yield "Agent(redaction=...) needs the agent's own worker"
    if harness.skills or harness.skill_discovery is not None:
        yield "skills are not supported on the shared worker yet"
    if agent.completion is not None:
        yield "completion= is not supported; use the default Mistral provider"
    elif agent.provider != authoring_types.LLMProvider.MISTRAL:
        # Every other provider reads its API key from an environment variable.
        yield f"provider {str(agent.provider)!r} needs an API key secret; only the Mistral provider is supported"
    if agent.tool_errors != DEFAULT_TOOL_ERRORS:
        # The control plane stores it, but only the agent's own worker runs it: the shared worker hides tool errors.
        yield f"tool_errors={agent.tool_errors!r} needs the agent's own worker"
    yield from _uncarried_sandbox_issues(harness.sandbox)
    yield from _uncarried_secret_issues(harness.secrets, harness.sandbox)
    for name, source in harness.mcps.items():
        yield from _mcp_issues(name, source)


def _built_sandbox_issues(sandbox: contracts.Sandbox) -> Iterator[str]:
    # The settings refuse these too. The sandbox as built also holds this process's defaults, which on the shared
    # worker apply to every tenant, so these are checked again on it; an explicit False stays allowed.
    if not isinstance(sandbox, contracts.MistralSandbox):
        return
    # These would act with the platform's sandbox account, on behalf of any tenant.
    if sandbox.pre_provisioned_sandbox_id is not None:
        yield "MistralSandbox(pre_provisioned_sandbox_id=...) is not supported"
    if sandbox.privileged:
        yield "MistralSandbox(privileged=True) is not supported"
    if sandbox.docker_daemon_enabled:
        yield "MistralSandbox(docker_daemon_enabled=True) is not supported"
    if sandbox.enable_mesh:
        yield "MistralSandbox(enable_mesh=True) is not supported: it would join the platform's private network"


def _uncarried_sandbox_issues(sandbox: contracts.Sandbox) -> Iterator[str]:
    if type(sandbox) not in _SUPPORTED_SANDBOXES:
        supported = ", ".join(sandbox_type.__name__ for sandbox_type in _SUPPORTED_SANDBOXES)
        yield f"{type(sandbox).__name__} is not supported; use one of {supported}"
        return
    if sandbox.hooks:
        yield "Sandbox Hooks need the author's code"
    if isinstance(sandbox, contracts.BashkitSandbox) and not sandbox.block_private_ips:
        yield "BashkitSandbox(block_private_ips=False) would reach the platform's private network"
    if isinstance(sandbox, contracts.MistralSandbox):
        if sandbox.egress is not None:
            yield "MistralSandbox(egress=...) is not supported"
        if sandbox._entrypoint is not None:
            yield "MistralSandbox(entrypoint=...) is not in the control plane's sandbox configuration"
        if sandbox._limit_runtime_memory:
            yield "MistralSandbox(limit_runtime_memory=True) is not in the control plane's sandbox configuration"
        # The control plane stores only what its typed sandbox config has fields for.
        for setting in sandbox.authored_settings:
            if setting in _SETTINGS_FOR_ITS_OWN_WORKER:
                yield f"MistralSandbox({setting}=...) needs the agent's own worker"
            elif setting not in _STORED_SANDBOX_SETTINGS:
                yield f"MistralSandbox({setting}=...) is not in the control plane's sandbox configuration"


def _uncarried_secret_issues(secrets: dict[str, SecretOrigin], sandbox: contracts.Sandbox) -> Iterator[str]:
    # The settings carry a secret only as the workspace reference of a HeaderBinding, which Sandbox Proxy reads as
    # the executing user. The shared worker never reads a secret itself.
    read_by_sandbox = set(sandbox.secret_names) if isinstance(sandbox, contracts.MistralSandbox) else set()
    for name, origin in secrets.items():
        if origin.worker_env or name not in read_by_sandbox:
            yield f"secret {name!r} is an agents.MistralSecret, which needs a secret binding"


def _mcp_issues(name: str, source: McpHttpSourceConfiguration) -> Iterator[str]:
    if source.auth_header_env_vars:
        yield f"MCP server {name!r} reads auth headers from environment variables, which needs a secret"
    unsupported = [
        field
        for field in ("id", "name", "namespace", "model_access")
        if getattr(source, field) != getattr(_DEFAULT_MCP, field)
    ]
    if unsupported:
        yield f"MCP server {name!r} sets {', '.join(unsupported)}, which the shared worker does not support yet"


__all__ = [
    "SharedWorkerAgentError",
    "build_shared_worker_settings",
    "compile_shared_worker_settings",
    "has_code",
]
