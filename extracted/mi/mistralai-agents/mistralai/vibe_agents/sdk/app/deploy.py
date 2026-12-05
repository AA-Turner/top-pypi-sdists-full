from __future__ import annotations

import re
import subprocess
import tomllib
from collections.abc import Callable, Collection, Mapping, Sequence
from datetime import datetime
from functools import partial
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, TypedDict, assert_never
from uuid import UUID

import httpx
from packaging.version import InvalidVersion, Version
from pydantic import BaseModel, ConfigDict, ValidationError

from mistralai.vibe.harness.app_server.session import McpHttpSourceConfiguration
from mistralai.vibe_agents import __version__ as _CLI_SDK_VERSION
from mistralai.vibe_agents.agents_client import AgentsClient, ManagedAgentResponse, api_models
from mistralai.vibe_agents.agents_client.api_models import (
    MISTRAL_SANDBOX_SETTINGS_BY_NAME,
    BashkitNetworkInput,
    ConnectorInput,
    ConnectorSelectionInput,
    GitHubProxyInput,
    HarnessConfigInput,
    HeaderBindingProxyInput,
    MistralApiProxyInput,
    PlainMCPServerInput,
    SandboxConfigInput,
    SandboxImageInput,
    SandboxProxyEntryInput,
    SandboxProxyInput,
    SecretBindingInput,
    SessionInputSchemas,
    SkillInput,
    WorkspaceHeaderBindingsProxyInput,
)
from mistralai.vibe_agents.agents_client.must_understand import must_understand_refusal
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring import types as authoring_types
from mistralai.vibe_agents.sdk.authoring.agent import AgentAuthoring
from mistralai.vibe_agents.sdk.authoring.sandbox_policy import (
    GitHubBinding,
    HeaderBinding,
    MistralApiBinding,
    Network,
    SandboxHeaderBinding,
    WorkspaceHeaderBindings,
)
from mistralai.vibe_agents.sdk.authoring.secrets import SecretOrigin
from mistralai.vibe_agents.sdk.authoring.tool_errors import DEFAULT_TOOL_ERRORS
from mistralai.vibe_agents.sdk.content_encryption import worker_content_key
from mistralai.vibe_agents.sdk.transport import telemetry
from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings
from mistralai.vibe_agents.session_workflow.controller_info import ControllerFeature
from mistralai.vibe_agents.session_workflow.inputs import SubagentPolicy

from . import config
from .controller_features import (
    NO_DEFAULT_INBOUNDS_REFUSAL,
    ControllerFeaturesUnreadableError,
    controller_feature_refusal,
    read_controller_info,
    required_controller_features,
    send_in_version_2_or_1,
    takes_agent_settings,
    version_1_stores_less,
)
from .dockerfile import build_inputs as dockerfile_build_inputs
from .dockerfile import missing as missing_build_files
from .dockerfile import write_missing as write_missing_build_files
from .loader import AgentApp, declared_session_input_schemas, declared_subagent_policy

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.authoring.subagent import Subagent

    from .deploy_wait import DeployProgress

_GITHUB_REMOTE_RE = re.compile(r"^(?:https://github\.com/|git@github\.com:)(.+?)(?:\.git)?$")
_URL_CREDENTIALS_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*://)[^/@]*@")
_GIT_TIMEOUT_SECONDS = 30


class DeployError(Exception):
    pass


class WorkerStartError(DeployError):
    """The image was built and the worker did not come up: its own output may say why."""

    def __init__(self, message: str, *, deployment_name: str | None = None) -> None:
        super().__init__(message)
        # The Workflows deployment whose logs hold that output, as the control plane reported it.
        self.deployment_name = deployment_name


class BuildFilesMissing(DeployError):
    """The project lacks build files that `write_build_files` can write; the caller decides whether to."""

    def __init__(self, project: Path, names: list[str]) -> None:
        super().__init__(f"{project} has no {' and no '.join(names)}.")
        self.project = project
        self.names = names


class BuildRequired(DeployError):
    """The control plane refused an agent sent without a build: it runs only on a deployment of its own."""

    def __init__(self, message: str, reasons: list[str]) -> None:
        super().__init__(message)
        self.reasons = reasons


class GitContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    github_url: str
    revision: str
    working_dir: str


class DeploySpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    agent_name: str
    workflow_name: str
    github_url: str
    revision: str
    working_dir: str | None
    dockerfile_path: str | None


