"""``flyte create|get|update|delete sandbox-pool`` and ``flyte create sandbox-template``: the nodes that run
an organization's sandboxes in a cluster pool, and the template their session disks are copied from."""

from __future__ import annotations

from typing import Optional

import rich_click as click
from flyte.cli import _common as common

from flyteplugins.union.utils._sandbox_pool import DEFAULT_RUNTIME, RUNTIMES

_RUNTIME = click.Choice(RUNTIMES, case_sensitive=False)

_TEMPLATE_HELP = (
    "The template session disks are copied from: NAME (its latest version) or NAME:VERSION, an artifact "
    "`flyte create sandbox-template` published in the project and domain."
)


def _flags(cluster_pool: str, runtime: Optional[str], project: Optional[str], domain: Optional[str]) -> str:
    """The flags naming this pool (and its template's project and domain, if given) for a hint."""
    flags = f"--cluster-pool {cluster_pool}"
    if runtime and runtime.lower() != DEFAULT_RUNTIME:
        flags += f" --runtime {runtime.lower()}"
    if project:
        flags += f" -p {project}"
    if domain:
        flags += f" -d {domain}"
    return flags


def _error(
    verb: str,
    cluster_pool: str,
    e: Exception,
    runtime: Optional[str] = None,
    project: Optional[str] = None,
    domain: Optional[str] = None,
) -> click.ClickException:
    from connectrpc.code import Code
    from connectrpc.errors import ConnectError

    from flyteplugins.union.remote._sandbox_pool import SandboxPoolExistsError, SandboxPoolNotFoundError

    message = str(e)
    flags = _flags(cluster_pool, runtime, project, domain)
    if isinstance(e, SandboxPoolExistsError):
        message += f". Change it with: flyte update sandbox-pool {flags}"
    elif isinstance(e, SandboxPoolNotFoundError) and verb in ("get", "update"):
        message += f". Create one with: flyte create sandbox-pool {flags} --template NAME"
    elif isinstance(e, ConnectError) and e.code == Code.UNIMPLEMENTED and "pool was set" not in message:
        # A failure after the pool was set (its prewarm, say) is reported as the server words it.
        message = "this control plane does not serve sandbox pools yet"
    return click.ClickException(f"Unable to {verb} sandbox pool: {message}")


def _summary(pool) -> str:
    where = f"[cyan]{pool.runtime}[/cyan] in cluster pool [cyan]{pool.cluster_pool}[/cyan]"
    parts = [
        f"template volume {pool.template_volume or '—'}",
        f"concurrency {pool.concurrency or 'default'}",
        f"max replicas {pool.max_replicas or 'default'}",
        f"{pool.replicas if pool.prewarm is not None else '—'} warm",
    ]
    return f"{where}: {', '.join(parts)}"


