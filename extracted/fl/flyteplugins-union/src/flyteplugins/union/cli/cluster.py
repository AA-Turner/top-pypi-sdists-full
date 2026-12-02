from __future__ import annotations

from typing import TYPE_CHECKING

import rich_click as click
from flyte.cli import _common as common

from flyteplugins.union.utils._format import rows_for_format

if TYPE_CHECKING:
    from flyteplugins.union.remote import Cluster


@click.command("cluster")
@click.argument("name", type=str)
@click.option("--pool", "cluster_pool_name", type=str, default="", help="Cluster pool to associate the cluster with.")
@click.pass_obj
def create_cluster(cfg: common.CLIConfig, name: str, cluster_pool_name: str):
    """Register a new cluster.

    The cluster also gets an implicit queue of the same name, in the same pool,
    routing to it and nothing else. The cluster owns that name: `flyte create
    queue` is rejected for it, and the queue's clusters/pool can no longer be
    edited directly. The name 'default' is reserved and cannot be used.

    Without --pool the cluster joins the reserved pool named 'default'; any
    other pool must already exist and be live. When the default pool has been
    deleted, --pool is required — name a pool or undelete the default pool.

    Examples:

        $ flyte create cluster my-cluster

        $ flyte create cluster my-cluster --pool my-pool
    """
    from flyteplugins.union.remote import Cluster

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        Cluster.create(name, cluster_pool_name=cluster_pool_name)
        console.print(f"[green]✓[/green] Successfully created cluster: [cyan]{name}[/cyan]")
    except Exception as e:
        raise click.ClickException(f"Unable to create cluster: {e}") from e


@click.command("cluster")
@click.argument("name", type=str)
@click.option("--pool", "cluster_pool_name", type=str, default="", help="Cluster pool to move the cluster to.")
@click.option("--drain", is_flag=True, help="Begin draining the cluster (it stops receiving new work)")
@click.option("--activate", is_flag=True, help="Re-activate a draining or drained cluster")
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def update_cluster(
    cfg: common.CLIConfig,
    name: str,
    cluster_pool_name: str,
    drain: bool,
    activate: bool,
    yes: bool,
):
    """Update a cluster: drain it, re-activate it, or move it to another pool.

    Use --drain to begin draining: the cluster stops receiving new work while
    work already on it keeps running, and its co-named implicit queue is set to
    draining with it (a queue already deleted on its own is left as is).
    Draining requires that no apps are assigned to the cluster and that no
    other queue explicitly pins it. The drain completes asynchronously — watch
    `flyte get cluster NAME` until the drain state reaches 'drained'. To take
    a cluster out of service without waiting for its work, use
    `flyte delete cluster` instead.

    Use --activate to re-activate a draining or drained cluster. Its co-named
    queue is activated with it — even when the queue had been drained on its
    own — but a queue deleted on its own stays deleted (`flyte undelete queue`
    brings it back). A deleting or deleted cluster cannot be drained or
    activated.

    Use --pool to move the cluster to a different cluster pool. The target pool
    must already exist, be live, and differ from the cluster's current one. The
    cluster's co-named implicit queue moves along with it, so that queue must be
    drained first. Any other live queue pinning this cluster blocks the move and
    has to be unpinned; already-deleted ones don't block it.

    Examples:

        $ flyte update cluster my-cluster --drain

        $ flyte update cluster my-cluster --activate

    Moving a cluster to another pool:

        $ flyte update queue my-cluster --drain    # wait for status 'drained'

        $ flyte update cluster my-cluster --pool my-pool

        $ flyte update queue my-cluster --activate
    """
    from flyteplugins.union.remote import Cluster

    chosen = [
        flag for flag, on in (("--pool", bool(cluster_pool_name)), ("--drain", drain), ("--activate", activate)) if on
    ]
    if len(chosen) != 1:
        raise click.ClickException("Specify exactly one of --pool, --drain or --activate")

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        if drain:
            Cluster.drain(name)
            console.print(f"[green]✓[/green] Cluster [cyan]{name}[/cyan] is now draining")
            console.print(f"[dim]Watch its drain state with:[/dim] flyte get cluster {name}")
        elif activate:
            Cluster.activate(name)
            console.print(f"[green]✓[/green] Cluster [cyan]{name}[/cyan] is now active")
            console.print(
                "[dim]Its co-named queue is activated with it, unless that queue was deleted on its own.[/dim]"
            )
        else:
            if not yes:
                console.print(
                    f"[yellow]⚠ Warning:[/yellow] moving cluster '{name}' to another pool changes the object store "
                    "and secret store its workloads use, and can break in-flight runs on this cluster."
                )
                click.confirm(
                    f"Are you sure you want to move cluster '{name}' to pool '{cluster_pool_name}' in org '{cfg.org}'?",
                    abort=True,
                )
            Cluster.update(name, cluster_pool_name=cluster_pool_name)
            console.print(
                f"[green]✓[/green] Successfully moved cluster [cyan]{name}[/cyan] "
                f"to pool: [cyan]{cluster_pool_name}[/cyan]"
            )
    except click.Abort:
        raise
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Unable to update cluster: {e}") from e


