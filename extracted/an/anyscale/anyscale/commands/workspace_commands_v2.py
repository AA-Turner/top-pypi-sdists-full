from dataclasses import dataclass
from enum import Enum
from io import StringIO
import json
import pathlib
import shlex
import shutil
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple

import click
from rich.console import Console
from rich.table import Table
import yaml

from anyscale._private.models.image_uri import ImageURI
from anyscale._private.models.validation import RAY_VERSION_DEPRECATION_MESSAGE
from anyscale._private.sdk import _LAZY_SDK_SINGLETONS
from anyscale.authenticate import get_auth_api_client
from anyscale.cli_logger import BlockLogger
from anyscale.commands import command_examples, events_commands, resource_logs_commands
from anyscale.commands.apply_commands import resolve_cloud_id
from anyscale.commands.doc_metadata import (
    command_metadata,
    CommandExample,
    ReleaseStatus,
)
from anyscale.commands.list_util import (
    display_list,
    MAX_PAGE_SIZE,
    NON_INTERACTIVE_DEFAULT_MAX_ITEMS,
    resolve_interactive,
    validate_page_size,
)
from anyscale.commands.output_format import (
    OUTPUT_FLAG,
    OUTPUT_FLAG_LONG,
    OutputFormat,
    print_output,
    warn_deprecated_flag,
)
from anyscale.commands.util import (
    AnyscaleCommand,
    build_kv_table,
    convert_kv_strings_to_dict,
    parse_repeatable_tags_to_dict,
    parse_tags_kv_to_str_map,
)
from anyscale.controllers.kuberay_workload_controller import KuberayWorkloadController
from anyscale.util import (
    AnyscaleJSONEncoder,
    confirm,
    get_endpoint,
    validate_non_negative_arg,
    validate_workspace_state_filter,
)
from anyscale.utils.entity_arg_utils import validate_exactly_one_name_or_id
from anyscale.utils.name_utils import validate_resource_name
import anyscale.workspace
from anyscale.workspace._private.clone import (
    clone_workspace,
    CloneError,
    cr_problem,
    Destination,
    local_dir_problem,
    SourceRef,
)
from anyscale.workspace._private.workspace_sdk import ANYSCALE_WORKSPACES_SSH_OPTIONS
from anyscale.workspace.commands import _WORKSPACE_SDK_SINGLETON_KEY
from anyscale.workspace.models import (
    UpdateWorkspaceConfig,
    Workspace,
    WorkspaceConfig,
    WorkspaceSortField,
    WorkspaceSortOrder,
    WorkspaceState,
)


log = BlockLogger()  # CLI Logger

# Constants for SSH configuration
HTTPS_PORT = "443"
SSH_TEST_TIMEOUT_SECONDS = 8
PREFERRED_AUTH_METHOD = "PreferredAuthentications=publickey"


def validate_max_items(ctx, param, value):
    """Click callback to validate max_items argument."""
    if value is None:
        return None
    return validate_non_negative_arg(ctx, param, value)


def _parse_sort_option(
    sort: Optional[str],
) -> Tuple[Optional[str], WorkspaceSortOrder]:
    """Parse sort string (e.g. "-created_at") into field and order."""
    if not sort:
        return None, WorkspaceSortOrder.ASC

    # Build case-insensitive map of allowed fields
    allowed = {f.value.lower(): f.value for f in WorkspaceSortField.__members__.values()}

    # Detect leading '-' for descending
    if sort.startswith("-"):
        raw = sort[1:]
        order = WorkspaceSortOrder.DESC
    else:
        raw = sort
        order = WorkspaceSortOrder.ASC

    key = raw.lower()
    if key not in allowed:
        allowed_names = ", ".join(sorted(allowed.values()))
        raise click.BadParameter(f"Invalid sort field '{raw}'. Allowed: {allowed_names}")

    return allowed[key], order


def _create_workspace_list_table(show_header: bool) -> Table:
    table = Table(show_header=show_header, expand=True)
    # Allow wrapping for all columns to prevent text cutoff
    table.add_column("NAME", no_wrap=False, overflow="fold", ratio=3, min_width=15)
    table.add_column("ID", no_wrap=False, overflow="fold", ratio=2, min_width=20)
    table.add_column("STATE", no_wrap=False, overflow="fold", ratio=2, min_width=12)
    table.add_column("PROJECT", no_wrap=False, overflow="fold", ratio=2, min_width=15)
    table.add_column("CLOUD", no_wrap=False, overflow="fold", ratio=2, min_width=12)
    table.add_column("CREATED BY", no_wrap=False, overflow="fold", ratio=3, min_width=24)
    table.add_column("CREATED AT", no_wrap=False, overflow="fold", ratio=2, min_width=20)
    return table


def _create_workspace_list_table_verbose(show_header: bool) -> Table:
    table = Table(show_header=show_header, expand=True, box=None)
    table.add_column("NAME", overflow="fold", no_wrap=False)
    table.add_column("ID", overflow="fold", no_wrap=False)
    table.add_column("STATE", overflow="fold", no_wrap=False)
    table.add_column("PROJECT", overflow="fold", no_wrap=False)
    table.add_column("CLOUD", overflow="fold", no_wrap=False)
    table.add_column("CLUSTER", overflow="fold", no_wrap=False)
    table.add_column("CREATED BY", overflow="fold", no_wrap=False)
    table.add_column("CREATED AT", overflow="fold", no_wrap=False)
    table.add_column("LAST STARTED AT", overflow="fold", no_wrap=False)
    return table


def _format_workspace_output(workspace: Workspace) -> Dict[str, str]:
    created_at = workspace.created_at.strftime("%Y-%m-%d %H:%M") if workspace.created_at else ""

    return {
        "name": workspace.name,
        "id": workspace.id,
        "state": str(workspace.state),
        "project": workspace.project_id or "",
        "cloud": workspace.cloud_id or "",
        "created_by": workspace.creator_email or workspace.creator_id or "",
        "created_at": created_at,
    }


def _format_workspace_output_verbose(workspace: Workspace) -> Dict[str, str]:
    created_at = workspace.created_at.strftime("%Y-%m-%d %H:%M") if workspace.created_at else ""
    last_started = (
        workspace.last_started_at.strftime("%Y-%m-%d %H:%M") if workspace.last_started_at else ""
    )

    return {
        "name": workspace.name,
        "id": workspace.id,
        "state": str(workspace.state),
        "project": workspace.project_id or "",
        "cloud": workspace.cloud_id or "",
        "cluster": workspace.cluster_id or "",
        "created_by": workspace.creator_email or workspace.creator_id or "",
        "created_at": created_at,
        "last_started_at": last_started,
    }


def _validate_workspace_name_and_id(
    name: Optional[str],
    id: Optional[str],  # noqa: A002
):
    validate_exactly_one_name_or_id(name, id)


def _check_workspace_is_running(
    name: Optional[str],
    id: Optional[str],  # noqa: A002
    cloud: Optional[str],
    project: Optional[str],
) -> None:
    """Verify that the workspace is in RUNNING state."""
    try:
        workspace_status = anyscale.workspace.status(
            name=name, id=id, cloud=cloud, project=project
        )
        if workspace_status != WorkspaceState.RUNNING:
            raise click.ClickException(
                f"Workspace must be running to SSH into it. Current status: {workspace_status}"
            )
    except ValueError as e:
        # Handle workspace not found or other value errors
        error_msg = str(e)
        if "not found" in error_msg.lower():
            workspace_identifier = name if name else id
            raise click.ClickException(
                f"Workspace '{workspace_identifier}' not found. Please check the workspace name/id and try again."
            )
        else:
            raise click.ClickException(f"Error checking workspace status: {error_msg}")
    except (AttributeError, KeyError, TypeError):
        # Handle any other errors from status check
        raise click.ClickException(
            "Failed to check workspace status. Please ensure the workspace exists and you have access to it."
        )


def _get_workspace_directory_name(
    name: Optional[str],
    id: Optional[str],  # noqa: A002
    cloud: Optional[str],
    project: Optional[str],
) -> str:
    """Get the default directory name for the workspace."""
    try:
        workspace_private_sdk = _LAZY_SDK_SINGLETONS[_WORKSPACE_SDK_SINGLETON_KEY]
        return workspace_private_sdk.get_default_dir_name(
            name=name, id=id, cloud=cloud, project=project
        )
    except (AttributeError, KeyError, ValueError, TypeError):
        # Handle errors getting default directory name
        raise click.ClickException(
            "Failed to retrieve workspace configuration. Please try again later."
        )


