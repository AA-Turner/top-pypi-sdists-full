from __future__ import annotations

import importlib
import os
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

from . import config, dockerfile

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mistralai.vibe.harness.app_server.session import AgentConfig, SubagentConfig
    from mistralai.vibe_agents.sdk.authoring.agent import Agent
    from mistralai.vibe_agents.sdk.authoring.contracts import Harness, Sandbox
    from mistralai.vibe_agents.sdk.authoring.subagent import Subagent

    from .loader import AgentApp

# A mounted service-account token authenticates a worker just as an API key does, and is what a
# managed deployment gets instead of one; the Workflows auth factory already prefers it. Requiring a
# key here would reject the very workers the platform runs.
_CREDENTIAL_VARS = ("MISTRAL_API_KEY", "PROD_MISTRAL_API_KEY", "MISTRAL_SA_TOKEN_PATH")
DEFAULT_DOCKERFILE = "Dockerfile"
# The CLI does not read .env itself: `uv run --env-file .env` loads it, as every docs example does.
_MISSING_MISTRAL_API_KEY = (
    "MISTRAL_API_KEY is not set. Export it in your shell, or put it in .env and run the command with "
    "`uv run --env-file .env`."
)
# The URL itself is not shown: it may carry a user and password.
_UNREADABLE_BASE_URL = (
    "The model's base_url is not a valid URL: its host or port cannot be read. Fix base_url in the agent's "
    "completion config."
)


class PreflightError(Exception):
    """Raised when the environment or the project cannot run the command; one line per issue."""

    def __init__(self, issues: list[str]) -> None:
        super().__init__("; ".join(issues))
        self.issues = issues


def worker_config_issues(env: Mapping[str, str] | None = None) -> list[str]:
    # Friendly, actionable pre-flight for `agents serve`. Returns one line per missing requirement so
    # the CLI can print them and stop BEFORE run_worker raises a raw ValueError / exits the process.
    source = os.environ if env is None else env
    issues: list[str] = []
    if not any(source.get(name, "").strip() for name in _CREDENTIAL_VARS):
        issues.append(_MISSING_MISTRAL_API_KEY)
    # DEPLOYMENT_NAME is intentionally NOT required: when it is unset, the control plane chooses the task
    # queue at registration, and serve shows it in the banner.
    return issues


def model_key_issues(agent: Agent, env: Mapping[str, str] | None = None) -> list[str]:
    """Name a missing Mistral key before a project's agent runs in this process, as `agents chat` runs it.

    The Harness reads the key only when the session builds the model, and then raises a bare KeyError.
    Only a Mistral model is checked, against the keys the Harness reads for it: another provider reads its
    own key, and a scripted model none.
    """
    from mistralai.vibe.harness.runtime.completion.config import (  # noqa: PLC0415
        accepts_mistral_api_key,
        mistral_api_key_env_vars,
        mistral_api_key_unset_message,
        parse_completion_config,
    )
    from mistralai.vibe.harness.runtime.completion.providers.mistral import MistralCompletionConfig  # noqa: PLC0415

    if agent._bundle.completion_provider is not None:
        return []
    completion = parse_completion_config(agent._to_agent_config().completion)
    if not isinstance(completion, MistralCompletionConfig):
        return []
    source = os.environ if env is None else env
    try:
        variables = mistral_api_key_env_vars(completion)
    except ValueError:
        return [_UNREADABLE_BASE_URL]
    if any(source.get(name, "").strip() for name in variables):
        return []
    if accepts_mistral_api_key(completion):
        return [_MISSING_MISTRAL_API_KEY]
    unset = mistral_api_key_unset_message(completion)
    variable = completion.resolved_api_key_env_var
    return [f"{unset} To read {variable} from .env, run the command with `uv run --env-file .env`."]


def require_usable_model_keys(config: AgentConfig | SubagentConfig) -> None:
    """Raise ``agents.SdkError`` naming the variable, never the key, if a model key cannot be sent from here.

    Otherwise a key pasted with a typographic quote or a newline fails in httpx at the first model call, with
    a bare ``UnicodeEncodeError`` or a turn failure that does not name the key. A Mistral base_url whose host
    or port cannot be read is refused too, rather than a bare ``ValueError``. An unset key is left to the
    Harness. Each subagent with its own model is checked too.
    """
    from mistralai.vibe_agents._http import _header_api_key  # noqa: PLC0415

    if config.completion is not None:
        variables = _model_key_variables(config.completion)
        # The first set variable is the one the Harness reads (`mistral_api_key_env_vars` for Mistral).
        name = next((name for name in variables if os.environ.get(name, "").strip()), None)
        if name is not None:
            _header_api_key(os.environ[name], name=name)
    for subagent in (config.subagents or {}).values():
        require_usable_model_keys(subagent)


