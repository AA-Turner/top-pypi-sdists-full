from __future__ import annotations

from typing import TYPE_CHECKING

import rich_click as click
import yaml as _yaml
from flyte.cli import _common as common

from flyteplugins.union.cli import edit_with_retry
from flyteplugins.union.utils._cluster_pool import SECRET_STORE_TYPES
from flyteplugins.union.utils._format import rows_for_format

if TYPE_CHECKING:
    from flyteplugins.union.remote import ClusterPool

# A cluster pool is the configuration shared by its member clusters: an object
# store, a secret store, and (optionally) an image registry.
_KEY_HELP = """\
# Cluster pool configuration. A pool is the config shared by its member clusters.
#
# Keys:
#   name                              (required)  pool name
#   member_clusters                               list of cluster names in the pool
#                                                 (add-only here; to move a cluster
#                                                 use 'flyte update cluster --pool')
#   config.object_store_ref.uri       (required)  e.g. s3://my-bucket/prefix
#   config.object_store_ref.endpoint              optional custom endpoint
#   config.secret_store.type          (required)  one of the types listed below
#   config.secret_store.locator                   optional path / identifier
#   config.image_registry.locator                 optional, e.g. public.ecr.aws/abc123
#
# Valid config.secret_store.type values:
"""


def _template_comment() -> str:
    comment = _KEY_HELP
    for t in SECRET_STORE_TYPES:
        comment += f"#   - {t}\n"
    return comment + "\n"


def _new_pool_yaml(name: str) -> str:
    """Generate a commented YAML template for creating a new cluster pool."""
    data = {
        "name": name,
        "member_clusters": [],
        "config": {
            "object_store_ref": {"uri": "s3://my-bucket/prefix", "endpoint": ""},
            "secret_store": {"type": SECRET_STORE_TYPES[0], "locator": ""},
            "image_registry": {"locator": ""},
        },
    }
    body = _yaml.safe_dump(data, default_flow_style=False, sort_keys=False)
    return _template_comment() + body


def _pool_to_yaml(pool: ClusterPool) -> str:
    """Serialize an existing pool to YAML for interactive editing."""
    data = {
        "name": pool.name,
        "member_clusters": pool.member_clusters,
        "config": {
            "object_store_ref": {"uri": pool.object_store_uri, "endpoint": pool.object_store_endpoint},
            "secret_store": {"type": pool.secret_store_type, "locator": pool.secret_store_locator},
            "image_registry": {"locator": pool.image_registry},
        },
    }
    body = _yaml.safe_dump(data, default_flow_style=False, sort_keys=False)
    return _template_comment() + body


def _kwargs_from_yaml(data: dict) -> dict:
    """Extract ClusterPool.create/update kwargs from parsed YAML."""
    config = data.get("config") or {}
    object_store = config.get("object_store_ref") or {}
    secret_store = config.get("secret_store") or {}
    image_registry = config.get("image_registry") or {}

    uri = object_store.get("uri")
    if not uri:
        raise click.ClickException("config.object_store_ref.uri is required.")
    secret_type = secret_store.get("type")
    if not secret_type:
        raise click.ClickException("config.secret_store.type is required.")

    return {
        "object_store_uri": uri,
        "object_store_endpoint": object_store.get("endpoint", ""),
        "secret_store_type": secret_type,
        "secret_store_locator": secret_store.get("locator", ""),
        "image_registry": image_registry.get("locator", ""),
        "member_clusters": data.get("member_clusters") or [],
    }