def resolve_git_context(path: Path) -> GitContext:
    """Return the GitHub repository and commit to build: HEAD, pushed to the remote that the current branch tracks.

    Each error says what the deploy needs, what it found and the git commands that fix it, so that a person or
    an agent reading it can act on it.
    """
    toplevel = _run_git(path, ["rev-parse", "--show-toplevel"], check=False)
    if toplevel.returncode != 0:
        raise DeployError(
            f"`agents deploy` builds the agent from a commit pushed to GitHub, but {path} is not in a git "
            "repository. Run `git init`, commit the project, create a GitHub repository for it, then run "
            "`git remote add origin <repository-url>` and `git push -u origin HEAD`, and deploy again."
        )
    root = Path(toplevel.stdout.strip())
    remotes = _remote_urls(root)
    if not remotes:
        raise DeployError(
            "`agents deploy` builds the agent from a commit pushed to GitHub, but this repository has no remote. "
            "Create a GitHub repository for the project, then run `git remote add origin <repository-url>` and "
            "`git push -u origin HEAD`, and deploy again."
        )
    push = _push_to_github(remotes)
    branch = _run_git(root, ["symbolic-ref", "--quiet", "--short", "HEAD"], check=False).stdout.strip()
    if not branch:
        raise DeployError(
            "`agents deploy` builds the commit of a branch pushed to GitHub, but HEAD is detached. "
            "Run `git switch <branch>` to go back to a branch, or `git switch -c <new-branch>` to keep this commit "
            f"on a new one. Then {push}, and deploy again."
        )
    remote_name = _run_git(root, ["for-each-ref", "--format=%(upstream:remotename)", f"refs/heads/{branch}"]).stdout
    remote_name = remote_name.strip()
    # Empty when the branch tracks nothing, and "." when it tracks another local branch.
    if remote_name not in remotes:
        raise DeployError(
            f"`agents deploy` builds from the GitHub repository that the current branch tracks, but branch "
            f"'{branch}' tracks no remote branch. Remotes: {_describe(remotes)}. "
            f"To fix it, {push}, and deploy again."
        )
    remote_url = remotes[remote_name]
    match = _GITHUB_REMOTE_RE.match(remote_url)
    if match is None:
        raise DeployError(
            f"`agents deploy` builds from GitHub only, but branch '{branch}' tracks remote '{remote_name}', "
            f"which is not a GitHub URL: {_redact(remote_url)}. To fix it, {push}, and deploy again."
        )
    # The upstream comes from the branch's config, so its remote branch can be gone: deleted on GitHub and
    # pruned, or never fetched.
    counted = _run_git(root, ["rev-list", "--count", "@{u}..HEAD"], check=False)
    if counted.returncode != 0:
        raise DeployError(
            f"`agents deploy` builds the commit pushed to GitHub, but branch '{branch}' tracks a branch of "
            f"'{remote_name}' that this repository does not have: it was deleted on GitHub, or never fetched. "
            f"Run `git fetch {remote_name}` if it still exists, or `git push -u {remote_name} HEAD` to push it "
            "again, and deploy again."
        )
    unpushed = counted.stdout.strip()
    if unpushed != "0":
        raise DeployError(
            f"`agents deploy` builds the commit pushed to GitHub, but branch '{branch}' has {unpushed} commit(s) "
            f"not pushed to '{remote_name}'. Run `git push`, and deploy again."
        )
    revision = _run_git(root, ["rev-parse", "HEAD"]).stdout.strip()
    working_dir = _relative_working_dir(path, root)
    return GitContext(
        github_url=f"https://github.com/{match.group(1)}",
        revision=revision,
        working_dir=working_dir,
    )


def _remote_urls(root: Path) -> dict[str, str]:
    """Map each remote of the repository to its fetch URL.

    Not parsed from `git remote -v`, whose lines carry a filter in a partial clone and whose URLs can hold spaces.
    """
    names = _run_git(root, ["remote"]).stdout.split()
    return {name: _run_git(root, ["remote", "get-url", name]).stdout.strip() for name in names}


def _push_to_github(remotes: Mapping[str, str]) -> str:
    """Return the git commands that push the current branch to GitHub and track it, for an error message."""
    github_remote = next((name for name, url in remotes.items() if _GITHUB_REMOTE_RE.match(url)), None)
    if github_remote is not None:
        return f"run `git push -u {github_remote} HEAD`"
    # `git remote add origin` fails when origin exists, for example on another host.
    name = "origin" if "origin" not in remotes else "github"
    return (
        f"create a GitHub repository for the project, then run `git remote add {name} <repository-url>` and "
        f"`git push -u {name} HEAD`"
    )


def _describe(remotes: Mapping[str, str]) -> str:
    return ", ".join(f"'{name}' ({_redact(url)})" for name, url in remotes.items())


def _redact(url: str) -> str:
    """Drop the credentials of a URL such as ``https://user:token@host/repo.git``, so an error can show it."""
    return _URL_CREDENTIALS_RE.sub(r"\1", url)


def require_committed(path: Path, files: Sequence[str]) -> None:
    """Raise unless ``files``, relative to ``path``, are in HEAD: the platform builds that commit, not the checkout."""
    missing = [file for file in files if _run_git(path, ["cat-file", "-e", f"HEAD:./{file}"], check=False).returncode]
    if not missing:
        return
    if len(missing) == 1:
        raise DeployError(f"{missing[0]} is not committed. Commit and push it, then run `agents deploy` again.")
    raise DeployError(f"{', '.join(missing)} are not committed. Commit and push them, then run `agents deploy` again.")


def uncommitted_changes(path: Path) -> tuple[str, ...]:
    """The files under ``path`` that differ from HEAD, untracked ones included, relative to ``path``.

    The platform builds the pushed commit, so none of these changes reach the deployment. The list only
    feeds a warning: when git cannot read the checkout, it is empty rather than an error.
    """
    try:
        prefix = _run_git(path, ["rev-parse", "--show-prefix"], check=False)
        # Explicit options, so that a user's `status.showUntrackedFiles` or `status.renames` does not hide changes.
        status = _run_git(
            path, ["status", "--porcelain", "-z", "--untracked-files=normal", "--renames", "--", "."], check=False
        )
    # A file name that is not UTF-8 fails to decode (ValueError): that too only costs the warning.
    except (DeployError, ValueError):
        return ()
    if prefix.returncode or status.returncode:
        return ()
    # Each entry is "XY <path>", relative to the repository root. A rename or copy, staged (X) or in the working
    # tree only (Y, after `git add -N`), is followed by its old path.
    fields = iter(status.stdout.split("\0"))
    changes: list[str] = []
    for field in fields:
        if not field:
            continue
        changes.append(field[3:].removeprefix(prefix.stdout.rstrip("\n")))
        if {"R", "C"} & set(field[:2]):
            next(fields, None)
    return tuple(changes)


