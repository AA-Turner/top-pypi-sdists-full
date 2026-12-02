import asyncio
import re
from datetime import datetime, timedelta, timezone

import rich_click as click
from flyte.cli import _common as common
from flyteidl2.logs.dataplane import payload_pb2 as logs_pb2

from flyteplugins.union.internal.support import payload_pb2 as support_pb2

# Each choice is its `Application` enum name, lowercased with the separators
# dropped, so the flag value and the proto value stay recognisably the same thing.
APPLICATIONS = {
    "unionoperator": support_pb2.APPLICATION_UNION_OPERATOR,
    "flytepropeller": support_pb2.APPLICATION_FLYTE_PROPELLER,
    "leaseworker": support_pb2.APPLICATION_LEASEWORKER,
    "unionoperatorproxy": support_pb2.APPLICATION_UNION_OPERATOR_PROXY,
}

SOURCES = {
    "liveorpersisted": logs_pb2.LogsSource.LIVE_OR_PERSISTED,
    "liveonly": logs_pb2.LogsSource.LIVE_ONLY,
    "persistedonly": logs_pb2.LogsSource.PERSISTED_ONLY,
}

_DURATION = re.compile(r"(\d+)([smhd])")


def _parse_since(since: str) -> datetime:
    """A duration before now, written as in `kubectl logs --since` (e.g. `5m`, `1h30m`)."""
    if not re.fullmatch(r"(?:\d+[smhd])+", since):
        raise click.ClickException(f"Invalid --since duration '{since}'. Use e.g. 30s, 5m, 1h, 1h30m, 2d.")
    units = {"s": "seconds", "m": "minutes", "h": "hours", "d": "days"}
    delta = timedelta(**{units[unit]: int(amount) for amount, unit in _DURATION.findall(since)})
    return datetime.now(timezone.utc) - delta


def _parse_since_time(since_time: str) -> datetime:
    """An absolute RFC3339 time. Naive input is read as UTC, as the server stores it."""
    try:
        # `fromisoformat` only learned to read a trailing Z in 3.11, and this
        # package supports 3.10.
        parsed = datetime.fromisoformat(since_time.replace("Z", "+00:00"))
    except ValueError as e:
        raise click.ClickException(
            f"Invalid --since-time '{since_time}'. Use RFC3339, e.g. 2026-08-20T10:00:00Z."
        ) from e
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


@click.command("system-logs")
@click.argument("cluster_name", type=str)
@click.option(
    "--namespace",
    "-n",
    type=str,
    required=True,
    help="Kubernetes namespace the components run in.",
)
@click.option(
    "--application",
    type=click.Choice(sorted(APPLICATIONS)),
    default=None,
    help="Component to tail. Defaults to unionoperator. Cannot be combined with --pod-label-selector.",
)
@click.option(
    "--pod-label-selector",
    type=str,
    default=None,
    help="Tail the pods matching this Kubernetes label selector instead of a named application.",
)
@click.option(
    "--node",
    type=str,
    default=None,
    help="Only tail pods running on this Kubernetes node.",
)
@click.option(
    "--since",
    type=str,
    default=None,
    help="Show logs newer than this duration, e.g. 5m, 1h30m. Cannot be combined with --since-time.",
)
@click.option(
    "--since-time",
    type=str,
    default=None,
    help="Show logs newer than this RFC3339 time, e.g. 2026-08-20T10:00:00Z.",
)
@click.option(
    "--source",
    type=click.Choice(sorted(SOURCES)),
    default="liveorpersisted",
    help="Where to read logs from: live pods, the persisted backend, or (default) live falling back to persisted.",
)
@click.option("--lines", "-l", type=int, default=30, help="Number of lines to keep in view, only useful for --pretty.")
@click.option("--show-ts", is_flag=True, help="Show timestamps.")
@click.option(
    "--pretty",
    is_flag=True,
    default=False,
    help="Show logs in an auto-scrolling box, where number of lines is limited to `--lines`.",
)
@click.pass_obj
def get_system_logs(
    cfg: common.CLIConfig,
    cluster_name: str,
    namespace: str,
    application: str | None,
    pod_label_selector: str | None,
    node: str | None,
    since: str | None,
    since_time: str | None,
    source: str,
    lines: int,
    show_ts: bool,
    pretty: bool,
):
    """Stream the system logs of a cluster's dataplane components.

    Tails the logs of the Union infrastructure running on a cluster (the union
    operator, flytepropeller, the lease worker), read from the cluster's
    dataplane. The stream ends when the dataplane closes it.

    Examples:

        $ flyte get system-logs my-cluster -n my-namespace

        $ flyte get system-logs my-cluster -n my-namespace --application flytepropeller --since 5m

        $ flyte get system-logs my-cluster -n my-ns --pod-label-selector "app.kubernetes.io/name=flyte-pod-webhook"

        $ flyte get system-logs my-cluster -n my-namespace --source persistedonly --since-time 2026-08-20T10:00:00Z
    """
    from flyteplugins.union.remote import SystemLogs

    if application and pod_label_selector:
        raise click.ClickException("--application and --pod-label-selector cannot be used together")
    if since and since_time:
        raise click.ClickException("--since and --since-time cannot be used together")

    start_time = None
    if since:
        start_time = _parse_since(since)
    elif since_time:
        start_time = _parse_since_time(since_time)

    if pod_label_selector:
        selected_application = None
    else:
        # Applied after the mutual-exclusion check above, so that `--application`
        # having a default doesn't read as the user having passed it.
        selected_application = APPLICATIONS[application or "unionoperator"]

    cfg.init(project="", domain="")

    async def _stream():
        task = asyncio.create_task(
            SystemLogs.create_viewer(
                cluster_name=cluster_name,
                namespace=namespace,
                application=selected_application,
                pod_label_selector=pod_label_selector,
                start_time=start_time,
                node_name=node,
                source=SOURCES[source],
                max_lines=lines,
                show_ts=show_ts,
                raw=not pretty,
            )
        )
        try:
            await task
        except KeyboardInterrupt:
            task.cancel()

    try:
        asyncio.run(_stream())
    except KeyboardInterrupt:
        pass
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Unable to tail system logs: {e}") from e