def _create_directory_setup_command(dir_name: str) -> str:
    """Create shell command to set up the workspace directory."""
    # Even though dir_name comes from our API, we should still shell escape it.
    dir_name_escaped = shlex.quote(dir_name)
    return (
        f'if [ -d "$HOME/{dir_name_escaped}" ]; then '
        f'cd "$HOME/{dir_name_escaped}"; '
        f"else "
        f'mkdir -p "$HOME/{dir_name_escaped}" 2>/dev/null && '
        f'cd "$HOME/{dir_name_escaped}" && '
        f'echo "Created directory $HOME/{dir_name_escaped} (it did not exist)." >&2 || '
        f'echo "Warning: Could not access or create directory $HOME/{dir_name_escaped}. Staying in home directory." >&2; '
        f"fi"
    )


class ConnectionType(Enum):
    HTTPS = "https"
    LEGACY = "legacy"


@dataclass
class SSHConfig:
    """Configuration for SSH connection to workspace."""

    target_host: str
    config_file: str
    connection_type: ConnectionType
    proxy_command: Optional[str] = None
    port: Optional[str] = None

    @property
    def ssh_options(self) -> List[str]:
        """Get SSH options based on connection type."""
        if self.connection_type == ConnectionType.HTTPS:
            options = [
                "-p",
                self.port or HTTPS_PORT,
                "-o",
                PREFERRED_AUTH_METHOD,
            ]
            if self.proxy_command:
                options.extend(["-o", f"ProxyCommand={self.proxy_command}"])
            return options
        return []


def _setup_https_connection(
    workspace_obj: Workspace, workspace_private_sdk, host_name: str, config_file: str
) -> SSHConfig:
    """Set up HTTPS connection and return SSHConfig object.

    Resolved through the SDK rather than here: this used to duplicate the SDK's own
    hostname and token lookups, and a KubeRay branch added to only one copy would leave
    the other broken.
    """
    workspace_model = workspace_private_sdk._resolve_to_workspace_model(  # noqa: SLF001
        id=workspace_obj.id
    )
    target = workspace_private_sdk._resolve_ssh_target(workspace_model)  # noqa: SLF001

    if not target.hostname:
        raise click.ClickException(
            "Could not retrieve hostname for HTTPS connection. "
            "Required cluster configuration is not available."
        )
    if not target.token:
        raise click.ClickException("Failed to retrieve authentication token. Please try again.")

    # Through the SDK, which writes the token to a 0600 file and passes its path: ssh runs
    # a ProxyCommand through `sh -c`, so a token in that string sits in a world-readable
    # /proc/<pid>/cmdline for the life of the session.
    proxy_cmd = workspace_private_sdk._create_https_proxy_command(  # noqa: SLF001
        target.hostname, target.token, str(pathlib.Path(config_file).parent), target.key_name
    )
    if proxy_cmd is None:
        raise click.ClickException(
            "Could not locate the Anyscale SSH tunnel helper. Reinstall the anyscale package."
        )

    return SSHConfig(
        target_host=f"ray@{host_name}",
        config_file=config_file,
        connection_type=ConnectionType.HTTPS,
        proxy_command=proxy_cmd,
        port=HTTPS_PORT,
    )


def _build_ssh_command(
    ssh_config: SSHConfig,
    user_args: List[str],
    shell_command: str,
) -> List[str]:
    """Build the final SSH command with all options."""
    # Build SSH command with basic options
    base_cmd = (
        ["ssh"]
        + ANYSCALE_WORKSPACES_SSH_OPTIONS
        + ssh_config.ssh_options
        + [ssh_config.target_host, "-F", ssh_config.config_file]
    )

    # Process user-supplied arguments
    if not user_args:
        # No user args, use default interactive shell
        return base_cmd + ["-tt", f"bash -c '{shell_command} && exec bash -i'"]

    # Parse user arguments into options and commands
    user_options, user_command = _parse_user_args(user_args)

    ssh_cmd = base_cmd + user_options

    if user_command:
        # User supplied their own command, use it directly
        ssh_cmd.extend(user_command)
    else:
        # Only options provided, add interactive shell
        # Use -tt for interactive shell unless -T or -N was specified
        if not any(opt in {"-T", "-N"} for opt in user_options):
            ssh_cmd.append("-tt")
        ssh_cmd.append(f"bash -c '{shell_command} && exec bash -i'")

    return ssh_cmd


def _parse_user_args(user_args: List[str]) -> Tuple[List[str], List[str]]:
    """Parse user arguments into options and commands."""
    # Find where command section starts (first non-option argument)
    command_start_idx = None
    for i, arg in enumerate(user_args):
        if arg and not arg.startswith("-"):
            command_start_idx = i
            break

    if command_start_idx is not None:
        user_options = [arg for arg in user_args[:command_start_idx] if arg]
        user_command = [arg for arg in user_args[command_start_idx:] if arg]
    else:
        user_options = [arg for arg in user_args if arg]
        user_command = []

    return user_options, user_command


def _test_https_connectivity(
    workspace_obj: Workspace,
    workspace_private_sdk,
    host_name: str,
    config_file: str,
) -> bool:
    """Test HTTPS SSH connectivity with a quick command. Returns True if available.

    No `sessions`-backed cluster pre-check: a KubeRay workspace has no such row, and
    gating on one meant the tunnel was never tried for exactly the workspaces that have
    no other way in.
    """
    try:
        ssh_config = _setup_https_connection(
            workspace_obj, workspace_private_sdk, host_name, config_file
        )

        # Build a test command using the same logic as the actual connection
        # but with a simple echo command that exits immediately
        test_args = [
            "-o",
            "ConnectTimeout=5",
            "-o",
            "BatchMode=yes",
            "echo",
            "connectivity_test",
        ]
        test_cmd = _build_ssh_command(ssh_config, test_args, "")

        # Run test with a timeout
        result = subprocess.run(
            test_cmd,
            check=False,
            timeout=SSH_TEST_TIMEOUT_SECONDS,
            capture_output=True,
            text=True,
        )

        # Check if we got the expected output
        # Connection failed - no need to show error code to user
        return result.returncode == 0 and "connectivity_test" in result.stdout

    except subprocess.TimeoutExpired:
        # Silent failure - the main code will show a user-friendly message
        return False
    except OSError:
        # Silent failure
        return False
    except (click.ClickException, ValueError, AttributeError, KeyError, TypeError):
        # Silent failure
        return False


def _execute_https_ssh(
    workspace_obj: Workspace,
    workspace_private_sdk,
    host_name: str,
    config_file: str,
    ctx_args: List[str],
    shell_command: str,
) -> None:
    """Execute HTTPS SSH connection without timeout."""
    ssh_config = _setup_https_connection(
        workspace_obj, workspace_private_sdk, host_name, config_file
    )
    ssh_cmd = _build_ssh_command(ssh_config, ctx_args, shell_command)
    # Run the actual SSH session without any timeout
    subprocess.run(ssh_cmd, check=False)


def _execute_legacy_ssh(
    ssh_target_host: str,
    config_file: str,
    ctx_args: List[str],
    shell_command: str,
) -> None:
    """Execute legacy SSH connection."""
    legacy_ssh_config = SSHConfig(
        target_host=ssh_target_host,
        config_file=config_file,
        connection_type=ConnectionType.LEGACY,
        proxy_command=None,
        port=None,
    )

    ssh_cmd = _build_ssh_command(legacy_ssh_config, ctx_args, shell_command)
    subprocess.run(ssh_cmd, check=False)