@click.command("cluster-pool")
@click.argument("name", type=str)
@click.option("--file", "file_path", type=click.Path(exists=True), default=None, help="Create pool from a YAML file")
@click.option("--edit", "edit_mode", is_flag=True, help="Open an editor to configure the pool before creating")
@click.pass_obj
def create_cluster_pool(cfg: common.CLIConfig, name: str, file_path: str | None, edit_mode: bool):
    """Create a cluster pool.

    A cluster pool holds the object store / secret store / image registry config
    shared by its member clusters. Requires --file or --edit to supply the config.

    Examples:

        $ flyte create cluster-pool my-pool --edit

        $ flyte create cluster-pool my-pool --file pool.yaml
    """
    from flyteplugins.union.remote import ClusterPool

    if not file_path and not edit_mode:
        raise click.ClickException("Must specify --file or --edit to configure the cluster pool.")

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        if file_path:
            with open(file_path) as f:
                data = _yaml.safe_load(f.read())
            ClusterPool.create(data["name"], **_kwargs_from_yaml(data))
            console.print(f"[green]✓[/green] Successfully created cluster pool: [cyan]{data['name']}[/cyan]")
        else:

            def _apply(edited_yaml):
                data = _yaml.safe_load(edited_yaml)
                ClusterPool.create(data["name"], **_kwargs_from_yaml(data))
                return data["name"]

            pool_name = edit_with_retry(_new_pool_yaml(name), _apply, console=console, noun="cluster pool")
            if pool_name is None:
                return
            console.print(f"[green]✓[/green] Successfully created cluster pool: [cyan]{pool_name}[/cyan]")
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Unable to create cluster pool: {e}") from e


@click.command("cluster-pool")
@click.argument("name", type=str, required=False)
@click.option("--limit", type=int, default=100, help="Maximum number of cluster pools to list")
@click.option(
    "--deleted",
    is_flag=True,
    help=(
        "List only soft-deleted cluster pools (candidates for 'flyte undelete cluster-pool'). "
        "Cannot be combined with NAME."
    ),
)
@click.pass_obj
def get_cluster_pool(cfg: common.CLIConfig, name: str | None, limit: int, deleted: bool):
    """Get or list cluster pools.

    If NAME is provided, gets a specific pool. Otherwise, lists all pools.

    Deleted pools are hidden by default; --deleted lists them instead, which is
    how you find a pool to pass to `flyte undelete cluster-pool`.

    Examples:

        $ flyte get cluster-pool

        $ flyte get cluster-pool my-pool

        $ flyte get cluster-pool --deleted
    """
    from flyteplugins.union.remote import ClusterPool

    if deleted and name:
        # Get never returns a soft-deleted pool, so a name + --deleted
        # combination could only ever come back empty.
        raise click.ClickException("--deleted lists deleted cluster pools and cannot be combined with a pool NAME")

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        if name:
            pool = ClusterPool.get(name)
            if cfg.output_format in ("json", "json-raw"):
                console.print(common.format(f"Cluster pool {name}", [pool], cfg.output_format))
            else:
                console.print(_render_pool_detail(pool))
        else:
            pools = list(ClusterPool.listall(limit=limit, deleted=deleted))
            if not pools:
                console.print(f"[yellow]No {'deleted ' if deleted else ''}cluster pools found.[/yellow]")
                return
            console.print(
                common.format(
                    "Deleted Cluster Pools" if deleted else "Cluster Pools",
                    rows_for_format(pools, cfg.output_format),
                    cfg.output_format,
                )
            )
    except Exception as e:
        raise click.ClickException(f"Unable to get cluster pool(s): {e}") from e


# ---------------------------------------------------------------------------
# Detailed single-pool rendering
# ---------------------------------------------------------------------------


def _render_pool_detail(pool: ClusterPool):
    """Render a multi-section Panel for a single cluster pool, including its config."""
    from rich.panel import Panel
    from rich.table import Table

    outer = Table.grid(padding=(0, 0))
    outer.add_column(ratio=1)

    sections = [
        (
            "Identity",
            # authorship_rows() is empty when nothing readable was returned.
            _kv_table([("name", pool.name), ("organization", pool.organization), *pool.authorship_rows()]),
        ),
        (
            "Members",
            _kv_table([("clusters", ", ".join(pool.member_clusters) or "—")]),
        ),
        (
            "Config",
            _kv_table(
                [
                    ("object store", pool.object_store_uri),
                    ("object store endpoint", pool.object_store_endpoint),
                    ("secret store", pool.secret_store_type),
                    ("secret store locator", pool.secret_store_locator),
                    ("image registry", pool.image_registry),
                ],
                skip_empty=True,
            ),
        ),
    ]

    for title, body in sections:
        if body is None:
            continue
        outer.add_row(Panel(body, title=f"[bold]{title}[/bold]", border_style="dim"))

    return outer


