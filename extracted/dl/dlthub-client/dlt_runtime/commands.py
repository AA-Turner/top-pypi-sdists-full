# Python internals
import argparse
from collections.abc import Callable
from typing import Any

# Current package
from dlthub_dlt_shim import (
    HAS_ENVIRONMENTS,
    SupportsCliCommand,
    TCliCommandCompose,
    TProfileOptions,
)

PROFILE_SCOPE_HELP = "Target the scope of this profile"
WORKSPACE_SCOPE_HELP = "Target the workspace-wide scope"

ENVIRONMENT_OPTIONS: TProfileOptions = {"takes": "environment"}
"""A command that works with the remote workspace of an environment. dlt activates that
environment."""
NO_PROFILE_OPTIONS: TProfileOptions = {"takes": "none"}
"""A command that uses no profile."""
SCOPE_OPTIONS: TProfileOptions = {
    "takes": "both",
    "option_help": {
        "--profile": PROFILE_SCOPE_HELP,
        "--workspace": WORKSPACE_SCOPE_HELP,
    },
}
"""`--profile` names the variable scope of a profile, `--workspace` the workspace-wide scope."""
VARIABLE_OPTIONS: TProfileOptions = {
    **SCOPE_OPTIONS,
    "subcommands": {
        "set": {**SCOPE_OPTIONS, "required": True},
        "delete": {**SCOPE_OPTIONS, "required": True},
    },
}
"""A read takes either scope; a write needs one explicitly."""


def _apply_timestamps(args: argparse.Namespace) -> None:
    # Current package
    from dlt_runtime._runtime_command_views import set_show_exact_timestamps

    set_show_exact_timestamps(bool(getattr(args, "timestamps", False)))


def _dispatch(action: Callable[[], Any]) -> None:
    """Run `action`. For a command with `--environment`, dlt activates that environment
    before this call."""
    # Current package
    from dlt_runtime.exceptions import RuntimeNotAuthenticated
    from dlthub_dlt_shim.workspace import CliCommandInnerException, fmt
    from dlthub_sdk.errors import NotAuthenticated as SdkNotAuthenticated

    try:
        action()
    except (RuntimeNotAuthenticated, SdkNotAuthenticated) as e:
        # a 401 mid-command logged the credential out: the next command logs in again
        # through `@requires_auth(auto_login=True)`
        raise CliCommandInnerException(
            cmd="dlthub",
            msg=str(e) or "Authentication is required. Run `dlthub login`.",
            inner_exc=e,
        ) from e
    except CliCommandInnerException:
        raise
    except Exception as e:
        # an error without a message, for example a bare `StopIteration`, otherwise
        # ends the command silently
        raise CliCommandInnerException(
            cmd="dlthub", msg=str(e) or repr(e), inner_exc=e
        ) from e
    finally:
        fmt.echo("")


def _add_timestamps_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--timestamps",
        action="store_true",
        help=(
            "Show exact ISO timestamps and precise durations (for example 1.291 s)"
            " instead of humanized relative times."
        ),
    )


def _add_run_flags(
    parser: argparse.ArgumentParser,
    *,
    follow_help: str,
    add_refresh: bool,
) -> None:
    """Add the flags of every command that ends in `_do_run`: run, serve and pipeline
    run."""
    _add_timestamps_flag(parser)
    parser.add_argument(
        "-f",
        "--follow",
        action="store_true",
        help=follow_help,
    )
    if add_refresh:
        parser.add_argument(
            "--refresh",
            action="store_true",
            help=(
                "Re-run from scratch (full reload). Cascades to freshness-graph"
                " downstream jobs."
            ),
        )
    parser.add_argument(
        "--job-ref",
        type=str,
        default=None,
        metavar="REF",
        help=(
            "Pick this job from the matched candidate set when the selector"
            " matches multiple jobs. If REF is not in the matched set, the command"
            " fails."
        ),
    )


def _add_run_serve_args(
    parser: argparse.ArgumentParser,
    *,
    selector_help: str,
    follow_help: str,
    add_refresh: bool,
) -> None:
    """Add the arguments of `dlthub run` and `dlthub serve`: the positional argument,
    `--deployment` and the run flags."""
    parser.add_argument(
        "selector_or_job_ref",
        nargs="?",
        default=None,
        help=selector_help,
    )
    parser.add_argument(
        "--deployment",
        type=str,
        default=None,
        help=(
            "Python file to generate the deployment manifest from, instead of the"
            " default deployment module"
        ),
    )
    _add_run_flags(parser, follow_help=follow_help, add_refresh=add_refresh)


