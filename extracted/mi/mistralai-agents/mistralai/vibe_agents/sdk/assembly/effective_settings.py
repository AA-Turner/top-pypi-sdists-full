"""The settings a Session's tools and hooks read with ``experimental.agent_settings(ctx)``.

The settings are the effective ones: the agent's, after the Session's own changes. ``of_sandbox`` reads
them from the sandbox a Session runs with, once, when ``compile_sandbox`` writes the sandbox's config.
That config travels in the Session's harness definition, and the Workflow reads the settings back from it
with ``of_definition`` once per run, in ``activity_inputs.callable_activity_inputs``: each tool and Hook activity
gets the result in its input's ``settings``. ``of_definition`` reads the model and the reasoning effort from the
definition's own completion, which already holds the Session's customization, or a subagent's own completion. A
sandbox hook reads ``of_sandbox``, which has no completion, so it gets neither.
"""

from collections.abc import Mapping
from typing import assert_never, cast, get_args

from pydantic import JsonValue, ValidationError

from mistralai.vibe.harness.runtime.completion import UnsupportedCompletionProviderError, parse_completion_config
from mistralai.vibe.harness.runtime.completion.profile import ProfileError, parse_reasoning
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import WorkflowHarnessDefinition
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring.errors import SdkError
from mistralai.vibe_agents.sdk.authoring.sandbox_policy import (
    GitHubBinding,
    HeaderBinding,
    MistralApiBinding,
    Network,
    SandboxHeaderBinding,
    WorkspaceHeaderBindings,
)
from mistralai.vibe_agents.sdk.authoring.secrets import SecretOrigin, workspace_secret_name
from mistralai.vibe_agents.session_workflow.agent_settings import (
    SANDBOX_HEADER_BINDING_KINDS,
    AgentSettings,
    BashkitSandboxSettings,
    HeaderBindingSettings,
    MistralSandboxSettings,
    NoSandboxSettings,
    ReasoningEffort,
    SandboxHeaderBindingSettings,
)
from mistralai.vibe_agents.session_workflow.session_environment import (
    SessionGitProviderIntegration,
    SessionGitResource,
    SessionMistralApiBinding,
    SessionWorkspaceHeaderBindings,
)

# The key of the settings in the options of the sandbox config that `compile_sandbox` writes.
SANDBOX_OPTIONS_KEY = "agent_settings"


def of_sandbox(sandbox: contracts.Sandbox) -> AgentSettings:
    """The settings of a Session whose sandbox is ``sandbox``: the agent's, or the Session's copy of it."""

    match sandbox:
        case contracts.NoSandbox():
            return AgentSettings(environment=NoSandboxSettings())
        case contracts.BashkitSandbox():
            return AgentSettings(environment=BashkitSandboxSettings())
        case contracts.MistralSandbox():
            bindings = [
                header_binding_entry(binding, sandbox.secret_origins)
                for binding in sandbox.header_bindings
                # TODO: keep a HeaderBinding's entry once no supported worker runs 1.2.0rc1 to rc4. Those workers
                # read these settings from the Session's definition, and refuse a kind they do not know.
                if not isinstance(binding, HeaderBinding)
            ]
            return AgentSettings(
                environment=MistralSandboxSettings(
                    # The default, no network, is left out, as `agent_settings()` writes it.
                    network=None if sandbox.network == Network.none() else sandbox.network,
                    header_bindings=(*bindings, *sandbox._session_git_access),
                )
            )
        case _:
            return AgentSettings()


def of_definition(definition: WorkflowHarnessDefinition) -> AgentSettings:
    """The settings of the Session that ``definition``, with its runtime sandbox, describes.

    A Mistral or a custom sandbox keeps the config ``compile_sandbox`` wrote, settings included. The
    Harness gives other sandboxes a config of its own, so their kind is read from it.
    """

    settings = _environment_of_definition(definition)
    completion = definition.agent_config.completion
    model = completion.get("model")
    return settings.model_copy(
        update={
            "model": model if isinstance(model, str) and model else None,
            "reasoning_effort": _reasoning_effort(completion),
        }
    )


