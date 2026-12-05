"""The Agents shared worker's routing names, and what it runs of an agent's settings.

The shared worker is one platform deployment, in a reserved Workflows namespace, that runs the
data-only Agents of every workspace. The worker registers these Workflows on this deployment,
and the control plane routes a shared-worker Agent's Sessions to them, so both sides read the
names from here.

Each Session carries the Agent's ``AgentSettings``: the same JSON that ``Agent(...)``, the Agents API
and the Session API use. The worker is a platform process shared across tenants, so it runs only the
settings that ``shared_worker_settings_issues`` allows. The check is an allowlist: a setting that the
check does not name is refused, so a new setting stays refused until it is reviewed here. The control
plane applies the same check at deploy and at each Session start, and the worker applies it again.
"""

from collections.abc import Mapping
from typing import Final

from mistralai.vibe.harness.runtime.session.configuration import BASH_MAX_TIMEOUT_SECONDS
from mistralai.vibe_agents.session_workflow.agent_settings import (
    URL_PATH_SAFE_CONNECTOR_NAME,
    AgentSettings,
    AllConnectorsSettings,
    BashkitSandboxSettings,
    ConnectorSettings,
    MistralSandboxSettings,
    UnknownHeaderBindingSettings,
    unknown_kinds,
)
from mistralai.vibe_agents.session_workflow.session_environment import SessionGitProviderIntegration

SHARED_WORKER_DEPLOYMENT_NAME: Final = "shared-agents-worker"

# A reserved namespace only accepts Workflow names with this prefix.
SHARED_WORKFLOW_PREFIX: Final = "__shared-"

# `on_behalf_of` is fixed when a Workflow is registered, and the platform refuses an
# on-behalf-of execution that has no user identity. One Workflow per value lets an Agent that
# needs the executing user's credentials, and one that does not, share the same worker.
SHARED_WORKER_WORKFLOW_NAME: Final = f"{SHARED_WORKFLOW_PREFIX}agents-session"
SHARED_WORKER_ON_BEHALF_OF_WORKFLOW_NAME: Final = f"{SHARED_WORKFLOW_PREFIX}agents-session-obo"
SHARED_WORKER_WORKFLOW_NAMES: Final = frozenset({SHARED_WORKER_WORKFLOW_NAME, SHARED_WORKER_ON_BEHALF_OF_WORKFLOW_NAME})


def shared_worker_workflow_name(*, on_behalf_of: bool) -> str:
    return SHARED_WORKER_ON_BEHALF_OF_WORKFLOW_NAME if on_behalf_of else SHARED_WORKER_WORKFLOW_NAME