class LoginCommand(SupportsCliCommand):
    command = "login"
    help_string = "Log in to dltHub (identity only)"
    description = (
        "Log in to dltHub. The login authenticates the current user and does not"
        " connect a workspace. To connect the local workspace to a remote workspace,"
        " run `dlthub workspace connect`. By default, the login opens your browser."
        " On a remote session, use `--device` for the device-code flow."
    )
    docs_url: str | None = None
    # the login belongs to the user, not to a profile
    profile_options: TProfileOptions = NO_PROFILE_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        parser.add_argument(
            "--resume",
            type=str,
            default=None,
            metavar="DEVICE_CODE",
            help=(
                "Resume a device flow login that `dlthub login` started. `dlthub login`"
                " prints the DEVICE_CODE when no terminal is attached."
            ),
        )
        parser.add_argument(
            "--device",
            action="store_true",
            default=False,
            help=(
                "Force the device authorization flow instead of the default"
                " browser loopback login."
            ),
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _dispatch(
            lambda: cmd.login(
                minimal_logging=False, resume=args.resume, force_device=args.device
            )
        )


class LogoutCommand(SupportsCliCommand):
    command = "logout"
    help_string = "Log out from dltHub"
    description = "Log out from dltHub"
    docs_url: str | None = None
    profile_options: TProfileOptions = NO_PROFILE_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _dispatch(cmd.logout)


class RunCommand(SupportsCliCommand):
    command = "run"
    help_string = (
        "Deploy code and configuration, then run a batch job (alias for"
        " `dlthub job run`)"
    )
    description = (
        "Deploy the current workspace and run a batch job remotely. Use -f/--follow"
        " to stream the logs until the job run ends. You can also pass a plain `.py`"
        " file. If the file exposes no jobs, dlt deploys it and runs it remotely as a"
        " job. Alias for `dlthub job run`."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        _add_run_serve_args(
            parser,
            selector_help=(
                "Selector or job ref that picks a job from the deployment manifest, or"
                " the path of a `.py` file to deploy and run as a job"
            ),
            follow_help=(
                "Follow the status changes and stream the logs until the run ends"
            ),
            add_refresh=True,
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _apply_timestamps(args)
        _dispatch(
            lambda: cmd.run(
                selector_or_job_ref=args.selector_or_job_ref,
                deployment=getattr(args, "deployment", None),
                follow=bool(args.follow),
                refresh=bool(getattr(args, "refresh", False)),
                job_ref=getattr(args, "job_ref", None),
            )
        )


class ServeCommand(SupportsCliCommand):
    command = "serve"
    help_string = (
        "Deploy and serve an interactive data app (alias for `dlthub job serve`)"
    )
    description = (
        "Deploy the current workspace and serve an interactive job as a read-only data"
        " app. When the CLI is interactive, dlt opens the data app URL in a browser."
        " `--non-interactive` (also implied when stdin is not a tty) prints the URL and"
        " does not open a browser. You can also pass a plain `.py` file, for example a"
        " marimo notebook, a Streamlit app or a FastMCP server. dlt deploys it and"
        " serves it remotely as a job. Alias for `dlthub job serve`."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        _add_run_serve_args(
            parser,
            selector_help=(
                "Selector or job ref that picks an interactive job from the deployment"
                " manifest, or the path of a `.py` file to deploy and serve as a job"
            ),
            follow_help="Stream the logs until the data app stops",
            add_refresh=False,
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _apply_timestamps(args)
        _dispatch(
            lambda: cmd.serve(
                selector_or_job_ref=args.selector_or_job_ref,
                deployment=getattr(args, "deployment", None),
                follow=bool(getattr(args, "follow", False)),
                job_ref=getattr(args, "job_ref", None),
            )
        )


class JobRunCommand(RunCommand):
    """`dlthub job run`, the canonical form of the `dlthub run` alias."""

    parent: str | None = "job"
    help_string = "Deploy code and configuration, then run a batch job"
    description = (
        "Deploy the current workspace and run a batch job remotely. Use -f/--follow"
        " to stream the logs until the job run ends. You can also pass a plain `.py`"
        " file. If the file exposes no jobs, dlt deploys it and runs it remotely as a"
        " job."
    )


class JobServeCommand(ServeCommand):
    """`dlthub job serve`, the canonical form of the `dlthub serve` alias."""

    parent: str | None = "job"
    help_string = "Deploy and serve an interactive data app"
    description = (
        "Deploy the current workspace and serve an interactive job as a read-only data"
        " app. When the CLI is interactive, dlt opens the data app URL in a browser."
        " `--non-interactive` (also implied when stdin is not a tty) prints the URL and"
        " does not open a browser. You can also pass a plain `.py` file, for example a"
        " marimo notebook, a Streamlit app or a FastMCP server. dlt deploys it and"
        " serves it remotely as a job."
    )


class DeployCommand(SupportsCliCommand):
    command = "deploy"
    help_string = "Upload code and configuration, then deploy jobs"
    description = (
        "Upload the workspace files and the configuration. Then generate the deployment"
        " manifest from the deployment module, and reconcile the jobs with the runtime."
        " Use --dry-run to preview the changes."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        _add_timestamps_flag(parser)
        self._add_args(parser)

    @staticmethod
    def _add_args(parser: argparse.ArgumentParser) -> None:
        # no --timestamps: `WorkspaceCommand` declares it when it mounts this command
        parser.add_argument(
            "--deployment",
            type=str,
            default=None,
            help=(
                "Python file to generate the deployment manifest from, instead of the"
                " default deployment module"
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview changes without applying them",
        )
        parser.add_argument(
            "--show-manifest",
            action="store_true",
            help="Dump the expanded deployment manifest as YAML and exit",
        )
        parser.add_argument(
            "--show-requirements",
            action="store_true",
            help=(
                "Dump the requirements, which the deployment uploads with the code, as"
                " JSON and exit. This option needs no login."
            ),
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _apply_timestamps(args)
        if getattr(args, "show_requirements", False):
            _dispatch(cmd.show_requirements)
            return
        _dispatch(
            lambda: cmd.deploy_manifest(
                deployment=getattr(args, "deployment", None),
                dry_run=bool(getattr(args, "dry_run", False)),
                show_manifest=bool(getattr(args, "show_manifest", False)),
            )
        )


class ShowCommand(SupportsCliCommand):
    command = "show"
    help_string = "Open the current workspace in the dltHub web app (alias for `dlthub workspace show`)"
    description = (
        "Open the workspace overview for the current remote workspace in the browser."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _dispatch(cmd.open_workspace)


class DashboardCommand(SupportsCliCommand):
    command = "dashboard"
    help_string = "Open the workspace dashboard in the dltHub web app (deploys a default one if missing)"
    description = (
        "Open the workspace dashboard of the current remote workspace, and deploy a"
        " default dashboard if none exists."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _dispatch(cmd.open_dashboard)


class WorkspaceCommand(SupportsCliCommand):
    command = "workspace"
    compose: TCliCommandCompose = "additive"
    help_string = "Workspace operations: connect, list, info, show, deploy, deployment, configuration"
    description = (
        "Connect the local workspace to a remote dltHub workspace, and manage its"
        " deployments and configurations."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        _add_timestamps_flag(parser)
        sub = parser.add_subparsers(
            title="Available subcommands", dest="op1", required=False
        )

        sub.add_parser(
            "list",
            help="List all workspaces you have access to",
            description="List all workspaces you have access to",
        )

        connect_p = sub.add_parser(
            "connect",
            help="Connect the local workspace to a remote workspace by name or ID",
            description=(
                "Connect the local workspace to a remote workspace. Then you can"
                " deploy, schedule and run the local jobs and pipelines in the remote"
                " workspace."
            ),
        )
        connect_p.add_argument(
            "workspace",
            type=str,
            nargs="?",
            default=None,
            help=(
                "Name or ID of the remote workspace. An ID connects any workspace that"
                " you are a member of. A name connects the one workspace with this name"
                " that you own. Otherwise, dlt creates the workspace or shows a picker."
            ),
        )
        connect_p.add_argument(
            "--create",
            dest="create",
            action="store_true",
            default=False,
            help=(
                "Create a workspace with this name and connect it. If the organization"
                " already has a workspace with this name, the command fails."
            ),
        )
        connect_p.add_argument(
            "--org-id",
            dest="org_id",
            type=str,
            default=None,
            help=(
                "ID of the organization for the connection. If you belong to several"
                " organizations and no organization is connected, `--create` and the"
                " non-interactive mode need this option."
            ),
        )

        sub.add_parser(
            "info",
            help=(
                "Show an overview of the current dltHub workspace: the job count, the"
                " latest job run, the latest deployment and the latest configuration"
            ),
            description=(
                "Show the workspace ID and a summary of the deployments, configurations"
                " and jobs."
            ),
        )

        # `show`, `dashboard` and `deploy` reuse the top-level commands, so they behave
        # the same. `execute` dispatches to them.
        self._show_cmd = ShowCommand()
        sub.add_parser(
            "show",
            help=ShowCommand.help_string,
            description=ShowCommand.description,
        )

        self._dashboard_cmd = DashboardCommand()
        sub.add_parser(
            "dashboard",
            help=DashboardCommand.help_string,
            description=DashboardCommand.description,
        )

        deploy_p = sub.add_parser(
            "deploy",
            help=DeployCommand.help_string,
            description=DeployCommand.description,
        )
        # without --timestamps, which the workspace parser declares
        DeployCommand._add_args(deploy_p)
        self._deploy_cmd = DeployCommand()

        deployment_p = sub.add_parser(
            "deployment",
            help="Manage deployments in the workspace",
            description="Manage deployments in the workspace",
        )
        self._deployment_parser = deployment_p
        deployment_p.add_argument(
            "deployment_version_no",
            nargs="?",
            type=int,
            help="Version number of the deployment, for the `info` subcommand only",
        )
        dep_sub = deployment_p.add_subparsers(
            title="Available subcommands", dest="op2", required=False
        )
        dep_sub.add_parser(
            "list",
            help="List all deployments in the workspace",
            description="List all deployments in the workspace",
        )
        dep_sub.add_parser(
            "info",
            help="Show detailed information about a deployment",
            description="Show detailed information about a deployment",
        )
        dep_sync = dep_sub.add_parser(
            "sync",
            help="Create a new deployment if the local workspace files changed",
            description="Create a new deployment if the local workspace files changed",
        )
        dep_sync.add_argument(
            "--dry-run",
            action="store_true",
            help="Compare the local files to the latest deployment without an upload",
        )
        dep_sync.add_argument(
            "-v",
            "--verbose",
            action="store_true",
            help="Print per-file added/updated/deleted tree alongside the summary",
        )

        configuration_p = sub.add_parser(
            "configuration",
            help="Manage configurations in the workspace",
            description="Manage configurations in the workspace",
        )
        self._configuration_parser = configuration_p
        configuration_p.add_argument(
            "configuration_version_no",
            nargs="?",
            type=int,
            help="Version number of the configuration, for the `info` subcommand only",
        )
        cfg_sub = configuration_p.add_subparsers(
            title="Available subcommands", dest="op2", required=False
        )
        cfg_sub.add_parser(
            "list",
            help="List all configuration versions",
            description="List all configuration versions",
        )
        cfg_sub.add_parser(
            "info",
            help="Show detailed information about a configuration",
            description="Show detailed information about a configuration",
        )
        cfg_sync = cfg_sub.add_parser(
            "sync",
            help="Create a new configuration if the local settings files changed",
            description=(
                "Create a new configuration if the local settings files changed"
            ),
        )
        cfg_sync.add_argument(
            "--dry-run",
            action="store_true",
            help=(
                "Compare the local settings files to the latest configuration without"
                " an upload"
            ),
        )
        cfg_sync.add_argument(
            "-v",
            "--verbose",
            action="store_true",
            help="Print per-file added/updated/deleted tree alongside the summary",
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd
        from dlthub_dlt_shim.workspace import fmt

        _apply_timestamps(args)
        op1 = getattr(args, "op1", None)
        op2 = getattr(args, "op2", None)

        def action() -> None:
            if op1 is None:
                self.parser.print_help()
                return
            if op1 == "list":
                cmd.workspace_list()
            elif op1 == "connect":
                cmd.workspace_connect(
                    args.workspace, org_id=args.org_id, create=args.create
                )
            elif op1 == "info":
                cmd.runtime_info(int(getattr(args, "verbosity", 0) or 0))
            elif op1 == "show":
                self._show_cmd.execute(args)
            elif op1 == "dashboard":
                self._dashboard_cmd.execute(args)
            elif op1 == "deploy":
                self._deploy_cmd.execute(args)
            elif op1 == "deployment":
                if op2 is None:
                    self._deployment_parser.print_help()
                    return
                if op2 == "list":
                    cmd.get_deployments()
                elif op2 == "info":
                    cmd.get_deployment_info(
                        deployment_version_no=(
                            int(args.deployment_version_no)
                            if args.deployment_version_no
                            else None
                        ),
                    )
                elif op2 == "sync":
                    cmd.sync_deployment(
                        level="full",
                        dry_run=bool(getattr(args, "dry_run", False)),
                        verbose=bool(getattr(args, "verbose", False)),
                    )
                else:
                    fmt.echo(f"Unknown deployment subcommand: {op2}")
                    self._deployment_parser.print_usage()
            elif op1 == "configuration":
                if op2 is None:
                    self._configuration_parser.print_help()
                    return
                if op2 == "list":
                    cmd.get_configurations()
                elif op2 == "info":
                    cmd.get_configuration_info(
                        configuration_version_no=(
                            int(args.configuration_version_no)
                            if args.configuration_version_no
                            else None
                        ),
                    )
                elif op2 == "sync":
                    cmd.sync_configuration(
                        level="full",
                        dry_run=bool(getattr(args, "dry_run", False)),
                        verbose=bool(getattr(args, "verbose", False)),
                    )
                else:
                    fmt.echo(f"Unknown configuration subcommand: {op2}")
                    self._configuration_parser.print_usage()
            else:
                fmt.echo(f"Unknown workspace subcommand: {op1}")
                self.parser.print_usage()

        _dispatch(action)


class VariableCommand(SupportsCliCommand):
    command = "variable"
    compose: TCliCommandCompose = "additive"
    help_string = "Workspace variable operations: list, set, delete"
    description = (
        "Manage workspace variables: plain or secret values that every job run gets as"
        " environment variables. Scope a variable to the whole workspace or to one"
        " profile."
    )
    docs_url: str | None = None
    # --profile names a profile scope and its environment, --environment the remote
    # workspace and --workspace the workspace scope. A write needs one explicit scope.
    profile_options: TProfileOptions = VARIABLE_OPTIONS

    @staticmethod
    def _add_scope_args(
        parser: argparse.ArgumentParser, *, required: bool = False
    ) -> None:
        # dlt 1.33 and later gives the scope options, see `profile_options`
        if HAS_ENVIRONMENTS:
            return
        scope = parser.add_mutually_exclusive_group(required=required)
        scope.add_argument(
            "--profile",
            type=str,
            default=None,
            help=PROFILE_SCOPE_HELP,
        )
        scope.add_argument(
            "--workspace",
            dest="workspace_only",
            action="store_true",
            help=WORKSPACE_SCOPE_HELP,
        )

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        _add_timestamps_flag(parser)
        sub = parser.add_subparsers(
            title="Available subcommands", dest="op1", required=False
        )

        list_p = sub.add_parser(
            "list",
            help="List variables in every scope, or in one scope",
            description=(
                "List workspace variables. Without `--profile` or `--workspace`, the"
                " command lists every scope and shows the profile of each row. Secret"
                " values are masked."
            ),
        )
        self._add_scope_args(list_p)

        set_p = sub.add_parser(
            "set",
            help="Create or update one variable",
            description=(
                "Create or update a variable. Unless you pass --value, the command"
                " reads the value from stdin. This keeps secrets out of argv and the"
                " shell history."
            ),
        )
        set_p.add_argument("name", type=str, help="Variable name")
        set_p.add_argument(
            "--value",
            type=str,
            default=None,
            help="Value to store. Omit to read it from stdin",
        )
        # Never defaulted: an omitted flag is invisible, so either mistake would be silent.
        kind = set_p.add_mutually_exclusive_group(required=True)
        kind.add_argument(
            "--plain",
            dest="secret",
            action="store_false",
            help="Store a readable value",
        )
        kind.add_argument(
            "--secret",
            dest="secret",
            action="store_true",
            help="Store a write-only value, never shown again",
        )
        self._add_scope_args(set_p, required=True)

        delete_p = sub.add_parser(
            "delete",
            help="Remove one variable",
            description="Remove a variable from the workspace or a profile scope.",
        )
        delete_p.add_argument("name", type=str, help="Variable name")
        delete_p.add_argument(
            "--allow-missing",
            action="store_true",
            help="Treat an absent variable as success instead of an error",
        )
        self._add_scope_args(delete_p, required=True)

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd
        from dlthub_dlt_shim.workspace import fmt

        _apply_timestamps(args)
        # --environment picks the remote workspace, whose scopes `list` shows.
        # --workspace stores "" in `environment` and selects the workspace scope.
        profile = getattr(args, "profile", None)
        if HAS_ENVIRONMENTS:
            workspace_only = (
                profile is None and getattr(args, "environment", None) == ""
            )
        else:
            workspace_only = bool(getattr(args, "workspace_only", False))

        def action() -> None:
            op1 = getattr(args, "op1", None)
            if op1 is None:
                self.parser.print_help()
                return
            if op1 == "list":
                cmd.variable_list(profile, workspace_only)
            elif op1 == "set":
                cmd.variable_set(
                    args.name, bool(args.secret), getattr(args, "value", None), profile
                )
            elif op1 == "delete":
                cmd.variable_delete(
                    args.name, profile, bool(getattr(args, "allow_missing", False))
                )
            else:
                fmt.echo(f"Unknown variable subcommand: {op1}")
                self.parser.print_usage()

        _dispatch(action)


class JobCommand(SupportsCliCommand):
    command = "job"
    compose: TCliCommandCompose = "additive"
    help_string = (
        "Job operations: list, info, run, serve, trigger, publish, unpublish,"
        " pause, resume, logs, cancel, runs"
    )
    description = (
        "List and operate on jobs registered in the connected workspace, plus"
        " their runs."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        _add_timestamps_flag(parser)
        sub = parser.add_subparsers(
            title="Available subcommands", dest="op1", required=False
        )

        list_p = sub.add_parser(
            "list",
            help=("List jobs (filter with selectors: batch, schedule:*, tag:ops, ...)"),
            description=(
                "List jobs registered in the workspace. Pass selectors to filter:"
                " batch, interactive, schedule:*, tag:<name>, manual:* and more."
            ),
        )
        list_p.add_argument(
            "selector_or_job_name",
            nargs="*",
            help="Selector(s) or job name(s) used to filter the listing",
        )
        list_p.add_argument(
            "--archived",
            action="store_true",
            help="Include archived jobs in the listing (hidden by default)",
        )

        info_p = sub.add_parser(
            "info",
            help="Show job info",
            description="Show detailed information about the job",
        )
        info_p.add_argument(
            "selector_or_job_name",
            nargs="?",
            help="Job name, job file path or selector of the job",
        )

        show_p = sub.add_parser(
            "show",
            help="Open the job page in the dltHub web app",
            description=(
                "Print the URL of the job page in the dltHub web app and"
                " open it in a browser when interactive."
            ),
        )
        show_p.add_argument(
            "selector_or_job_name",
            nargs="?",
            help="Job name, job file path or selector of the job",
        )

        trigger_p = sub.add_parser(
            "trigger",
            help=(
                "Start job runs for the jobs that match the selectors, without an"
                " upload or a deployment"
            ),
            description=(
                "Start job runs for the jobs that match the given selectors. Only"
                " deployed jobs match. The command does not upload code or deploy jobs."
                " Examples: 'tag:backfill', 'manual:jobs.etl.*', 'schedule:*'"
            ),
        )
        trigger_p.add_argument(
            "selectors",
            nargs="+",
            help=(
                "Trigger selectors (fnmatch patterns), for example 'tag:backfill',"
                " 'manual:jobs.etl.*'"
            ),
        )
        trigger_p.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview matched jobs without creating runs",
        )
        trigger_p.add_argument(
            "--refresh",
            action="store_true",
            help=(
                "Refresh every job that starts. A job that a freshness check skips gets"
                " no refresh."
            ),
        )

        publish_p = sub.add_parser(
            "publish",
            help="Create or delete the public link of an interactive data app",
            description=(
                "Create the public link of a data app, or delete it with --cancel."
            ),
        )
        publish_p.add_argument("job_path", help="Job file path of the data app")
        publish_p.add_argument(
            "--cancel",
            action="store_true",
            help="Delete the public link of the data app",
        )

        unpublish_p = sub.add_parser(
            "unpublish",
            help="Delete the public link of an interactive data app",
            description="Delete the public link of an interactive data app.",
        )
        unpublish_p.add_argument("job_path", help="Job file path of the data app")

        pause_p = sub.add_parser(
            "pause",
            help="Pause the schedule of one or more jobs",
            description=(
                "Pause the schedule of every job matching the given names, refs or"
                " selectors (batch, schedule:*, tag:ops, ...). Only jobs with a schedule can be paused."
            ),
        )
        pause_p.add_argument(
            "selector_or_job_name",
            nargs="+",
            help="Job names, job file paths, job refs, or selectors.",
        )

        resume_p = sub.add_parser(
            "resume",
            help="Resume the schedule of one or more jobs",
            description=(
                "Resume the schedule of every job matching the given names, refs or"
                " selectors (batch, schedule:*, tag:ops, ...). The first run covers"
                " the whole period the job was paused for."
            ),
        )
        resume_p.add_argument(
            "selector_or_job_name",
            nargs="+",
            help="Job names, job file paths, job refs, or selectors.",
        )

        logs_p = sub.add_parser(
            "logs",
            help="Show the logs of the latest or selected job run",
            description=(
                "Show the logs of the latest run of a job, or of a specific run number."
                " Use -f/--follow to stream the logs in real time."
            ),
        )
        logs_p.add_argument(
            "selector_or_job_name",
            help=(
                "Run ID, or a job name, job file path or selector (for example batch,"
                " schedule:*)."
            ),
        )
        logs_p.add_argument(
            "run_number",
            nargs="?",
            type=int,
            help="Run number (optional, not allowed with a run ID)",
        )
        logs_p.add_argument(
            "-f",
            "--follow",
            action="store_true",
            help="Follow the logs in real time until the run ends",
        )

        cancel_p = sub.add_parser(
            "cancel",
            help="Cancel active runs for matching jobs",
            description=(
                "Cancel active (non-terminal) runs for jobs matching selectors or"
                " names. Multiple values cancel active runs for all matching"
                " jobs. Use --dry-run to preview."
            ),
        )
        cancel_p.add_argument(
            "selector_or_job_name",
            nargs="+",
            help="Job name, job file path or selector (for example batch, schedule:*).",
        )
        cancel_p.add_argument(
            "--dry-run",
            action="store_true",
            help="Show the job runs to cancel, but do not cancel them",
        )

        runs_p = sub.add_parser(
            "runs",
            help="Manage job runs: list, info, logs, cancel",
            description=(
                "Operate on runs of a job: list runs, show info, stream logs, cancel."
            ),
        )
        self._runs_parser = runs_p
        self._configure_runs(runs_p)

    @staticmethod
    def _configure_runs(runs_parser: argparse.ArgumentParser) -> None:
        runs_sub = runs_parser.add_subparsers(
            title="Available subcommands", dest="op2", required=False
        )

        runs_list_p = runs_sub.add_parser(
            "list",
            help="List job runs (filter with a selector: batch, schedule:*, ...)",
            description=(
                "List job runs registered in the workspace. Pass a selector to"
                " filter by matching jobs."
            ),
        )
        runs_list_p.add_argument(
            "selector_or_job_name",
            nargs="?",
            help="Selector or job name to filter runs by",
        )
        runs_list_p.add_argument(
            "--running",
            action="store_true",
            help="Show only runs that are not in a terminal state",
        )

        runs_info_p = runs_sub.add_parser(
            "info",
            help="Show job run info",
            description="Show detailed information about the job run",
        )
        runs_info_p.add_argument(
            "selector_or_job_name",
            help="Run ID, or a job name, job file path or selector",
        )
        runs_info_p.add_argument(
            "run_number",
            nargs="?",
            type=int,
            help="Run number (default: latest, not allowed with a run ID)",
        )

        runs_result_p = runs_sub.add_parser(
            "result",
            help="Show the job result a run declared (from telemetry)",
            description=(
                "Show the structured job result that the run delivered: its type,"
                " job, engine version, objects and payload."
            ),
        )
        runs_result_p.add_argument(
            "selector_or_job_name",
            help="Run ID, or a job name, job file path or selector",
        )
        runs_result_p.add_argument(
            "run_number",
            nargs="?",
            type=int,
            help="Run number (default: latest, not allowed with a run ID)",
        )
        runs_result_p.add_argument(
            "--json",
            action="store_true",
            help="Print the job result as JSON",
        )
        runs_result_p.add_argument(
            "--only-payload",
            action="store_true",
            help="Print only the result payload, as JSON",
        )

        runs_logs_p = runs_sub.add_parser(
            "logs",
            help="Show the logs of the latest or selected job run",
            description=(
                "Show the logs of the latest or selected job run. Use -f/--follow"
                " to stream the logs in real time until the run ends."
            ),
        )
        runs_logs_p.add_argument(
            "selector_or_job_name",
            help="Run ID, or a job name, job file path or selector",
        )
        runs_logs_p.add_argument(
            "run_number",
            nargs="?",
            type=int,
            help="Run number (default: latest, not allowed with a run ID)",
        )
        runs_logs_p.add_argument(
            "-f",
            "--follow",
            action="store_true",
            help="Follow the logs in real time until the run ends",
        )

        runs_show_p = runs_sub.add_parser(
            "show",
            help="Open the job run page in the dltHub web app",
            description=(
                "Print the URL of the job run page in the dltHub web app"
                " and open it in a browser when interactive."
            ),
        )
        runs_show_p.add_argument(
            "selector_or_job_name",
            help="Run ID, or a job name, job file path or selector",
        )
        runs_show_p.add_argument(
            "run_number",
            nargs="?",
            type=int,
            help="Run number (default: latest, not allowed with a run ID)",
        )

        runs_cancel_p = runs_sub.add_parser(
            "cancel",
            help="Cancel the latest or selected job run",
            description="Cancel the latest or selected job run",
        )
        runs_cancel_p.add_argument(
            "selector_or_job_name",
            help="Run ID, or a job name, job file path or selector",
        )
        runs_cancel_p.add_argument(
            "run_number",
            nargs="?",
            type=int,
            help="Run number (default: latest, not allowed with a run ID)",
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd
        from dlthub_dlt_shim.workspace import fmt

        _apply_timestamps(args)
        op1 = getattr(args, "op1", None)
        op2 = getattr(args, "op2", None)

        def action() -> None:
            if op1 is None:
                self.parser.print_help()
                return
            if op1 == "list":
                names = getattr(args, "selector_or_job_name", None) or []
                cmd.jobs_list(
                    selectors=names or None,
                    archived=bool(getattr(args, "archived", False)),
                )
            elif op1 == "info":
                cmd.job_info(getattr(args, "selector_or_job_name", None))
            elif op1 == "show":
                cmd.show_job(getattr(args, "selector_or_job_name", None))
            elif op1 == "trigger":
                cmd.trigger(
                    selectors=args.selectors,
                    dry_run=bool(getattr(args, "dry_run", False)),
                    refresh=bool(getattr(args, "refresh", False)),
                )
            elif op1 == "publish":
                if bool(getattr(args, "cancel", False)):
                    fmt.warning(
                        "`dlthub job publish --cancel` is deprecated. Use"
                        " `dlthub job unpublish <job_path>` instead."
                    )
                cmd.publish(
                    args.job_path,
                    cancel=bool(getattr(args, "cancel", False)),
                )
            elif op1 == "unpublish":
                cmd.unpublish(args.job_path)
            elif op1 == "pause":
                cmd.pause_job(args.selector_or_job_name)
            elif op1 == "resume":
                cmd.resume_job(args.selector_or_job_name)
            elif op1 == "logs":
                cmd.logs(
                    args.selector_or_job_name,
                    args.run_number,
                    follow=bool(args.follow),
                )
            elif op1 == "cancel":
                cmd.cancel(
                    args.selector_or_job_name,
                    dry_run=bool(getattr(args, "dry_run", False)),
                )
            elif op1 == "runs":
                if op2 is None:
                    self._runs_parser.print_help()
                    return
                if op2 == "list":
                    cmd.get_runs(
                        getattr(args, "selector_or_job_name", None),
                        running=bool(getattr(args, "running", False)),
                    )
                elif op2 == "info":
                    cmd.get_job_run_info(args.selector_or_job_name, args.run_number)
                elif op2 == "result":
                    cmd.get_job_run_result(
                        args.selector_or_job_name,
                        args.run_number,
                        as_json=bool(args.json),
                        only_payload=bool(args.only_payload),
                    )
                elif op2 == "logs":
                    cmd.job_run_logs(
                        args.selector_or_job_name,
                        args.run_number,
                        follow=bool(args.follow),
                    )
                elif op2 == "cancel":
                    cmd.cancel_job_run(args.selector_or_job_name, args.run_number)
                elif op2 == "show":
                    cmd.show_job_run(args.selector_or_job_name, args.run_number)
                else:
                    fmt.echo(f"Unknown runs subcommand: {op2}")
                    self.parser.print_usage()
            else:
                fmt.echo(f"Unknown job subcommand: {op1}")
                self.parser.print_usage()

        _dispatch(action)


# `dlthub pipeline run` and `show` are subcommands of the `pipeline` command of dlt
class PipelineRunCommand(SupportsCliCommand):
    command = "run"
    parent: str | None = "pipeline"
    compose: TCliCommandCompose = "replace"
    help_string = "Run a job by pipeline name"
    description = (
        "Run a job decorated with @run.pipeline, using pipeline_name: selector"
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        parser.add_argument(
            "pipeline_name",
            help="Name of the pipeline to run",
        )
        _add_run_flags(
            parser,
            follow_help=(
                "Follow the status changes and stream the logs until the run ends"
            ),
            add_refresh=True,
        )

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _apply_timestamps(args)
        _dispatch(
            lambda: cmd.run_pipeline(
                pipeline_name=args.pipeline_name,
                job_ref=getattr(args, "job_ref", None),
                follow=bool(getattr(args, "follow", False)),
                refresh=bool(getattr(args, "refresh", False)),
            )
        )


class PipelineShowCommand(SupportsCliCommand):
    command = "show"
    parent: str | None = "pipeline"
    compose: TCliCommandCompose = "replace"
    help_string = "Open the pipeline observability view in the dltHub web app"
    description = (
        "Show the URL of the pipeline observability view in the dltHub"
        " web app and open it in a browser when interactive. Replaces the"
        " local marimo `pipeline show` of dlt."
    )
    docs_url: str | None = None
    profile_options: TProfileOptions = ENVIRONMENT_OPTIONS

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        self.parser = parser
        parser.add_argument("pipeline_name", help="Name of the pipeline to show")

    def execute(self, args: argparse.Namespace) -> None:
        # Current package
        import dlt_runtime._runtime_command as cmd

        _dispatch(lambda: cmd.show_pipeline(pipeline_name=args.pipeline_name))