@click.group("workspace_v2", help="Anyscale workspace commands V2.")
def workspace_cli() -> None:
    pass


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    option_docs={
        "--ray-version": {
            "status": ReleaseStatus.DEPRECATED,
            "deprecation_info": {"message": RAY_VERSION_DEPRECATION_MESSAGE},
        },
    },
    examples=[
        CommandExample(
            description="Create a workspace from a YAML config file.",
            command="anyscale workspace_v2 create -f config.yml",
            output_raw=command_examples.WORKSPACE_CREATE_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="create",
    short_help="Create a workspace on Anyscale.",
    help=(
        "Create a workspace on Anyscale.\n\n"
        "A name must be provided, either with -n/--name or in the config file. "
        "Command-line flags override values in the config file."
    ),
    cls=AnyscaleCommand,
)
@click.option(
    "-f",
    "--config-file",
    required=False,
    default=None,
    type=str,
    help="Path to a YAML config file to deploy. When deploying from a file, import path and arguments cannot be provided. Command-line flags will overwrite values read from the file.",
)
@click.option(
    "-n",
    "--name",
    required=False,
    help="Name of the workspace to create.",
)
@click.option(
    "--image-uri",
    required=False,
    default=None,
    type=str,
    help="Container image to use for the workspace. This is exclusive with --containerfile.",
)
@click.option(
    "--registry-login-secret",
    required=False,
    default=None,
    type=str,
    help="Name or identifier of the secret containing credentials to authenticate to the docker registry hosting the image. "
    "This can only be used when 'image_uri' is specified and the image is not hosted on Anyscale.",
)
@click.option(
    "--containerfile",
    required=False,
    default=None,
    type=str,
    help="Path to a containerfile to build the image to use for the workspace. This is exclusive with --image-uri.",
)
@click.option(
    "--ray-version",
    required=False,
    default=None,
    type=str,
    help="Ray version (X.Y.Z) of the image from --image-uri. Only used with --image-uri. If not set, Anyscale doesn't assume a version.",
)
@click.option(
    "--compute-config",
    required=False,
    default=None,
    type=str,
    help="Named compute configuration to use for the workspace.",
)
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used (or, if running in a workspace, the cloud of the workspace).",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used (or, if running in a workspace, the project of the workspace).",
)
@click.option(
    "-r",
    "--requirements",
    required=False,
    default=None,
    type=str,
    help="Path to a requirements.txt file containing dependencies for the workspace. These will be installed on top of the image.",
)
@click.option(
    "--env",
    required=False,
    multiple=True,
    type=str,
    help="Environment variables to set for the workspace. The format is 'key=value'. This argument can be specified multiple times. When the same key is also specified in the config file, the value from the command-line flag will overwrite the value from the config file.",
)
@click.option(
    "--tag",
    "tags",
    multiple=True,
    help="Tag in key=value (or key:value) format. Repeat to add multiple.",
)
def create(  # noqa: PLR0913, PLR0912, C901
    config_file: Optional[str],
    name: Optional[str],
    image_uri: Optional[str],
    registry_login_secret: Optional[str],
    ray_version: Optional[str],
    containerfile: Optional[str],
    compute_config: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    requirements: Optional[str],
    env: Optional[Tuple[str]],
    tags: Optional[Tuple[str]],
) -> None:
    """Creates a new workspace.

    A name must be provided, either in the file or in the arguments.

    `$ anyscale workspace_v2 create -n my-workspace`

    or add all the information in the config file and do:

    `$ anyscale workspace_v2 create -f config-file.yaml`

    Command-line flags override values in the config file.
    """
    if config_file is not None:
        if not pathlib.Path(config_file).is_file():
            raise click.ClickException(f"Config file '{config_file}' not found.")

        try:
            config = WorkspaceConfig.from_yaml(config_file)
        except (TypeError, ValueError) as e:
            raise click.ClickException(str(e)) from None
    else:
        config = WorkspaceConfig()

    if containerfile and image_uri:
        raise click.ClickException(
            "Only one of '--containerfile' and '--image-uri' can be provided."
        )

    if ray_version and (not image_uri and not containerfile):
        raise click.ClickException(
            "Ray version can only be used with an image or containerfile.",
        )

    if registry_login_secret and (
        not image_uri or ImageURI.from_str(image_uri).is_cluster_env_image()
    ):
        raise click.ClickException(
            "Registry login secret can only be used with an image that is not hosted on Anyscale."
        )

    if name is not None:
        config = config.options(name=name)

    if not config.name:
        raise click.ClickException("Workspace name must be configured")

    # Validate the resolved name (from --name or the -f config file) at the
    # write boundary; the shared model no longer rejects, so reading back a
    # workspace with a legacy invalid name stays possible.
    try:
        validate_resource_name(config.name)
    except ValueError as e:
        raise click.ClickException(str(e)) from None

    if image_uri is not None:
        config = config.options(image_uri=image_uri)

    if registry_login_secret is not None:
        config = config.options(registry_login_secret=registry_login_secret)

    if ray_version is not None:
        config = config.options(ray_version=ray_version)

    if containerfile is not None:
        config = config.options(containerfile=containerfile)

    if compute_config is not None:
        config = config.options(compute_config=compute_config)

    if cloud is not None:
        config = config.options(cloud=cloud)
    if project is not None:
        config = config.options(project=project)

    if requirements is not None:
        if not pathlib.Path(requirements).is_file():
            raise click.ClickException(f"Requirements file '{requirements}' not found.")
        config = config.options(requirements=requirements)
    if env:
        env_dict = convert_kv_strings_to_dict(env, allow_empty_values=True)
        if env_dict:
            config = config.options(env_vars=env_dict)

    if tags:
        tag_map = parse_tags_kv_to_str_map(tags)
        if tag_map:
            config = config.options(tags=tag_map)

    try:
        anyscale.workspace.create(
            config,
        )
    except ValueError as e:
        raise click.ClickException(str(e)) from None


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Start a workspace by name.",
            command="anyscale workspace_v2 start --name my-workspace",
            output_raw=command_examples.WORKSPACE_START_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="start",
    short_help="Start a workspace.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
def start(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
) -> None:
    """Start a workspace.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    try:
        anyscale.workspace.start(name=name, id=id, cloud=cloud, project=project)
    except ValueError as e:
        raise click.ClickException(str(e)) from None


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Terminate a workspace by name.",
            command="anyscale workspace_v2 terminate --name my-workspace",
            output_raw=command_examples.WORKSPACE_TERMINATE_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="terminate",
    short_help="Terminate a workspace.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
def terminate(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
) -> None:
    """Terminate a workspace.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    anyscale.workspace.terminate(name=name, id=id, cloud=cloud, project=project)


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Delete a workspace by name.",
            command="anyscale workspace_v2 delete --name my-workspace --cloud my-cloud --project my-project",
            output_raw=command_examples.WORKSPACE_DELETE_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="delete",
    short_help="Delete a workspace.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud of the workspace (required with --name).",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project of the workspace (required with --name).",
)
@click.option("--yes", "-y", is_flag=True, default=False, help="Don't ask for confirmation.")
def delete(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    yes: bool,
) -> None:
    """Delete a workspace.

    Only a terminated workspace, or one that failed to start, can be deleted. Terminate a running workspace first. Deleting cannot be undone.

    To specify the workspace by name, use the --name flag along with --cloud and --project. To specify it by id, use the --id flag. Pass exactly one of --name and --id. If several workspaces in the project share the name, use --id to pick one.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    # The SDK rejects both of these too, but only after the user has answered the prompt.
    if id is not None and (cloud is not None or project is not None):
        raise click.ClickException("'--cloud' and '--project' should only be used with '--name'.")
    if name is not None and (cloud is None or project is None):
        raise click.ClickException("'--cloud' and '--project' are required when using '--name'.")
    target = f"'{id}'" if name is None else f"'{name}' in project '{project}' on cloud '{cloud}'"
    # Only a KubeRay delete reclaims the workspace's cluster storage, so the warning names it.
    confirm(
        f"Deleting workspace {target} cannot be undone. "
        "If it is a KubeRay workspace, its cluster storage, if any, is deleted too. "
        "Files kept only on the pod go with the pod. Continue?",
        yes,
    )
    try:
        anyscale.workspace.delete(name=name, id=id, cloud=cloud, project=project)
    except ValueError as e:
        raise click.ClickException(str(e)) from None


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Get the status of a workspace by name.",
            command="anyscale workspace_v2 status --name my-workspace",
            output_raw=command_examples.WORKSPACE_STATUS_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="status",
    short_help="Get the status of a workspace.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
def status(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
) -> None:
    """Get the status of a workspace.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    status = anyscale.workspace.status(name=name, id=id, cloud=cloud, project=project)
    log.info(status)


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Wait for a workspace to be running.",
            command="anyscale workspace_v2 wait --name my-workspace --state RUNNING",
            output_raw=command_examples.WORKSPACE_WAIT_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="wait",
    short_help="Wait for a workspace to reach a certain status.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