@click.command("cluster")
@click.argument("name", type=str)
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def delete_cluster(cfg: common.CLIConfig, name: str, yes: bool):
    """Delete a cluster.

    A cluster can be deleted from any live state. A drained cluster — already
    confirmed empty — is soft-deleted right away. An active or draining
    cluster enters the 'deleting' state instead: it stops receiving work, its
    workers are disconnected, and its running work is rescheduled on other
    clusters, after which it becomes 'deleted'. Deletion does not wait for
    running work and cannot be cancelled; pods left on the dataplane are your
    responsibility to clean up. To let running work finish first, drain the
    cluster and wait for 'drained' before deleting.

    The delete is a soft delete: the cluster stops being routed to and drops out
    of the `flyte get cluster` listing (fetching it by name still works and
    shows when it was deleted), but it keeps its name reserved — creating a
    cluster with the same name is rejected until it is restored with
    `flyte undelete cluster`.

    The cluster's co-named implicit queue is deleted with it, whatever state
    that queue is in (one already deleted on its own is left as is). Any other
    live queue that pins this cluster blocks the delete and has to be unpinned
    first; already-deleted queues do not block it, but can only be undeleted
    once the cluster is. Apps assigned to the cluster are neither evicted nor
    reassigned — their pods on the dataplane are yours to clean up too.

    Examples:

        $ flyte delete cluster my-cluster

        $ flyte delete cluster my-cluster --yes
    """
    from flyteplugins.union.remote import Cluster

    cfg.init(project="", domain="")
    console = common.get_console()

    if not yes:
        console.print(
            f"[yellow]⚠ Warning:[/yellow] deleting '{name}' does not wait for running work: work still on the "
            "cluster is rescheduled elsewhere, its workers are disconnected, and the deletion cannot be "
            "cancelled. Apps assigned to the cluster are not evicted — their pods are left on the dataplane."
        )
        click.confirm(f"Are you sure you want to delete cluster '{name}' in org '{cfg.org}'?", abort=True)

    try:
        cluster = Cluster.delete(name)
        if cluster.drain_state == "deleting":
            console.print(f"[green]✓[/green] Cluster [cyan]{name}[/cyan] is now deleting")
            console.print(
                "[dim]It becomes 'deleted' once its remaining work is cleaned up; "
                f"watch it with:[/dim] flyte get cluster {name}"
            )
        else:
            console.print(f"[green]✓[/green] Successfully deleted cluster: [cyan]{name}[/cyan]")
        console.print("[dim]Restore it with:[/dim] flyte undelete cluster " + name)
    except Exception as e:
        raise click.ClickException(f"Unable to delete cluster: {e}") from e


@click.command("cluster")
@click.argument("name", type=str)
@click.pass_obj
def undelete_cluster(cfg: common.CLIConfig, name: str):
    """Restore a soft-deleted cluster.

    The cluster comes back with the spec, status and pool it had when it was
    deleted, always in the 'drained' state — activate it to let it accept work
    again. Its co-named implicit queue, if deleted, is restored with it, also
    drained, and activating the cluster then activates the queue too. The queue
    is restored even if it had been deleted on its own before the cluster was:
    while the cluster is deleted, undeleting the cluster is the only way to
    bring that queue back, since `flyte undelete queue` refuses a queue whose
    cluster is gone. A co-named queue still 'deleting' is not touched — it
    finishes deleting on its own. A cluster that is still 'deleting' cannot be
    undeleted either; its deletion has to finish first. List the clusters
    eligible for this with `flyte get cluster --deleted`.

    The cluster's pool must not itself be deleted; undelete the pool first.

    Examples:

        $ flyte get cluster --deleted

        $ flyte undelete cluster my-cluster

        $ flyte update cluster my-cluster --activate
    """
    from flyteplugins.union.remote import Cluster

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        cluster = Cluster.undelete(name)
        console.print(f"[green]✓[/green] Successfully restored cluster: [cyan]{name}[/cyan]")
        console.print(common.format(f"Cluster {name}", [cluster], "json"))
        console.print(
            "[dim]The cluster is drained; activate it with:[/dim] flyte update cluster " + name + " --activate"
        )
    except Exception as e:
        raise click.ClickException(f"Unable to undelete cluster: {e}") from e