def _kv_table(rows: list[tuple[str, str]], *, skip_empty: bool = False):
    """Render label / value rows. Returns None when skip_empty and every value is empty."""
    from rich.table import Table
    from rich.text import Text

    rows = [(label, value) for label, value in rows if not (skip_empty and not value)]
    if not rows:
        return None

    t = Table.grid(padding=(0, 2))
    t.add_column(style="dim", no_wrap=True)
    t.add_column()
    for label, value in rows:
        t.add_row(label, Text.from_markup(str(value)) if value != "" else Text("—", style="dim"))
    return t


@click.command("cluster-pool")
@click.argument("name", type=str)
@click.pass_obj
def update_cluster_pool(cfg: common.CLIConfig, name: str):
    """Update a cluster pool interactively.

    Opens the pool in your $EDITOR as YAML. Save and close to apply changes.

    Examples:

        $ flyte update cluster-pool my-pool
    """
    from flyteplugins.union.remote import ClusterPool

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        pool = ClusterPool.get(name)
    except Exception as e:
        raise click.ClickException(f"Unable to get cluster pool '{name}': {e}") from e

    def _apply(edited_yaml):
        data = _yaml.safe_load(edited_yaml)
        ClusterPool.update(name, **_kwargs_from_yaml(data))

    result = edit_with_retry(_pool_to_yaml(pool), _apply, console=console, noun="cluster pool")
    if result is not None:
        console.print(f"[green]✓[/green] Successfully updated cluster pool: [cyan]{name}[/cyan]")


@click.command("cluster-pool")
@click.argument("name", type=str)
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def delete_cluster_pool(cfg: common.CLIConfig, name: str, yes: bool):
    """Delete a cluster pool.

    The delete is a soft delete: the pool drops out of `flyte get cluster-pool`
    and can no longer be assigned to clusters or queues, but it keeps its name
    reserved — creating a pool with the same name is rejected until it is
    restored with `flyte undelete cluster-pool`.

    The pool must be empty: no live member clusters and no live queues assigned
    to it. Clusters and queues that are themselves deleted do not block it, but
    neither can be undeleted until the pool is. The pool holding the
    organization's 'default' queue follows the same rules: deleting it requires
    draining and deleting that queue first, and while the default pool is
    deleted, `flyte create cluster` without --pool is rejected instead of
    falling back to it.

    Examples:

        $ flyte delete cluster-pool my-pool

        $ flyte delete cluster-pool my-pool --yes
    """
    from flyteplugins.union.remote import ClusterPool

    cfg.init(project="", domain="")
    console = common.get_console()

    if not yes:
        click.confirm(f"Are you sure you want to delete cluster pool '{name}' in org '{cfg.org}'?", abort=True)

    try:
        ClusterPool.delete(name)
        console.print(f"[green]✓[/green] Successfully deleted cluster pool: [cyan]{name}[/cyan]")
        console.print("[dim]Restore it with:[/dim] flyte undelete cluster-pool " + name)
    except Exception as e:
        raise click.ClickException(f"Unable to delete cluster pool: {e}") from e


@click.command("cluster-pool")
@click.argument("name", type=str)
@click.pass_obj
def undelete_cluster_pool(cfg: common.CLIConfig, name: str):
    """Restore a soft-deleted cluster pool.

    The pool comes back with the config it had when it was deleted. Queues and
    clusters that were deleted while assigned to it stay deleted and can now be
    undeleted too. List the pools eligible for this with
    `flyte get cluster-pool --deleted`.

    Examples:

        $ flyte get cluster-pool --deleted

        $ flyte undelete cluster-pool my-pool
    """
    from flyteplugins.union.remote import ClusterPool

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        pool = ClusterPool.undelete(name)
        console.print(f"[green]✓[/green] Successfully restored cluster pool: [cyan]{name}[/cyan]")
        console.print(common.format(f"Cluster pool {name}", [pool], "json"))
    except Exception as e:
        raise click.ClickException(f"Unable to undelete cluster pool: {e}") from e