def parse_secret_bindings(values: list[str]) -> list[SecretBindingInput]:
    """Turn repeated ``--secret-binding ENV_VAR=secret:workspace:NAME`` values into bindings.

    Only a reference is accepted, never a secret's value: the platform reads the named
    secret at boot, so nothing sensitive is typed on the command line or sent from here.
    """
    bindings: list[SecretBindingInput] = []
    seen: set[str] = set()
    for value in values:
        env_var_name, separator, reference = value.partition("=")
        if not separator:
            raise DeployError("--secret-binding must be ENV_VAR=secret:workspace:NAME")
        problem = api_models.env_var_name_error(env_var_name)
        if problem is not None:
            raise DeployError(f"--secret-binding environment variable {env_var_name!r} {problem}.")
        if env_var_name in seen:
            raise DeployError(f"--secret-binding sets {env_var_name} more than once.")
        if not api_models.is_valid_secret_reference(reference):
            # The rejected value is never echoed: it may be a secret pasted by mistake, and
            # this message reaches terminals and CI logs.
            raise DeployError(f"--secret-binding {env_var_name} {api_models.SECRET_REFERENCE_ERROR}")
        seen.add(env_var_name)
        bindings.append(SecretBindingInput(env_var_name=env_var_name, reference=reference))
    return bindings


def resolve_secret_bindings(
    secrets: Mapping[str, SecretOrigin],
    overrides: Sequence[SecretBindingInput],
    sandbox_secret_names: Collection[str] = (),
) -> list[SecretBindingInput]:
    """Resolve each declared Secret Manager origin, and return what the worker gets as env vars.

    A ``--secret-binding`` sets or overrides the origin of a declared secret. A declared secret left
    without any reference fails the deploy, so every secret the agent gets shows in the code or on
    the command line. A binding for an undeclared name stays a plain worker env var, such as the
    worker's own settings.
    """
    by_name = {binding.env_var_name: binding.reference for binding in overrides}
    if fixed := [
        name
        for name, origin in secrets.items()
        if name in sandbox_secret_names and name in by_name and by_name[name] != origin.ref
    ]:
        raise DeployError(
            f"--secret-binding cannot change {', '.join(fixed)}: an agents.HeaderBinding sends the workspace secret "
            "that MistralSecret.workspace(...) names in your code. Change it there."
        )
    bindings = [binding for binding in overrides if binding.env_var_name not in secrets]
    unbound: list[str] = []
    for name, origin in secrets.items():
        reference = by_name.get(name, origin.ref)
        if reference is None:
            unbound.append(name)
        elif origin.worker_env:
            bindings.append(SecretBindingInput(env_var_name=name, reference=reference))
    if unbound:
        flags = " ".join(f"--secret-binding {name}=secret:workspace:NAME" for name in unbound)
        raise DeployError(
            f"Secrets {', '.join(unbound)} have no reference. Pass {flags}, or use MistralSecret.workspace(...)."
        )
    return bindings


def build_deploy_spec(git: GitContext, dockerfile_path: str | None = None) -> DeploySpec:
    return DeploySpec(
        agent_name="",
        workflow_name="",
        github_url=git.github_url,
        revision=git.revision,
        working_dir=git.working_dir or None,
        dockerfile_path=dockerfile_path,
    )


async def create_managed_deployment(
    *,
    agent_name: str,
    workflow_name: str,
    github_url: str | None,
    revision: str | None,
    working_dir: str | None,
    dockerfile_path: str | None,
    api_key: str,
    server_url: str,
    is_hardened: bool,
    description: str | None = None,
    harness_config: HarnessConfigInput | None = None,
    skills: list[SkillInput] | None = None,
    connectors: list[ConnectorInput] | None = None,
    secret_bindings: list[SecretBindingInput] | None = None,
    connector_selection: ConnectorSelectionInput | None = None,
    session_input_schemas: SessionInputSchemas | None = None,
    default_subagent_policy: SubagentPolicy | None = None,
    sandbox_config: SandboxConfigInput | None = None,
    mcp_servers: list[PlainMCPServerInput] | None = None,
    sdk_version: str | None = None,
    allow_unsupported_settings: Sequence[str] = (),
    has_code: bool = True,
    channels: api_models.ChannelsInput | None = None,
    required_features: Mapping[ControllerFeature, str] = MappingProxyType({}),
    non_default: bool = False,
    agent_settings: AgentSettings | None = None,
) -> ManagedAgentResponse:
    async with AgentsClient(
        base_url=server_url,
        api_key=api_key,
    ) as client:
        try:
            try:
                controller = await read_controller_info(
                    client, required_features, may_fall_back=not version_1_stores_less(agent_settings)
                )
            except ControllerFeaturesUnreadableError as exc:
                # Nothing was sent: no registration failure for telemetry.
                raise DeployError(f"Cannot deploy: {exc}") from exc
            # A refusal is a decision, not a failed registration: DeployError skips the handlers below and telemetry.
            if (feature_refusal := controller_feature_refusal(controller, required_features)) is not None:
                raise DeployError(f"Cannot deploy: {feature_refusal}")
            create = partial(
                client.create_managed_agent,
                agent_name=agent_name,
                workflow_name=workflow_name,
                github_url=github_url,
                revision=revision,
                working_dir=working_dir,
                dockerfile_path=dockerfile_path,
                is_hardened=is_hardened,
                description=description,
                harness_config=harness_config,
                skills=skills,
                connectors=connectors,
                secret_bindings=secret_bindings,
                connector_selection=connector_selection,
                session_input_schemas=session_input_schemas,
                default_subagent_policy=default_subagent_policy,
                sandbox_config=sandbox_config,
                mcp_servers=mcp_servers,
                sdk_version=sdk_version,
                allow_unsupported_settings=allow_unsupported_settings,
                has_code=has_code,
                channels=channels,
                non_default=non_default,
            )
            # A controller without version 2, or one that cannot store every setting in it, takes version 1.
            return await send_in_version_2_or_1(
                lambda settings: create(agent_settings=settings),
                agent_settings if takes_agent_settings(controller, agent_settings) else None,
            )
        except httpx.HTTPStatusError as exc:
            await telemetry.agent_registration_failed(
                exc, agent_name=agent_name, workflow_name=workflow_name, worker_hosting="managed"
            )
            if (refusal := must_understand_refusal(exc.response)) is not None:
                raise DeployError(f"Cannot deploy: {refusal.with_hint()}") from exc
            if (
                unavailable := _managed_deployments_unavailable(exc.response, control_plane_url=server_url)
            ) is not None:
                raise DeployError(unavailable) from exc
            if exc.response.status_code == httpx.codes.FAILED_DEPENDENCY:
                raise DeployError(f"Cannot deploy: {_response_detail(exc.response)}") from exc
            message = f"Failed to create the deployment (HTTP {exc.response.status_code})"
            detail = exc.response.text.strip()
            if detail:
                message = f"{message}: {detail}"
            if github_url is None and (reasons := _build_reasons(exc.response)):
                raise BuildRequired(message, reasons) from exc
            raise DeployError(message) from exc
        # ValueError also covers a 2xx whose body is not JSON (JSONDecodeError) and a pydantic ValidationError.
        except (httpx.HTTPError, ValueError) as exc:
            await telemetry.agent_registration_failed(
                exc, agent_name=agent_name, workflow_name=workflow_name, worker_hosting="managed"
            )
            raise DeployError(f"Failed to create the deployment: {exc}") from exc