def _model_key_variables(completion: Mapping[str, object]) -> tuple[str, ...]:
    from mistralai.vibe.harness.runtime.completion.config import (  # noqa: PLC0415
        UnsupportedCompletionProviderError,
        mistral_api_key_env_vars,
        parse_completion_config,
    )
    from mistralai.vibe.harness.runtime.completion.providers.anthropic import (  # noqa: PLC0415
        AnthropicCompletionConfig,
    )
    from mistralai.vibe.harness.runtime.completion.providers.mistral import MistralCompletionConfig  # noqa: PLC0415
    from mistralai.vibe.harness.runtime.completion.providers.openai import OpenAICompletionConfig  # noqa: PLC0415
    from mistralai.vibe.harness.runtime.completion.providers.openai_responses import (  # noqa: PLC0415
        OpenAIResponsesCompletionConfig,
    )
    from mistralai.vibe_agents.sdk.authoring.errors import SdkError  # noqa: PLC0415

    try:
        parsed = parse_completion_config(completion)
    except UnsupportedCompletionProviderError:
        return ()
    if isinstance(parsed, MistralCompletionConfig):
        try:
            return mistral_api_key_env_vars(parsed)
        except ValueError:
            raise SdkError(_UNREADABLE_BASE_URL) from None
    if isinstance(parsed, OpenAICompletionConfig | OpenAIResponsesCompletionConfig | AnthropicCompletionConfig):
        return (parsed.api_key_env_var,)
    # Ollama reads no key, and a custom provider owns its credentials and how it sends them.
    return ()


def sandbox_config_issues(harness: Harness) -> list[str]:
    # The sandbox is created by the first session's activity; without this check a worker missing its
    # sandbox credentials starts, registers, and then fails every session.
    from mistralai.vibe_agents.sdk.authoring.contracts import MistralSandbox  # noqa: PLC0415

    if not isinstance(harness.sandbox, MistralSandbox):
        return []
    return harness.sandbox._managed_backend().config_issues()


def _where_the_agent_runs() -> str:
    # A managed deployment gets its variables from the platform; anywhere else, from this process's environment.
    return "in this deployment" if config.is_managed_worker() else "here"


def sandbox_lifetime_warning(harness: Harness, settings: config.AppSettings) -> str | None:
    """Say when an explicit sandbox lifetime ends before a Session can, or None.

    The worker honors that lifetime, so it starts anyway: a Session that outlives its sandbox loses
    the sandbox's files.
    """
    from mistralai.vibe_agents.sdk.authoring.contracts import MistralSandbox  # noqa: PLC0415

    sandbox = harness.sandbox
    if not isinstance(sandbox, MistralSandbox):
        return None
    # A Session stopped at its lifetime limit can still run for the limit grace.
    session_seconds = settings.lifetime_limit_seconds + settings.limit_grace_seconds
    if not sandbox._ttl_is_explicit or sandbox.ttl_seconds >= session_seconds:
        return None
    return (
        f"{type(sandbox).__name__} ttl_seconds is {sandbox.ttl_seconds}, less than the {session_seconds:.0f} seconds "
        "a session can run (AGENTS_SDK_LIFETIME_LIMIT_SECONDS plus AGENTS_SDK_LIMIT_GRACE_SECONDS). Each sandbox is "
        "deleted that long after its creation, also when its session still runs, and the session loses the "
        "sandbox's files. To keep the sandbox for the whole session, remove ttl_seconds, and "
        "AGENTS_SDK_MISTRAL_SANDBOX_TTL_SECONDS or any deprecated name that sets it, such as "
        "AGENTS_SDK_KOYEB_SANDBOX_TTL_SECONDS."
    )


def koyeb_config_issues() -> list[str]:
    settings = config.KoyebSandboxRuntimeSettings()
    if not settings.has_credential():
        return [
            f"The agent uses a MistralSandbox but no credential to create it with is set {_where_the_agent_runs()}. "
            "Set MISTRAL_API_KEY, whose user needs the cloud_user role."
        ]
    if settings.has_koyeb_token():
        return []
    issue = settings.cloud_api_url_issue()
    return [] if issue is None else [issue]


