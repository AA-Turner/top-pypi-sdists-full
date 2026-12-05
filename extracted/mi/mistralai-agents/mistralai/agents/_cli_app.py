import sys
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Annotated
from uuid import UUID

import typer
from rich.console import Console

from mistralai.agents._cli_chat import _TerminalChat, read_message
from mistralai.agents._cli_commands._shared import can_prompt as _can_prompt
from mistralai.agents._cli_commands._shared import fail as _fail
from mistralai.agents._cli_commands._shared import loading_spinner as _loading_spinner
from mistralai.agents._cli_commands.init.command import init_command
from mistralai.agents._cli_commands.skills.command import skills_app

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mistralai.vibe.harness.app_server.session import SessionClient
    from mistralai.vibe_agents.agents_client.api_models import InboundTriggerResponse, ManagedAgentResponse
    from mistralai.vibe_agents.sdk.app.deploy import BuildFilesMissing, DeployPlan
    from mistralai.vibe_agents.sdk.app.loader import AgentApp
    from mistralai.vibe_agents.sdk.app.logs import LogLine
    from mistralai.vibe_agents.sdk.app.worker.serve import ServeReady

# The CLI is a rendering layer: each command calls one operation of `mistralai.vibe_agents.sdk.app`,
# then turns its result into terminal output and its errors into an exit code. Behaviour that a script
# or a platform could also want belongs in that package, not here.

_SESSIONS_DOCS_URL = "https://docs.mistral.ai/studio/agents/learn/sessions"
_OWN_DOCKERFILE_DOCS_URL = "https://docs.mistral.ai/studio/agents/learn/where-it-runs/deploy#bring-your-own-dockerfile"

app = typer.Typer(
    help="Run agents defined in Python.",
    no_args_is_help=True,
)

ProjectArg = Annotated[Path, typer.Argument(help="Project root (default: current directory).")]


def _print_version(value: bool) -> None:
    if not value:
        return
    from importlib.metadata import version  # noqa: PLC0415

    typer.echo(f"mistralai-agents {version('mistralai-agents')}")
    raise typer.Exit(0)


@app.callback()
def _main(
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_print_version,
            is_eager=True,
            help="Show the installed mistralai-agents version and exit.",
        ),
    ] = False,
) -> None:
    """Run agents defined in Python."""


@contextmanager
def _silenced_sdk_imports() -> Iterator[None]:
    from mistralai.agents import _silence

    _silence.quiet_framework_loggers()
    # The CLI owns its process, so it may configure structlog, which the SDK as a library does not.
    _silence.route_structlog_to_stdlib()
    yield


@contextmanager
def _worker_sdk_imports() -> Iterator[None]:
    """Import the SDK in a worker command: it sets up no logging, so the worker sets it up once the project's own
    code has run, and a setup in that code wins."""
    from mistralai.agents import _silence

    _silence.quiet_framework_loggers()
    yield


class _ServeSdkImports:
    """How `agents serve` imports the SDK, decided on first use, inside the loading spinner, then kept.

    With `LOG_LEVEL` or `LOG_FORMAT` set, serve logs as a deployed worker does, so it imports the SDK as a worker
    command does; otherwise as the CLI does, and prints only warnings. The project must load under the same
    choice as `serve()`: routing structlog first would make the worker's logging setup skip.
    """

    def __init__(self) -> None:
        self._logs_as_worker: bool | None = None

    @property
    def logs_as_worker(self) -> bool:
        if self._logs_as_worker is None:
            from mistralai.agents import _silence  # noqa: PLC0415

            self._logs_as_worker = _silence.worker_logging_requested()
        return self._logs_as_worker

    def __call__(self) -> AbstractContextManager[None]:
        return _worker_sdk_imports() if self.logs_as_worker else _silenced_sdk_imports()


# `init` creates a project rather than running one, so it lives with its helpers in its own module.
app.command(name="init")(init_command)
# `skills` installs files the SDK ships rather than running a project, so it lives in its own module too.
app.add_typer(skills_app, name="skills")


@app.command(name="info")
def info_command(path: ProjectArg = Path(".")) -> None:
    """Show the agent's configuration, then any problem found in it."""
    from rich.text import Text  # noqa: PLC0415

    rendered: Text | None = None
    error: str | None = None
    with _loading_spinner("Loading agents SDK...") as set_stage:
        with _silenced_sdk_imports():
            from mistralai.vibe_agents.sdk.app import info, loader, preflight
            from mistralai.vibe_agents.sdk.app.errors import AgentProjectError

        set_stage("Loading agent...")
        failed = False
        try:
            loaded = loader.load_app(path)
            errors = [
                *preflight.sandbox_dependency_issues(loaded),
                *preflight.worker_sandbox_issues(loaded.harness, loaded.agent.subagents),
            ]
            # Warnings, not errors: a deployed worker reads these variables from its own secret bindings.
            warnings = [
                f"{issue} Until then, `agents serve` refuses to start here."
                for issue in preflight.mcp_credential_issues(loaded.harness, loaded.agent.subagents)
            ]
            rendered = info.render(loaded, errors=errors, warnings=warnings)
            failed = bool(errors)
        except AgentProjectError as exc:
            error = exc.message

    if error is not None:
        raise _fail(error)
    # Soft wrap: piped output keeps one line per entry instead of breaking at 80 columns.
    Console(highlight=False, soft_wrap=True).print(rendered, markup=False)
    if failed:
        raise typer.Exit(1)


