import rich_click as click
from flyte.cli import _common as common


@click.command("cluster-config")
@click.argument("cluster_name", type=str)
@click.option(
    "--config-map",
    "config_map",
    type=str,
    default=None,
    help="Only show this ConfigMap (e.g. union-operator, executor, leaseworker, flyte-propeller-config).",
)
@click.option(
    "--key",
    type=str,
    default=None,
    help="Only show this key within the ConfigMap. Requires --config-map.",
)
@click.option(
    "--raw",
    is_flag=True,
    help="Print the selected value(s) unformatted, with no panels — useful for piping. Requires --config-map.",
)
@click.pass_obj
def get_cluster_config(
    cfg: common.CLIConfig,
    cluster_name: str,
    config_map: str | None,
    key: str | None,
    raw: bool,
):
    """Get the tracked ConfigMaps of a cluster.

    Shows the live contents of the ConfigMaps the cluster is running with, read
    from the cluster's dataplane. Values are served verbatim.

    Examples:

        $ flyte get cluster-config my-cluster

        $ flyte get cluster-config my-cluster --config-map union-operator

        $ flyte get cluster-config my-cluster --config-map executor --key config.yaml --raw
    """
    from flyteplugins.union.remote import ClusterConfig

    if key and not config_map:
        raise click.ClickException("--key requires --config-map")
    if raw and not config_map:
        raise click.ClickException("--raw requires --config-map")

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        config = ClusterConfig.get(cluster_name)
    except Exception as e:
        raise click.ClickException(f"Unable to get cluster config: {e}") from e

    config_maps = config.config_maps

    if config_map is not None:
        if config_map not in config_maps:
            # A tracked ConfigMap the cluster could not collect is not simply missing, and the
            # reason ("not found" vs "permission denied") is what tells the two apart.
            reason = config.omitted.get(config_map)
            if reason:
                raise click.ClickException(
                    f"Cluster '{cluster_name}' did not return ConfigMap '{config_map}': {reason}."
                )
            available = ", ".join(config.names) or "none"
            raise click.ClickException(f"Cluster '{cluster_name}' has no ConfigMap '{config_map}'. Found: {available}")
        config_maps = {config_map: config_maps[config_map]}

        if key is not None:
            data = config_maps[config_map]
            if key not in data:
                available = ", ".join(sorted(data)) or "none"
                raise click.ClickException(f"ConfigMap '{config_map}' has no key '{key}'. Found: {available}")
            config_maps = {config_map: {key: data[key]}}

    if not config_maps:
        console.print(f"[yellow]Cluster '{cluster_name}' reported no tracked ConfigMaps.[/yellow]")
        _print_omitted(console, config.omitted)
        return

    if raw:
        for value in config_maps[config_map].values():
            # Deliberately unformatted (no rich console) so output stays pipeable.
            print(value)
        return

    if cfg.output_format in ("json", "json-raw"):
        console.print(common.format(f"Cluster config {cluster_name}", [config], cfg.output_format))
        return

    for name in sorted(config_maps):
        console.print(_render_config_map(name, config_maps[name]))

    if config_map is None:
        # Only on the unfiltered view: with --config-map the user asked about one
        # ConfigMap, and it was found, so the rest are not their concern.
        _print_omitted(console, config.omitted)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def _print_omitted(console, omitted: dict[str, str]) -> None:
    """Report the tracked ConfigMaps the cluster could not return, and why.

    Without this a short list of panels is indistinguishable from a cluster that
    reported everything it has.
    """
    if not omitted:
        return

    listed = ", ".join(f"{name} ({reason})" for name, reason in sorted(omitted.items()))
    console.print(f"[dim]Not collected: {listed}[/dim]")


def _render_config_map(name: str, data: dict[str, str]):
    """Render one ConfigMap as a panel: a kv grid for scalars, sub-panels for blobs."""
    from rich.panel import Panel
    from rich.syntax import Syntax
    from rich.table import Table
    from rich.text import Text

    outer = Table.grid(padding=(0, 0))
    outer.add_column(ratio=1)

    scalars = Table.grid(padding=(0, 2))
    scalars.add_column(style="dim", no_wrap=True)
    scalars.add_column()
    has_scalars = False

    for key in sorted(data):
        value = data[key]
        if "\n" in value.strip():
            continue
        has_scalars = True
        scalars.add_row(key, Text(value) if value else Text("—", style="dim"))

    if has_scalars:
        outer.add_row(scalars)

    for key in sorted(data):
        value = data[key]
        if "\n" not in value.strip():
            continue
        outer.add_row(
            Panel(
                Syntax(value, _lexer_for(key), theme="ansi_dark", background_color="default", word_wrap=True),
                title=f"[bold]{key}[/bold]",
                border_style="dim",
            )
        )

    if not data:
        outer.add_row(Text("empty", style="dim"))

    return Panel(outer, title=f"[bold cyan]{name}[/bold cyan]", border_style="dim")


def _lexer_for(key: str) -> str:
    """Guess a lexer from the ConfigMap key's extension; YAML is the common case."""
    if key.endswith(".json"):
        return "json"
    if key.endswith((".toml", ".ini", ".conf")):
        return "ini"
    return "yaml"
