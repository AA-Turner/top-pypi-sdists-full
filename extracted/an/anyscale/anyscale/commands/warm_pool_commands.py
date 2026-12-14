from datetime import datetime
from typing import List, Optional

import click
import tabulate

import anyscale
from anyscale.cli_logger import BlockLogger
from anyscale.commands import command_examples
from anyscale.commands.doc_metadata import command_metadata, CommandExample, ReleaseStatus
from anyscale.commands.output_format import (
    OUTPUT_FLAG,
    OUTPUT_FLAG_LONG,
    OutputFormat,
    print_output,
)
from anyscale.commands.util import AnyscaleCommand
from anyscale.errors import ApiResponseError, from_api_response_error
from anyscale.util import confirm
from anyscale.warm_pool.models import (
    validate_warm_pool_name,
    WarmPool,
    WarmPoolConfig,
    WarmPoolHost,
)


log = BlockLogger()


_EXAMPLE_POOL = WarmPool(
    id="wp_abcdef",
    name="gpu-pool",
    cloud_id="cld_abcdef",
    cloud_resource_id="cldrsrc_abcdef",
    cloud_resource="vm-primary",
    instance_type="g5.xlarge",
    market="ON_DEMAND",
    idle_timeout_s=600,
    created_at=datetime(2026, 12, 1),
)

_EXAMPLE_HOST = WarmPoolHost(
    state="IDLE",
    launched_at=datetime(2026, 12, 1, 10, 0),
    instance_id="i-0abc123",
    zone="us-east-1a",
    idle_since=datetime(2026, 12, 1, 10, 5),
)


def _output_option(what: str):
    return click.option(
        OUTPUT_FLAG,
        OUTPUT_FLAG_LONG,
        "output_format",
        type=click.Choice(
            [OutputFormat.TEXT.value, OutputFormat.JSON.value, OutputFormat.YAML.value]
        ),
        default=OutputFormat.TEXT.value,
        show_default=True,
        help=f"Output format for the {what}.",
    )


_NAME_OPTION = click.option("-n", "--name", required=True, help="Name of the warm pool.")
_CLOUD_OPTION = click.option(
    "--cloud",
    default=None,
    help="Name of the pool's cloud. Defaults to the workspace's cloud inside a workspace, else "
    "your default cloud.",
)


def _format_pools(pools: List[WarmPool]) -> str:
    rows = [
        [
            pool.name,
            pool.id,
            pool.instance_type,
            str(pool.market),
            pool.cloud_resource or pool.cloud_resource_id,
            ", ".join(pool.zones) or "any",
            pool.idle_timeout_s,
            pool.max_host_age_s if pool.max_host_age_s is not None else "-",
        ]
        for pool in pools
    ]
    return tabulate.tabulate(
        rows,
        headers=[
            "NAME",
            "ID",
            "INSTANCE TYPE",
            "MARKET",
            "CLOUD RESOURCE",
            "ZONES",
            "IDLE TIMEOUT (S)",
            "MAX HOST AGE (S)",
        ],
        tablefmt="plain",
        disable_numparse=True,
    )


def _format_hosts(hosts: List[WarmPoolHost]) -> str:
    rows = [
        [
            host.instance_id or "-",
            str(host.state),
            host.zone or "-",
            host.cluster_id or "-",
            host.launched_at.isoformat(),
            host.idle_since.isoformat() if host.idle_since else "-",
        ]
        for host in hosts
    ]
    return tabulate.tabulate(
        rows,
        headers=["INSTANCE ID", "STATE", "ZONE", "CLUSTER ID", "LAUNCHED AT", "IDLE SINCE"],
        tablefmt="plain",
        disable_numparse=True,
    )


@click.group("warm-pool", help="Manage a cloud's warm pools of host VMs kept between clusters.")
def warm_pool_group() -> None:
    pass