def _load_worker_app(
    path: Path, *, command: str, sdk_imports: Callable[[], AbstractContextManager[None]]
) -> "AgentApp":
    loaded: AgentApp | None = None
    error_lines: list[str] = []
    with _loading_spinner("Loading agents SDK...") as set_stage:
        with sdk_imports():
            from mistralai.vibe_agents.sdk.app import preflight
            from mistralai.vibe_agents.sdk.app.errors import AgentProjectError

        set_stage("Loading agent...")
        try:
            loaded = preflight.load_worker_app(path)
        except preflight.PreflightError as exc:
            error_lines = [f"Cannot start `{command}`:", *(f"  - {issue}" for issue in exc.issues)]
        except AgentProjectError as exc:
            error_lines = [exc.message]

    if loaded is None:
        raise _fail(*error_lines)
    return loaded


def _print_serve_banner(ready: "ServeReady") -> None:
    if not ready.is_default:
        _print_non_default_banner(ready)
        return
    typer.echo(f"\n✓ Agent {ready.agent_name} is serving on {ready.deployment_name}")
    typer.echo("")
    _print_try_the_agent(ready.chat_url)
    _print_inbound_triggers(ready.triggers, declared_ids=ready.declared_inbound_ids)
    if ready.debug_url is not None:
        typer.echo(f"  Debug:  {ready.debug_url}")
        typer.echo("")
    typer.echo("Press Ctrl+C to stop.\n")


def _print_non_default_banner(ready: "ServeReady") -> None:
    typer.echo(f"\n✓ Agent {ready.agent_name}, version {ready.agent_id}, is serving on {ready.deployment_name}")
    _print_try_this_version(ready.agent_name, ready.agent_id, debug_url=ready.debug_url)
    typer.echo("Press Ctrl+C to stop.\n")


def _print_try_this_version(agent_name: str, agent_id: "UUID | None", *, debug_url: str | None = None) -> None:
    # The name keeps resolving to its default, so the chat link would open another version: only the ID reaches it.
    typer.echo(f"  The name {agent_name} still resolves to its default version.")
    typer.echo("")
    typer.echo("  Try this version:")
    typer.echo(f'  • Agent.load_from(agent_id="{agent_id}")')
    typer.echo(f"  • the Session API, with agent_id={agent_id}: {_SESSIONS_DOCS_URL}")
    typer.echo("")
    if debug_url is not None:
        typer.echo(f"  Debug:  {debug_url}")
        typer.echo("")
    typer.echo(f"  Stop it for good with: agents shutdown --agent-id {agent_id}")


def _print_deployed_version(response: "ManagedAgentResponse", *, declared_ids: "Sequence[str]") -> None:
    if response.is_default:
        _print_try_the_agent(response.chat_url)
        _print_inbound_triggers(
            response.channels.triggers if response.channels is not None else [], declared_ids=declared_ids
        )
        return
    _print_try_this_version(response.agent_name, response.agent_id)
    typer.echo("")


def _print_inbound_triggers(triggers: "Sequence[InboundTriggerResponse]", *, declared_ids: "Sequence[str]") -> None:
    # The control plane lists the trigger of each inbound. One that stores channels but predates their
    # triggers lists none: an inbound with no trigger gets no event, which the author must hear about.
    listed = {trigger.inbound_id for trigger in triggers}
    for inbound_id in declared_ids:
        if inbound_id not in listed:
            typer.echo(
                f"Warning: the control plane registered no trigger for inbound {inbound_id!r}, so it gets no event.",
                err=True,
            )
    if not triggers:
        return
    typer.echo("  Inbounds:")
    for trigger in triggers:
        if trigger.trigger_id is None:
            # The control plane creates a trigger as a user or as the agent's service account, so an agent deployed
            # with a workspace API key may never get one.
            typer.echo(
                f"Warning: inbound {trigger.inbound_id!r} has no trigger, so it gets no event. The control plane keeps "
                "trying to create it; if it never does, serve or deploy again with a user API key.",
                err=True,
            )
            typer.echo(f"  • {trigger.inbound_id}: no trigger")
        else:
            typer.echo(f"  • {trigger.inbound_id}: trigger {trigger.trigger_id}")
        if trigger.webhook_url is not None:
            typer.echo(f"    Send the webhook's events to {trigger.webhook_url}")
    typer.echo("")


def _print_try_the_agent(chat_url: str | None) -> None:
    # The control plane sends the chat link of its environment; without one, only the Session API remains.
    typer.echo("  Try the agent:")
    if chat_url is not None:
        typer.echo(f"  • in Vibe Code Web:          {chat_url}")
    typer.echo(f"  • programmatically, using the Session API: {_SESSIONS_DOCS_URL}")
    typer.echo("")


# One definition for `agents serve` and `agents deploy`, so their public option cannot drift apart.
NoDefaultOption = Annotated[
    bool,
    typer.Option(
        "--no-default",
        help=(
            "Experimental: publish a version that the agent name does not resolve to. The name keeps its current "
            "default version; this version is reached only by the agent_id the command prints, by callers who may "
            "update the workspace's agents. It runs on its own, and stays open until `agents shutdown --agent-id`. "
            "The option is refused for an agent that declares inbounds, and needs a control plane that supports "
            "non-default versions. `agents serve` also refuses it with --no-send-config, or with DEPLOYMENT_NAME or "
            "AGENTS_SDK_ENCRYPTION_KEY set."
        ),
    ),
]