# The AgentSettings fields that the shared worker runs as they are. The fields of `_CHECKED_APART` have their
# own checks below.
SHARED_WORKER_AGENT_SETTINGS: Final = frozenset(
    {
        "instructions",
        "keyed_instructions",
        "description",
        "reasoning_effort",
        "temperature",
        "max_iterations",
        "first_output_timeout_seconds",
        "max_identical_tool_failures",
        "stream_idle_timeout_seconds",
        "program_timeout_seconds",
        "bash_timeout",
        "auto_compact_threshold",
        "permission_mode",
        "permission_policy",
        "builtins",
    }
)
_CHECKED_APART: Final = frozenset({"model", "provider", "tool_errors", "environment", "connectors", "mcps", "skills"})
# The MistralSandboxSettings fields that the shared worker runs. A sandbox runs on Koyeb, outside the platform's
# network, so it may open its network as `vibe.code`'s sandboxes do.
SHARED_WORKER_MISTRAL_SANDBOX_SETTINGS: Final = frozenset(
    {
        "kind",
        "access",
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
        "network",
        "header_bindings",
    }
)
# The header bindings that the shared worker runs, by `kind`: every kind. Sandbox Proxy decides where
# `git_provider` and `mistral_api` send the executing user's own credential, and where `workspace_header_bindings`
# sends workspace secrets, by the rules a workspace admin stored. A `header_binding` sends a workspace secret, which
# Sandbox Proxy reads as the executing user, to a host that the agent's author chooses: running the agent gives its
# author every workspace secret that the runner can read (the HeaderBinding trust rule), also when the author only
# wrote its configuration.
SHARED_WORKER_HEADER_BINDING_KINDS: Final = frozenset(
    {"git_provider", "mistral_api", "workspace_header_bindings", "header_binding"}
)
# The Git providers of a `git_provider` binding that the shared worker runs. The provider names the Sandbox Proxy
# route that the worker calls, `/bootstrap/{provider}`, and the other routes serve other credentials.
SHARED_WORKER_GIT_PROVIDERS: Final = frozenset({"github", "gitlab", "git-server"})
# The ConnectorSettings fields that the shared worker runs, so a new connector field stays refused until it is
# reviewed here.
SHARED_WORKER_CONNECTOR_SETTINGS: Final = frozenset(
    {"kind", "connector_name", "run_as", "auto_auth", "credentials_name", "allow_mcp_ui"}
)
# The AllConnectorsSettings fields that the shared worker runs, reviewed as the ConnectorSettings ones are.
SHARED_WORKER_ALL_CONNECTORS_SETTINGS: Final = frozenset(
    {"kind", "exclude", "max_connectors", "auto_auth", "allow_mcp_ui"}
)
# Why the shared worker refuses the other settings of a Mistral sandbox: it makes every sandbox with the
# platform's sandbox account, for any tenant.
_REFUSED_MISTRAL_SANDBOX_SETTINGS: Final[Mapping[str, str]] = {
    "image": "another image would be pulled with the platform's registry credentials",
    "instance_type": "the shared worker sets it itself",
    "region": "the shared worker sets it itself",
    "name_prefix": "the shared worker sets it itself",
    "supports_background_processes": "the shared worker sets it itself",
    "privileged": "it would act with the platform's sandbox account",
    "docker_daemon_enabled": "it would act with the platform's sandbox account",
    "docker_daemon_network_mode": "it would act with the platform's sandbox account",
    "pre_provisioned_sandbox_id": "it would act with the platform's sandbox account",
    "enable_mesh": "it would join the platform's private sandbox network",
    "egress": "the shared worker opens a sandbox's network as a whole, or not at all",
}

# Refused only when on: off is what the shared worker does for every sandbox.
_OFF_IS_ALLOWED: Final = frozenset({"privileged", "docker_daemon_enabled", "enable_mesh"})

# How long a model call on the shared worker may stay silent after its first output, at most: a silent stream holds
# one of the platform's worker activities. The default is 300 seconds; an agent's own worker allows up to the limit of
# one model call.
SHARED_WORKER_STREAM_IDLE_TIMEOUT_MAX_SECONDS: Final = 600

# How long one program on the shared worker may run, at most: the platform runs every agent `agents deploy` runs
# without its code there. An agent's own worker allows up to 4 hours.
SHARED_WORKER_PROGRAM_TIMEOUT_MAX_SECONDS: Final = 600

# The platform pays for every managed sandbox the shared worker makes, on its own sandbox account, so every
# numeric sandbox setting stays within these bounds (low, high). Each low bound is also what the worker's
# Koyeb provider accepts, so a value the policy allows never fails later, when the Session opens its sandbox.
SHARED_WORKER_SANDBOX_LIMITS: Final[Mapping[str, tuple[float, float]]] = {
    "ttl_seconds": (60, 3600),
    "idle_timeout_seconds": (0, 3600),
    "default_exec_timeout_seconds": (1, 600),
    "setup_script_timeout_seconds": (1, 600),
    "readiness_max_retries": (1, 60),
    "readiness_interval_seconds": (0.5, 30),
    "readiness_probe_timeout_seconds": (1, 60),
    "wait_ready_timeout_seconds": (1, 600),
}


def shared_worker_sandbox_limit_issues(sandbox: object) -> list[str]:
    """Every numeric sandbox setting of `sandbox` outside `SHARED_WORKER_SANDBOX_LIMITS`; unset ones pass.

    Reads the settings by name, so it applies alike to the settings, to a sandbox as built, and to the worker's
    defaults, which fill every setting that the settings leave out.
    """

    issues: list[str] = []
    for setting, (low, high) in SHARED_WORKER_SANDBOX_LIMITS.items():
        value = getattr(sandbox, setting, None)
        if value is not None and not low <= value <= high:
            issues.append(
                f"sandbox {setting} is {value:g}; it must be between {low:g} and {high:g} on the shared worker"
            )
    return issues