# What the Agent Controller answers when it has no managed deployment backend configured.
_CONTROLLER_HAS_NO_MANAGED_DEPLOYMENTS = "Workflows managed deployment support is not configured"
# What the Workflows API answers when it cannot reach the service that builds and runs a managed
# deployment, during an outage of that service. An older self-hosted Workflows API without that service also
# answers it to every deploy; a current one answers 501 instead. The public API always has the service, so
# there it is an outage; elsewhere the message names both causes.
_WORKFLOWS_UPSTREAM_ERROR = "Upstream service error"


def _managed_deployments_unavailable(response: httpx.Response, *, control_plane_url: str) -> str | None:
    """The one-line error for a control plane that cannot create a managed deployment, or None.

    Only answers whose cause is known are mapped; any other failure keeps its raw status and body.
    """
    detail = _response_detail(response)
    # The controller relays the Workflows API's 501 without its error code, so the status alone decides.
    if response.status_code == httpx.codes.NOT_IMPLEMENTED or (
        response.status_code == httpx.codes.SERVICE_UNAVAILABLE and _CONTROLLER_HAS_NO_MANAGED_DEPLOYMENTS in detail
    ):
        return (
            f"Cannot deploy: managed deployments are not available on this install ({control_plane_url}). "
            "Run the agent with `agents serve` instead."
        )
    if response.status_code != httpx.codes.BAD_GATEWAY or detail != _WORKFLOWS_UPSTREAM_ERROR:
        return None
    if config.is_public_mistral_api(control_plane_url):
        return (
            f"Cannot deploy: the control plane at {control_plane_url} could not reach its managed deployment "
            f"backend (HTTP 502: {_WORKFLOWS_UPSTREAM_ERROR}). Retry later."
        )
    return (
        f"Cannot deploy: the control plane at {control_plane_url} could not reach a managed deployment "
        f"backend (HTTP 502: {_WORKFLOWS_UPSTREAM_ERROR}). A self-hosted install without managed "
        "deployments always answers so: run the agent with `agents serve` there. Otherwise, retry later."
    )


def _build_reasons(response: httpx.Response) -> list[str]:
    """Why the control plane answered that the agent needs a build: a 422 whose detail lists its reasons."""
    if response.status_code != httpx.codes.UNPROCESSABLE_ENTITY:
        return []
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        return []
    # A request validation error also answers 422, with a list of objects instead.
    if isinstance(detail, list) and all(isinstance(issue, str) for issue in detail):
        return detail
    return []


def _response_detail(response: httpx.Response) -> str:
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        detail = None
    if isinstance(detail, dict):
        detail = detail.get("detail")
    if isinstance(detail, str) and detail.strip():
        return detail.strip()
    return response.text.strip() or f"HTTP {response.status_code}"


class AgentConfiguration(TypedDict):
    harness_config: HarnessConfigInput
    sandbox_config: SandboxConfigInput | None
    connectors: list[ConnectorInput]
    connector_selection: ConnectorSelectionInput | None
    mcp_servers: list[PlainMCPServerInput]


class PublishedConfig(AgentConfiguration):
    """What `agents deploy` and `agents serve` both send the control plane about the agent.

    ``agent_settings`` is the agent's configuration in version 2, which a controller that takes it gets instead of
    the version 1 fields; None when version 2 cannot describe the agent.
    """

    description: str | None
    skills: list[SkillInput] | None
    channels: api_models.ChannelsInput | None
    agent_settings: AgentSettings | None