def worker_secret_issues(harness: Harness, env: Mapping[str, str] | None = None) -> list[str]:
    """Name each ``worker_env`` secret that is not set where the agent runs.

    A deployed worker gets them from the platform at boot; ``agents serve`` takes them from the shell.
    """
    from mistralai.vibe_agents.sdk.authoring.secrets import MistralSecret  # noqa: PLC0415

    values = os.environ if env is None else env
    where = _where_the_agent_runs()
    return [
        f"Secret {name} has worker_env=True but {name} is not set {where}. "
        "Export it in your shell, or put it in .env and run the command with `uv run --env-file .env`."
        for name, origin in harness.secrets.items()
        if isinstance(origin, MistralSecret) and origin.worker_env and not values.get(name, "").strip()
    ]


def mcp_credential_issues(harness: Harness, subagents: Sequence[Subagent] = ()) -> list[str]:
    """Name each RemoteMCP credential variable that the worker cannot send.

    The worker reads these variables when a Session lists the source's tools, by the same rule as
    this check. An unusable one there drops the source from every Session behind a notice, as an
    in-process Session does, but a worker's variables are the same for every Session and nobody
    watches its Sessions start, so the worker refuses to start instead. A Subagent that leaves
    ``mcps`` unset inherits its parent's sources, already checked.
    """
    from mistralai.vibe.harness.runtime.capabilities.mcp_credentials import HeaderCredentialProblem  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.assembly.mcp import credential_problems  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.assembly.subagents import authored_mcp_layers  # noqa: PLC0415

    # A managed worker gets its variables only from secret bindings, so the fix is a redeploy.
    fix = (
        "Bind each with `agents deploy --secret-binding NAME=secret:workspace:SECRET`, then deploy again."
        if config.is_managed_worker()
        else "Export each in your shell, or put it in .env and run the command with `uv run --env-file .env`."
    )
    runs_at = _where_the_agent_runs()
    issues: list[str] = []
    for path, mcps in authored_mcp_layers(harness.mcps, subagents):
        where = f" in subagent {'/'.join(path)!r}" if path else ""
        for name, problems in sorted(credential_problems(mcps).items()):
            if unset := problems.get(HeaderCredentialProblem.UNSET):
                verb = "is" if len(unset) == 1 else "are"
                issues.append(
                    f"MCP server {name!r}{where} reads its auth headers from {', '.join(unset)}, which {verb} not "
                    f"set {runs_at}. {fix}"
                )
            if illegal := problems.get(HeaderCredentialProblem.ILLEGAL):
                # Named, never quoted: the value is a credential.
                issues.append(
                    f"MCP server {name!r}{where} reads its auth headers from {', '.join(illegal)}, which holds a "
                    "character a header cannot carry, such as a newline inside the value. Set it to the header "
                    "value on one line."
                )
    return issues


def require_worker_sandbox_config(harness: Harness) -> None:
    """Raise PreflightError if the worker environment cannot create the harness's sandbox."""
    issues = sandbox_config_issues(harness)
    if issues:
        raise PreflightError(issues)


def load_worker_app(path: Path) -> AgentApp:
    """Check the worker environment, then load the project's agent.

    Raises PreflightError for a missing requirement and AgentProjectError for an invalid project.
    """
    from . import loader  # noqa: PLC0415

    issues = worker_config_issues()
    if issues:
        raise PreflightError(issues)
    app = loader.load_app(path)
    issues = sandbox_dependency_issues(app)
    if issues:
        raise PreflightError(issues)
    harness = app.agent._resolve_harness(app.harness)
    require_worker_sandbox_config(harness)
    issues = [
        *worker_sandbox_issues(harness, app.agent.subagents),
        *worker_secret_issues(harness),
        *mcp_credential_issues(harness, app.agent.subagents),
    ]
    if issues:
        raise PreflightError(issues)
    return app


def worker_sandbox_issues(harness: Harness, subagents: Sequence[Subagent]) -> list[str]:
    """What the agent tree needs a MistralSandbox for, without one: file uploads and the tools that reach the sandbox.

    A deployed or served worker refuses such an agent, so `agents deploy`, `agents serve` and `agents info` check this.
    """
    from mistralai.vibe_agents.sdk.authoring import contracts  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.resources import tools as resource_tools  # noqa: PLC0415

    issues = (contracts.file_uploads_issue(harness), resource_tools.sandbox_tools_issue(harness, subagents))
    return [issue for issue in issues if issue is not None]


