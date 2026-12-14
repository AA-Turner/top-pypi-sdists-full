import logging
import os
from typing import Any, Tuple

import click

from anyscale.cli_logger import BlockLogger
from anyscale.commands.actor_commands import actor_cli
from anyscale.commands.aggregated_instance_usage_commands import (
    aggregated_instance_usage_cli,
)
from anyscale.commands.anyscale_api.api_commands import anyscale_api
from anyscale.commands.apply_commands import apply as apply_command
from anyscale.commands.auth_commands import auth_cli
from anyscale.commands.cloud_commands import cloud_cli
from anyscale.commands.cluster_commands import cluster_cli
from anyscale.commands.compute_config_commands import compute_config_cli
from anyscale.commands.config_commands import config_cli
from anyscale.commands.doc_metadata import (
    command_metadata,
    CommandExample,
    ReleaseStatus,
)
from anyscale.commands.experimental_integrations_commands import (
    experimental_integrations_cli,
)
from anyscale.commands.gpu_commands import gpu_cli
from anyscale.commands.image_commands import image_cli
from anyscale.commands.job_commands import job_cli
from anyscale.commands.job_queue_commands import job_queue_cli
from anyscale.commands.login_commands import anyscale_login, anyscale_logout
from anyscale.commands.logs_commands import log_cli
from anyscale.commands.machine_pool_commands import machine_pool_cli
from anyscale.commands.metrics_commands import metrics_cli
from anyscale.commands.migrate_commands import migrate_cli
from anyscale.commands.node_commands import node_cli
from anyscale.commands.organization_invitation_commands import (
    organization_invitation_cli,
)
from anyscale.commands.output_format import (
    OUTPUT_FLAG,
    OUTPUT_FLAG_LONG,
    OutputFormat,
    print_output,
    resolve_output_format,
    warn_deprecated_flag,
)
from anyscale.commands.policy_commands import policy_cli
from anyscale.commands.project_commands import project_cli
from anyscale.commands.resource_quota_commands import resource_quota_cli
from anyscale.commands.role_binding_commands import role_binding_cli
from anyscale.commands.role_commands import role_cli
from anyscale.commands.schedule_commands import schedule_cli
from anyscale.commands.scheduler_commands import scheduler_cli
from anyscale.commands.scim_commands import scim_cli
from anyscale.commands.service_account_commands import service_account_cli
from anyscale.commands.service_commands import service_cli
from anyscale.commands.session_commands_hidden import session_cli
from anyscale.commands.skills_commands import skills_cli
from anyscale.commands.task_commands import task_cli
from anyscale.commands.user_commands import user_cli
from anyscale.commands.user_group_commands import user_group_cli
from anyscale.commands.util import AnyscaleCommand
from anyscale.commands.warm_pool_commands import warm_pool_group
from anyscale.commands.workspace_commands_v2 import workspace_cli as workspace_cli_v2
import anyscale.conf
from anyscale.errors import handle_uncaught_exception
import anyscale.telemetry
from anyscale.utils.cli_version_check_util import log_warning_if_version_needs_upgrade
from anyscale.utils.extra_headers_util import HEADER_OPTION, set_cli_headers


logger = logging.getLogger(__name__)
logging.getLogger("botocore").setLevel(logging.CRITICAL)

log = BlockLogger()  # CLI Logger

if anyscale.conf.AWS_PROFILE is not None:
    logger.info("Using AWS profile %s", anyscale.conf.AWS_PROFILE)
    os.environ["AWS_PROFILE"] = anyscale.conf.AWS_PROFILE


# Identity lookups users and coding agents guess at the top level. the
# command lives at `anyscale auth show`, so redirect instead of dead-ending
# with a bare "No such command".
WHOAMI_SYNONYMS = {"whoami", "me", "who-am-i", "identity"}


class AliasedGroup(click.Group):
    # This is from https://stackoverflow.com/questions/46641928/python-click-multiple-command-names
    def get_command(self, ctx: Any, cmd_name: str) -> Any:
        if cmd_name in ALIASES:
            cmd_name = ALIASES[cmd_name].name
        cmd = super().get_command(ctx, cmd_name)
        if cmd is None and cmd_name in WHOAMI_SYNONYMS:
            raise click.UsageError(
                f"No such command '{cmd_name}'. To show the current "
                "authenticated user and organization, run: anyscale auth show"
            )
        return cmd


def _set_cli_headers(ctx: click.Context, param: click.Parameter, value: Tuple[str, ...]) -> None:
    """Keep the --header values for the API clients. Raise BadParameter for an invalid value."""
    # Shell completion parses without running a command, so it builds no client.
    if ctx.resilient_parsing:
        return
    try:
        set_cli_headers(value or ())
    except ValueError as e:
        raise click.BadParameter(str(e), ctx=ctx, param=param) from e