AllowUnsupportedSettingsOption = Annotated[
    list[str] | None,
    typer.Option(
        "--allow-unsupported-settings",
        metavar="SETTING",
        help=(
            "Let the control plane drop this setting if it does not support it, for this run only, "
            "instead of refusing the agent. Use the setting the refusal names, such as "
            "sandbox_config.access. Repeat for several settings. The agent still uses the setting "
            "where its code applies it; the control plane does not store or apply it."
        ),
    ),
]


@app.command(name="serve")
def serve_command(
    path: ProjectArg = Path("."),
    name: Annotated[str | None, typer.Option(help="Agent name (overrides the agent's defined name).")] = None,
    send_config: Annotated[
        bool,
        typer.Option(
            "--send-config/--no-send-config",
            envvar="AGENTS_SDK_SERVE_SEND_CONFIG",
            help=(
                "Send the agent's configuration to Mistral, as `agents deploy` does, so it shows "
                "with the agent and its sessions in your workspace. A restart of the same code keeps the agent. "
                "Pass --no-send-config to register the agent without its configuration. "
                "A worker with AGENTS_SDK_ENCRYPTION_KEY (experimental) never sends it."
            ),
        ),
    ] = True,
    allow_unsupported_settings: AllowUnsupportedSettingsOption = None,
    no_default: NoDefaultOption = False,
) -> None:
    """Run the agent on your machine, register it in your workspace, and print a link to trigger it."""
    import asyncio  # noqa: PLC0415

    sdk_imports = _ServeSdkImports()
    loaded = _load_worker_app(path, command="agents serve", sdk_imports=sdk_imports)
    with sdk_imports():
        from mistralai.vibe_agents.sdk.app.errors import AgentProjectError
        from mistralai.vibe_agents.sdk.app.worker import runner, serve

    # The first Ctrl+C or SIGTERM stops the worker, which lets running tool calls finish within its grace time;
    # a later Ctrl+C exits at once. The worker runs detached, so the Workflows SDK does not handle SIGTERM for
    # it. Any startup failure (e.g. the detached worker exits during setup) is one stderr line and a nonzero
    # exit, never a raw traceback.
    try:
        asyncio.run(
            runner.run_until_interrupted(
                serve.serve(
                    loaded,
                    name,
                    on_ready=_print_serve_banner,
                    send_config=send_config,
                    allow_unsupported_settings=allow_unsupported_settings or [],
                    non_default=no_default,
                    logs_as_worker=sdk_imports.logs_as_worker,
                )
            )
        )
    except KeyboardInterrupt:
        raise typer.Exit(0) from None
    except AgentProjectError as exc:
        raise _fail(exc.message) from exc
    except serve.RegistrationError as exc:
        raise _fail(
            f"Cannot serve agent: registration failed at {exc.control_plane_url}: {exc}",
            "The agent cannot receive sessions until it is registered.",
        ) from exc
    except Exception as exc:  # noqa: BLE001 - surface any startup failure as one friendly line
        if _worker_key_refused(exc):
            credential = _worker_credential()
            raise _fail(
                f"Cannot serve agent: {credential} was refused (HTTP 401).",
                f"agents serve needs a credential allowed to serve agents in this workspace; check {credential}.",
            ) from exc
        raise _fail(f"Cannot serve agent: {exc}") from exc


def _worker_key_refused(exc: BaseException) -> bool:
    from mistralai.workflows.exceptions import ErrorCode, WorkflowsException  # noqa: PLC0415

    pending: list[BaseException] = [exc]
    seen: set[int] = set()
    while pending:
        error = pending.pop()
        if id(error) in seen:
            continue
        seen.add(id(error))
        if (
            isinstance(error, WorkflowsException)
            and str(error.code) == ErrorCode.TEMPORAL_CONNECTION_ERROR
            and error.status == HTTPStatus.UNAUTHORIZED
        ):
            return True
        if isinstance(error, BaseExceptionGroup):
            pending.extend(error.exceptions)
        linked = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
        if linked is not None:
            pending.append(linked)
    return False


def _worker_credential() -> str:
    from mistralai.workflows.core.config.config import config  # noqa: PLC0415

    if config.temporal.api_key:
        return "TEMPORAL_API_KEY"
    if config.common.mistral_sa_token_path:
        return "the service-account token"
    return "MISTRAL_API_KEY"