class DeployConfig(PublishedConfig):
    session_input_schemas: SessionInputSchemas
    default_subagent_policy: SubagentPolicy | None
    has_code: bool


def agent_configuration(agent: AgentAuthoring, harness: contracts.Harness) -> AgentConfiguration:
    """The Agent in the control plane's typed configuration, the one shape every deploy sends.

    It carries everything those fields can express. For an Agent without code (``has_code``),
    that is the whole Agent, and the control plane can run it from this configuration alone.
    """
    discovery = harness.connector_discovery
    return {
        "harness_config": HarnessConfigInput(
            model_name=agent.model,
            instructions=agent.instructions,
            permission_mode=agent.permission_mode,
            permission_policy=agent.permission_policy,
            auto_compact_threshold=agent.auto_compact_threshold,
            max_iterations=agent.max_iterations,
            temperature=agent.temperature,
            thinking=agent.reasoning_effort,
            first_output_timeout_seconds=agent.first_output_timeout_seconds,
            bash_timeout=agent.bash_timeout,
            builtins=None if agent.builtins == authoring_types.Builtins() else agent.builtins.model_dump(mode="json"),
            # Left out at the value every agent had before these fields, so an unchanged agent sends the same body
            # and the control plane stores the same row.
            provider=None if agent.provider == authoring_types.LLMProvider.MISTRAL else agent.provider.value,
            tool_errors=None if agent.tool_errors == DEFAULT_TOOL_ERRORS else agent.tool_errors,
            keyed_instructions=agent.keyed_instructions or None,
            max_identical_tool_failures=agent._max_identical_tool_failures,
            stream_idle_timeout_seconds=agent._stream_idle_timeout_seconds,
            program_timeout_seconds=agent._program_timeout_seconds,
        ),
        "sandbox_config": _sandbox_config(harness.sandbox),
        "connectors": [
            ConnectorInput(
                connector_name=c.connector_name,
                run_as=c.run_as.value,
                auto_auth=c.auto_auth,
                credentials_name=c.credentials_name,
                allow_mcp_ui=c.allow_mcp_ui,
            )
            for c in harness.connectors
            if getattr(c, "gateway", False) is not True
        ],
        "connector_selection": (
            None if discovery is None else ConnectorSelectionInput.model_validate(discovery, from_attributes=True)
        ),
        "mcp_servers": [
            PlainMCPServerInput(
                name=name,
                url=source.url,
                disabled_tools=list(source.disabled_tools),
                startup_timeout_sec=source.startup_timeout_seconds,
                tool_timeout_sec=source.tool_timeout_seconds,
                model_access=None if source.model_access == _DEFAULT_MCP_MODEL_ACCESS else source.model_access,
                namespace=source.namespace,
                source_id=source.id,
                display_name=source.name,
            )
            for name, source in harness.mcps.items()
        ],
    }


_DEFAULT_MCP_MODEL_ACCESS = McpHttpSourceConfiguration.model_fields["model_access"].default


def _sandbox_config(sandbox: contracts.Sandbox) -> SandboxConfigInput | None:
    if isinstance(sandbox, contracts.BashkitSandbox):
        network = sandbox.network
        return SandboxConfigInput(
            kind="bashkit",
            access=sandbox.access,
            bashkit_network=(
                None
                if network.mode == "none"
                else BashkitNetworkInput(allow=list(network.hosts), allow_all=network.mode == "all")
            ),
            bashkit_instance_id=sandbox.instance_id,
            bashkit_block_private_ips=None if sandbox.block_private_ips else False,
        )
    if isinstance(sandbox, contracts.MistralSandbox):
        if sandbox._managed_backend().sandbox_kind == "blokhus":
            # Blokhus: the worker creates the sandbox itself, so the control plane makes none. It
            # stores the kind to ask for the cloud_user role the service account needs.
            return SandboxConfigInput(kind="blokhus", access=sandbox.access)
        # Only what the author passed: the worker that makes the sandbox applies its own defaults.
        values = {
            key: value for key, value in sandbox.authored_settings.items() if key in MISTRAL_SANDBOX_SETTINGS_BY_NAME
        }
        image_values = {
            key: values.pop(key) for key in ("image", "instance_type", "region", "name_prefix") if key in values
        }
        integrations = [_proxy_entry(binding, sandbox) for binding in sandbox.header_bindings]
        return SandboxConfigInput(
            kind="mistral",
            access=sandbox.access,
            image=SandboxImageInput(**image_values) if image_values else None,
            **values,
            # No network, the default, is left out for the same reason.
            network=None if sandbox.network == Network.none() else sandbox.network,
            egress=sandbox.egress,
            sandbox_proxy=SandboxProxyInput(integrations=integrations) if integrations else None,
        )
    return None


def _proxy_entry(binding: SandboxHeaderBinding, sandbox: contracts.MistralSandbox) -> SandboxProxyEntryInput:
    match binding:
        case GitHubBinding():
            return GitHubProxyInput(
                repo_whitelist=[] if binding.repos == "all" else list(binding.repos),
                all_accessible_repos=binding.repos == "all",
                ttl_seconds=binding.ttl_seconds,
                host=binding.host,
            )
        case HeaderBinding():
            return HeaderBindingProxyInput(
                host=binding.host,
                path_prefix=binding.path_prefix,
                header=binding.header,
                prefix=binding.prefix,
                suffix=binding.suffix,
                secret_ref=sandbox.secret_origins[binding.secret_name].ref,
            )
        case MistralApiBinding():
            return MistralApiProxyInput(run_as=binding.run_as, ttl_seconds=binding.ttl_seconds)
        case WorkspaceHeaderBindings():
            return WorkspaceHeaderBindingsProxyInput()
        case _:
            assert_never(binding)


