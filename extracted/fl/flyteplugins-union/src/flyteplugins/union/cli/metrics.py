from __future__ import annotations

from typing import TYPE_CHECKING

import rich_click as click
from flyte.cli import _common as common

from flyteplugins.union.cli.system_logs import _parse_since, _parse_since_time
from flyteplugins.union.utils._metrics import METRIC_NAMES

if TYPE_CHECKING:
    from flyteplugins.union.remote import Metrics


class _SeriesRow:
    """One table row: a metric's single time series, summarized."""

    def __init__(self, name: str, labels: dict[str, str], values: list[tuple], error: str = ""):
        self.metric = name
        self.labels = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        self.error = error
        raw = [v for _, v in values]
        self.samples = len(raw)
        self.latest = raw[-1] if raw else None
        self.min = min(raw) if raw else None
        self.max = max(raw) if raw else None
        self.avg = sum(raw) / len(raw) if raw else None

    @staticmethod
    def _fmt(value) -> str:
        return f"{value:g}" if value is not None else ""

    def __rich_repr__(self):
        yield "metric", self.metric
        yield "labels", self.labels
        yield "latest", self._fmt(self.latest)
        yield "avg", self._fmt(self.avg)
        yield "min", self._fmt(self.min)
        yield "max", self._fmt(self.max)
        yield "samples", str(self.samples)
        yield "error", self.error


def _rows(metrics: Metrics) -> list[_SeriesRow]:
    rows = []
    for result in metrics.results:
        if result.error:
            rows.append(_SeriesRow(result.name, {}, [], error=result.error))
            continue
        series = result.series
        if not series:
            rows.append(_SeriesRow(result.name, {}, []))
        for s in series:
            rows.append(_SeriesRow(result.name, s.labels, s.values))
    return rows


@click.command("metrics", cls=common.CommandBase)
@click.argument("run_name", type=str, required=False)
@click.argument("action_name", type=str, required=False)
@click.option("--app", "app_name", type=str, default=None, help="Get metrics for this app instead of a run's action.")
@click.option(
    "--attempt",
    "-a",
    type=int,
    default=None,
    help="Attempt number to get metrics for, defaults to the latest attempt.",
)
@click.option(
    "--metric",
    "-m",
    "metric_names",
    type=click.Choice(sorted(METRIC_NAMES)),
    multiple=True,
    help="Metric to query; repeat for several. Defaults to the server's default set for the queried object.",
)
@click.option(
    "--since",
    type=str,
    default=None,
    help="Only with --app: start of the time window as a duration before now, e.g. 6h, 2d. Defaults to 24h.",
)
@click.option(
    "--since-time",
    type=str,
    default=None,
    help="Only with --app: start of the time window as an RFC3339 time, e.g. 2026-08-20T10:00:00Z.",
)
@click.option(
    "--end-time",
    type=str,
    default=None,
    help="Only with --app: end of the time window as an RFC3339 time. Defaults to now.",
)
@click.pass_obj
def get_metrics(
    cfg: common.CLIConfig,
    run_name: str | None,
    action_name: str | None,
    app_name: str | None,
    attempt: int | None,
    metric_names: tuple[str, ...],
    since: str | None,
    since_time: str | None,
    end_time: str | None,
    project: str | None = None,
    domain: str | None = None,
):
    """Get pod metrics for a task's action attempt or an app.

    Metrics (CPU, memory, GPU utilization and health, app request metrics) are
    collected from the pods an execution ran on and answered by the cluster's
    dataplane, as shown in the Union UI.

    Examples:

        # Metrics of a run's root action (its task pod)
        $ flyte get metrics my-run

        # Metrics of a specific action attempt, restricted to two metrics
        $ flyte get metrics my-run a1 --attempt 2 -m cpu_utilization -m memory_utilization

        # Metrics of an app's pods over the last 6 hours
        $ flyte get metrics --app my-app --since 6h

        # Full prometheus time series, as JSON
        $ flyte get metrics my-run --output json
    """
    from flyteplugins.union.remote import Metrics

    if app_name and run_name:
        raise click.ClickException("Provide either RUN_NAME or --app, not both.")
    if not app_name and not run_name:
        raise click.ClickException("Provide a RUN_NAME or --app APP_NAME to get metrics for.")
    if not app_name and (since or since_time or end_time):
        raise click.ClickException("--since, --since-time and --end-time only apply to --app metrics.")
    if app_name and attempt is not None:
        raise click.ClickException("--attempt only applies to action metrics.")
    if since and since_time:
        raise click.ClickException("--since and --since-time cannot be used together")

    cfg.init(project=project, domain=domain)
    console = common.get_console()

    try:
        if app_name:
            start = None
            if since:
                start = _parse_since(since)
            elif since_time:
                start = _parse_since_time(since_time)
            metrics = Metrics.get_for_app(
                name=app_name,
                project=project,
                domain=domain,
                metrics=metric_names,
                start_time=start,
                end_time=_parse_since_time(end_time) if end_time else None,
            )
            title = f"Metrics for app {app_name}"
        else:
            metrics = Metrics.get_for_action(
                run_name=run_name,
                action_name=action_name,
                attempt=attempt,
                metrics=metric_names,
            )
            title = f"Metrics for {run_name}.{action_name}" if action_name else f"Metrics for {run_name}"
    except Exception as e:
        raise click.ClickException(f"Unable to get metrics: {e}") from e

    if not metrics.results:
        console.print("[yellow]No metrics found.[/yellow]")
        return

    if cfg.output_format in ("json", "json-raw"):
        # The full prometheus time series, not the table's summary of them.
        console.print(common.format(title, metrics.results, cfg.output_format))
        return

    console.print(common.format(title, _rows(metrics), cfg.output_format))