@app.command(name="app-server")
def app_server_command(
    path: ProjectArg = Path("."),
    session_socket: Annotated[
        Path,
        typer.Option("--session-socket", help="Unix socket to serve the agent's Sessions on, as JSON-RPC."),
    ] = Path("agent-sessions.sock"),
    environment_socket: Annotated[
        str | None,
        typer.Option(
            "--environment-socket",
            help="Unix socket of an environment you serve; the agent's commands and file reads run there.",
        ),
    ] = None,
) -> None:
    """Experimental: serve the agent's Sessions to another local process, with no worker or control plane."""
    # No spinner: stdout carries the one ready line a parent process reads.
    with _silenced_sdk_imports():
        from mistralai.vibe_agents.sdk.app import app_server, preflight
        from mistralai.vibe_agents.sdk.app.errors import AgentProjectError

    try:
        app_server.run(path, session_socket=session_socket, environment_socket=environment_socket)
    except KeyboardInterrupt:
        raise typer.Exit(0) from None
    except preflight.PreflightError as exc:
        raise _fail("Cannot start `agents app-server`:", *(f"  - {issue}" for issue in exc.issues)) from exc
    except AgentProjectError as exc:
        raise _fail(exc.message) from exc
    except Exception as exc:  # noqa: BLE001 - surface any startup failure as one friendly line
        raise _fail(f"Cannot serve agent: {exc}") from exc


# Hidden from `agents --help`: the command is the CMD of an `agents deploy` image, not something to run by
# hand. Run an agent with `agents serve` or `agents deploy`.
@app.command(name="run-worker", hidden=True)
def run_worker_command(path: ProjectArg = Path(".")) -> None:
    """Run the agent's worker only, without registering it. Use this as the Dockerfile CMD for `agents deploy`."""
    import asyncio  # noqa: PLC0415

    # The worker logs at LOG_LEVEL in LOG_FORMAT, as any Workflows worker does (`runner.run_worker()`).
    loaded = _load_worker_app(path, command="agents run-worker", sdk_imports=_worker_sdk_imports)
    with _worker_sdk_imports():
        from mistralai.vibe_agents.sdk.app.deployment import DeploymentNameError
        from mistralai.vibe_agents.sdk.app.worker import runner

    try:
        asyncio.run(runner.run_until_interrupted(loaded.agent.run_worker()))
    except KeyboardInterrupt:
        raise typer.Exit(0) from None
    except DeploymentNameError as exc:
        raise _fail(f"Cannot run the worker: {exc}") from exc


# The platform runs this command; an author never does, so it stays out of the help.
@app.command(name="run-shared-worker", hidden=True)
def run_shared_worker_command() -> None:
    """Run the platform's shared worker, which serves the agents the control plane runs without building them."""
    import asyncio  # noqa: PLC0415

    # The worker logs at LOG_LEVEL in LOG_FORMAT, as any Workflows worker does (`runner.run_shared_worker()`).
    with _worker_sdk_imports():
        from mistralai.vibe_agents.sdk.app.worker import runner  # noqa: PLC0415

    try:
        asyncio.run(runner.run_until_interrupted(runner.run_shared_worker()))
    except runner.SharedWorkerConfigError as exc:
        raise _fail("Cannot run the shared worker:", *(f"  - {issue}" for issue in exc.issues)) from exc
    except KeyboardInterrupt:
        raise typer.Exit(0) from None


@app.command(name="shutdown")
def shutdown_command(
    name: Annotated[
        str | None, typer.Argument(help="Agent name to shut down: the version the name resolves to.")
    ] = None,
    agent_id: Annotated[
        UUID | None,
        typer.Option(
            "--agent-id",
            help=(
                "Shut down this agent version instead, default or not, such as one that "
                "`agents serve --no-default` or `agents deploy --no-default` printed."
            ),
        ),
    ] = None,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip the confirmation prompt."),
    ] = False,
) -> None:
    """Shut an agent down permanently: the version its name resolves to, or one version with --agent-id.

    It never reads the agent from the project: `agents serve --name` and `agents deploy --name` can rename it.
    """
    import asyncio  # noqa: PLC0415

    from mistralai.vibe_agents.sdk.app import shutdown  # noqa: PLC0415

    if (name is None) == (agent_id is None):
        raise _fail("Name the agent to shut down, or pass --agent-id, but not both.")
    label = name if name is not None else f"agent version {agent_id}"
    if not yes:
        typer.echo(f"Shutting down {label} cannot be undone.")
        typer.confirm(f"Shut down {label}?", abort=True)

    try:
        with _loading_spinner(f"Shutting down {label}..."):
            result = asyncio.run(shutdown.shutdown(name, agent_id=agent_id))
    except shutdown.ShutdownError as exc:
        raise _fail(str(exc)) from exc

    if result.is_default:
        typer.echo(f"Agent {result.agent_name} is shut down. Sessions can no longer reach it.")
    else:
        typer.echo(
            f"Version {agent_id} of agent {result.agent_name} is shut down. "
            f"The name {result.agent_name} still resolves to its default."
        )
    if result.managed:
        typer.echo(f"  Its deployment {result.deployment_name} was deleted.")
        typer.echo("  Deploy again to bring the agent back, under a new agent id.")
    elif result.shared_worker:
        typer.echo("  It had no deployment of its own: nothing else was deleted.")
        typer.echo("  Deploy again to bring the agent back, under a new agent id.")
    else:
        # Be explicit: the operator will otherwise assume their process was stopped for them.
        typer.echo(f"  The process that serves it ({result.deployment_name}) is not stopped and may still be running.")
        typer.echo("  If it is, stop that process yourself. Running `agents serve` again registers the name again.")
    raise typer.Exit(0)