def published_config(app: AgentApp) -> PublishedConfig:
    """The agent's configuration, as the control plane stores it for both a deployed and a served agent.

    Secrets are never part of it: a secret is bound by reference, and an MCP server's credential
    stays in the environment variables its `auth_header_env_vars` name.
    """
    from mistralai.vibe_agents.sdk.assembly.agent_settings import agent_settings  # noqa: PLC0415

    configuration = agent_configuration(app.agent, app.harness)
    settings = agent_settings(app.agent, app.harness)
    skills = [SkillInput(name=s.name, body=s.content, description=s.description) for s in app.skills] or None
    return {
        **configuration,
        "agent_settings": None if _keeps_version_1(configuration, settings, skills, app.harness) else settings,
        "description": app.description,
        "skills": skills,
        "channels": declared_channels(app.agent),
    }


def _keeps_version_1(
    configuration: AgentConfiguration,
    settings: AgentSettings,
    skills: list[SkillInput] | None,
    harness: contracts.Harness,
) -> bool:
    """Whether the agent registers in version 1 also with a controller that takes version 2."""
    # Version 2 has no sandbox kind for some sandboxes that version 1 stores, such as a `BlokhusSandbox` or an
    # author's own subclass of `MistralSandbox`, so the control plane would not store the sandbox.
    if configuration["sandbox_config"] is not None and settings.environment is None:
        return True
    # Version 2 has no place for the registration's skill catalog, which the control plane attaches to each Session.
    if skills:
        return True
    # Skills that the settings cannot name, such as the sandbox's workspace skills or a Registry skill listed twice:
    # version 2 would store no skill.
    return bool(harness.skills or harness.workspace_skills) and settings.skills is None


def declared_channels(agent: AgentAuthoring) -> api_models.ChannelsInput | None:
    """The inbounds the agent declares, as a register and a deploy send them, or None."""
    channels = agent._channels()
    return None if channels is None else channels._to_input()


def declared_inbound_ids(channels: api_models.ChannelsInput | None) -> tuple[str, ...]:
    """The ids of the declared inbounds, in order."""
    return () if channels is None else tuple(inbound.id for inbound in channels.inbounds)


def has_code(agent: AgentAuthoring, harness: contracts.Harness) -> bool:
    from mistralai.vibe_agents.sdk.assembly import shared_worker  # noqa: PLC0415

    return shared_worker.has_code(agent, harness)


def build_deploy_config(app: AgentApp) -> DeployConfig:
    """Extract deployable config from a loaded AgentApp for forwarding to the control plane.

    Returns keyword arguments suitable for ``create_managed_deployment(**config)``.
    """
    return {
        **published_config(app),
        "session_input_schemas": declared_session_input_schemas(app.agent, app.harness),
        "default_subagent_policy": declared_subagent_policy(app.agent),
        "has_code": has_code(app.agent, app.harness),
    }


class DeployPlan(BaseModel):
    """Everything a deploy sends, resolved and checked before anything is created.

    The control plane decides where the agent runs. ``spec`` lets it build a deployment of the
    agent's own; an agent without code can also run without a build. A plan always has ``spec``
    for an agent with code or a secret.
    """

    model_config = ConfigDict(frozen=True)

    agent_name: str
    workflow_name: str
    spec: DeploySpec | None
    # Why the project cannot be built; empty when ``spec`` is set.
    build_issues: list[str] = []
    build_files_missing: list[str] = []
    secret_bindings: list[SecretBindingInput]
    deploy_config: DeployConfig
    settings: config.DeploySettings
    hardened: bool
    # Changes under the project that the pushed commit lacks: the deploy goes on, and the CLI warns about them.
    # Empty without ``spec``: nothing is built from the commit.
    uncommitted_changes: tuple[str, ...] = ()
    warnings: list[str] = []
    # The Agents SDK release the image installs, or None when the project has no uv.lock that names it.
    sdk_version: str | None = None
    # Must-understand settings the control plane may drop for this deploy, from --allow-unsupported-settings.
    allow_unsupported_settings: list[str] = []
    # The controller features the agent needs during a Session, with what needs each; the deploy is refused before
    # anything is created.
    required_features: Mapping[ControllerFeature, str] = {}
    # Publish a version the agent name does not resolve to, from --no-default.
    non_default: bool = False


_SDK_DISTRIBUTION = "mistralai-agents"


def locked_sdk_version(project: Path, built: Path) -> str | None:
    """The Agents SDK release the image installs, whatever release runs `agents deploy`; None when unknown.

    Only the generated Dockerfile is known to install from uv.lock: another Dockerfile may install any
    release. The platform builds the pushed commit, so the lock is read from HEAD, not from the checkout.
    """
    if "uv.lock" not in dockerfile_build_inputs(built):
        return None
    committed = _run_git(project, ["show", "HEAD:./uv.lock"], check=False)
    if committed.returncode != 0:
        return None
    try:
        lock = tomllib.loads(committed.stdout)
    except tomllib.TOMLDecodeError:
        return None
    for package in lock.get("package", []):
        if package.get("name") != _SDK_DISTRIBUTION:
            continue
        try:
            return str(Version(str(package.get("version"))))
        except InvalidVersion:
            return None
    return None