@click.group(
    "anyscale",
    invoke_without_command=True,
    no_args_is_help=True,
    cls=AliasedGroup,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Manage Anyscale jobs, services, workspaces, clouds, and compute from the command line.",
)
@click.option(
    "--version",
    "-v",
    "version_flag",
    is_flag=True,
    default=False,
    help="Current anyscale version.",
)
@click.option(
    "--json",
    "show_json",
    is_flag=True,
    default=False,
    help="Return output as json, for use with --version. Deprecated: use `anyscale version -o json`.",
)
@click.option(
    HEADER_OPTION,
    "headers",
    multiple=True,
    expose_value=False,
    callback=_set_cli_headers,
    help=(
        "HTTP header to add to every request sent to the Anyscale API, as 'Name: Value' "
        "(e.g. 'X-Proxy-Token: abc'). Repeat for multiple headers. Takes precedence over "
        "a header of the same name in the ANYSCALE_EXTRA_HEADERS environment variable "
        "(a JSON object)."
    ),
)
@click.pass_context
def cli(ctx: Any, version_flag: bool, show_json: bool) -> None:
    if version_flag:
        if show_json:
            # The top-level group has no -o flag, so steer users to the
            # canonical `anyscale version -o json` form and render JSON without
            # re-triggering version_cli's own --json warning.
            warn_deprecated_flag("--json", "anyscale version -o json")
            ctx.invoke(version_cli, output_format=OutputFormat.JSON.value)
        else:
            ctx.invoke(version_cli)
    log_warning_if_version_needs_upgrade()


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
            description="Display the anyscale CLI version.",
            command="anyscale version",
            output_instance=lambda: {"version": anyscale.__version__},
        ),
    ],
)
@click.command(
    name="version",
    short_help="Display the anyscale CLI version.",
    help="Display the anyscale CLI version.",
    cls=AnyscaleCommand,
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
@click.option("--json", "show_json", is_flag=True, default=False, help="Return output as json.")
def version_cli(show_json: bool, output_format: str = OutputFormat.TEXT.value) -> None:
    if show_json:
        warn_deprecated_flag("--json", "-o json")
    resolved = resolve_output_format(output_format, show_json)
    if resolved != OutputFormat.TEXT.value:
        print_output({"version": anyscale.__version__}, resolved)
    else:
        print(anyscale.__version__)


@cli.command(name="help", help="Display help documentation for anyscale CLI.", hidden=True)
@click.pass_context
def anyscale_help(ctx: Any) -> None:
    print(ctx.parent.get_help())


cli.add_command(session_cli)
cli.add_command(cloud_cli)
cli.add_command(config_cli)
cli.add_command(migrate_cli)
cli.add_command(project_cli)
cli.add_command(version_cli)
cli.add_command(job_cli)
cli.add_command(apply_command)
cli.add_command(job_queue_cli)
cli.add_command(schedule_cli)
cli.add_command(scheduler_cli)
cli.add_command(service_cli)
cli.add_command(cluster_cli)
cli.add_command(workspace_cli_v2)
cli.add_command(experimental_integrations_cli)
cli.add_command(auth_cli)

cli.add_command(anyscale_help)
cli.add_command(compute_config_cli)
cli.add_command(image_cli)

# Commands to interact with the Anyscale API
cli.add_command(anyscale_api)

cli.add_command(log_cli)
cli.add_command(metrics_cli)
cli.add_command(node_cli)
cli.add_command(gpu_cli)
cli.add_command(task_cli)
cli.add_command(actor_cli)
cli.add_command(anyscale_login)
cli.add_command(anyscale_logout)
cli.add_command(machine_pool_cli)
cli.add_command(warm_pool_group)
cli.add_command(service_account_cli)
cli.add_command(resource_quota_cli)
cli.add_command(aggregated_instance_usage_cli)
cli.add_command(user_cli)
cli.add_command(organization_invitation_cli)
cli.add_command(user_group_cli)
cli.add_command(scim_cli)
cli.add_command(policy_cli)
cli.add_command(role_cli)
cli.add_command(role_binding_cli)
cli.add_command(skills_cli)

ALIASES = {
    "h": anyscale_help,
    "schedules": schedule_cli,
    "jobs": job_cli,
    "jq": job_queue_cli,
    "services": service_cli,
    "cluster-compute": compute_config_cli,
    "images": image_cli,
    "sa": service_account_cli,
}


def main() -> Any:
    """Install CLI telemetry, run the CLI, and turn any uncaught exception into a clean error.

    Click handles ClickException and Abort itself, and SystemExit derives from
    BaseException. This handler therefore sees only the exceptions that would
    print a traceback.
    """
    # Patch Click here, not at import, so `import anyscale` never instruments a host
    # process's own Click commands.
    anyscale.telemetry.patch_click()
    try:
        return cli()
    except Exception as e:  # noqa: BLE001
        handle_uncaught_exception(e)


if __name__ == "__main__":
    logger.addHandler(logging.StreamHandler())
    logger.setLevel(os.environ.get("ANYSCALE_LOGLEVEL", "WARN"))
    main()