def _print_deploy_plan(plan: "DeployPlan") -> None:
    from rich.table import Table  # noqa: PLC0415

    from mistralai.vibe_agents.sdk.app import preflight  # noqa: PLC0415

    console = Console()
    if plan.spec is not None:
        git_config = Table(title="Git configuration", show_header=False)
        git_config.add_column(style="bold")
        git_config.add_column()
        git_config.add_row("Repository", plan.spec.github_url)
        git_config.add_row("Revision", plan.spec.revision)
        git_config.add_row("Working directory", plan.spec.working_dir or "(root)")
        git_config.add_row("Dockerfile", plan.spec.dockerfile_path or preflight.DEFAULT_DOCKERFILE)
        git_config.add_row("Agents SDK", plan.sdk_version or "unknown")
        console.print(git_config)
    if plan.secret_bindings:
        secret_config = Table(title="Secret bindings", show_header=False)
        secret_config.add_column(style="bold")
        secret_config.add_column()
        for binding in plan.secret_bindings:
            secret_config.add_row(binding.env_var_name, binding.reference)
        console.print(secret_config)
    for warning in plan.warnings:
        typer.echo(f"Warning: {warning}", err=True)


# A long list of changes would push the deploy's own output off the screen.
_MAX_LISTED_CHANGES = 10


def _warn_uncommitted_changes(plan: "DeployPlan") -> None:
    # The deploy goes on: the user may mean to deploy the pushed commit, and the warning says what it lacks.
    from mistralai.vibe_agents.sdk.app.runtime_logs import terminal_safe  # noqa: PLC0415

    changes = plan.uncommitted_changes
    if plan.spec is None or not changes:
        return
    typer.echo(
        f"Warning: `agents deploy` builds your pushed commit {plan.spec.revision}, not your working copy. "
        "These changes in the project are not in it:",
        err=True,
    )
    for change in changes[:_MAX_LISTED_CHANGES]:
        typer.echo(f"  {terminal_safe(change)}", err=True)
    if len(changes) > _MAX_LISTED_CHANGES:
        typer.echo(f"  ... and {len(changes) - _MAX_LISTED_CHANGES} more", err=True)
    typer.echo("To deploy them, commit and push them, then run `agents deploy` again.", err=True)


def _worker_output_lines(plan: "DeployPlan", deployment_name: str) -> list[str]:
    # The status only says the worker is unhealthy; its own output says why.
    import asyncio  # noqa: PLC0415

    from mistralai.vibe_agents.sdk.app import deploy  # noqa: PLC0415

    with _loading_spinner("Reading the deployment's logs..."):
        output = asyncio.run(deploy.worker_output(plan, deployment_name))
    if output is None:
        return [
            "",
            "Could not read the deployment's logs. Read them with:",
            f"  {deploy.worker_logs_command(plan, deployment_name)}",
        ]
    if not output:
        return []
    return ["", "Last output from the deployment:", *(f"  {line}" for line in output)]


def _write_build_files(missing: "BuildFilesMissing", *, yes: bool) -> typer.Exit:
    # The deploy only ever writes these files once the user agreed, and never commits them: the user
    # reviews, commits and pushes them, then deploys again.
    from mistralai.vibe_agents.sdk.app import deploy  # noqa: PLC0415

    files = " and ".join(missing.names)
    if not yes:
        if not _can_prompt():
            return _fail(
                str(missing),
                f"Run `agents deploy` in a terminal to have {files} written, or pass --yes.",
                f"To write your own Dockerfile, see {_OWN_DOCKERFILE_DOCS_URL}",
            )
        if not typer.confirm(f"{missing} Write {files}?", default=True):
            return _fail(f"Add a Dockerfile before you deploy. To write your own, see {_OWN_DOCKERFILE_DOCS_URL}")
    written = deploy.write_build_files(missing.project)
    typer.echo(f"Wrote {' and '.join(written)} in {missing.project}.")
    typer.echo("Commit and push them with pyproject.toml and uv.lock, then run `agents deploy` again.")
    return typer.Exit(1)