def shared_worker_settings_issues(settings: AgentSettings) -> list[str]:
    """Every setting of the agent that the shared worker refuses to run for a tenant.

    Three kinds: what the shared worker has no way to run (another provider, remote MCP servers, Bashkit),
    what would act with the platform's authority or let a tenant or the model choose where the worker
    connects, and what would spend more of the platform's sandbox capacity than the worker's own settings.

    The shared worker runs inside the platform's network, with platform credentials. Until its egress is
    enforced at the network layer, its own connections all go to platform-fixed hosts: the
    completion gateway, the Mistral API for connectors and Sandbox Proxy, and Koyeb. A sandbox runs on Koyeb,
    outside the platform's network, and may open its network, as `vibe.code`'s sandboxes do.
    """

    issues: list[str] = [f"{entry}: the shared worker does not know this kind" for entry in unknown_kinds(settings)]
    if settings.model is None:
        issues.append("the settings name no model")
    if settings.provider not in (None, "mistral"):
        issues.append(f"provider {settings.provider!r} needs an API key secret; only the Mistral provider is supported")
    if settings.tool_errors not in (None, "hide"):
        issues.append(f"tool_errors {settings.tool_errors!r} is not supported on the shared worker yet")
    issues.extend(
        f"{name} is not supported on the shared worker"
        for name in sorted(settings.model_fields_set - SHARED_WORKER_AGENT_SETTINGS - _CHECKED_APART)
        if getattr(settings, name) is not None
    )
    issues.extend(
        f"MCP server {name!r}: the shared worker does not call remote MCP servers yet, "
        "since it would call a tenant-chosen URL from inside the platform's network"
        for name in settings.mcps or {}
    )
    if settings.skills is not None:
        # The shared worker serves no skills yet. A local skill's files are the agent's code, which it does not have.
        issues.append("skills: the shared worker does not serve skills yet")
    bash_timeout = settings.bash_timeout
    if bash_timeout is not None and bash_timeout.max_seconds > BASH_MAX_TIMEOUT_SECONDS:
        issues.append(
            f"bash_timeout max_seconds is {bash_timeout.max_seconds}; "
            f"it must be at most {BASH_MAX_TIMEOUT_SECONDS} on the shared worker"
        )
    if (
        settings.stream_idle_timeout_seconds is not None
        and settings.stream_idle_timeout_seconds > SHARED_WORKER_STREAM_IDLE_TIMEOUT_MAX_SECONDS
    ):
        issues.append(
            f"stream_idle_timeout_seconds is {settings.stream_idle_timeout_seconds:g}; "
            f"it must be at most {SHARED_WORKER_STREAM_IDLE_TIMEOUT_MAX_SECONDS} on the shared worker"
        )
    if (
        settings.program_timeout_seconds is not None
        and settings.program_timeout_seconds > SHARED_WORKER_PROGRAM_TIMEOUT_MAX_SECONDS
    ):
        issues.append(
            f"program_timeout_seconds is {settings.program_timeout_seconds!r}; it must be at most "
            f"{SHARED_WORKER_PROGRAM_TIMEOUT_MAX_SECONDS} on the shared worker; deploy the agent with its code for more"
        )
    issues.extend(_connector_issues(settings))
    environment = settings.environment
    if isinstance(environment, BashkitSandboxSettings):
        issues.append(
            "the shared worker does not run a Bashkit sandbox yet: it runs in the worker process, "
            "inside the platform's network"
        )
    if isinstance(environment, MistralSandboxSettings):
        issues.extend(_mistral_sandbox_issues(environment))
    return issues