@click.option(
    "--timeout-s",
    required=False,
    default=1800,
    type=float,
    help="The maximum time in seconds to wait for the workspace to reach the desired state. Default to 30 minutes.",
)
@click.option(
    "--state",
    required=False,
    default=WorkspaceState.RUNNING,
    type=str,
    help="The desired terminal state to wait for. Default is 'RUNNING'.",
)
def wait(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    timeout_s: float,
    state: str,
) -> None:
    """Wait for a workspace to reach a terminal state.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    try:
        state = WorkspaceState.validate(state)
    except ValueError as e:
        raise click.ClickException(str(e))

    try:
        anyscale.workspace.wait(
            name=name,
            id=id,
            cloud=cloud,
            project=project,
            timeout_s=timeout_s,
            state=state,
        )
    except Exception as e:  # noqa: BLE001
        raise click.ClickException(str(e)) from None


@workspace_cli.group("tags", help="Manage tags for workspaces.")
def workspace_tags_cli() -> None:
    pass


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Add tags to a workspace by name.",
            command="anyscale workspace_v2 tags add --name my-workspace --tag team=ml --tag env=prod",
            output_raw=command_examples.WORKSPACE_TAGS_ADD_EXAMPLE,
        ),
    ],
)
@workspace_tags_cli.command(
    name="add",
    short_help="Add or update tags on a workspace.",
    help=(
        "Add or update tags on a workspace.\n\n"
        "Specify the workspace by name (--name) or by ID (--id), one of which is "
        "required. Provide at least one --tag in key=value format, and repeat --tag "
        "to set multiple. Existing tags with the same key are overwritten."
    ),
    cls=AnyscaleCommand,
)
@click.option(
    "--workspace-id",
    "--id",
    "workspace_id",
    required=False,
    help="Unique ID of the workspace.",
)
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="Cloud name (used when resolving by name).",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Project name (used when resolving by name).",
)
@click.option(
    "--tag",
    "tags",
    multiple=True,
    help="Tag in key=value (or key:value) format. Repeat to add multiple.",
)
def add_tags(
    workspace_id: Optional[str],
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    tags: Tuple[str],
) -> None:
    if not workspace_id and not name:
        raise click.ClickException("Provide either --id or --name.")
    tag_map = parse_tags_kv_to_str_map(tags)
    if not tag_map:
        raise click.ClickException("Provide at least one --tag key=value.")
    anyscale.workspace.add_tags(  # type: ignore
        id=workspace_id, name=name, cloud=cloud, project=project, tags=tag_map
    )
    stderr = Console(stderr=True)
    ident = workspace_id or name or "<unknown>"
    stderr.print(f"Tags updated for workspace '{ident}'.")


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Remove tags from a workspace by name.",
            command="anyscale workspace_v2 tags remove --name my-workspace --key team --key env",
            output_raw=command_examples.WORKSPACE_TAGS_REMOVE_EXAMPLE,
        ),
    ],
)
@workspace_tags_cli.command(
    name="remove",
    short_help="Remove tags by key from a workspace.",
    help=(
        "Remove tags by key from a workspace.\n\n"
        "Specify the workspace by name (--name) or by ID (--id), one of which is "
        "required. Provide at least one --key to remove, and repeat --key to remove multiple."
    ),
    cls=AnyscaleCommand,
)
@click.option(
    "--workspace-id",
    "--id",
    "workspace_id",
    required=False,
    help="Unique ID of the workspace.",
)
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="Cloud name (used when resolving by name).",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Project name (used when resolving by name).",
)
@click.option("--key", "keys", multiple=True, help="Tag key to remove. Repeatable.")
def remove_tags(
    workspace_id: Optional[str],
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    keys: Tuple[str],
) -> None:
    if not workspace_id and not name:
        raise click.ClickException("Provide either --id or --name.")
    key_list = [k for k in keys if k and k.strip()]
    if not key_list:
        raise click.ClickException("Provide at least one --key to remove.")
    anyscale.workspace.remove_tags(  # type: ignore
        id=workspace_id, name=name, cloud=cloud, project=project, keys=key_list
    )
    stderr = Console(stderr=True)
    ident = workspace_id or name or "<unknown>"
    stderr.print(f"Removed tag keys {key_list} from workspace '{ident}'.")


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[
        OutputFormat.TEXT,
        OutputFormat.JSON,
        OutputFormat.YAML,
        OutputFormat.TABLE,
    ],
    option_docs={
        "--json": {
            "status": ReleaseStatus.DEPRECATED,
            "deprecation_info": {"message": "Use -o json instead."},
        }
    },
    examples=[
        CommandExample(
            description="List the tags of a workspace by name.",
            command="anyscale workspace_v2 tags list --name my-workspace",
            output_raw=command_examples.WORKSPACE_TAGS_LIST_EXAMPLE,
            output_instance={"team": "ml", "env": "prod"},
        ),
    ],
)
@workspace_tags_cli.command(
    name="list",
    short_help="List tags for a workspace.",
    help=(
        "List tags for a workspace.\n\n"
        "Specify the workspace by name (--name) or by ID (--id), one of which is required."
    ),
    cls=AnyscaleCommand,
)
@click.option(
    "--workspace-id",
    "--id",
    "workspace_id",
    required=False,
    help="Unique ID of the workspace.",
)
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="Cloud name (used when resolving by name).",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Project name (used when resolving by name).",
)
@click.option(
    OUTPUT_FLAG,
    OUTPUT_FLAG_LONG,
    "output_format",
    type=click.Choice([f.value for f in OutputFormat]),
    default=OutputFormat.TEXT.value,
    show_default=True,
    help="Output format for the result.",
)
@click.option("--json", "json_output", is_flag=True, default=False, help="JSON output.")
def list_tags(
    workspace_id: Optional[str],
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    output_format: str,
    json_output: bool,
) -> None:
    if json_output:
        warn_deprecated_flag("--json", "-o json")
    if not workspace_id and not name:
        raise click.ClickException("Provide either --id or --name.")
    tag_map = anyscale.workspace.list_tags(  # type: ignore
        id=workspace_id, name=name, cloud=cloud, project=project
    )
    if output_format != OutputFormat.TEXT.value:
        print_output(tag_map, output_format)
    elif json_output:
        Console().print_json(json=json.dumps(tag_map, indent=2))
    else:
        stderr = Console(stderr=True)
        if not tag_map:
            stderr.print("No tags found.")
            return
        pairs = tag_map.items()
        stderr.print(build_kv_table(pairs, title="Tags"))


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="SSH into a workspace by name.",
            command="anyscale workspace_v2 ssh --name my-workspace",
            output_raw=command_examples.WORKSPACE_SSH_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="ssh",
    short_help="SSH into a workspace.",
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
@click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Use legacy SSH connection method, bypassing HTTPS SSH.",
)
@click.pass_context
def ssh(  # noqa: PLR0912
    ctx,
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    legacy: bool,
) -> None:
    """SSH into a workspace.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.

        You may pass extra args for the ssh command, for example to setup port forwarding:
        anyscale workspace_v2 ssh -n workspace-name -- -L 9000:localhost:9000

        Use the --legacy flag to bypass HTTPS SSH and use the legacy connection method directly.
    """
    try:
        _validate_workspace_name_and_id(name=name, id=id)

        # Verify workspace is running
        _check_workspace_is_running(name, id, cloud, project)

        # Inform user that connection might take time (earliest point after verifying workspace is running)
        connection_mode = " (Legacy SSH)" if legacy else ""
        print(
            f"Connecting to workspace{connection_mode}... This might take a while. Press Ctrl+C to cancel."
        )

        # Get workspace directory name
        dir_name = _get_workspace_directory_name(name, id, cloud, project)

        # Create the shell command that will:
        # 1. Try to cd to the directory
        # 2. If that fails, create it and cd to it
        # 3. If that fails too, just stay in home directory with a warning
        shell_command = _create_directory_setup_command(dir_name)

        with tempfile.TemporaryDirectory() as tmpdirname:
            try:
                host_name, config_file = anyscale.workspace.generate_ssh_config_file(
                    name=name,
                    id=id,
                    cloud=cloud,
                    project=project,
                    ssh_config_path=tmpdirname,
                )
            except ValueError as e:
                error_msg = str(e)
                if "not found" in error_msg.lower():
                    workspace_identifier = name if name else id
                    raise click.ClickException(
                        f"Workspace '{workspace_identifier}' not found or not accessible."
                    )
                else:
                    raise click.ClickException("Failed to generate SSH configuration.")
            except (
                OSError,
                IOError,
                RuntimeError,
                AttributeError,
                KeyError,
                TypeError,
            ):
                # Handle any other errors from SSH config generation
                raise click.ClickException(
                    "Failed to generate SSH configuration. Please check your network connection and try again."
                )

            # Get workspace and cluster information to determine connection method
            ssh_target_host = host_name

            # Skip HTTPS if --legacy flag is used
            https_connection_successful = False
            if not legacy:
                # Try HTTPS first (unless legacy flag is set)
                try:
                    # include_config=False: only the id is used below, and the config costs
                    # several further requests.
                    workspace_obj = anyscale.workspace.get(
                        name=name, id=id, cloud=cloud, project=project, include_config=False
                    )
                    workspace_private_sdk = _LAZY_SDK_SINGLETONS[_WORKSPACE_SDK_SINGLETON_KEY]
                    # No cluster pre-check: it resolved through `sessions`, which a KubeRay
                    # workspace has no row in, so the tunnel was never even attempted and the
                    # command fell through to a jump host that does not exist. The test below
                    # already reports failure by returning False.
                    https_connection_successful = _test_https_connectivity(
                        workspace_obj,
                        workspace_private_sdk,
                        host_name,
                        config_file,
                    )

                except (ValueError, AttributeError, KeyError, TypeError):
                    # If we can't get workspace/cluster info, proceed with legacy SSH
                    pass

            # Execute the appropriate SSH connection based on test results
            if https_connection_successful:
                # HTTPS connectivity test passed, run actual SSH session without timeout
                _execute_https_ssh(
                    workspace_obj,
                    workspace_private_sdk,
                    host_name,
                    config_file,
                    ctx.args,
                    shell_command,
                )
            else:
                # HTTPS test failed or --legacy was specified, use legacy SSH
                if not legacy:  # Only show message if we tried HTTPS first
                    print("Connecting via standard SSH...")
                _execute_legacy_ssh(ssh_target_host, config_file, ctx.args, shell_command)

    except click.ClickException:
        # Re-raise click exceptions as they already have user-friendly messages
        raise
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        raise click.ClickException("SSH connection cancelled by user.")
    except (
        OSError,
        IOError,
        RuntimeError,
        ValueError,
        AttributeError,
        KeyError,
        TypeError,
    ):
        # Catch any unexpected exceptions and provide a generic user-friendly message
        raise click.ClickException(
            "An unexpected error occurred while establishing SSH connection. "
            "Please try again or contact support if the issue persists."
        )


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Run a shell command in a workspace.",
            command='anyscale workspace_v2 run_command --name my-workspace "echo hello world"',
            output_raw=command_examples.WORKSPACE_RUN_COMMAND_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="run_command",
    short_help="Run a command in a workspace.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
@click.argument("command", type=str)
def run_command(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    command: str,
) -> None:
    """Run a command in a workspace.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    anyscale.workspace.run_command(name=name, id=id, cloud=cloud, project=project, command=command)


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Pull the working directory of a workspace to a local directory.",
            command="anyscale workspace_v2 pull --name my-workspace --local-dir my-local",
            output_raw=command_examples.WORKSPACE_PULL_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="pull",
    short_help="Pull the working directory of a workspace.",
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
@click.option(
    "--local-dir",
    required=False,
    default=None,
    type=str,
    help="Local directory to pull the workspace directory to. If not provided, the current directory will be used.",
)
@click.option(
    "--pull-git-state",
    required=False,
    default=False,
    is_flag=True,
    help="Pull the git state of the workspace.",
)
@click.option(
    "--delete",
    required=False,
    default=False,
    is_flag=True,
    help="Delete files in the local directory that are not in the workspace. Excluded files are preserved.",
)
@click.option(
    "--direct-ssh",
    is_flag=True,
    default=False,
    help="Use direct SSH connection (port 22) instead of SSH-over-HTTPS tunnel.",
)
@click.pass_context
def pull(  # noqa: PLR0913
    ctx,
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    local_dir: Optional[str],
    pull_git_state: bool = False,
    delete: bool = False,
    direct_ssh: bool = False,
) -> None:
    """Pull the working directory of a workspace. New files will be created, existing files will be overwritten.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.

        This command depends on rsync, please make sure it is installed on your system.

        The --delete flag removes files in the local directory that don't exist in the workspace.
        Excluded files (like .git unless --pull-git-state is used) are preserved and not deleted.

        You may pass extra args for the rsync command, for example to exclude files:
        anyscale workspace_v2 pull -n workspace-name -- --exclude='log.txt'
    """
    _validate_workspace_name_and_id(name=name, id=id)
    anyscale.workspace.pull(
        name=name,
        id=id,
        cloud=cloud,
        project=project,
        local_dir=local_dir,
        pull_git_state=pull_git_state,
        rsync_args=ctx.args,
        delete=delete,
        direct_ssh=direct_ssh,
    )


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Push a local directory to a workspace.",
            command="anyscale workspace_v2 push --name my-workspace --local-dir my-local",
            output_raw=command_examples.WORKSPACE_PUSH_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="push",
    short_help="Push a local directory to a workspace.",
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
@click.option(
    "--local-dir",
    required=False,
    default=None,
    type=str,
    help="Local directory to push to the workspace. If not provided, the current directory will be used.",
)
@click.option(
    "--push-git-state",
    required=False,
    default=False,
    is_flag=True,
    help="Push the git state of the workspace.",
)
@click.option(
    "--delete",
    required=False,
    default=False,
    is_flag=True,
    help="Delete files in the workspace that are not in the local directory. Excluded files are preserved.",
)
@click.option(
    "--direct-ssh",
    is_flag=True,
    default=False,
    help="Use direct SSH connection (port 22) instead of SSH-over-HTTPS tunnel.",
)
@click.pass_context
def push(  # noqa: PLR0913
    ctx,
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    local_dir: Optional[str],
    push_git_state: bool = False,
    delete: bool = False,
    direct_ssh: bool = False,
) -> None:
    """Push a local directory to a workspace. New files will be created, existing files will be overwritten.

        To specify the workspace by name, use the --name flag. To specify the workspace by id, use the --id flag. Either name or
    id should be used, specifying both will result in an error.

        This command depends on rsync, please make sure it is installed on your system.

        The --delete flag removes files in the workspace that don't exist locally.
        Excluded files (like .git unless --push-git-state is used) are preserved and not deleted.

        You may pass extra args for the rsync command, for example to exclude files:
        anyscale workspace_v2 push -n workspace-name -- --exclude='log.txt'
    """
    _validate_workspace_name_and_id(name=name, id=id)
    anyscale.workspace.push(
        name=name,
        id=id,
        cloud=cloud,
        project=project,
        local_dir=local_dir,
        push_git_state=push_git_state,
        rsync_args=ctx.args,
        delete=delete,
        direct_ssh=direct_ssh,
    )