def _reasoning_effort(completion: Mapping[str, JsonValue]) -> ReasoningEffort | None:
    """The completion's reasoning setting as a standard one, read through its provider's names for them.

    The completion is read as its config class, built-in or registered, which names its setting
    (``configured_reasoning``) and the format its adapter speaks: Anthropic's ``disabled`` is ``off``.
    A completion no class reads, or a level of the model's own that no standard setting names, gives none.
    """

    try:
        config = parse_completion_config(dict(completion))
    except (UnsupportedCompletionProviderError, ValidationError):
        return None
    written = config.configured_reasoning()
    if written is None:
        return None
    try:
        setting = parse_reasoning(written, type(config).adapter_capabilities.wire)
    except ProfileError:
        return None
    return cast(ReasoningEffort, setting) if setting in get_args(ReasoningEffort) else None


def _environment_of_definition(definition: WorkflowHarnessDefinition) -> AgentSettings:
    if definition.sandbox is None:
        return AgentSettings(environment=NoSandboxSettings())
    options = definition.sandbox.options
    if (stored := options.get(SANDBOX_OPTIONS_KEY)) is not None:
        return AgentSettings.model_validate(_without_unknown_bindings(stored))
    runtime = options.get("definition")
    if isinstance(runtime, Mapping) and runtime.get("type") == "bashkit":
        return AgentSettings(environment=BashkitSandboxSettings())
    return AgentSettings()


def _without_unknown_bindings(stored: object) -> object:
    """The stored settings without the bindings of a kind this release does not know.

    A worker of a later release may write such a binding. It is left out, so the settings show a sandbox with
    fewer bindings, never more.
    """
    if not isinstance(stored, Mapping):
        return stored
    environment = stored.get("environment")
    if not isinstance(environment, Mapping) or not isinstance(bindings := environment.get("header_bindings"), list):
        return stored
    known = [
        binding
        for binding in bindings
        if not isinstance(binding, Mapping) or binding.get("kind") in SANDBOX_HEADER_BINDING_KINDS
    ]
    return {**stored, "environment": {**environment, "header_bindings": known}}


def header_binding_entry(
    binding: SandboxHeaderBinding, secret_origins: Mapping[str, SecretOrigin]
) -> SandboxHeaderBindingSettings:
    """The settings entry of an authored binding.

    A ``HeaderBinding`` holds its secret's reference from ``secret_origins``, never its value. Raises ``SdkError``
    for one whose secret has no workspace reference there, which an Agent's ``MistralSandbox`` already refuses.
    """

    match binding:
        case GitHubBinding():
            return SessionGitProviderIntegration(
                provider="github",
                connector_name="github_app",
                host=binding.host,
                resources="all" if binding.repos == "all" else tuple(SessionGitResource(path=r) for r in binding.repos),
                # Left out when default, so the entry reads as a Session writes it.
                ttl_seconds=None
                if binding.ttl_seconds == GitHubBinding.model_fields["ttl_seconds"].default
                else binding.ttl_seconds,
            )
        case MistralApiBinding():
            return SessionMistralApiBinding(ttl_seconds=binding.ttl_seconds)
        case WorkspaceHeaderBindings():
            return SessionWorkspaceHeaderBindings()
        case HeaderBinding():
            origin = secret_origins.get(binding.secret_name)
            if origin is None or origin.ref is None or workspace_secret_name(origin) is None:
                raise SdkError(
                    f"agents.HeaderBinding names secret {binding.secret_name!r} without its reference: declare it "
                    "as agents.MistralSecret.workspace(NAME) in Agent(secrets=...)"
                )
            return HeaderBindingSettings(
                host=binding.host,
                header=binding.header,
                secret_ref=origin.ref,
                path_prefix=binding.path_prefix,
                prefix=binding.prefix,
                suffix=binding.suffix,
            )
        case unreachable:
            assert_never(unreachable)


__all__ = ["SANDBOX_OPTIONS_KEY", "header_binding_entry", "of_definition", "of_sandbox"]