def _connector_issues(settings: AgentSettings) -> list[str]:
    issues: list[str] = []
    for entry in settings.connectors or ():
        if isinstance(entry, AllConnectorsSettings):
            # The worker resolves the set per Session, as the Session's user, from the connectors API.
            issues.extend(
                f"all_connectors(): {name} is not supported on the shared worker yet"
                for name in sorted(entry.model_fields_set - SHARED_WORKER_ALL_CONNECTORS_SETTINGS)
            )
            continue
        if not isinstance(entry, ConnectorSettings):
            # Named in the issues of an unknown kind.
            continue
        issues.extend(
            f"connector {entry.connector_name!r}: {name} is not supported on the shared worker yet"
            for name in sorted(entry.model_fields_set - SHARED_WORKER_CONNECTOR_SETTINGS)
        )
        if entry.run_as == "deployment":
            issues.append(
                f"connector {entry.connector_name!r} runs as the deployment, which on the shared worker is the "
                "platform; let it run as the executing user"
            )
        for name in (entry.connector_name, entry.credentials_name):
            if name is not None and not URL_PATH_SAFE_CONNECTOR_NAME.fullmatch(name):
                issues.append(
                    f"connector name {name!r} may use only letters, digits, '_', '.' and '-', and cannot be '.' or '..'"
                )
    return issues


def _mistral_sandbox_issues(sandbox: MistralSandboxSettings) -> list[str]:
    issues: list[str] = []
    for name in sorted(sandbox.model_fields_set - SHARED_WORKER_MISTRAL_SANDBOX_SETTINGS):
        value = getattr(sandbox, name)
        # An explicit False asks for what the worker does anyway.
        if value is None or (name in _OFF_IS_ALLOWED and value is False):
            continue
        reason = _REFUSED_MISTRAL_SANDBOX_SETTINGS.get(name, "the shared worker does not run it yet")
        issues.append(f"environment.{name} is not supported on the shared worker: {reason}")
    issues.extend(
        f"environment.header_bindings[{index}]: kind {binding.kind!r} is not supported on the shared worker yet"
        for index, binding in enumerate(sandbox.header_bindings)
        # An unknown kind is named in the issues of `unknown_kinds`.
        if binding.kind not in SHARED_WORKER_HEADER_BINDING_KINDS
        and not isinstance(binding, UnknownHeaderBindingSettings)
    )
    issues.extend(
        f"environment.header_bindings[{index}]: Git provider {binding.provider!r} is not supported on the shared "
        f"worker; use one of {', '.join(sorted(SHARED_WORKER_GIT_PROVIDERS))}"
        for index, binding in enumerate(sandbox.header_bindings)
        if isinstance(binding, SessionGitProviderIntegration) and binding.provider not in SHARED_WORKER_GIT_PROVIDERS
    )
    issues.extend(shared_worker_sandbox_limit_issues(sandbox))
    return issues


def shared_worker_requires_on_behalf_of(settings: AgentSettings) -> bool:
    """Whether the agent's Sessions run on the on-behalf-of Workflow: it has a connector or a header binding."""

    if settings.connectors:
        return True
    environment = settings.environment
    return isinstance(environment, MistralSandboxSettings) and bool(environment.header_bindings)


__all__ = [
    "SHARED_WORKER_AGENT_SETTINGS",
    "SHARED_WORKER_ALL_CONNECTORS_SETTINGS",
    "SHARED_WORKER_CONNECTOR_SETTINGS",
    "SHARED_WORKER_DEPLOYMENT_NAME",
    "SHARED_WORKER_GIT_PROVIDERS",
    "SHARED_WORKER_HEADER_BINDING_KINDS",
    "SHARED_WORKER_MISTRAL_SANDBOX_SETTINGS",
    "SHARED_WORKER_ON_BEHALF_OF_WORKFLOW_NAME",
    "SHARED_WORKER_SANDBOX_LIMITS",
    "SHARED_WORKER_STREAM_IDLE_TIMEOUT_MAX_SECONDS",
    "SHARED_WORKER_WORKFLOW_NAME",
    "SHARED_WORKER_WORKFLOW_NAMES",
    "SHARED_WORKFLOW_PREFIX",
    "shared_worker_requires_on_behalf_of",
    "shared_worker_sandbox_limit_issues",
    "shared_worker_settings_issues",
    "shared_worker_workflow_name",
]