@command_metadata(
    status=ReleaseStatus.BETA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT, OutputFormat.JSON, OutputFormat.YAML],
    examples=[
        CommandExample(
            description="Create a warm pool, or change its limits, from a YAML file.",
            command="anyscale warm-pool apply -f gpu-pool.yaml",
            output_raw=command_examples.WARM_POOL_APPLY_EXAMPLE,
            output_instance=lambda: _EXAMPLE_POOL,
        ),
    ],
    output_schema=WarmPool,
)
@warm_pool_group.command(
    name="apply",
    short_help="Create a warm pool, or change its idle timeout and max host age.",
    cls=AnyscaleCommand,
    is_beta=True,
)
@click.option(
    "-f",
    "--config-file",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Path to a YAML file with the warm pool's settings.",
)
@click.option(
    "--cloud",
    default=None,
    help="Name of the pool's cloud. Overrides the cloud in the config file.",
)
@_output_option("warm pool")
def apply(config_file: str, cloud: Optional[str], output_format: str) -> None:
    """Create a warm pool, or change the idle timeout and max host age of the one that exists.

    The pool's other settings can't change once it exists: delete it and apply it again to
    change them. A limit left out of the file goes back to its default.
    """
    try:
        config = WarmPoolConfig.from_yaml(config_file, **({"cloud": cloud} if cloud else {}))
    except Exception as e:  # noqa: BLE001 - YAML parse and validation errors surface here
        raise click.ClickException(
            f"Failed to load the warm pool from '{config_file}': {e}"
        ) from None
    try:
        with log.spinner(f"Applying warm pool '{config.name}'..."):
            pool = anyscale.warm_pool.apply(config)
    except ApiResponseError as e:
        raise from_api_response_error(e) from None
    except (ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from None
    if output_format != OutputFormat.TEXT.value:
        print_output(pool, output_format)
        return
    log.info(f"Applied warm pool '{pool.name}' ({pool.id}).")


@command_metadata(
    status=ReleaseStatus.BETA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT, OutputFormat.JSON, OutputFormat.YAML],
    examples=[
        CommandExample(
            description="Show a warm pool.",
            command="anyscale warm-pool get -n gpu-pool --cloud my-cloud",
            output_raw=command_examples.WARM_POOL_GET_EXAMPLE,
            output_instance=lambda: _EXAMPLE_POOL,
        ),
    ],
    output_schema=WarmPool,
)
@warm_pool_group.command(
    name="get", short_help="Show a warm pool.", cls=AnyscaleCommand, is_beta=True
)
@_NAME_OPTION
@_CLOUD_OPTION
@_output_option("warm pool")
def get(name: str, cloud: Optional[str], output_format: str) -> None:
    """Show a warm pool's settings."""
    try:
        pool = anyscale.warm_pool.get(name=name, cloud=cloud)
    except ApiResponseError as e:
        raise from_api_response_error(e) from None
    except (ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from None
    if output_format != OutputFormat.TEXT.value:
        print_output(pool, output_format)
        return
    click.echo(_format_pools([pool]))


@command_metadata(
    status=ReleaseStatus.BETA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT, OutputFormat.JSON, OutputFormat.YAML],
    examples=[
        CommandExample(
            description="List a cloud's warm pools.",
            command="anyscale warm-pool list --cloud my-cloud",
            output_raw=command_examples.WARM_POOL_LIST_EXAMPLE,
            output_instance=lambda: [_EXAMPLE_POOL],
        ),
    ],
    output_schema=WarmPool,
)
@warm_pool_group.command(
    name="list", short_help="List a cloud's warm pools.", cls=AnyscaleCommand, is_beta=True
)
@_CLOUD_OPTION
@_output_option("warm pools")
def list_warm_pools(cloud: Optional[str], output_format: str) -> None:
    """List a cloud's warm pools, newest first."""
    try:
        pools = anyscale.warm_pool.list(cloud=cloud)
    except ApiResponseError as e:
        raise from_api_response_error(e) from None
    except (ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from None
    if output_format != OutputFormat.TEXT.value:
        print_output(pools, output_format)
        return
    click.echo(_format_pools(pools) if pools else "No warm pools found.")


@command_metadata(
    status=ReleaseStatus.BETA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT, OutputFormat.JSON, OutputFormat.YAML],
    examples=[
        CommandExample(
            description="List a warm pool's host VMs.",
            command="anyscale warm-pool hosts -n gpu-pool --cloud my-cloud",
            output_raw=command_examples.WARM_POOL_HOSTS_EXAMPLE,
            output_instance=lambda: [_EXAMPLE_HOST],
        ),
    ],
    output_schema=WarmPoolHost,
)
@warm_pool_group.command(
    name="hosts", short_help="List a warm pool's host VMs.", cls=AnyscaleCommand, is_beta=True
)
@_NAME_OPTION
@_CLOUD_OPTION
@_output_option("hosts")
def hosts(name: str, cloud: Optional[str], output_format: str) -> None:
    """List a warm pool's host VMs, oldest first, as the cloud's instance manager has them."""
    try:
        pool_hosts = anyscale.warm_pool.hosts(name=name, cloud=cloud)
    except ApiResponseError as e:
        raise from_api_response_error(e) from None
    except (ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from None
    if output_format != OutputFormat.TEXT.value:
        print_output(pool_hosts, output_format)
        return
    click.echo(_format_hosts(pool_hosts) if pool_hosts else "The warm pool has no hosts.")


@command_metadata(
    status=ReleaseStatus.BETA,
    since="0.0.0",
    output_formats=[OutputFormat.TEXT],
    examples=[
        CommandExample(
            description="Delete a warm pool.",
            command="anyscale warm-pool delete -n gpu-pool --cloud my-cloud -y",
            output_raw=command_examples.WARM_POOL_DELETE_EXAMPLE,
        ),
    ],
)
@warm_pool_group.command(
    name="delete", short_help="Delete a warm pool.", cls=AnyscaleCommand, is_beta=True
)
@_NAME_OPTION
@_CLOUD_OPTION
@click.option("--yes", "-y", is_flag=True, default=False, help="Skip asking for confirmation.")
def delete(name: str, cloud: Optional[str], yes: bool) -> None:
    """Delete a warm pool. Its idle hosts are terminated, and busy ones once their node ends."""
    try:
        validate_warm_pool_name(name)
    except ValueError as e:
        raise click.ClickException(str(e)) from None
    confirm(
        f"Delete warm pool '{name}'? Its idle hosts are terminated now, and busy ones once "
        "their node ends.",
        yes,
    )
    try:
        anyscale.warm_pool.delete(name=name, cloud=cloud)
    except ApiResponseError as e:
        raise from_api_response_error(e) from None
    except (ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from None
    log.info(f"Deleted warm pool '{name}'.")