@app.command(name="deploy")
def deploy_command(
    path: ProjectArg = Path("."),
    name: Annotated[str | None, typer.Option(help="Agent name (overrides the agent's defined name).")] = None,
    hardened: Annotated[
        bool | None,
        typer.Option(
            "--hardened/--no-hardened",
            help=(
                "Harden the deployment so the agent can use connectors/MCPs "
                "on behalf of the user who triggered the session. "
                "Default: hardened when the agent acts on behalf of the session's user."
            ),
        ),
    ] = None,
    dockerfile: Annotated[
        str | None,
        typer.Option(
            "--dockerfile",
            help="Dockerfile to build, relative to the project (default: Dockerfile).",
        ),
    ] = None,
    secret_binding: Annotated[
        list[str] | None,
        typer.Option(
            "--secret-binding",
            metavar="ENV_VAR=secret:workspace:NAME",
            help=(
                "Bind a workspace secret to an environment variable on the deployed agent, "
                "as ENV_VAR=secret:workspace:NAME. Pass a reference, never a secret value. "
                "Repeat for several variables. This is the complete set: a deploy that omits "
                "the option unbinds the secrets a previous deploy bound."
            ),
        ),
    ] = None,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Write a missing Dockerfile and .python-version without asking."),
    ] = False,
    allow_unsupported_settings: AllowUnsupportedSettingsOption = None,
    no_default: NoDefaultOption = False,
) -> None:
    """Deploy the agent with Studio (self-hosted or Mistral-managed), in your workspace.

    The platform builds it, unless it has no code to build.
    """
    import asyncio  # noqa: PLC0415

    plan: DeployPlan | None = None
    missing: BuildFilesMissing | None = None
    setup_error: list[str] = []
    with _loading_spinner("Loading agents SDK...") as set_stage:
        with _silenced_sdk_imports():
            from mistralai.vibe_agents.sdk.app import deploy, deploy_wait, preflight
            from mistralai.vibe_agents.sdk.app.errors import AgentProjectError

        set_stage("Preparing deploy...")
        try:
            plan = deploy.plan_deploy(
                path,
                name=name,
                dockerfile=dockerfile,
                secret_bindings=secret_binding or [],
                hardened=hardened,
                on_stage=set_stage,
                allow_unsupported_settings=allow_unsupported_settings or [],
                non_default=no_default,
            )
        except preflight.PreflightError as exc:
            setup_error = ["Cannot deploy:", *(f"  - {issue}" for issue in exc.issues)]
        except AgentProjectError as exc:
            setup_error = [exc.message]
        except deploy.BuildFilesMissing as exc:
            missing = exc
        except deploy.DeployError as exc:
            setup_error = [str(exc)]

    if missing is not None:
        raise _write_build_files(missing, yes=yes)
    if plan is None:
        raise _fail(*setup_error)

    _print_deploy_plan(plan)
    _warn_uncommitted_changes(plan)
    agent_name = plan.agent_name
    typer.echo(f"Deploying {agent_name}...")
    if plan.spec is not None and plan.hardened and hardened is None:
        typer.echo("Hardening the deployment: the agent acts on behalf of the session user.")
    requested_at = datetime.now(UTC)
    try:
        response = asyncio.run(deploy.create_deployment(plan))
    except deploy.DeployError as exc:
        if isinstance(exc, deploy.BuildRequired) and plan.build_files_missing:
            typer.echo(f"The platform must build {agent_name}: {' '.join(exc.reasons)}", err=True)
            missing_files = deploy.BuildFilesMissing(path.resolve(), plan.build_files_missing)
            raise _write_build_files(missing_files, yes=yes) from exc
        # Sent without a build only because the project cannot be built; say why if one was needed.
        reasons = [f"  - {issue}" for issue in plan.build_issues]
        raise _fail(str(exc), *(["The project cannot be built:", *reasons] if reasons else [])) from exc

    if response.service_id is None:
        typer.echo(f"Created agent {response.agent_id}. It has no code, so nothing was built.")
        if not asyncio.run(deploy.is_live(plan, response.agent_id)):
            typer.echo(
                f"Nothing serves it in this environment yet. Sessions of {agent_name} wait until something does.",
                err=True,
            )
            raise typer.Exit(0)
        typer.echo(f"Agent {agent_name} is live.")
        _print_deployed_version(response, declared_ids=deploy.declared_inbound_ids(plan.deploy_config["channels"]))
        raise typer.Exit(0)

    from mistralai.vibe_agents.sdk.app.runtime_logs import terminal_safe  # noqa: PLC0415

    service_id = response.service_id
    # The id is the control plane's: it must not drive the terminal.
    typer.echo(f"Created agent {response.agent_id} (deployment: {terminal_safe(service_id)}).")
    try:
        with Console().status("Waiting for the deployment...", spinner="dots") as spinner:
            elapsed_seconds = asyncio.run(
                deploy.wait_until_live(
                    plan,
                    response.agent_id,
                    requested_at=requested_at,
                    on_progress=lambda progress, elapsed: spinner.update(
                        f"{progress.label} · {deploy_wait.format_elapsed(elapsed)}"
                    ),
                )
            )
    except KeyboardInterrupt:
        typer.echo(
            f"\nStopped waiting. Agent {agent_name} is still deploying and is not ready yet; "
            "it keeps deploying in the background.",
            err=True,
        )
        raise typer.Exit(130) from None
    except deploy.WorkerStartError as exc:
        # The control plane names a managed deployment after its agent; the status read says so when it can.
        deployment_name = exc.deployment_name or agent_name
        raise _fail(str(exc), *_worker_output_lines(plan, deployment_name)) from exc
    except deploy.DeployError as exc:
        raise _fail(str(exc)) from exc

    typer.echo(f"Agent {agent_name} is live after {deploy_wait.format_elapsed(elapsed_seconds)}.")
    _print_deployed_version(response, declared_ids=deploy.declared_inbound_ids(plan.deploy_config["channels"]))
    raise typer.Exit(0)


@app.command(name="list")
def list_command() -> None:
    """List this workspace's agents, the ones you serve and the ones you deploy, and whether they are running."""
    import asyncio  # noqa: PLC0415

    from mistralai.vibe_agents.sdk.app import catalog  # noqa: PLC0415

    try:
        with _loading_spinner("Listing agents..."):
            agents = asyncio.run(catalog.list_workspace_agents_from_env())
    except catalog.CatalogError as exc:
        raise _fail(str(exc)) from exc

    if not agents:
        typer.echo("No agents in this workspace. Start one with `agents serve` or `agents deploy`.")
        raise typer.Exit(0)
    # Plain aligned columns: the name is what every other command takes, so it is never truncated.
    width = max(len("NAME"), *(len(agent.agent_name) for agent in agents))
    typer.echo(f"{'NAME':<{width}}  {'KIND':<8}  STATUS")
    for agent in agents:
        kind = "deployed" if agent.managed else "served"
        # The control plane cannot tell a stopped worker from one it failed to look up, so "not running" would
        # claim more than it knows.
        status = "running" if agent.is_active else "not observed"
        typer.echo(f"{agent.agent_name:<{width}}  {kind:<8}  {status}")
    raise typer.Exit(0)