def sandbox_dependency_issues(app: AgentApp, env: Mapping[str, str] | None = None) -> list[str]:
    """Check that this environment can create the agent's sandbox. For `agents info`, `agents serve` and the worker."""
    issue = missing_sandbox_package(getattr(app.harness, "sandbox", None), env)
    return [] if issue is None else [issue]


def require_sandbox_package(sandbox: Sandbox) -> None:
    """Raise ``agents.AgentsError`` if this process cannot create ``sandbox``, before a Session starts.

    Subagents run in their root's sandbox, so the root's is the only one to check.
    """
    from mistralai.vibe_agents.sdk.authoring.errors import AgentsError  # noqa: PLC0415

    issue = missing_sandbox_package(sandbox)
    if issue is not None:
        raise AgentsError(issue)


# A sandbox imports its package (koyeb-sdk, mistralai-blokhus, docker) only when a session creates it.
# Without this check a worker missing the package starts, registers and fails every session instead of
# refusing to start, and an in-process session fails only after the sandbox create's retries.
def missing_sandbox_package(sandbox: object, env: Mapping[str, str] | None = None) -> str | None:
    """Say what to install when this environment lacks the Python package ``sandbox`` is created with."""
    from mistralai.vibe_agents.sdk.authoring import contracts  # noqa: PLC0415

    if isinstance(sandbox, contracts.MistralSandbox):
        return sandbox._managed_backend().missing_package(env)
    if isinstance(sandbox, contracts.LocalDockerSandbox) and not _docker_installed():
        return (
            "This agent uses LocalDockerSandbox, which needs the docker package, and it is not installed. "
            "Install it with `uv add docker` (or `pip install docker`), then run the command again."
        )
    if isinstance(sandbox, contracts.BashkitSandbox) and not _bashkit_installed():
        return missing_sandbox_extra("BashkitSandbox", "bashkit", env)
    return None


def missing_sandbox_extra(sandbox_class: str, extra: str, env: Mapping[str, str] | None = None) -> str:
    """The fix for a missing or too old sandbox extra, on a managed worker or anywhere else."""
    missing = f"This agent uses {sandbox_class}, which needs the {extra} extra"
    requirement = f"mistralai-agents[{extra}]"
    if config.is_managed_worker(env):
        # Installing into the running container fixes nothing: the image is rebuilt from the project.
        return (
            f"{missing}, and this deployment's image is missing it or has a version that is too old. "
            f"In your project, run "
            f"`uv add '{requirement}'`, make sure your Dockerfile installs the project's dependencies, "
            "then commit, push and run `agents deploy` again."
        )
    return (
        f"{missing}, and it is not installed or is too old. Install it with `uv add '{requirement}'` "
        f"(or `pip install '{requirement}'`), then run the command again."
    )


def _docker_installed() -> bool:
    try:
        importlib.import_module("docker")
    except ImportError as error:
        # As for koyeb-sdk: a dependency of docker failing to import is not a missing package, so it propagates.
        if error.name == "docker":
            return False
        raise
    return True


def _bashkit_installed() -> bool:
    try:
        bashkit = importlib.import_module("bashkit")
    except ImportError as error:
        if error.name == "bashkit":
            return False
        raise
    return hasattr(bashkit, "Bash")


def deploy_project_issues(path: Path, dockerfile_path: str | None = None) -> list[str]:
    # A managed deployment builds the project's Dockerfile: the one it has, or the one the deploy writes
    # for a uv project. Checking it here turns a failure that would otherwise surface minutes later in a
    # remote build log into an error raised before anything is created.
    project_path = path.resolve()
    issues: list[str] = []
    try:
        config.reject_project_runtime_declaration(project_path)
    except ValueError as exc:
        issues.append(str(exc))
    if dockerfile_path is not None:
        if not (project_path / dockerfile_path).is_file():
            issues.append(f"No Dockerfile at {dockerfile_path}. Check the path passed to --dockerfile.")
    elif not (project_path / DEFAULT_DOCKERFILE).is_file():
        issues.extend(dockerfile.generation_issues(project_path))
    return issues