@command_metadata(
    status=ReleaseStatus.ALPHA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Clone a workspace into a new workspace defined by a RayCluster CR.",
            command="anyscale workspace_v2 clone --id expwrk_abc123 --to-cr workspace.yaml --to-cloud my-kuberay-cloud",
        ),
        CommandExample(
            description="Clone a workspace into a new workspace on another cloud.",
            command="anyscale workspace_v2 clone -n my-workspace --to-name my-workspace-copy --to-cloud other-cloud",
        ),
    ],
)
@workspace_cli.command(
    name="clone",
    short_help="Copy a workspace's files and settings into a new or existing workspace.",
    cls=AnyscaleCommand,
    hidden=True,
)
@click.option(
    "--workspace-id", "--id", "id", required=False, help="ID of the workspace to copy from."
)
@click.option("--name", "-n", required=False, help="Name of the workspace to copy from.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="Cloud of the workspace named by --name. Defaults to the organization default cloud.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Project of the workspace named by --name. Defaults to the cloud's default project.",
)
@click.option(
    "--to-cr",
    "to_cr",
    required=False,
    default=None,
    type=str,
    help='Path to a RayCluster CR annotated anyscale.com/workspace: "true". Submits it as the new workspace.',
)
@click.option(
    "-f",
    "--to-config-file",
    "to_config_file",
    required=False,
    default=None,
    type=str,
    help="Path to a workspace YAML config file for the new workspace, as `workspace_v2 create -f` takes.",
)
@click.option(
    "--to-name",
    required=False,
    default=None,
    type=str,
    help="Name of the new workspace. Overrides the name in --to-config-file or the CR.",
)
@click.option(
    "--to-cloud",
    required=False,
    default=None,
    type=str,
    help="Cloud for the new workspace. Defaults to the organization default cloud.",
)
@click.option(
    "--to-project",
    required=False,
    default=None,
    type=str,
    help="Project for the new workspace. Defaults to the cloud's default project. Not used with --to-cr.",
)
@click.option(
    "--to-id",
    required=False,
    default=None,
    type=str,
    help="ID of an existing workspace to copy into instead of creating one. It is started if stopped. "
    "Use a new or unused workspace: the source's files, settings and env var values replace "
    "those there. Running the clone again into it is safe.",
)
@click.option(
    "--local-dir",
    required=False,
    default=None,
    type=str,
    help="Empty directory to stage the files in and keep afterwards. Defaults to a temporary directory.",
)
@click.option(
    "--no-git-state",
    is_flag=True,
    default=False,
    help="Leave out .git directories. By default git state is copied.",
)
@click.option(
    "--start-source",
    is_flag=True,
    default=False,
    help="Start the source workspace if it is not running. By default a stopped source is an error.",
)
@click.option(
    "--include-editor-state",
    is_flag=True,
    default=False,
    help="Also copy editor server settings and extensions (~/.vscode-server, "
    "~/.vscode-server-insiders, ~/.cursor-server). These can be large.",
)
@click.option(
    "--timeout-s",
    required=False,
    default=1800,
    type=click.FloatRange(min=1),
    help="Seconds to wait for each workspace to start running.",
)
@click.option(
    "--direct-ssh",
    is_flag=True,
    default=False,
    help="Use direct SSH connection (port 22) instead of SSH-over-HTTPS tunnel.",
)
def clone(  # noqa: PLR0913, PLR0912, C901
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    to_cr: Optional[str],
    to_config_file: Optional[str],
    to_name: Optional[str],
    to_cloud: Optional[str],
    to_project: Optional[str],
    to_id: Optional[str],
    local_dir: Optional[str],
    no_git_state: bool,
    start_source: bool,
    include_editor_state: bool,
    timeout_s: float,
    direct_ssh: bool,
) -> None:
    """Copy a workspace's working directory and user items into a new or existing workspace.

    Copies the working directory (including gitignored files and .venv), saved environment
    variables, installed dependencies (pip-installed on the destination), ~/.workspacerc, ~/.vimrc,
    ~/.tmux.conf, git config, and bash and zsh history. Existing copies of the dotfiles and
    histories on the destination are overwritten. Environment variables take effect on the
    destination's next start. The SSH key is never copied.

    The files pass through this machine over the same connection `pull` and `push` use, so the
    two workspaces can be on different clouds. The source must be running.

    Name the destination with exactly one of --to-cr, --to-config-file or --to-name, or --to-id.
    """
    _validate_workspace_name_and_id(name=name, id=id)
    if to_id is not None:
        if to_cr or to_config_file or to_name or to_cloud or to_project:
            raise click.ClickException(
                "--to-id copies into an existing workspace; it can't be combined with "
                "--to-cr, --to-config-file, --to-name, --to-cloud or --to-project."
            )
    elif to_cr is not None:
        if to_config_file or to_project:
            raise click.ClickException(
                "--to-cr can't be combined with --to-config-file or --to-project."
            )
    elif not (to_config_file or to_name):
        raise click.ClickException(
            "Name the destination with --to-cr, --to-config-file, --to-name or --to-id."
        )

    if shutil.which("rsync") is None:
        raise click.ClickException("clone needs rsync; install it and try again.")
    if local_dir is not None:
        problem = local_dir_problem(local_dir)
        if problem:
            raise click.ClickException(problem)

    if to_id is not None:
        try:
            anyscale.workspace.get(id=to_id, include_config=False)
        except ValueError as e:
            raise click.ClickException(str(e)) from None
        destination = Destination(workspace_id=to_id)
    elif to_cr is not None:
        try:
            with open(to_cr) as f:
                spec = yaml.safe_load(f)
        except OSError as e:
            raise click.ClickException(f"Could not read file '{to_cr}': {e}") from None
        except yaml.YAMLError as e:
            raise click.ClickException(f"'{to_cr}' is not valid YAML: {e}") from None
        problem = cr_problem(spec, name=to_name)
        if problem:
            raise click.ClickException(problem)
        controller = KuberayWorkloadController()
        cloud_id = resolve_cloud_id(
            controller, cloud=to_cloud, cloud_id=None, flag_hint="--to-cloud"
        )

        def submit_cr(cr_spec):
            return controller.apply(
                spec=cr_spec, cloud_id=cloud_id, project_id=None, name=to_name
            ).workload_id

        destination = Destination(cr_spec=spec, submit_cr=submit_cr)
    else:
        if to_config_file is not None:
            if not pathlib.Path(to_config_file).is_file():
                raise click.ClickException(f"Config file '{to_config_file}' not found.")
            try:
                config = WorkspaceConfig.from_yaml(to_config_file)
            except (TypeError, ValueError) as e:
                raise click.ClickException(str(e)) from None
        else:
            config = WorkspaceConfig()
        if to_name is not None:
            config = config.options(name=to_name)
        if not config.name:
            raise click.ClickException("The new workspace needs a name: pass --to-name.")
        try:
            validate_resource_name(config.name)
        except ValueError as e:
            raise click.ClickException(str(e)) from None
        if to_cloud is not None:
            config = config.options(cloud=to_cloud)
        if to_project is not None:
            config = config.options(project=to_project)
        destination = Destination(config=config)

    try:
        result = clone_workspace(
            source=SourceRef(id=id, name=name, cloud=cloud, project=project),
            destination=destination,
            local_dir=local_dir,
            include_git_state=not no_git_state,
            start_source=start_source,
            timeout_s=timeout_s,
            direct_ssh=direct_ssh,
            log=log.info,
            include_editor_state=include_editor_state,
        )
    except (CloneError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from None

    verb = "Created" if result.created else "Updated"
    log.info(
        f"{verb} workspace '{result.destination_name}' (id: {result.destination_id}) with the "
        f"working directory of '{result.source_name}' (id: {result.source_id})."
    )
    if result.local_dir:
        log.info(f"A copy of the files stays in {result.local_dir}.")
    log.info(f"Connect with: anyscale workspace_v2 ssh --id {result.destination_id}")
    if result.warnings:
        raise click.ClickException(
            "The working directory was copied, but these items were not:\n  "
            + "\n  ".join(result.warnings)
            + f"\nRunning the clone again is safe and retries them:\n  {result.retry_command}"
        )


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    option_docs={
        "--ray-version": {
            "status": ReleaseStatus.DEPRECATED,
            "deprecation_info": {"message": RAY_VERSION_DEPRECATION_MESSAGE},
        },
    },
    examples=[
        CommandExample(
            description="Update a workspace from a YAML config file.",
            command="anyscale workspace_v2 update expwrk_abc123 --config-file config.yaml",
            output_raw=command_examples.WORKSPACE_UPDATE_EXAMPLE,
        ),
    ],
)
@workspace_cli.command(
    name="update",
    short_help="Update an existing workspace on Anyscale.",
    help=(
        "Update an existing workspace on Anyscale.\n\n"
        "Takes one positional argument: the ID of the workspace to update. "
        "Command-line flags override values in the config file. Unspecified "
        "fields retain their current values, while specified fields are updated."
    ),
    cls=AnyscaleCommand,
)
@click.argument("workspace-id", type=str)
@click.option(
    "-f",
    "--config-file",
    required=False,
    default=None,
    type=str,
    help="Path to a YAML config file to update. Command-line flags will overwrite values read from the file. Unspecified fields will retain their current values, while specified fields will be updated.",
)
@click.option(
    "-n",
    "--name",
    required=False,
    help="New name of the workspace.",
)
@click.option(
    "--image-uri",
    required=False,
    default=None,
    type=str,
    help="New container image to use for the workspace. This is exclusive with --containerfile.",
)
@click.option(
    "--registry-login-secret",
    required=False,
    default=None,
    type=str,
    help="Name or identifier of the secret containing credentials to authenticate to the docker registry hosting the image. "
    "This can only be used when 'image_uri' is specified and the image is not hosted on Anyscale.",
)
@click.option(
    "--containerfile",
    required=False,
    default=None,
    type=str,
    help="Path to a containerfile to build the image to use for the workspace. This is exclusive with --image-uri.",
)
@click.option(
    "--ray-version",
    required=False,
    default=None,
    type=str,
    help="New Ray version (X.Y.Z) of the image from --image-uri. Only used with --image-uri. If not set, Anyscale doesn't assume a version.",
)
@click.option(
    "--compute-config",
    required=False,
    default=None,
    type=str,
    help="New named compute configuration to use for the workspace.",
)
@click.option(
    "-r",
    "--requirements",
    required=False,
    default=None,
    type=str,
    help="Path to a requirements.txt file containing dependencies for the workspace. These will be installed on top of the image.",
)
@click.option(
    "--env",
    required=False,
    multiple=True,
    type=str,
    help="New environment variables to set for the workspace. The format is 'key=value'. This argument can be specified multiple times. When the same key is also specified in the config file, the value from the command-line flag will overwrite the value from the config file.",
)
def update(  # noqa: PLR0913, PLR0912, C901
    workspace_id: str,
    config_file: Optional[str],
    name: Optional[str],
    image_uri: Optional[str],
    registry_login_secret: Optional[str],
    ray_version: Optional[str],
    containerfile: Optional[str],
    compute_config: Optional[str],
    requirements: Optional[str],
    env: Optional[Tuple[str]],
) -> None:
    """Updates an existing workspace.

    Example:
    `$ anyscale workspace_v2 update <workspace-id> --name new-name`

    Command-line flags override values in the config file.
    Unspecified fields will retain their current values, while specified fields will be updated.
    """

    if config_file is not None:
        if not pathlib.Path(config_file).is_file():
            raise click.ClickException(f"Config file '{config_file}' not found.")

        try:
            config = UpdateWorkspaceConfig.from_yaml(config_file)
        except (TypeError, ValueError) as e:
            raise click.ClickException(str(e)) from None
    else:
        config = UpdateWorkspaceConfig()

    if containerfile and image_uri:
        raise click.ClickException(
            "Only one of '--containerfile' and '--image-uri' can be provided."
        )

    if ray_version and (not image_uri and not containerfile):
        raise click.ClickException(
            "Ray version can only be used with an image or containerfile.",
        )

    if registry_login_secret and (
        not image_uri or ImageURI.from_str(image_uri).is_cluster_env_image()
    ):
        raise click.ClickException(
            "Registry login secret can only be used with an image that is not hosted on Anyscale."
        )

    if name is not None:
        config = config.options(name=name)

    if image_uri is not None:
        config = config.options(image_uri=image_uri)

    if registry_login_secret is not None:
        config = config.options(registry_login_secret=registry_login_secret)

    if ray_version is not None:
        config = config.options(ray_version=ray_version)

    if containerfile is not None:
        config = config.options(containerfile=containerfile)

    if compute_config is not None:
        config = config.options(compute_config=compute_config)

    if requirements is not None:
        if not pathlib.Path(requirements).is_file():
            raise click.ClickException(f"Requirements file '{requirements}' not found.")
        config = config.options(requirements=requirements)

    if env:
        env_dict = convert_kv_strings_to_dict(env, allow_empty_values=True)
        if env_dict:
            config = config.options(env_vars=env_dict)

    # Apply the update
    try:
        anyscale.workspace.update(id=workspace_id, config=config)
    except ValueError as e:
        raise click.ClickException(str(e)) from None


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT, OutputFormat.JSON, OutputFormat.YAML],
    option_docs={
        "--json": {
            "status": ReleaseStatus.DEPRECATED,
            "deprecation_info": {"message": "Use -o json instead."},
        },
        "--yaml": {
            "status": ReleaseStatus.DEPRECATED,
            "deprecation_info": {"message": "Use -o yaml instead."},
        },
    },
    examples=[
        CommandExample(
            description="Get a workspace by name.",
            command="anyscale workspace_v2 get --name my-workspace",
            output_raw=command_examples.WORKSPACE_GET_EXAMPLE,
            output_instance={
                "id": "expwrk_abc123",
                "name": "my-workspace",
                "state": "RUNNING",
            },
        ),
    ],
    output_schema=Workspace,
)
@workspace_cli.command(
    name="get",
    short_help="Get a workspace.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "id", required=False, help="Unique ID of the workspace.")
@click.option("--name", "-n", required=False, help="Name of the workspace.")
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="The Anyscale Cloud to run this workload on. If not provided, the organization default will be used.",
)
@click.option(
    "--project",
    required=False,
    default=None,
    type=str,
    help="Named project to use for the workspace. If not provided, the default project for the cloud will be used.",
)
@click.option(
    "-j",
    "--json",
    "json_output",
    is_flag=True,
    default=False,
    help="Output the workspace in a structured JSON format.",
)
@click.option(
    "--yaml",
    "yaml_output",
    is_flag=True,
    default=False,
    help="Output as YAML.",
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    help="Include verbose details.",
)
@click.option(
    OUTPUT_FLAG,
    OUTPUT_FLAG_LONG,
    "output_format",
    type=click.Choice([OutputFormat.TEXT.value, OutputFormat.JSON.value, OutputFormat.YAML.value]),
    default=OutputFormat.TEXT.value,
    show_default=True,
    help="Output format for the result.",
)
def get(
    id: Optional[str],  # noqa: A002
    name: Optional[str],
    cloud: Optional[str],
    project: Optional[str],
    json_output: bool,
    yaml_output: bool,
    verbose: bool,
    output_format: str,
) -> None:
    """Retrieve workspace details by name or ID.

    Use --name to specify by name or --id for the workspace ID; using both will result in an error.
    """
    if json_output:
        warn_deprecated_flag("--json", "-o json")
    if yaml_output:
        warn_deprecated_flag("--yaml", "-o yaml")
    _validate_workspace_name_and_id(name=name, id=id)

    try:
        # For structured output, include full config; for table output, skip
        # the expensive config fetch.
        include_config = json_output or yaml_output or output_format != OutputFormat.TEXT.value

        workspace: Workspace = anyscale.workspace.get(
            name=name,
            id=id,
            cloud=cloud,
            project=project,
            include_config=include_config,
        )

        if output_format != OutputFormat.TEXT.value:
            print_output(workspace, output_format)
        elif json_output:
            print(json.dumps(workspace.to_dict(), indent=2, cls=AnyscaleJSONEncoder))
        elif yaml_output:
            stream = StringIO()
            yaml.safe_dump(workspace.to_dict(), stream, sort_keys=False)
            print(stream.getvalue(), end="")
        else:
            # Use Console() with force_terminal=False for testability
            console = Console(force_terminal=False)

            if verbose:
                table = _create_workspace_list_table_verbose(show_header=True)
                formatted = _format_workspace_output_verbose(workspace)
                table.add_row(
                    formatted["name"],
                    formatted["id"],
                    formatted["state"],
                    formatted["project"],
                    formatted["cloud"],
                    formatted["cluster"],
                    formatted["created_by"],
                    formatted["created_at"],
                    formatted["last_started_at"],
                )
            else:
                table = _create_workspace_list_table(show_header=True)
                formatted = _format_workspace_output(workspace)
                table.add_row(
                    formatted["name"],
                    formatted["id"],
                    formatted["state"],
                    formatted["project"],
                    formatted["cloud"],
                    formatted["created_by"],
                    formatted["created_at"],
                )

            console.print(table)

    except ValueError as e:
        raise click.ClickException(str(e)) from None
    except Exception as e:  # noqa: BLE001
        raise click.ClickException(f"Failed to get workspace: {e}") from None