# A field longer than this is cut: one structured record must stay one readable line.
_MAX_FIELD_LENGTH = 120


def _short_field(value: object) -> object:
    text = value if isinstance(value, str) else repr(value)
    return value if len(text) <= _MAX_FIELD_LENGTH else f"{text[: _MAX_FIELD_LENGTH - 1]}…"


class _LogPrinter:
    """Prints each parsed log line through structlog's console renderer, the format `agents serve` prints.

    Colored only when the line's stream is a terminal, so a pipe or a file gets plain text.
    """

    def __init__(self, *, timestamps: bool, as_json: bool) -> None:
        from structlog.dev import ConsoleRenderer  # noqa: PLC0415

        self._timestamps = timestamps
        self._as_json = as_json
        # pad_event_to=0: most lines are a bare message, which padding would only end with spaces.
        self._renderers = {
            colors: ConsoleRenderer(colors=colors, sort_keys=False, pad_event_to=0) for colors in (True, False)
        }

    def print(self, line: "LogLine") -> None:
        import json  # noqa: PLC0415

        if self._as_json:
            typer.echo(json.dumps(line.to_record(), ensure_ascii=False, default=str))
            return
        err = line.stream == "stderr"
        stream = sys.stderr if err else sys.stdout
        event: dict[str, object] = {"event": line.message}
        event.update((key, _short_field(value)) for key, value in line.fields.items())
        if self._timestamps and line.created_at is not None:
            event["timestamp"] = line.created_at.isoformat(timespec="seconds")
        if line.is_platform:
            event["logger"] = "platform"
        elif line.logger:
            event["logger"] = line.logger
        level = line.level.name.lower() if line.level is not None else ""
        if level:
            event["level"] = level
        # The detail is printed as the worker wrote it: handed to the renderer, it would be re-formatted
        # as a local exception and draw a warning.
        rendered = self._renderers[stream.isatty()](None, level, event)
        typer.echo(f"{rendered}\n{line.detail}" if line.detail else rendered, err=err)


@app.command(name="logs")
def logs_command(
    name: Annotated[str, typer.Argument(help="Name of the deployed agent.")],
    follow: Annotated[
        bool, typer.Option("--follow", "-f", help="Keep printing new lines as they are written.")
    ] = False,
    lines: Annotated[
        int,
        typer.Option("--lines", "-n", min=1, max=1000, help="How many of the latest lines to print first."),
    ] = 100,
    timestamps: Annotated[bool, typer.Option("--timestamps", "-t", help="Prefix each line with its time.")] = False,
    level: Annotated[
        str | None,
        typer.Option(
            "--level",
            "-l",
            metavar="LEVEL",
            help=(
                "Only lines at this level or above: debug, info, warning, error. "
                "Indented continuations of kept lines, such as traceback frames, are kept too."
            ),
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="One JSON object per line, with time, stream, level, logger, message and fields."),
    ] = False,
) -> None:
    """Print a deployed agent's logs.

    A served agent's logs are in the terminal that runs `agents serve`.
    """
    import asyncio  # noqa: PLC0415

    from mistralai.vibe_agents.sdk.app import logs  # noqa: PLC0415

    minimum = None
    if level is not None:
        minimum = logs.parse_level(level)
        if minimum is None:
            raise _fail(f"Unknown level {level!r}: use debug, info, warning or error.")

    try:
        with _loading_spinner(f"Finding {name}..."):
            source = asyncio.run(logs.resolve(name))
    except logs.LogsError as exc:
        raise _fail(str(exc)) from exc

    printer = _LogPrinter(timestamps=timestamps, as_json=as_json)

    # False: a continuation the read starts on, cut from its first line, has no kept line to follow.
    previous_shown = False

    def show(line: "LogLine") -> None:
        nonlocal previous_shown
        if minimum is None:
            printer.print(line)
            return
        # An indented line, such as a traceback frame, follows the line it belongs to; any other line
        # without a level is noise once the user asked for a level.
        shown = previous_shown if line.is_continuation else line.level is not None and line.level >= minimum
        previous_shown = shown
        if shown:
            printer.print(line)

    async def stream() -> None:
        if not follow:
            read = await logs.read(source, lines=lines)
            if not read:
                typer.echo(f"{name} has not logged anything yet.", err=True)
            for line in read:
                show(line)
            return
        async for line in logs.follow(source, lines=lines):
            show(line)

    try:
        asyncio.run(stream())
    except KeyboardInterrupt:
        raise typer.Exit(0) from None
    except logs.LogRetentionError as exc:
        # The equivalent request is refused the same way, so it is not offered.
        raise _fail(str(exc)) from exc
    except logs.LogsError as exc:
        raise _fail(str(exc), "Read them with:", f"  {logs.logs_command(source)}") from exc
    raise typer.Exit(0)


