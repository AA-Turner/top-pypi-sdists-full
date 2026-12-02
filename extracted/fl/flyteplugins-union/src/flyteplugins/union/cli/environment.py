from __future__ import annotations

from typing import TYPE_CHECKING

import rich_click as click
from flyte.cli import _common as common

from flyteplugins.union.utils._environment import assignment_state_name, cluster_state_name, worker_state_name
from flyteplugins.union.utils._format import format_resource_entries, format_timestamp

if TYPE_CHECKING:
    from flyteplugins.union.remote import Environment


@click.command("environment", cls=common.CommandBase)
@click.argument("name", type=str, required=False)
@click.option("--version", type=str, default=None, help="Version to get. Defaults to the most recently active one.")
@click.option("--limit", type=int, default=100, help="Maximum number of environment versions to list")
@click.pass_obj
def get_environment(
    cfg: common.CLIConfig,
    name: str | None,
    version: str | None,
    limit: int,
    project: str | None = None,
    domain: str | None = None,
):
    """Get or list environments.

    Without NAME, lists every retained environment version in the project and
    domain. Each version is an independent worker pool; a version that no
    cluster has reported recently is INACTIVE.

    With NAME, shows one version in detail: its spec, scaling, and each
    cluster's workers, pending/assigned actions and recent worker errors.

    Examples:

        $ flyte get environment

        $ flyte get environment my-env

        $ flyte get environment my-env --version abc123

        $ flyte get environment my-env --output json
    """
    from flyteplugins.union.remote import Environment

    if version and not name:
        raise click.ClickException("--version requires an environment NAME")

    cfg.init(project=project, domain=domain)
    console = common.get_console()

    try:
        if name:
            env = Environment.get(name, version=version, project=project, domain=domain)
            if cfg.output_format in ("json", "json-raw"):
                console.print(common.format(f"Environment {name}", [env], cfg.output_format))
            else:
                console.print(_render_environment_detail(env))
        else:
            versions = list(Environment.listall(project=project, domain=domain, limit=limit))
            if not versions:
                console.print("[yellow]No environments found.[/yellow]")
                return
            console.print(common.format("Environments", versions, cfg.output_format))
    except Exception as e:
        raise click.ClickException(f"Unable to get environment(s): {e}") from e


# ---------------------------------------------------------------------------
# Detailed single-environment rendering
# ---------------------------------------------------------------------------


def _render_environment_detail(env: Environment):
    """Render a multi-section Panel for one environment version."""
    from rich.panel import Panel
    from rich.table import Table

    spec = env.spec
    scaling = env.scaling
    outer = Table.grid(padding=(0, 0))
    outer.add_column(ratio=1)

    sections = [
        (
            "Identity",
            _kv_table(
                [
                    ("name", env.name),
                    ("version", env.version),
                    ("project", env.id.project),
                    ("domain", env.id.domain),
                    ("state", env.state),
                ]
            ),
        ),
        (
            "Spec",
            _kv_table(
                [
                    ("image", spec.image),
                    ("requests", format_resource_entries(spec.resources.requests)),
                    ("limits", format_resource_entries(spec.resources.limits)),
                    ("accelerator", spec.extended_resources.gpu_accelerator.device),
                    ("parallelism", str(spec.parallelism)),
                    ("interruptible", str(spec.interruptible) if spec.HasField("interruptible") else ""),
                    ("pod template", spec.pod_template_name if spec.HasField("pod_template_name") else ""),
                    ("env vars", ", ".join(kv.key for kv in spec.env_vars)),
                ],
                skip_empty=True,
            ),
        ),
        (
            "Scaling",
            _kv_table(
                [
                    ("replicas", str(scaling.replicas)),
                    ("min replicas", str(scaling.min_replicas) if scaling.HasField("min_replicas") else ""),
                    ("idle ttl", f"{scaling.idle_ttl.seconds}s"),
                    ("scaledown ttl", f"{scaling.scaledown_ttl.seconds}s"),
                ],
                skip_empty=True,
            ),
        ),
        ("Clusters", _clusters_table(env)),
        ("Workers", _workers_table(env)),
        ("Actions", _actions_table(env)),
        ("Recent worker errors", _errors_table(env)),
    ]

    for title, body in sections:
        if body is None:
            continue
        outer.add_row(Panel(body, title=f"[bold]{title}[/bold]", border_style="dim"))

    return outer


def _clusters_table(env: Environment):
    if not env.cluster_statuses:
        return None
    t = _table("cluster", "state", "namespace", "workers", "actions", "updated", "failure")
    for s in env.cluster_statuses:
        snap = s.snapshot
        # Counts stay authoritative when the worker/action arrays are truncated.
        workers = f"{snap.worker_count}{' (truncated)' if snap.workers_truncated else ''}"
        actions = f"{snap.action_count}{' (truncated)' if snap.actions_truncated else ''}"
        t.add_row(
            s.id.cluster,
            cluster_state_name(snap.state),
            snap.kubernetes_namespace,
            workers,
            actions,
            format_timestamp(s.last_updated_at),
            snap.failure_message if snap.HasField("failure_message") else "",
        )
    return t


def _workers_table(env: Environment):
    if not env.workers:
        return None
    t = _table("cluster", "worker", "state", "tasks", "heartbeat", "detail")
    for cluster, w in env.workers:
        tasks = f"{w.active_tasks}/{w.task_capacity}" if w.HasField("task_capacity") else ""
        detail = w.error if w.HasField("error") else (w.state_detail if w.HasField("state_detail") else "")
        t.add_row(cluster, w.id, worker_state_name(w.state), tasks, format_timestamp(w.last_heartbeat_at), detail)
    return t


def _actions_table(env: Environment):
    if not env.actions:
        return None
    t = _table("cluster", "run", "action", "attempt", "state", "worker")
    for cluster, a in env.actions:
        t.add_row(
            cluster,
            a.action_id.run.name,
            a.action_id.name,
            str(a.attempt),
            assignment_state_name(a.assignment_state),
            a.worker_id if a.HasField("worker_id") else "",
        )
    return t


def _errors_table(env: Environment):
    if not env.recent_worker_errors:
        return None
    t = _table("cluster", "worker", "observed", "exited", "error")
    for cluster, e in env.recent_worker_errors:
        t.add_row(cluster, e.worker_id, format_timestamp(e.observed_at), format_timestamp(e.exited_at), e.error)
    return t


def _table(*columns: str):
    from rich.table import Table

    t = Table(box=None, header_style="dim", pad_edge=False)
    for c in columns:
        t.add_column(c, overflow="fold")
    return t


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
        t.add_row(label, Text(str(value)) if value != "" else Text("—", style="dim"))
    return t