@command_metadata(
    status=ReleaseStatus.GA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT, OutputFormat.JSON],
    option_docs={
        "--json": {
            "status": ReleaseStatus.DEPRECATED,
            "deprecation_info": {"message": "Use -o json instead."},
        }
    },
    examples=[
        CommandExample(
            description="List workspaces.",
            command="anyscale workspace_v2 list",
            output_raw=command_examples.WORKSPACE_LIST_EXAMPLE,
            output_instance=[
                {"id": "expwrk_abc123", "name": "my-workspace-1", "state": "RUNNING"},
                {"id": "expwrk_def456", "name": "my-workspace-2", "state": "STARTING"},
            ],
        ),
    ],
    output_schema=Workspace,
)
@workspace_cli.command(
    name="list",
    short_help="List workspaces.",
    help="List workspaces with optional filters.",
    cls=AnyscaleCommand,
)
@click.option("--workspace-id", "--id", "workspace_id", help="ID of the workspace to display.")
@click.option("--name", "-n", help="Substring to match against the workspace name.")
@click.option("--project", help="Filter workspaces by project name.")
@click.option("--cloud", help="Filter workspaces by cloud name.")
@click.option(
    "--created-by-me",
    is_flag=True,
    default=False,
    help="List workspaces created by me only.",
)
@click.option(
    "--state",
    "-s",
    "state_filter",
    multiple=True,
    callback=validate_workspace_state_filter,
    help=(
        "Filter by workspace state (repeatable). "
        f"Allowed: {', '.join(s.value for s in WorkspaceState)}"
    ),
)
@click.option(
    "--include-archived",
    is_flag=True,
    default=False,
    hidden=True,
    help="(Deprecated) No longer has any effect; will be removed in a future release.",
)
@click.option(
    "--tag",
    "tags",
    multiple=True,
    help=(
        "Filter by tags. Can be repeated for multiple tags. "
        "Tags with the same key are ORed, different keys are ANDed. "
        "Example: --tag team:mlops --tag team:infra --tag env:prod filters to (team: mlops OR infra) AND env:prod."
    ),
)
@click.option(
    "--max-items",
    type=int,
    callback=validate_max_items,
    help="Max total items (only with --no-interactive).",
)
@click.option(
    "--page-size",
    type=int,
    default=10,
    show_default=True,
    callback=validate_page_size,
    help=f"Items per page (max {MAX_PAGE_SIZE}).",
)
@click.option(
    "--interactive/--no-interactive",
    default=True,
    show_default=True,
    help="Use interactive paging.",
)
@click.option(
    "--sort",
    help=(
        "Sort by FIELD (prefix with '-' for desc). "
        f"Allowed: {', '.join(f.value for f in WorkspaceSortField.__members__.values())}"
    ),
)
@click.option(
    OUTPUT_FLAG,
    OUTPUT_FLAG_LONG,
    "output_format",
    type=click.Choice([OutputFormat.TEXT.value, OutputFormat.JSON.value]),
    default=OutputFormat.TEXT.value,
    show_default=True,
    help="Output format for the result.",
)
@click.option(
    "-j",
    "--json",
    "json_output",
    is_flag=True,
    default=False,
    help="Emit structured JSON to stdout.",
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    help="Show all fields including IDs and metadata.",
)
def list(  # noqa: A001, PLR0912, PLR0913, PLR0917
    workspace_id: Optional[str],
    name: Optional[str],
    project: Optional[str],
    cloud: Optional[str],
    created_by_me: bool,
    state_filter: List[str],
    include_archived: bool,
    tags: Tuple[str],
    max_items: Optional[int],
    page_size: int,
    interactive: bool,
    sort: Optional[str],
    output_format: str,
    json_output: bool,
    verbose: bool,
) -> None:
    """List workspaces with optional filters."""
    if json_output:
        warn_deprecated_flag("--json", "-o json")
    json_output = json_output or output_format == OutputFormat.JSON.value
    if include_archived:
        # --include-archived no longer has any effect (it was never forwarded to
        # anyscale.workspace.list()). It is kept as a hidden, accepted no-op so
        # existing scripts that pass it do not break; warn and proceed. Full
        # removal will follow in a later change. See MLDX-1246.
        log.warning(
            "The --include-archived flag is deprecated and has no effect; "
            "it will be removed in a future release."
        )
    interactive = resolve_interactive(interactive, json_output)

    if max_items is not None and interactive:
        raise click.UsageError("--max-items only allowed with --no-interactive")

    # Parse sort option
    sort_field, sort_order = _parse_sort_option(sort)

    stderr = Console(stderr=True)
    effective_max = max_items
    if not interactive and effective_max is None:
        stderr.print(
            f"Defaulting to {NON_INTERACTIVE_DEFAULT_MAX_ITEMS} items in batch mode; "
            "use --max-items to override."
        )
        effective_max = NON_INTERACTIVE_DEFAULT_MAX_ITEMS

    console = Console()
    creator_id = None
    if created_by_me:
        auth_block = get_auth_api_client()
        creator_id = auth_block.api_client.get_user_info_api_v2_userinfo_get().result.id

    # Parse tags filter
    tags_filter = parse_repeatable_tags_to_dict(tags) if tags else None

    # Convert state filter strings to WorkspaceState enums
    workspace_states = None
    if state_filter:
        workspace_states = [WorkspaceState.validate(s) for s in state_filter]

    stderr.print("[bold]Listing workspaces with:[/]")
    stderr.print(f"• name              = {name or '<any>'}")
    stderr.print(f"• project           = {project or '<any>'}")
    stderr.print(f"• cloud             = {cloud or '<any>'}")
    stderr.print(f"• created_by_me     = {created_by_me}")
    stderr.print(f"• states            = {', '.join(state_filter) or '<all>'}")
    stderr.print(f"• tags              = {tags_filter or '<none>'}")
    stderr.print(f"• sort              = {sort or '<none>'}")
    stderr.print(f"• mode                = {'interactive' if interactive else 'batch'}")
    stderr.print(f"• per-page limit      = {page_size}")
    stderr.print(f"• max-items total     = {effective_max or 'all'}")
    stderr.print(f"\nView your Workspaces in the UI at {get_endpoint('/workspaces')}\n")

    if json_output:

        def formatter(workspace):
            return workspace.to_dict()

        table_creator = _create_workspace_list_table
    elif verbose:
        formatter = _format_workspace_output_verbose
        table_creator = _create_workspace_list_table_verbose
    else:
        formatter = _format_workspace_output
        table_creator = _create_workspace_list_table

    try:
        iterator = anyscale.workspace.list(
            workspace_id=workspace_id,
            name=name,
            project=project,
            cloud=cloud,
            creator_id=creator_id,
            state_filter=workspace_states,
            tags_filter=tags_filter,
            include_config=False,  # CLI only needs metadata, not expensive config
            sort_field=sort_field,
            sort_order=sort_order,
            max_items=None if interactive else effective_max,
            page_size=page_size,
        )
        total = display_list(
            iterator=iter(iterator),
            item_formatter=formatter,
            table_creator=table_creator,
            json_output=json_output,
            page_size=page_size,
            interactive=interactive,
            max_items=effective_max,
            console=console,
        )

        if not json_output:
            if total > 0:
                stderr.print(f"\nFetched {total} workspaces.")
            else:
                stderr.print("\nNo workspaces found.")
    except ValueError as e:
        raise click.ClickException(str(e)) from None
    except Exception as e:  # noqa: BLE001
        raise click.ClickException(f"Failed to list workspaces: {e}") from None


# `anyscale workspace events` is implemented once for every resource in
# events_commands.py; only the registration lives here.
workspace_cli.add_command(events_commands.workspace_events)
# Same shape for `anyscale workspace_v2 logs`: resource_logs_commands.py.
workspace_cli.add_command(resource_logs_commands.workspace_logs)
