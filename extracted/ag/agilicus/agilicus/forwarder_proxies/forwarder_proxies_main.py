import click

from agilicus.command_helpers import Command
from ..output.table import output_entry
from . import forwarder_proxies

cmd = Command()


@cmd.command(name="add-forwarder-proxy")
@click.option(
    "--name",
    default=None,
    help="Name of the forwarder proxy (auto-generated if omitted)",
)
@click.option(
    "--forwarding-mode",
    type=click.Choice(
        list(forwarder_proxies.PROXY_FORWARDING_MODES), case_sensitive=False
    ),
    default="proxy",
    help="Forwarding mode: proxy (HTTP CONNECT) or sni",
)
@click.option("--connector-id", default=None, help="Source connector ID")
@click.option("--bind-address", default=None, help="Local bind IP address")
@click.option(
    "--source-port",
    default=None,
    help="Local port or port range (e.g. 8080 or 8080-8082)",
)
@click.option("--port", type=int, default=None, help="Local listen port")
@click.option(
    "--resource-group-ids",
    multiple=True,
    default=None,
    help="Resource group IDs (repeatable or comma-separated)",
)
@click.option(
    "--allow-unauthenticated-clients/--disallow-unauthenticated-clients",
    is_flag=True,
    default=True,
    help="Allow unauthenticated requests falling back to connector identity",
)
@click.option("--protocol", default="tcp", help="Protocol (default: tcp)")
@click.option("--org-id", default=None)
@click.pass_context
def add_forwarder_proxy(ctx, **kwargs):
    result = forwarder_proxies.add_forwarder_proxy(ctx, **kwargs)
    output_entry(ctx, result.to_dict())


@cmd.command(name="list-forwarder-proxies")
@click.option("--org-id", default=None)
@click.option("--limit", type=int, default=500)
@click.option("--connector-id", default=None, help="Filter by source connector ID")
@click.option(
    "--forwarding-mode",
    type=click.Choice(
        list(forwarder_proxies.PROXY_FORWARDING_MODES), case_sensitive=False
    ),
    multiple=True,
    default=None,
    help="Filter by forwarding mode (proxy or sni)",
)
@click.option("--includes-any-label", type=str, multiple=True, default=None)
@click.option("--has-label", type=bool, default=None)
@click.option(
    "--expand-networks",
    is_flag=True,
    default=None,
    help="Include expanded application services / network definitions",
)
@click.pass_context
def list_forwarder_proxies(ctx, **kwargs):
    results = forwarder_proxies.list_forwarder_proxies(ctx, **kwargs)
    table = forwarder_proxies.format_forwarder_proxies_as_text(ctx, results)
    print(table)


@cmd.command(name="update-forwarder-proxy")
@click.argument("id")
@click.option("--org-id", default=None)
@click.option("--name", default=None)
@click.option(
    "--forwarding-mode",
    type=click.Choice(
        list(forwarder_proxies.PROXY_FORWARDING_MODES), case_sensitive=False
    ),
    default=None,
    help="Forwarding mode: proxy or sni",
)
@click.option("--connector-id", default=None, help="Source connector ID")
@click.option("--bind-address", default=None, help="Local bind IP address")
@click.option(
    "--source-port",
    default=None,
    help="Local port or port range (empty string clears override)",
)
@click.option("--port", type=int, default=None, help="Local listen port")
@click.option(
    "--resource-group-ids",
    multiple=True,
    default=None,
    help="Resource group IDs (repeatable or comma-separated)",
)
@click.option(
    "--allow-unauthenticated-clients/--disallow-unauthenticated-clients",
    is_flag=True,
    default=None,
    help="Allow/disallow unauthenticated requests",
)
@click.option("--protocol", default=None)
@click.pass_context
def update_forwarder_proxy(ctx, id, **kwargs):
    result = forwarder_proxies.update_forwarder_proxy(ctx, id, **kwargs)
    output_entry(ctx, result.to_dict())


@cmd.command(name="delete-forwarder-proxy")
@click.argument("id")
@click.option("--org-id", default=None)
@click.pass_context
def delete_forwarder_proxy(ctx, id, **kwargs):
    forwarder_proxies.delete_forwarder_proxy(ctx, id, **kwargs)


def add_commands(cli):
    cmd.add_to_cli(cli)