@click.command("cluster")
@click.argument("name", type=str, required=False)
@click.option("--limit", type=int, default=100, help="Maximum number of clusters to return.")
@click.option(
    "--deleted",
    is_flag=True,
    help="List only soft-deleted clusters (candidates for 'flyte undelete cluster'). Cannot be combined with NAME.",
)
@click.pass_obj
def get_cluster(cfg: common.CLIConfig, name: str | None, limit: int, deleted: bool):
    """Get a cluster or list all clusters.

    If NAME is provided, fetch that specific cluster and render a detailed view.
    Otherwise list all clusters.

    Deleted clusters are hidden from the listing by default; --deleted lists
    them instead, which is how you find a cluster to pass to
    `flyte undelete cluster`. Fetching a cluster by NAME returns it even when
    deleted, showing its deletion time.

    Examples:

        $ flyte get cluster

        $ flyte get cluster my-cluster

        $ flyte get cluster --deleted
    """
    from flyteplugins.union.remote import Cluster

    if deleted and name:
        # --deleted filters the listing; a named GetCluster returns the cluster
        # whether it is deleted or not, so the flag adds nothing there.
        raise click.ClickException("--deleted lists deleted clusters and cannot be combined with a cluster NAME")

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        if name:
            cluster = Cluster.get(name)
            if cfg.output_format in ("json", "json-raw"):
                console.print(common.format(f"Cluster {name}", [cluster], cfg.output_format))
            else:
                console.print(_render_cluster_detail(cluster))
            return

        clusters = list(Cluster.listall(limit=limit, deleted=deleted))
        if not clusters:
            console.print(f"[yellow]No {'deleted ' if deleted else ''}clusters found.[/yellow]")
            return
        if deleted:
            # A deleted cluster's enabled/disabled state is beside the point — it
            # is not routed to either way, so keep them in one table.
            console.print(
                common.format("Deleted Clusters", rows_for_format(clusters, cfg.output_format), cfg.output_format)
            )
            return
        enabled = [c for c in clusters if c.state == "enabled"]
        disabled = [c for c in clusters if c.state != "enabled"]
        if enabled:
            console.print(
                common.format("Enabled Clusters", rows_for_format(enabled, cfg.output_format), cfg.output_format)
            )
        if disabled:
            if enabled:
                console.print()
            console.print(
                common.format("Disabled Clusters", rows_for_format(disabled, cfg.output_format), cfg.output_format)
            )
    except Exception as e:
        raise click.ClickException(f"Unable to get clusters: {e}") from e


# ---------------------------------------------------------------------------
# Detailed single-cluster rendering
# ---------------------------------------------------------------------------