def sdk_version_mismatch(locked: str | None) -> str | None:
    """A warning when the image runs another Agents SDK release than the one that deploys it."""
    if locked is None:
        return None
    cli = Version(_CLI_SDK_VERSION)
    # A build from an untagged checkout reports a 0.0.0 release, which names no release to compare.
    if not any(cli.release) or cli == Version(locked):
        return None
    return (
        f"This CLI is {_SDK_DISTRIBUTION} {_CLI_SDK_VERSION}, but the project's uv.lock installs "
        f"{locked}: the deployed agent runs {locked}. "
        "Run `uv run agents deploy` to deploy with the locked release."
    )


def resolve_hardened(app: AgentApp, hardened: bool | None) -> bool:
    """Decide whether the deployment is hardened.

    File uploads require hardening, to exchange the session user's credential, so `--no-hardened` is
    refused for them. Otherwise an explicit choice wins, and user-scoped agents are hardened by default.
    """
    if app.harness.file_uploads and hardened is False:
        raise DeployError(
            "Agent(file_uploads=True) requires a hardened deployment; remove --no-hardened (hardened=False)"
        )
    if hardened is not None:
        return hardened
    return contracts.requires_on_behalf_of(app.harness, app.agent.subagents)


def unhardened_on_behalf_of_warning(app: AgentApp, hardened: bool | None) -> str | None:
    """Warn when `--no-hardened` turns off the hardening an on-behalf-of agent needs."""
    if hardened is not False or not contracts.requires_on_behalf_of(app.harness, app.agent.subagents):
        return None
    return (
        "--no-hardened: the agent acts on behalf of the session user, so it cannot register "
        "on an unhardened deployment and the deployment will not come up."
    )


def plan_deploy(
    path: Path,
    *,
    name: str | None = None,
    dockerfile: str | None = None,
    secret_bindings: Sequence[str] = (),
    hardened: bool | None = None,
    on_stage: Callable[[str], None] | None = None,
    allow_unsupported_settings: Sequence[str] = (),
    non_default: bool = False,
) -> DeployPlan:
    """Check the environment and the project, and resolve what `agents deploy` would send.

    An agent with code must be buildable: pushed to GitHub, with a Dockerfile. An agent with no
    code is sent as data too, so the control plane can run it without a build.

    Raises PreflightError for missing requirements, AgentProjectError for an invalid project, and
    DeployError for a set encryption key, a bad secret binding, git state or setting. BuildFilesMissing
    names the Dockerfile, and the `.python-version` it builds with, when the project lacks them: nothing
    is written here.
    """
    from . import entrypoint, loader, preflight  # noqa: PLC0415

    stage = on_stage or (lambda _stage: None)
    issues = preflight.worker_config_issues()
    if issues:
        raise preflight.PreflightError(issues)
    # A deployed agent runs on a Mistral-run worker, which must never hold the key, and its configuration
    # (instructions, skills) is Session content too.
    if worker_content_key() is not None:
        raise DeployError(
            "Encrypted sessions need a worker you run: `agents deploy` sends the agent to a Mistral-run worker. "
            "Unset AGENTS_SDK_ENCRYPTION_KEY, or run the worker with `agents serve`."
        )
    try:
        settings = config.load_deploy_settings()
    except config.SettingsError as exc:
        raise DeployError(str(exc)) from exc
    # Parsed before the slow work so a mistyped reference fails immediately.
    bindings = parse_secret_bindings(list(secret_bindings))
    stage("Loading agent...")
    app = loader.load_app(path)
    agent_name = entrypoint.resolve_agent_name(app.name, name)
    # Before the build checks: no build or Dockerfile fixes an agent that cannot be deployed at all.
    if issues := preflight.worker_sandbox_issues(app.harness, app.agent.subagents):
        raise DeployError("; ".join(issues))
    resolved_hardened = resolve_hardened(app, hardened)
    deploy_config = build_deploy_config(app)
    if non_default and deploy_config["channels"] is not None:
        raise DeployError(NO_DEFAULT_INBOUNDS_REFUSAL)
    # A secret is an environment variable of the agent's own deployment, so only a build serves it. A declared
    # secret already makes the agent count as code.
    needs_build = deploy_config["has_code"] or bool(bindings)
    spec: DeploySpec | None = None
    build_issues: list[str] = []
    build_files: list[str] = []
    built = dockerfile or preflight.DEFAULT_DOCKERFILE
    try:
        # Checked once the agent loads, since an agent without code needs no build. A broken project is then
        # not offered a Dockerfile it cannot use.
        if project_issues := preflight.deploy_project_issues(path, dockerfile):
            raise preflight.PreflightError(project_issues)
        if dockerfile is None:
            project = path.resolve()
            missing = missing_build_files(project, preflight.DEFAULT_DOCKERFILE)
            if missing:
                raise BuildFilesMissing(project, missing)
        stage("Detecting git context...")
        git = resolve_git_context(path)
        require_committed(path, [built, *dockerfile_build_inputs(path / built)])
        spec = build_deploy_spec(git, dockerfile).model_copy(
            update={"agent_name": agent_name, "workflow_name": app.name}
        )
    except (DeployError, preflight.PreflightError) as exc:
        # An agent without code can run without a build: the control plane decides where it runs.
        if needs_build:
            raise
        build_issues = [str(exc)]
        if isinstance(exc, BuildFilesMissing):
            build_files = exc.names
    harness = app.agent._resolve_harness(app.harness)
    resolved_bindings = resolve_secret_bindings(harness.secrets, bindings, contracts._secrets_read_by(harness.sandbox))
    # Only a build installs the project's Agents SDK: the shared worker runs its own release.
    locked = None if spec is None else locked_sdk_version(path, path / built)
    mismatch = sdk_version_mismatch(locked)
    unhardened = unhardened_on_behalf_of_warning(app, hardened)
    return DeployPlan(
        allow_unsupported_settings=list(allow_unsupported_settings),
        agent_name=agent_name,
        workflow_name=app.name,
        spec=spec,
        build_issues=build_issues,
        build_files_missing=build_files,
        secret_bindings=resolved_bindings,
        deploy_config=deploy_config,
        settings=settings,
        hardened=resolved_hardened,
        uncommitted_changes=() if spec is None else uncommitted_changes(path),
        warnings=[
            *unbound_mcp_credential_warnings(harness, app.agent.subagents, resolved_bindings),
            *([] if mismatch is None else [mismatch]),
            *([] if unhardened is None else [unhardened]),
        ],
        sdk_version=locked,
        required_features=required_controller_features(app, non_default=non_default),
        non_default=non_default,
    )