@app.command(name="chat")
def chat_command(
    name: Annotated[
        str | None,
        typer.Argument(
            help="A served agent or a deployed agent to talk to. Omit to run the project's agent in this process."
        ),
    ] = None,
    path: Annotated[
        Path | None, typer.Option("--path", help="Project root, without NAME (default: current directory).")
    ] = None,
    message: Annotated[
        str | None,
        typer.Option("--message", "-m", help="Send this one message, print the reply and exit."),
    ] = None,
) -> None:
    """Talk to an agent: the project's agent in this process, or a served agent or a deployed agent by name.

    Ctrl+C interrupts the agent's turn. At the prompt, Ctrl+C, Ctrl+D, `/exit` or `/quit` ends the chat.
    """
    import asyncio  # noqa: PLC0415

    if name is not None and path is not None:
        raise typer.BadParameter("only applies without NAME.", param_hint="'--path'")
    if message is not None and not message.strip():
        raise typer.BadParameter("the message is empty.", param_hint="'--message'")

    session: SessionClient | None = None
    error: str | None = None
    target = name or "the agent"
    with _loading_spinner("Loading agents SDK...") as set_stage:
        with _silenced_sdk_imports():
            from mistralai.vibe_agents.sdk.app import chat
            from mistralai.vibe_agents.sdk.app.errors import AgentProjectError
            from mistralai.vibe_agents.sdk.app.runtime_logs import terminal_safe

        chat.hide_noticed_connector_logs()
        set_stage(f"Connecting to {name}..." if name else "Loading agent...")
        runner = asyncio.Runner()
        try:
            session = runner.run(chat.open_session(agent_name=name, path=path or Path(".")))
        except AgentProjectError as exc:
            error = exc.message
        except chat.ChatError as exc:
            # Kept multi-line (the preflight list), but cleaned: the text can come from the control plane.
            error = terminal_safe(str(exc), keep_newlines=True)
    if session is None:
        runner.close()
        raise _fail(error or f"Cannot start a session with {target}.")

    console = Console(highlight=False)
    # Without a name, the agent and its tools run in this process, and write to this terminal.
    output = _TerminalChat(console, tools_write_here=name is None)

    def turn(text: str) -> bool | None:
        """Run one turn: True when it completed, False when it failed or was interrupted, None if the stream was lost.

        Every expected error ends as one line instead of a traceback, in both modes.
        """
        from mistralai.vibe.harness.app_server.session import SessionEventStreamLostError  # noqa: PLC0415

        output.turn_started()
        try:
            try:
                return runner.run(chat.run_turn(session, text, output))
            finally:
                # Before any line below: the waiting indicator must not be left over an error.
                output.turn_ended()
        # The approval prompt raises Abort, not KeyboardInterrupt, for a Ctrl+C.
        except (KeyboardInterrupt, typer.Abort):
            # The turn is interrupted on the agent's side; the session stays open for the next message.
            console.print("\nInterrupted.", style="dim", markup=False)
            return False
        except SessionEventStreamLostError as exc:
            # The turn may still be running on the agent's side, so another message now would collide with it.
            console.print(
                f"\nLost the connection to the session; its turn may still be running. {terminal_safe(str(exc))}",
                style="red",
                markup=False,
            )
            if name is not None:
                console.print(
                    f"Read it later with `Agent.load_from(agent_name={name!r}).session({session.session_id!r})`.",
                    style="dim",
                    markup=False,
                )
            return None
        except Exception as exc:  # noqa: BLE001 - a failed turn is one line, not a traceback
            # The error text can come from the network, so it is cleaned like everything else the chat prints.
            reason = str(exc)
            if name is not None:
                # A served agent whose `agents serve` stopped, or an agent shut down, leaves only a timeout.
                try:
                    runner.run(chat.require_reachable(name))
                except chat.AgentUnreachableError as unreachable:
                    reason = str(unreachable)
                except (chat.ChatError, KeyboardInterrupt):
                    pass
            console.print(f"The turn failed: {terminal_safe(reason)}", style="red", markup=False)
            return False

    try:
        # Inside the try, so a Ctrl+C while the notices are read still closes the session.
        try:
            runner.run(chat.report_startup_notices(session, output))
        except Exception:  # noqa: BLE001 - the notices only inform; the chat works without them
            from mistralai.vibe_agents._internal.replay_safe_logging import get_logger  # noqa: PLC0415

            get_logger(__name__).debug("agents chat could not read the session's startup notices", exc_info=True)
        if message is not None:
            completed = turn(message)
            if completed is not True:
                # The failure is already printed; a script needs the exit code to tell it from a reply.
                raise typer.Exit(1)
            return
        where = f"{name}" if name else f"{target} in this process"
        console.print(
            f"Talking to {where} (session {session.session_id}). Ctrl+D or /exit to quit.", style="dim", markup=False
        )
        while True:
            try:
                text = read_message(console)
            except (EOFError, KeyboardInterrupt):
                console.print()
                return
            if text.strip() in ("/exit", "/quit"):
                return
            if not text.strip():
                continue
            if turn(text) is None:
                raise typer.Exit(1)
    finally:
        try:
            runner.run(session.close())
        finally:
            runner.close()