def _render_cluster_detail(cluster: Cluster):
    """Render a multi-section Panel for a single cluster."""
    from rich.panel import Panel
    from rich.table import Table

    outer = Table.grid(padding=(0, 0))
    outer.add_column(ratio=1)

    # ``Cluster.state`` (enabled/disabled) is deprecated in favor of the drain
    # lifecycle, so the detail view shows only ``drain``.
    state_fields = [
        ("drain", "drain_display"),
        ("generation", "_drain_generation"),
    ]
    if cluster.is_deleted:
        state_fields.append(("deleted at", "deleted_at"))
    if cluster.drain_status.HasField("workloads"):
        state_fields.extend([("runs", "_runs_drain_status"), ("apps", "_apps_drain_status")])
    state_fields.extend([("health", "health_display"), ("unhealthy reasons", "_unhealthy_reasons_str")])

    identity_fields = [("name", "name"), ("organization", "organization"), ("pool", "pool")]
    if cluster.has_authorship:
        # Only when readable: pre-authorship clusters carry nothing, and a
        # subject-only identity renders as nothing — see remote._authorship.
        identity_fields.extend([("created by", "created_by"), ("updated by", "updated_by")])

    sections = [
        (
            "Identity",
            _kv_table(cluster, identity_fields),
        ),
        (
            "State",
            _kv_table(cluster, state_fields),
        ),
        (
            "Cloud",
            _kv_table(
                cluster,
                [
                    ("host", "cloud_host_name"),
                    ("storage", "storage_type"),
                    ("bucket", "bucket_name"),
                    ("region", "bucket_region"),
                    ("metadata prefix", "metadata_bucket_prefix"),
                    ("gcp project", "gcp_project_id"),
                    ("user role", "user_role"),
                    ("operator app", "operator_app_id"),
                ],
                skip_empty=True,
            ),
        ),
        (
            "Config",
            _kv_table(
                cluster,
                [
                    ("assigned", "assigned_config_id"),
                    ("synced", "synced_config_id"),
                    ("synced at", "synced_at"),
                    ("drift", "_drift_display"),
                ],
                skip_empty=True,
            ),
        ),
        (
            "Capacity",
            _kv_table(cluster, [("resources", "capacity"), ("ingress (dataplane)", "dataplane_ingress_enabled")]),
        ),
        (
            "Deployment",
            _kv_table(
                cluster,
                [
                    ("helm chart", "helm_chart_version"),
                    ("helm app", "helm_app_version"),
                    ("build version", "build_version"),
                    ("git branch", "git_branch"),
                    ("build time", "build_time"),
                ],
                skip_empty=True,
            ),
        ),
        (
            "Tunnel",
            _kv_table(
                cluster,
                [("status", "tunnel_status_display"), ("public url", "tunnel_url")],
                skip_empty=True,
            ),
        ),
    ]

    for title, body in sections:
        if body is None:
            continue
        outer.add_row(Panel(body, title=f"[bold]{title}[/bold]", border_style="dim"))

    if cluster.queues:
        outer.add_row(_render_queues_panel(cluster.queues))

    return outer


def _kv_table(cluster: Cluster, fields: list[tuple[str, str]], *, skip_empty: bool = False):
    """Render label / value rows. Returns None when skip_empty and every value is empty."""
    from rich.table import Table
    from rich.text import Text

    rows = []
    for label, accessor in fields:
        value = _accessor(cluster, accessor)
        if skip_empty and not value and value is not False:
            continue
        rows.append((label, value))

    if not rows:
        return None

    t = Table.grid(padding=(0, 2))
    t.add_column(style="dim", no_wrap=True)
    t.add_column()
    for label, value in rows:
        t.add_row(label, Text.from_markup(str(value)) if value != "" else Text("—", style="dim"))
    return t


def _accessor(cluster: Cluster, name: str):
    """Pull a property/value from the cluster, or compute a small helper string."""
    if name == "_unhealthy_reasons_str":
        return "; ".join(cluster.unhealthy_reasons) if cluster.unhealthy_reasons else ""
    if name == "_drain_generation":
        return cluster.drain_status.generation
    if name == "_runs_drain_status":
        return _workload_drain_display(cluster.drain_status.workloads.runs)
    if name == "_apps_drain_status":
        return _workload_drain_display(cluster.drain_status.workloads.apps)
    if name == "_drift_display":
        if not cluster.assigned_config_id:
            return ""
        return "[bright_red]drifted[/bright_red]" if cluster.config_drift else "[green]in sync[/green]"
    return getattr(cluster, name)


def _workload_drain_display(status) -> str:
    """Format one workload's drain flag and last report timestamp."""
    state = "drained" if status.drained else "pending"
    reported_at = status.reported_at.ToDatetime().isoformat() if status.HasField("reported_at") else "—"
    return f"{state} ({reported_at})"


def _render_queues_panel(queues: list[dict]):
    """Render the cluster's bound queues as a small panel."""
    from rich.panel import Panel
    from rich.table import Table

    t = Table.grid(padding=(0, 2))
    t.add_column(style="dim", no_wrap=True)
    t.add_column()
    for q in queues:
        scope_parts = [s for s in (q.get("project"), q.get("domain")) if s]
        scope = "/".join(scope_parts) if scope_parts else "—"
        t.add_row(q["name"], scope)

    return Panel(t, title=f"[bold]Queues ({len(queues)})[/bold]", border_style="dim")