def unbound_mcp_credential_warnings(
    harness: contracts.Harness,
    subagents: Sequence[Subagent],
    bindings: Sequence[SecretBindingInput],
) -> list[str]:
    """Warn for each RemoteMCP credential variable that no secret binding sets on the deployed worker.

    The control plane never sees ``auth_header_env_vars``, so only this check can tell. It is a
    warning, not an error, because the project's Dockerfile can set the variable itself.
    """
    from mistralai.vibe_agents.sdk.assembly.mcp import declared_credential_variables  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.assembly.subagents import authored_mcp_layers  # noqa: PLC0415

    bound = {binding.env_var_name for binding in bindings}
    warnings: list[str] = []
    for path, mcps in authored_mcp_layers(harness.mcps, subagents):
        where = f" in subagent {'/'.join(path)!r}" if path else ""
        for name, variables in sorted(declared_credential_variables(mcps).items()):
            warnings.extend(
                f"MCP server {name!r}{where} reads its auth headers from {variable}, which no secret binding "
                f"sets. Unless the Dockerfile sets it, the deployed agent will refuse to start: pass "
                f"--secret-binding {variable}=secret:workspace:NAME."
                for variable in variables
                if variable not in bound
            )
    return warnings


def write_build_files(project: Path) -> list[str]:
    """Write the build files a BuildFilesMissing named, and return their names.

    The platform builds the pushed commit, so the deploy cannot go on until the user commits and pushes them.
    """
    from . import preflight  # noqa: PLC0415

    return write_missing_build_files(project, preflight.DEFAULT_DOCKERFILE)


async def create_deployment(plan: DeployPlan) -> ManagedAgentResponse:
    spec = plan.spec
    return await create_managed_deployment(
        agent_name=plan.agent_name,
        workflow_name=plan.workflow_name,
        github_url=spec.github_url if spec is not None else None,
        revision=spec.revision if spec is not None else None,
        working_dir=spec.working_dir if spec is not None else None,
        dockerfile_path=spec.dockerfile_path if spec is not None else None,
        api_key=plan.settings.api_key,
        server_url=plan.settings.deploy_control_plane_url,
        is_hardened=plan.hardened,
        secret_bindings=plan.secret_bindings,
        sdk_version=plan.sdk_version,
        allow_unsupported_settings=plan.allow_unsupported_settings,
        required_features=plan.required_features,
        non_default=plan.non_default,
        **plan.deploy_config,
    )


async def is_live(plan: DeployPlan, agent_id: UUID) -> bool:
    """Whether a worker polls the Agent's Workflow now."""
    async with AgentsClient(
        base_url=plan.settings.deploy_control_plane_url,
        api_key=plan.settings.api_key,
    ) as client:
        try:
            return (await client.get_agent(agent_id)).is_active
        except (httpx.HTTPError, ValidationError):
            return False


async def wait_until_live(
    plan: DeployPlan,
    agent_id: UUID,
    *,
    requested_at: datetime,
    on_progress: Callable[[DeployProgress, float], None],
) -> float:
    """Wait until the created agent's worker is live; return the seconds it took."""
    from . import deploy_wait  # noqa: PLC0415

    return await deploy_wait.wait_for_deploy(
        agent_id=agent_id,
        api_key=plan.settings.api_key,
        server_url=plan.settings.deploy_control_plane_url,
        timeout_seconds=plan.settings.deploy_wait_timeout_seconds,
        poll_interval_seconds=plan.settings.deploy_poll_interval_seconds,
        on_progress=on_progress,
        revision=plan.spec.revision if plan.spec is not None else None,
        requested_at=requested_at,
    )


async def worker_output(plan: DeployPlan, deployment_name: str) -> list[str] | None:
    """What the deployed worker printed on its latest start, or None if its logs could not be read."""
    from . import deploy_logs  # noqa: PLC0415

    return await deploy_logs.fetch_worker_output(
        deployment_name=deployment_name,
        api_key=plan.settings.api_key,
        deployments_url=plan.settings.deploy_workflow_deployments_url,
    )


def worker_logs_command(plan: DeployPlan, deployment_name: str) -> str:
    from . import runtime_logs  # noqa: PLC0415

    return runtime_logs.logs_command(plan.settings.deploy_workflow_deployments_url, deployment_name)


def _relative_working_dir(path: Path, root: Path) -> str:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ""
    rel_str = str(rel)
    return "" if rel_str == "." else rel_str


def _run_git(cwd: Path, args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=check,
            timeout=_GIT_TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as exc:
        message = (exc.stderr or exc.stdout or "").strip()
        raise DeployError(message or f"Git command failed: git {' '.join(args)}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DeployError(f"Git command timed out after {_GIT_TIMEOUT_SECONDS}s: git {' '.join(args)}") from exc