@click.command("sandbox-template", cls=common.CommandBase)
@click.option("--cluster-pool", required=True, help="The cluster pool whose sandbox pools will use the template.")
@click.option(
    "--queue",
    default=None,
    help="The queue of the cluster pool to run on. Default: an active queue of the pool the project can use.",
)
@click.option(
    "--force",
    is_flag=True,
    help=(
        "Make a new template instead of returning the cached one: after its artifact was deleted, or its data "
        "removed from storage."
    ),
)
@click.option(
    "--image",
    default=None,
    help="The container image to make it in, if not the default. It needs FUSE, mkfs.ext4 and this plugin.",
)
@click.pass_obj
def create_sandbox_template(
    cfg: common.CLIConfig,
    cluster_pool: str,
    queue: Optional[str],
    force: bool,
    image: Optional[str],
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Make the template a cluster pool's sandbox pools copy session disks from.

    Runs a task in the cluster pool, in the project and domain, that makes an empty disk in the cluster
    pool's storage and publishes it as the artifact
    sandbox-template-CLUSTER_POOL. The task is cached: running this again returns the template already
    made. A cached template whose artifact was deleted is refused; one whose data was removed from
    storage (by a bucket lifecycle rule, say) is not noticed. --force makes a new one in either case.
    Give the template to `flyte create sandbox-pool --template`.

    Examples:

        $ flyte create sandbox-template --cluster-pool gpu

        $ flyte create sandbox-template --cluster-pool gpu -p sandboxes -d production
    """
    from flyteplugins.union.remote._sandbox_pool import check_published, run_output, start_sandbox_template

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    try:
        run = start_sandbox_template(
            cluster_pool, project=project, domain=domain, image=image, queue=queue, force=force
        )
    except Exception as e:
        raise click.ClickException(f"Unable to create sandbox template: {e}") from e
    console.print(f"Making the sandbox template of cluster pool [cyan]{cluster_pool}[/cyan]: {run.url}")
    run.wait(quiet=True)
    if run.phase not in ("succeeded", "recovered"):
        raise click.ClickException(f"Unable to create sandbox template: run {run.name} ended {run.phase}: {run.url}")
    ref = run_output(run)
    try:
        check_published(ref, project=project, domain=domain)
    except Exception as e:
        raise click.ClickException(f"Unable to create sandbox template: {e}") from e
    name = ref.partition(":")[0]
    console.print(f"[green]✓[/green] Sandbox template [cyan]{ref}[/cyan]")
    flags = _flags(cluster_pool, None, project, domain)
    console.print(f"Use it with: flyte create sandbox-pool {flags} --template {name}")


def _pool_options(fn):
    """--runtime, --concurrency, --max-replicas and --replicas, shared by create and update."""
    options = [
        click.option("--runtime", type=_RUNTIME, default=DEFAULT_RUNTIME, show_default=True, help="Sandbox runtime."),
        click.option(
            "--concurrency",
            type=click.IntRange(min=0),
            default=None,
            help="Sessions one node runs at once; 0 for the platform's default.",
        ),
        click.option(
            "--max-replicas",
            type=click.IntRange(min=0),
            default=None,
            help="The most nodes the pool runs; 0 for the platform's default.",
        ),
        click.option(
            "--replicas",
            type=click.IntRange(min=0),
            default=None,
            help="Nodes to keep warm with nothing queued, so a session starts without waiting for one.",
        ),
    ]
    for option in reversed(options):
        fn = option(fn)
    return fn


@click.command("sandbox-pool", cls=common.CommandBase)
@click.option("--cluster-pool", required=True, help="The cluster pool whose clusters run the pool's nodes.")
@click.option("--template", required=True, help=_TEMPLATE_HELP)
@_pool_options
@click.pass_obj
def create_sandbox_pool(
    cfg: common.CLIConfig,
    cluster_pool: str,
    template: str,
    runtime: str,
    concurrency: Optional[int],
    max_replicas: Optional[int],
    replicas: Optional[int],
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Run the organization's sandboxes of a runtime in a cluster pool.

    Refused if the cluster pool already has a sandbox pool of this runtime: change that one with
    `flyte update sandbox-pool`. Needs Union admin access to the organization. Make the template first
    with `flyte create sandbox-template`.

    Examples:

        $ flyte create sandbox-pool --cluster-pool gpu --template sandbox-template-gpu

        $ flyte create sandbox-pool --cluster-pool gpu --template sandbox-template-gpu --replicas 4

        $ flyte create sandbox-pool --cluster-pool default --runtime gvisor --template sandbox-template-default
    """
    from flyteplugins.union.remote import SandboxPool

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    try:
        pool = SandboxPool.create(
            cluster_pool,
            template=template,
            runtime=runtime,
            concurrency=concurrency,
            max_replicas=max_replicas,
            replicas=replicas,
            project=project,
            domain=domain,
        )
    except Exception as e:
        raise _error("create", cluster_pool, e, runtime, project, domain) from e
    console.print(f"[green]✓[/green] Created sandbox pool {_summary(pool)}")


@click.command("sandbox-pool")
@click.option("--cluster-pool", default=None, help="Get this cluster pool's sandbox pool; without it, list them.")
@click.option(
    "--runtime",
    type=_RUNTIME,
    default=None,
    help=f"Sandbox runtime. With --cluster-pool, default {DEFAULT_RUNTIME}; without, only list this runtime's.",
)
@click.pass_obj
def get_sandbox_pool(cfg: common.CLIConfig, cluster_pool: Optional[str], runtime: Optional[str]):
    """Get a sandbox pool, or list the organization's.

    Shows each pool's template volume, how many sessions a node runs, how many nodes it may grow to, and the
    nodes it keeps warm: how many are running and starting, and why the rest are not.

    Examples:

        $ flyte get sandbox-pool

        $ flyte get sandbox-pool --cluster-pool gpu

        $ flyte get sandbox-pool --cluster-pool gpu --runtime gvisor
    """
    from flyteplugins.union.remote import SandboxPool
    from flyteplugins.union.remote._sandbox_pool import reason_text

    cfg.init(project="", domain="")
    console = common.get_console()
    try:
        if cluster_pool:
            pools = [SandboxPool.get(cluster_pool, runtime=runtime or DEFAULT_RUNTIME)]
        else:
            pools = sorted(SandboxPool.listall(runtime=runtime), key=lambda p: (p.cluster_pool, p.runtime))
    except Exception as e:
        raise _error("get", cluster_pool or "", e, runtime) from e

    if not pools:
        console.print("[yellow]No sandbox pools found.[/yellow]")
        return
    console.print(common.format("Sandbox Pools", pools, cfg.output_format))
    if cluster_pool and cfg.output_format not in ("json", "json-raw"):
        for r in pools[0].reasons:
            if r.message:
                console.print(f"[yellow]{reason_text(r)}[/yellow]: {r.message}")


@click.command("sandbox-pool", cls=common.CommandBase)
@click.option("--cluster-pool", required=True, help="The cluster pool of the sandbox pool.")
@click.option(
    "--template",
    default=None,
    help=_TEMPLATE_HELP + " Without it the pool keeps its template.",
)
@_pool_options
@click.pass_obj
def update_sandbox_pool(
    cfg: common.CLIConfig,
    cluster_pool: str,
    template: Optional[str],
    runtime: str,
    concurrency: Optional[int],
    max_replicas: Optional[int],
    replicas: Optional[int],
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Change a sandbox pool, and move its nodes to the platform's current node version.

    --concurrency, --max-replicas and --replicas not given keep their current values. --concurrency 0 and
    --max-replicas 0 go back to the platform's defaults; --replicas 0 keeps no nodes warm. --template not
    given keeps the pool's template.
    Refused if the cluster pool has no sandbox pool of this runtime.

    Examples:

        $ flyte update sandbox-pool --cluster-pool gpu --replicas 8

        $ flyte update sandbox-pool --cluster-pool gpu --template sandbox-template-gpu --concurrency 2
    """
    from flyteplugins.union.remote import SandboxPool

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    try:
        pool = SandboxPool.update(
            cluster_pool,
            template=template,
            runtime=runtime,
            concurrency=concurrency,
            max_replicas=max_replicas,
            replicas=replicas,
            project=project,
            domain=domain,
        )
    except Exception as e:
        raise _error("update", cluster_pool, e, runtime, project, domain) from e
    console.print(f"[green]✓[/green] Updated sandbox pool {_summary(pool)}")


@click.command("sandbox-pool")
@click.option("--cluster-pool", required=True, help="The cluster pool of the sandbox pool.")
@click.option("--runtime", type=_RUNTIME, default=DEFAULT_RUNTIME, show_default=True, help="Sandbox runtime.")
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def delete_sandbox_pool(cfg: common.CLIConfig, cluster_pool: str, runtime: str, yes: bool):
    """Delete a sandbox pool: no new sessions start on its nodes, which stop once idle.

    Examples:

        $ flyte delete sandbox-pool --cluster-pool gpu

        $ flyte delete sandbox-pool --cluster-pool gpu --runtime gvisor --yes
    """
    from flyteplugins.union.remote import SandboxPool

    cfg.init(project="", domain="")
    console = common.get_console()

    if not yes:
        click.confirm(
            f"Are you sure you want to delete the {runtime} sandbox pool of cluster pool '{cluster_pool}' "
            f"in org '{cfg.org}'?",
            abort=True,
        )
    try:
        SandboxPool.delete(cluster_pool, runtime=runtime)
    except Exception as e:
        raise _error("delete", cluster_pool, e) from e
    console.print(
        f"[green]✓[/green] Deleted the [cyan]{runtime}[/cyan] sandbox pool of cluster pool [cyan]{cluster_pool}[/cyan]"
    )
