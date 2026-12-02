from __future__ import annotations

from typing import TYPE_CHECKING

import rich_click as click

# All heavy imports (yaml, rich.*, remote objects) are deferred to inside
# command functions so that registering CLI entry points stays fast.
from flyteplugins.union.utils._format import rows_for_format
from flyteplugins.union.utils._queue import (
    ACCELERATOR_OTHER,
    MAX_RESOURCE_NAMES,
    PRIORITY_VALUES,
    SCHEDULING_UNSPECIFIED,
    SCHEDULING_VALUES,
    STATUS_VALUES,
    format_accelerator_selector,
    format_max_accelerators,
    format_max_resources,
    normalize_resource_name,
    parse_accelerator_selector,
)

if TYPE_CHECKING:
    from flyteplugins.union.remote import Queue

_PRIORITY_CHOICES = click.Choice(list(PRIORITY_VALUES), case_sensitive=False)
_STATE_CHOICES = click.Choice(list(STATUS_VALUES), case_sensitive=False)
_SCHEDULING_CHOICES = click.Choice(list(SCHEDULING_VALUES), case_sensitive=False)
_SCHEDULING_HELP = (
    "How the queue orders its actions. Both policies go in enqueue order; they differ when the "
    "action at the head of the queue does not fit the remaining capacity: strict_fifo holds the "
    "line behind it (head-of-line blocking, which is what a gang wants), greedy_capacity skips it "
    "and keeps packing what does fit (recommended for most queues)."
)


def _parse_max_resources(ctx, param, values: tuple[str, ...]) -> dict[str, str] | None:
    """Turn repeated ``NAME=QUANTITY`` values into the ``{name: quantity}`` dict ``Queue.create`` takes.

    Names are checked here so a typo fails as a usage error before anything is
    initialized; quantities are validated by the remote object. Returns None
    when the option was not given at all (no cap), never an empty dict.
    """
    if not values:
        return None
    parsed: dict[str, str] = {}
    for item in values:
        name, sep, quantity = item.partition("=")
        if not sep or not name or not quantity:
            raise click.BadParameter(f"expected NAME=QUANTITY, got '{item}'")
        try:
            key = normalize_resource_name(name)
        except ValueError as e:
            raise click.BadParameter(str(e)) from e
        if key in parsed:
            raise click.BadParameter(f"'{key}' is named more than once")
        parsed[key] = quantity
    return parsed


_MAX_ACCELERATORS_HELP = (
    "Cap the queue's in-flight GPU devices per accelerator type — the only way GPUs are capped. "
    "Repeat per cap: --max-accelerators H100=10 --max-accelerators V6E=10 "
    "--max-accelerators A100/1g.5gb=1 --max-accelerators nvidia_gpu=8. SELECTOR names a device by "
    "its canonical name (nvidia-t4, nvidia-a100-80gb, nvidia-h100, google-tpu-v6e, aws-trn1, "
    "amd-mi300x, ...; the task shorthand T4, A100 80G, V6E is accepted and stored as the canonical "
    "name), optionally with a partition. nvidia_gpu (or gpu) alone caps the GPUs requested without "
    "a device (unless a default GPU type is set in Settings, which makes them that type); it does "
    "not limit requests that name one, and when the scheduler assigns an untyped GPU a device it "
    "also counts against that device's cap. Only NVIDIA may be capped without a device. COUNT is "
    "positive; an "
    "accelerator not named is unlimited. Enforced with the same --scheduling rule as --max-resources."
)


def _parse_max_accelerators(ctx, param, values: tuple[str, ...]) -> dict[str, int] | None:
    """Turn repeated ``SELECTOR=COUNT`` values into the ``{selector: count}`` dict ``Queue.create`` takes.

    Selectors are parsed here so a typo fails as a usage error before anything
    is initialized; the same canonical form is used to catch two spellings of
    one accelerator. Returns None when the option was not given at all.
    """
    if not values:
        return None
    parsed: dict[str, int] = {}
    canonical_seen: dict[str, str] = {}
    for item in values:
        selector, sep, count = item.partition("=")
        if not sep or not selector or not count:
            raise click.BadParameter(f"expected SELECTOR=COUNT, got '{item}'")
        try:
            canonical = format_accelerator_selector(parse_accelerator_selector(selector))
        except ValueError as e:
            raise click.BadParameter(str(e)) from e
        if canonical in canonical_seen:
            raise click.BadParameter(
                f"'{selector}' and '{canonical_seen[canonical]}' name the same accelerator ({canonical})"
            )
        canonical_seen[canonical] = selector
        try:
            n = int(count)
        except ValueError:
            raise click.BadParameter(f"'{count}' is not a whole number of devices (in '{item}')") from None
        if n < 0:
            raise click.BadParameter(f"count must not be negative (in '{item}')")
        parsed[selector] = n
    return parsed


# ---------------------------------------------------------------------------
# create queue
# ---------------------------------------------------------------------------


@click.command("queue")
@click.argument("name", type=str)
@click.option("--run-concurrency", type=int, required=True, help="Max concurrent runs (required). 0 means no limit.")
@click.option(
    "--action-concurrency", type=int, required=True, help="Max concurrent actions (required). 0 means no limit."
)
@click.option("--depth", type=int, default=10000, show_default=True, help="Max queue depth. 0 means no limit.")
@click.option("--priority", type=_PRIORITY_CHOICES, default="medium", show_default=True, help="Queue priority")
@click.option(
    "--cluster",
    "clusters",
    type=str,
    multiple=True,
    help="Target cluster(s). Repeat for multiple. Defaults to '*' (every cluster in the "
    "pool); the wildcard cannot be mixed with explicit names.",
)
@click.option(
    "--cluster-pool",
    type=str,
    default=None,
    help="Cluster pool to bind the queue to. Optional; defaults to the pool named 'default'.",
)
@click.option(
    "--max-resources",
    "max_resources",
    metavar="NAME=QUANTITY",
    multiple=True,
    callback=_parse_max_resources,
    help="Cap the summed resource request of the queue's dispatched, not-yet-completed "
    "actions. Repeat per resource: --max-resources cpu=64 --max-resources memory=512Gi. "
    f"NAME is one of {', '.join(MAX_RESOURCE_NAMES)} (GPUs are capped per type with "
    "--max-accelerators); QUANTITY is a Kubernetes quantity (8, 0.5, 100m, 512Gi). A resource "
    "not named is unlimited — 0 is a hard cap that forbids every request on it, not 'unset'. "
    "Omit the option entirely for no cap.",
)
@click.option(
    "--max-accelerators",
    "max_accelerators",
    metavar="SELECTOR=COUNT",
    multiple=True,
    callback=_parse_max_accelerators,
    help=_MAX_ACCELERATORS_HELP,
)
@click.option("--scheduling", type=_SCHEDULING_CHOICES, default="strict_fifo", show_default=True, help=_SCHEDULING_HELP)
@click.option(
    "--project",
    type=str,
    default="",
    help="Scope queue to a project (currently rejected by the server: only organization-scoped queues can be created).",
)
@click.option(
    "--domain",
    type=str,
    default="",
    help="Scope queue to a domain (currently rejected by the server: only organization-scoped queues can be created).",
)
@click.pass_obj
def create_queue(
    cfg,
    name: str,
    run_concurrency: int,
    action_concurrency: int,
    depth: int,
    priority: str,
    clusters: tuple[str, ...],
    cluster_pool: str | None,
    max_resources: dict[str, str] | None,
    max_accelerators: dict[str, int] | None,
    scheduling: str,
    project: str,
    domain: str,
):
    """Create a scheduling queue.

    Examples:

        $ flyte create queue my-queue --run-concurrency 100 --action-concurrency 1000

        $ flyte create queue gpu-queue --run-concurrency 50 --action-concurrency 500 \\
            --priority min --cluster gpu-cluster-1

        $ flyte create queue gpu-queue --run-concurrency 50 --action-concurrency 500 \\
            --max-accelerators H100=8 --max-resources memory=512Gi

        $ flyte create queue pool-queue --run-concurrency 50 --action-concurrency 500 \\
            --cluster-pool gpu-pool

        $ flyte create queue backfill --run-concurrency 10 --action-concurrency 100 \\
            --depth 5000 --priority max

    Gang-style jobs (all GPUs at once) want strict_fifo, so smaller work cannot
    take the GPUs a waiting job needs:

        $ flyte create queue gangs --run-concurrency 50 --action-concurrency 500 \\
            --max-accelerators H100=64 --scheduling strict_fifo

    A shared queue: at most 8 GPUs requested without a device (gpu=1), and
    separate caps per device type:

        $ flyte create queue shared --run-concurrency 50 --action-concurrency 500 \\
            --max-accelerators nvidia_gpu=8 --max-accelerators H100=10 \\
            --max-accelerators V6E=10 --scheduling greedy_capacity
    """
    from flyte.cli import _common as common

    from flyteplugins.union.remote import Queue

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        queue = Queue.create(
            name,
            org=cfg.org,
            domain=domain,
            project=project,
            run_concurrency=run_concurrency,
            action_concurrency=action_concurrency,
            depth=depth,
            priority=priority,
            clusters=list(clusters) if clusters else None,
            cluster_pool=cluster_pool,
            max_resources=max_resources,
            max_accelerators=max_accelerators,
            scheduling=scheduling,
        )
        console.print(f"[green]✓[/green] Successfully created queue: [cyan]{queue.name}[/cyan]")
        console.print(common.format(f"Queue {queue.name}", [queue], "json"))
    except Exception as e:
        raise click.ClickException(f"Unable to create queue: {e}") from e


# ---------------------------------------------------------------------------
# get queue
# ---------------------------------------------------------------------------


@click.command("queue")
@click.argument("name", type=str, required=False)
@click.option("--project", type=str, default="", help="Scope to a project")
@click.option("--domain", type=str, default="", help="Scope to a domain")
@click.option("--limit", type=int, default=100, help="Maximum number of queues to return")
@click.option(
    "--watch",
    is_flag=True,
    help="Stream live metrics: one queue's utilization panel with NAME, or the dashboard of every "
    "live queue without it (resource caps, utilization, head-of-line blocks).",
)
@click.option(
    "--pool",
    "pools",
    type=str,
    multiple=True,
    help="With --watch and no NAME: restrict the dashboard to these cluster pool(s). Repeatable.",
)
@click.option(
    "--deleted",
    is_flag=True,
    help="List only soft-deleted queues (candidates for 'flyte undelete queue'). Cannot be combined with NAME.",
)
@click.option(
    "--state",
    type=_STATE_CHOICES,
    default=None,
    help="List only queues in this state. Cannot be combined with NAME.",
)
@click.pass_obj
def get_queue(
    cfg,
    name: str | None,
    project: str,
    domain: str,
    limit: int,
    watch: bool,
    pools: tuple[str, ...],
    deleted: bool,
    state: str | None,
):
    """Get a queue or list all queues.

    If NAME is provided, fetch that specific queue with its current metrics.
    Use --watch to stream live metrics with progress bars. Metrics are
    available for a queue in any state — a draining or drained queue can be
    watched to confirm its in-flight work has finished.
    Otherwise list all queues.

    Deleted queues are hidden from the listing by default; --deleted lists them
    instead, which is how you find a queue to pass to `flyte undelete queue`.
    Fetching a queue by NAME returns it even when deleted, showing its deletion
    time.

    --state narrows the listing to queues in one state (active, draining,
    drained, deleting or deleted); the server does the filtering. A deleting
    queue is still live and listed; deleted queues only show up under
    --deleted.

    Examples:

        $ flyte get queue

        $ flyte get queue my-queue

        $ flyte get queue my-queue --watch

        $ flyte get queue --watch                  # dashboard: every live queue

        $ flyte get queue --watch --pool gpu-pool

        $ flyte get queue --state active

        $ flyte get queue --deleted
    """
    if pools and (name or not watch):
        raise click.ClickException("--pool only applies to the dashboard (`--watch` without a queue NAME)")
    if deleted and name:
        # --deleted filters the listing; a named GetQueue returns the queue
        # whether it is deleted or not, so the flag adds nothing there.
        raise click.ClickException("--deleted lists deleted queues and cannot be combined with a queue NAME")
    if state and name:
        # GetQueue takes no filters; a named queue is fetched whatever its state.
        raise click.ClickException("--state filters the queue listing and cannot be combined with a queue NAME")

    from flyte.cli import _common as common

    from flyteplugins.union.remote import Queue

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        if watch and not name:
            _watch_pool(console, cfg.org, list(pools) or None, queue_cls=Queue)
        elif name and watch:
            _watch_queue(console, name, cfg.org, domain, project, queue_cls=Queue)
        elif name:
            queue = Queue.get(name, org=cfg.org, domain=domain, project=project)
            console.print(common.format(f"Queue {name}", [queue], "json"))

            # Show metrics snapshot
            try:
                metrics = Queue.details(name, org=cfg.org, domain=domain, project=project)
                console.print(_render_metrics(metrics, queue))
            except Exception:
                pass  # Metrics are best-effort
        else:
            queues = list(Queue.listall(org=cfg.org, limit=limit, deleted=deleted, state=state))
            qualifier = " ".join(filter(None, ("deleted" if deleted else "", state or "")))
            if not queues:
                console.print(f"[yellow]No {qualifier + ' ' if qualifier else ''}queues found.[/yellow]")
                return
            title = f"{qualifier.capitalize()} queues" if qualifier else "Queues"
            rows = rows_for_format(queues, cfg.output_format)
            if cfg.output_format not in ("json", "json-raw"):
                rows = _uniform_rows(rows)
            rendered = common.format(title, rows, cfg.output_format)
            json_args = ["flyte -of json get queue"]
            if deleted:
                json_args.append("--deleted")
            if state:
                json_args.append(f"--state {state}")
            if limit != 100:
                json_args.append(f"--limit {limit}")
            console.print(_tighten(rendered, console, json_hint=" ".join(json_args)))
    except Exception as e:
        raise click.ClickException(f"Unable to get queue(s): {e}") from e


# Shorter headers for the queue table, keyed by the ``__rich_repr__`` field.
_QUEUE_HEADERS = {
    "run_concurrency": "Runs",
    "action_concurrency": "Actions",
    "max_resources": "Max resources",
    "max_accelerators": "Max accelerators",
    "cluster_pool": "Pool",
    "cluster_managed": "Managed",
    "deleted_at": "Deleted at",
}

# Columns the queue table leaves out, first to last, when the terminal is too
# narrow for all of them. Name, status, the concurrency limits, project,
# domain and deleted_at (on a --deleted listing) always stay. The listing is
# org-wide, so project and domain are what tell two same-named queues apart.
_QUEUE_DROP_ORDER = (
    "updated by",
    "created by",
    "cluster_managed",
    "clusters",
    "max_accelerators",
    "max_resources",
    "depth",
    "priority",
    "cluster_pool",
    "scheduling",
)


def _uniform_rows(rows: list) -> list:
    """Give every row the same keys, in the same order, blank where a queue has none.

    ``Queue.__rich_repr__`` yields cluster_pool, project, domain and deleted_at
    only when set, and ``common.format`` takes the headers from the first row
    alone. Without this an org-scoped queue listed first leaves a
    project-scoped queue's project in a column with no header, and every value
    after it shifted one column over.
    """
    order: list = []
    for row in rows:
        at = -1
        for key, _ in row:
            if key in order:
                at = order.index(key)
            else:
                at += 1
                order.insert(at, key)
    return [[(key, dict(row).get(key, "")) for key in order] for row in rows]


def _tighten(rendered, console=None, json_hint: str = "flyte -of json get queue"):
    """Fit the queue table to its contents and, given a console, to its width.

    ``common.format`` builds the table with ``expand=True``, which pads every
    column in proportion to its width to fill the console. With a dozen columns
    that is a lot of dead space between narrow values, and on a narrow terminal
    it folds every column down to a letter or two per line. Here the table is
    sized to its contents, and when it is wider than the console the least
    useful columns are left out (in ``_QUEUE_DROP_ORDER``) with a caption naming
    them and the ``json_hint`` command that shows them all. Cells stay on one
    line unless even the kept columns do not fit, in which case they fold onto
    more lines rather than being cut. Non-table output formats pass through
    untouched.
    """
    from rich.measure import Measurement
    from rich.table import Table

    if not isinstance(rendered, Table):
        return rendered
    rendered.expand = False
    keys = {}
    for column in rendered.columns:
        key = str(column.header).lower()
        keys[id(column)] = key
        column.header = _QUEUE_HEADERS.get(key, column.header)
        # Rich narrows the widest wrappable columns first, so short values such
        # as the concurrency limits keep their width the longest, and fold
        # (not ellipsis) means a value that must narrow wraps instead of
        # losing characters.
        column.no_wrap = False
        column.overflow = "fold"
        # flyte (2.13+) pins short columns to their values' width when it judges the table too
        # wide for its own console; this sizes the table for the console it is printed to.
        column.width = None
    if console is None:
        return rendered

    # Measured without the console's width limit, which Measurement.get would
    # otherwise clamp the natural width to.
    unbounded = console.options.update_width(10**6)

    def too_wide() -> bool:
        return Measurement.get(console, unbounded, rendered).maximum > console.width

    hidden = []
    for key in _QUEUE_DROP_ORDER:
        if not too_wide():
            break
        for column in list(rendered.columns):
            if keys[id(column)] == key:
                rendered.columns.remove(column)
                hidden.append(str(column.header))
    if hidden:
        rendered.caption = (
            f"[dim]Hidden at this width: {', '.join(hidden)}. "
            f"Widen the terminal, or run `{json_hint}` to see every column.[/dim]"
        )
    return rendered


# ---------------------------------------------------------------------------
# Watch display helpers
# ---------------------------------------------------------------------------


def _pct_color(ratio: float) -> str:
    if ratio >= 0.9:
        return "bright_red"
    if ratio >= 0.7:
        return "yellow"
    return "medium_purple1"


def _bar_style(ratio: float) -> str:
    if ratio >= 0.9:
        return "bright_red"
    if ratio >= 0.7:
        return "yellow"
    return "medium_purple1"


def _render_metric_block(label: str, used: int, cap: int):
    """Render a single metric: header row with label/value/pct, then a slim bar.

    A cap of 0 means the queue sets no limit on this count, so it reads as
    ``used / Unlimited`` with no percentage and no bar, as in the console.
    """
    from rich.progress_bar import ProgressBar
    from rich.table import Table
    from rich.text import Text

    block = Table.grid(padding=0, expand=True)
    block.add_column("label", ratio=1)
    block.add_column("value", justify="right")
    block.add_column("pct", justify="right", min_width=6)

    if cap <= 0:
        block.add_row(Text(label, style="bold"), Text(f"{used:,} / Unlimited", style="dim"), Text(""))
        return block

    ratio = used / cap
    pct = ratio * 100
    color = _pct_color(ratio)
    style = _bar_style(ratio)

    block.add_row(
        Text(label, style="bold"),
        Text(f"{used:,} / {cap:,}", style="dim"),
        Text(f"{pct:.0f}%", style=color),
    )
    bar = ProgressBar(
        total=cap,
        completed=min(used, cap),
        width=None,
        style="bar.back",
        complete_style=style,
        finished_style=style,
    )
    # bar spans all columns
    block.add_row(bar, "", "")
    return block


_QUANTITY_SUFFIXES = {
    "Ki": 1024,
    "Mi": 1024**2,
    "Gi": 1024**3,
    "Ti": 1024**4,
    "Pi": 1024**5,
    "k": 1e3,
    "M": 1e6,
    "G": 1e9,
    "T": 1e12,
    "P": 1e15,
    "m": 1e-3,
}


def _parse_quantity(q: str) -> float:
    """Kubernetes quantity ("1500m", "3Gi", "8") to a float in base units (cores, bytes, count)."""
    q = str(q).strip()
    for suffix, mult in sorted(_QUANTITY_SUFFIXES.items(), key=lambda kv: -len(kv[0])):
        if q.endswith(suffix):
            return float(q[: -len(suffix)]) * mult
    return float(q)


def _human_quantity(name: str, value: float) -> str:
    if name in ("memory", "ephemeral_storage"):
        for unit, mult in (("Ti", 1024**4), ("Gi", 1024**3), ("Mi", 1024**2), ("Ki", 1024)):
            if value >= mult:
                v = value / mult
                return f"{v:.0f}{unit}" if v == int(v) else f"{v:.1f}{unit}"
        return f"{value:.0f}"
    return f"{value:.0f}" if value == int(value) else f"{value:.2f}".rstrip("0").rstrip(".")


_SPARK = "▁▂▃▄▅▆▇█"


def _sparkline(ratios: list[float]) -> str:
    return "".join(_SPARK[min(len(_SPARK) - 1, int(max(0.0, min(1.0, r)) * (len(_SPARK) - 1)))] for r in ratios)


def _fmt_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m{seconds % 60:02d}s"
    return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"


def _resource_rows(metrics: dict):
    """Per-dimension (name, used, cap-or-None, ratio) for the cap bars: every bounded
    dimension, plus any unbounded one with demand in flight (shown without a bar)."""
    used = metrics.get("in_flight_resources") or {}
    caps = metrics.get("max_resources") or {}
    rows = []
    # No gpu row: there is no GPU total (in_flight_resources never carries one);
    # GPUs are the per-type bars below.
    for name in MAX_RESOURCE_NAMES:
        if name not in caps and name not in used:
            continue
        u = _parse_quantity(used.get(name, "0"))
        c = _parse_quantity(caps[name]) if name in caps else None
        rows.append((name, u, c, (u / c if c else 0.0) if c is not None else None))
    return rows


def _accelerator_rows(metrics: dict):
    """Per-cap (selector, charged, cap) for the accelerator bars — one row per
    max_accelerators cap with what the in-flight split charges against it — plus,
    without a bar, any in-flight GPUs no cap covers: `nvidia_gpu` for GPUs
    requested without a device, `other` for devices."""
    caps = metrics.get("max_accelerators") or {}
    charged = metrics.get("accelerator_charges") or {}
    rows: list[tuple[str, float, float | None]] = [
        (sel, float(charged.get(sel, 0)), float(cap)) for sel, cap in caps.items()
    ]
    for key, count in charged.items():
        if key != ACCELERATOR_OTHER and key not in caps and count:
            rows.append((key, float(count), None))
    if charged.get(ACCELERATOR_OTHER):
        rows.append((ACCELERATOR_OTHER, float(charged[ACCELERATOR_OTHER]), None))
    return rows


def _render_resource_block(name: str, used: float, cap: float | None, label: str | None = None):
    """One cap dimension: label, `used / cap` and percentage, then a slim bar. An
    unbounded dimension with demand in flight shows its usage without a bar."""
    from rich.progress_bar import ProgressBar
    from rich.table import Table
    from rich.text import Text

    label = label or name
    block = Table.grid(padding=(0, 1), expand=True)
    block.add_column("label", ratio=1)
    block.add_column("value", justify="right")
    block.add_column("pct", justify="right", min_width=6)
    if cap is None:
        block.add_row(
            Text(label, style="bold"),
            Text(f"{_human_quantity(name, used)} in flight", style="dim"),
            Text("∞", style="dim"),
        )
        return block
    ratio = used / cap if cap > 0 else (1.0 if used > 0 else 0.0)
    block.add_row(
        Text(label, style="bold"),
        Text(f"{_human_quantity(name, used)} / {_human_quantity(name, cap)}", style="dim"),
        Text(f"{ratio * 100:.0f}%", style=_pct_color(ratio)),
    )
    bar = ProgressBar(
        total=max(cap, 1e-9),
        completed=min(used, cap),
        width=None,
        style="bar.back",
        complete_style=_bar_style(ratio),
        finished_style=_bar_style(ratio),
    )
    block.add_row(bar, "", "")
    return block


def _head_of_line_panel(metrics: dict, name: str):
    """The banner shown while the queue's head is waiting for resources (strict_fifo)."""
    from rich.panel import Panel
    from rich.text import Text

    if not metrics.get("head_blocked"):
        return None
    since = metrics.get("head_blocked_since")
    for_ = f" for {_fmt_duration(metrics['observed_at'] - since)}" if since else ""
    waiting = max(0, metrics.get("current_depth", 0) - metrics.get("actions_in_flight", 0))
    body = Text()
    body.append(f"HEAD-OF-LINE BLOCK{for_}\n", style="bold bright_red")
    body.append(
        f"The action at the head of the queue does not fit the cap; under strict_fifo nothing behind it "
        f"is dispatched ({waiting} waiting). It is admitted as soon as enough in-flight work completes.\n",
        style="white",
    )
    body.append(
        f"To let smaller actions overtake it:  flyte update queue {name} --scheduling greedy_capacity", style="dim"
    )
    return Panel(body, border_style="bright_red", padding=(0, 1))


def _render_metrics(metrics: dict, queue=None):
    """Build a rich Panel showing queue metrics with slim progress bars.

    The integer limits first, then one bar per capped resource dimension, then the
    head-of-line banner when the queue's head is waiting on the cap.
    """
    from datetime import datetime, timezone

    from rich.panel import Panel
    from rich.table import Table

    outer = Table.grid(padding=(1, 2))
    outer.add_column(ratio=1)

    outer.add_row(_render_metric_block("Runs in-flight", metrics["runs_in_flight"], metrics["run_concurrency"]))
    outer.add_row(
        _render_metric_block("Actions in-flight", metrics["actions_in_flight"], metrics["action_concurrency"])
    )
    outer.add_row(_render_metric_block("Queue depth", metrics["current_depth"], metrics["depth"]))
    for res_name, res_used, res_cap, _ in _resource_rows(metrics):
        outer.add_row(_render_resource_block(res_name, res_used, res_cap, label=f"Cap: {res_name}"))
    for acc_name, acc_used, acc_cap in _accelerator_rows(metrics):
        outer.add_row(_render_resource_block("gpu", acc_used, acc_cap, label=f"Cap: {acc_name}"))
    hol = _head_of_line_panel(metrics, metrics["name"])
    if hol is not None:
        outer.add_row(hol)

    ts = datetime.fromtimestamp(metrics["observed_at"], tz=timezone.utc).strftime("%H:%M:%S UTC")
    footer_parts = [f"last updated {ts}"]

    status_str = ""
    if queue:
        status_color = {
            "active": "green",
            "draining": "yellow",
            "drained": "dim",
            "deleting": "bright_red",
            "deleted": "bright_red",
        }.get(queue.status, "white")
        status_str = f"  [{status_color}]{queue.status}[/{status_color}]"
        if queue.cluster_managed:
            footer_parts.append("cluster-managed")
        footer_parts.append(f"priority: {queue.priority}")
        if queue.cluster_pool:
            footer_parts.append(f"pool: {queue.cluster_pool}")
        if queue.clusters:
            footer_parts.append(f"clusters: {', '.join(queue.clusters)}")
        if queue.max_resources:
            footer_parts.append(f"max resources: {format_max_resources(queue.max_resources)}")
        if queue.max_accelerators:
            footer_parts.append(f"max accelerators: {format_max_accelerators(queue.max_accelerators)}")
    # From the metrics when the scheduler reported it: that is the policy it is
    # actually applying, and a pool-wide watch has no spec to read. Otherwise
    # the metrics only echo the spec Queue.watch read when the stream opened,
    # so the queue re-fetched on this update is the fresher source.
    if queue is not None and not metrics.get("scheduling_reported"):
        sched = queue.scheduling
    else:
        sched = metrics.get("scheduling") or (queue.scheduling if queue else "")
    if sched:
        footer_parts.append(f"scheduling: {sched}")

    # A footer row inside the panel rather than the panel subtitle: a subtitle
    # is cut to one line at the panel width, which dropped the end of the
    # details ("pool: de") on an 80-column terminal.
    outer.add_row(_FooterLine(footer_parts))
    title = f"[bold]{metrics['name']}[/bold]{status_str}"
    return Panel(outer, title=title, border_style="dim")


class _FooterLine:
    """Dim ``a  |  b  |  c`` details that wrap between parts, not inside one.

    Each part goes on the current line when it fits and starts a new line when
    it does not, so a narrow terminal shows every part whole. A part wider than
    the line on its own wraps like ordinary text.
    """

    _SEP = "  |  "

    def __init__(self, parts: list[str]):
        self.parts = parts

    def __rich_console__(self, console, options):
        from rich.cells import cell_len
        from rich.text import Text

        width = options.max_width
        lines: list[str] = []
        for part in self.parts:
            if lines and cell_len(lines[-1] + self._SEP + part) <= width:
                lines[-1] += self._SEP + part
            else:
                lines.append(part)
        yield Text("\n".join(lines), style="dim")


def _watch_queue(console, name: str, org: str, domain: str, project: str, *, queue_cls: type[Queue]) -> None:
    """Stream live queue metrics using rich Live display."""
    from rich.console import Console
    from rich.live import Live

    queue = queue_cls.get(name, org=org, domain=domain, project=project)
    console.print(f"Watching queue [cyan]{name}[/cyan]  (Ctrl+C to stop)\n")

    # Use a console that auto-detects the real terminal width so that
    # Live's cursor-up count matches the actual number of physical lines.
    live_console = Console(force_terminal=True)
    try:
        with Live(console=live_console, refresh_per_second=4) as live:
            for metrics in queue_cls.watch(name, org=org, domain=domain, project=project):
                # Re-fetch queue config occasionally to pick up status changes
                try:
                    queue = queue_cls.get(name, org=org, domain=domain, project=project)
                except Exception:
                    pass
                live.update(_render_metrics(metrics, queue))
    except KeyboardInterrupt:
        console.print("\n[dim]Watch stopped.[/dim]")


def _budget_cell(name: str, metrics: dict, history: list[float]):
    """`used/cap ▁▂▃ 50%` for one dimension of the dashboard; `—` when the queue does not
    bound it and nothing is in flight."""
    from rich.text import Text

    used = metrics.get("in_flight_resources") or {}
    caps = metrics.get("max_resources") or {}
    if name not in caps and name not in used:
        return Text("—", style="dim")
    u = _parse_quantity(used.get(name, "0"))
    if name not in caps:
        return Text(f"{_human_quantity(name, u)} / ∞", style="dim")
    c = _parse_quantity(caps[name])
    ratio = u / c if c > 0 else (1.0 if u > 0 else 0.0)
    t = Text(f"{_human_quantity(name, u)}/{_human_quantity(name, c)} ", style=_pct_color(ratio))
    t.append(_sparkline(history[-16:]) or "", style="dim")
    t.append(f" {ratio * 100:3.0f}%", style=_pct_color(ratio))
    return t


def _gpu_cell(metrics: dict):
    """The dashboard's GPU column: devices in flight summed over the per-type split
    (there is no GPU total on the wire, and per-type caps do not add up to one
    bound); `—` when nothing GPU is in flight."""
    from rich.text import Text

    total = sum(int(n) for n in (metrics.get("in_flight_accelerators") or {}).values())
    if total <= 0:
        return Text("—", style="dim")
    return Text(f"{total} in flight", style="dim")


def _render_pool_dashboard(snapshot: list[dict], history: dict, org: str):
    """One row per live queue across the watched pools: caps with utilization and a
    sparkline of recent utilization, the integer counters, and the head-of-line state."""
    from datetime import datetime, timezone

    from rich.table import Table
    from rich.text import Text

    org = org or next((m.get("organization") for m in snapshot if m.get("organization")), "") or ""
    table = Table(title=f"[bold]Queues — {org}[/bold]  [dim](Ctrl+C to stop)[/dim]", expand=False, border_style="dim")
    table.add_column("Pool")
    table.add_column("Queue", style="cyan")
    table.add_column("Sched")
    table.add_column("CPU")
    table.add_column("Memory")
    table.add_column("GPU")
    table.add_column("Runs", justify="right")
    table.add_column("Actions", justify="right")
    table.add_column("Waiting", justify="right")
    table.add_column("Head of line")
    blocked = 0
    for m in snapshot:
        key = f"{m.get('pool', '')}/{m['name']}"
        h = history.setdefault(key, [])
        cap_cpu = _parse_quantity((m.get("max_resources") or {}).get("cpu", "0"))
        used_cpu = _parse_quantity((m.get("in_flight_resources") or {}).get("cpu", "0"))
        h.append(used_cpu / cap_cpu if cap_cpu > 0 else 0.0)
        del h[:-64]
        waiting = max(0, m["current_depth"] - m["actions_in_flight"])
        if m.get("head_blocked"):
            blocked += 1
            since = m.get("head_blocked_since")
            head = Text(
                f"⛔ blocked {_fmt_duration(m['observed_at'] - since) if since else ''}".rstrip(),
                style="bold bright_red",
            )
        elif waiting:
            head = Text(f"{waiting} waiting", style="yellow")
        else:
            head = Text("clear", style="green")
        sched = m.get("scheduling", "")
        table.add_row(
            m.get("pool", ""),
            m["name"],
            Text(sched, style="bright_red" if m.get("head_blocked") else ""),
            _budget_cell("cpu", m, h),
            _budget_cell("memory", m, []),
            _gpu_cell(m),
            f"{m['runs_in_flight']}" + (f"/{m['run_concurrency']}" if m.get("run_concurrency") else ""),
            f"{m['actions_in_flight']}" + (f"/{m['action_concurrency']}" if m.get("action_concurrency") else ""),
            str(waiting),
            head,
        )
    if snapshot:
        ts = datetime.fromtimestamp(max(m["observed_at"] for m in snapshot), tz=timezone.utc).strftime("%H:%M:%S UTC")
        foot = f"last updated {ts}  |  {len(snapshot)} queue(s)"
        if blocked:
            foot += (
                f"  |  [bright_red]{blocked} head-of-line block(s)[/bright_red] — strict_fifo holds the line; "
                "`flyte update queue NAME --scheduling greedy_capacity` lets smaller work overtake"
            )
        table.caption = f"[dim]{foot}[/dim]"
    return table


def _watch_pool(console, org: str, pools: list[str] | None, *, queue_cls: type[Queue]) -> None:
    """Live dashboard of every live queue in the org's pools (or the given pools)."""
    from rich.console import Console
    from rich.live import Live

    console.print(f"Watching queues in [cyan]{', '.join(pools) if pools else 'every pool'}[/cyan]  (Ctrl+C to stop)\n")
    live_console = Console(force_terminal=True)
    history: dict = {}
    try:
        with Live(console=live_console, refresh_per_second=4) as live:
            for snapshot in queue_cls.watch_pool(org=org, pools=pools):
                live.update(_render_pool_dashboard(snapshot, history, org))
    except KeyboardInterrupt:
        console.print("\n[dim]Watch stopped.[/dim]")


# ---------------------------------------------------------------------------
# YAML helpers for interactive editing
# ---------------------------------------------------------------------------


def _queue_to_yaml(queue) -> str:
    """Serialize a Queue to YAML for interactive editing."""
    import yaml as _yaml

    data = {
        "name": queue.name,
        "run_concurrency": queue.run_concurrency,
        "action_concurrency": queue.action_concurrency,
        "depth": queue.depth,
        "priority": queue.priority,
        "clusters": queue.clusters,
        "cluster_pool": queue.cluster_pool,
        # Always emitted, {} when uncapped, so the key is there to fill in and
        # "delete the key" (leave alone) stays distinct from "empty it" (clear).
        "max_resources": queue.max_resources,
        # Same contract: {} when uncapped; selectors are canonical (nvidia_gpu/nvidia-t4)
        # but task shorthand (T4, A100/1g.5gb) is accepted when editing. nvidia_gpu
        # alone is the cap on GPUs requested without a device.
        "max_accelerators": queue.max_accelerators,
        "scheduling": queue.scheduling,
    }
    if queue.project:
        data["project"] = queue.project
    if queue.domain:
        data["domain"] = queue.domain
    # Said up front when it applies to this queue, so the clusters/cluster_pool
    # edits it rules out are known before they are typed.
    managed_note = (
        "# THIS QUEUE IS MANAGED BY THE CLUSTER OF THE SAME NAME: its clusters and\n"
        "#   cluster pool belong to that cluster and edits to either are rejected.\n"
        if queue.cluster_managed
        else ""
    )
    comment = managed_note + (
        "# Edit queue configuration below.\n"
        "# Priority: min, medium, max\n"
        "# Clusters: list of cluster names, or ['*'] for all clusters in the pool\n"
        "#   (the wildcard cannot be mixed with explicit names)\n"
        "# Cluster pool: required — the server rejects updates without an explicit\n"
        "#   pool, so leaving it as-is resends the current one. Changing it moves the\n"
        "#   queue: the clusters above must belong to the target pool, and the queue\n"
        "#   must already be drained (flyte update queue NAME --drain).\n"
        "# A cluster's co-named implicit queue is the exception: its clusters and\n"
        "#   cluster pool are managed by that cluster and edits to either are rejected\n"
        "#   (move the cluster with `flyte update cluster NAME --pool ...` instead).\n"
        "#   Its other fields stay editable.\n"
        "# Max resources: cap on the summed request of the queue's dispatched,\n"
        "#   not-yet-completed actions, as name: quantity (Kubernetes quantities,\n"
        f"#   e.g. cpu: '64', memory: 512Gi). Names: {', '.join(MAX_RESOURCE_NAMES)}.\n"
        "#   A name left out is unlimited — 0 is a hard cap forbidding every request\n"
        "#   on it. Set it to {} to remove the cap; delete the key to leave it as is.\n"
        "# Max accelerators: cap per accelerator type, as selector: count (e.g. H100: 10,\n"
        "#   A100/1g.5gb: 1). nvidia_gpu alone caps the GPUs requested without a device.\n"
        "#   Set it to {} to remove the caps; delete the key to leave them as is.\n"
        "# Scheduling: what the resource gate does when the head of the queue does not\n"
        "#   fit the remaining capacity — strict_fifo holds the line behind it,\n"
        "#   greedy_capacity skips it and keeps packing. Names: "
        f"{', '.join(SCHEDULING_VALUES)}.\n"
        f"#   {SCHEDULING_UNSPECIFIED}: the queue has no policy (the default and cluster\n"
        "#   queues start this way) and is ordered by project round-robin; leave it to\n"
        "#   keep that, or set a policy to change the order.\n"
    )
    return comment + "\n" + _yaml.safe_dump(data, default_flow_style=False, sort_keys=False)


# ---------------------------------------------------------------------------
# update queue
# ---------------------------------------------------------------------------


@click.command("queue")
@click.argument("name", type=str)
@click.option("--project", type=str, default="", help="Scope to a project")
@click.option("--domain", type=str, default="", help="Scope to a domain")
@click.option("--drain", is_flag=True, help="Begin draining the queue")
@click.option("--activate", is_flag=True, help="Re-activate a draining or drained queue")
@click.option("--edit", "edit_mode", is_flag=True, help="Open an editor to modify queue settings")
@click.option(
    "--max-resources",
    "max_resources",
    type=str,
    multiple=True,
    callback=_parse_max_resources,
    help="Set the queue's resource cap, NAME=QUANTITY, repeatable per dimension "
    f"({', '.join(MAX_RESOURCE_NAMES)}). Replaces the whole cap: dimensions "
    "not named here become unbounded.",
)
@click.option(
    "--clear-max-resources",
    is_flag=True,
    help="Lift the queue's resource cap entirely (every dimension unlimited).",
)
@click.option(
    "--max-accelerators",
    "max_accelerators",
    metavar="SELECTOR=COUNT",
    multiple=True,
    callback=_parse_max_accelerators,
    help="Set the queue's per-accelerator caps, SELECTOR=COUNT, repeatable. Replaces the whole set: "
    "accelerators not named here become unlimited. " + _MAX_ACCELERATORS_HELP,
)
@click.option(
    "--clear-max-accelerators",
    is_flag=True,
    help="Lift the queue's per-accelerator caps entirely.",
)
@click.option("--scheduling", type=_SCHEDULING_CHOICES, default=None, help=_SCHEDULING_HELP)
@click.pass_obj
def update_queue(
    cfg,
    name: str,
    project: str,
    domain: str,
    drain: bool,
    activate: bool,
    edit_mode: bool,
    max_resources: dict[str, str] | None,
    clear_max_resources: bool,
    max_accelerators: dict[str, int] | None,
    clear_max_accelerators: bool,
    scheduling: str | None,
):
    """Update a queue.

    Use --drain to begin draining (stops new submissions). Any queue can be
    drained, including one referenced as run.default_queue in settings —
    runs that resolve to a queue that is not accepting work are rejected at
    creation with an actionable error. Only deleting such a queue is refused
    (see `flyte delete queue`).
    Use --activate to re-activate a draining or drained queue.
    Use --edit to interactively modify queue configuration, including moving
    the queue to a different cluster pool. A pool move is only accepted once the
    queue is fully drained, so --drain it first and wait for its status to reach
    'drained'; --activate it again after the move.

    Examples:

        $ flyte update queue my-queue --drain

        $ flyte update queue my-queue --activate

        $ flyte update queue my-queue --edit

    Moving a queue to another cluster pool:

        $ flyte update queue my-queue --drain     # wait for status 'drained'

        $ flyte update queue my-queue --edit      # set cluster_pool: other-pool

        $ flyte update queue my-queue --activate

    Set or lift the resource cap without opening an editor:

        $ flyte update queue shared --max-resources cpu=512 --max-resources memory=4Ti

        $ flyte update queue shared --clear-max-resources

        $ flyte update queue shared --scheduling greedy_capacity

    Set or lift the accelerator caps the same way. --max-accelerators replaces
    the whole set, so pass every cap the queue should keep:

        $ flyte update queue shared --max-accelerators nvidia_gpu=16 \\
            --max-accelerators H100=64

        $ flyte update queue shared --clear-max-accelerators
    """
    if drain and activate:
        raise click.ClickException("Cannot specify both --drain and --activate")
    if max_resources and clear_max_resources:
        raise click.ClickException("Cannot specify both --max-resources and --clear-max-resources")
    if max_accelerators and clear_max_accelerators:
        raise click.ClickException("Cannot specify both --max-accelerators and --clear-max-accelerators")
    # An empty dict is the wire form of "no cap"; None means "leave it alone".
    cap = {} if clear_max_resources else max_resources
    acc_cap = {} if clear_max_accelerators else max_accelerators
    if not drain and not activate and not edit_mode and cap is None and acc_cap is None and scheduling is None:
        raise click.ClickException(
            "Must specify --drain, --activate, --edit, --max-resources, --clear-max-resources, "
            "--max-accelerators, --clear-max-accelerators or --scheduling"
        )

    import yaml as _yaml
    from flyte.cli import _common as common

    from flyteplugins.union.cli import edit_with_retry
    from flyteplugins.union.remote import Queue

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        if drain:
            queue = Queue.drain(name, org=cfg.org, domain=domain, project=project)
            console.print(f"[green]✓[/green] Queue [cyan]{name}[/cyan] is now draining")
            console.print(common.format(f"Queue {name}", [queue], "json"))
        elif activate:
            queue = Queue.activate(name, org=cfg.org, domain=domain, project=project)
            console.print(f"[green]✓[/green] Queue [cyan]{name}[/cyan] is now active")
            console.print(common.format(f"Queue {name}", [queue], "json"))
        elif cap is not None or acc_cap is not None or scheduling is not None:
            # Non-interactive spec change. Queue.update reads the current spec
            # and overwrites only what it is given, so the queue's other
            # settings are carried through untouched — the flags can be set in
            # one call, and each is left alone when its value is None.
            queue = Queue.update(
                name,
                org=cfg.org,
                domain=domain,
                project=project,
                max_resources=cap,
                max_accelerators=acc_cap,
                scheduling=scheduling,
            )
            if cap:
                console.print(f"[green]✓[/green] Queue [cyan]{name}[/cyan] resource cap set")
            elif cap is not None:
                console.print(f"[green]✓[/green] Queue [cyan]{name}[/cyan] resource cap lifted")
            if scheduling is not None:
                console.print(f"[green]✓[/green] Queue [cyan]{name}[/cyan] scheduling is now {scheduling}")
            console.print(common.format(f"Queue {name}", [queue], "json"))
        else:
            # Interactive edit
            current = Queue.get(name, org=cfg.org, domain=domain, project=project)
            yaml_text = _queue_to_yaml(current)

            def _apply(edited_yaml):
                data = _yaml.safe_load(edited_yaml)
                clusters = data.get("clusters")
                # An empty/removed cluster_pool means "keep the current pool" —
                # a queue always belongs to one, so it cannot be cleared.
                cluster_pool = data.get("cluster_pool") or None
                # max_resources: key removed (or null) leaves the cap alone, {}
                # clears it, a mapping replaces it. YAML reads `cpu: 8` as an
                # int, so values go back to strings for the quantity check.
                max_resources = data.get("max_resources")
                if max_resources is not None:
                    if not isinstance(max_resources, dict):
                        raise ValueError(
                            "max_resources must be a mapping of resource name to quantity, "
                            "e.g. {cpu: '64', memory: 512Gi}, or {} to remove the cap"
                        )
                    max_resources = {str(k): str(v) for k, v in max_resources.items()}
                # max_accelerators: the same three-way rule, {selector: count}.
                max_accelerators = data.get("max_accelerators")
                if max_accelerators is not None and not isinstance(max_accelerators, dict):
                    raise ValueError(
                        "max_accelerators must be a mapping of accelerator selector to device count, "
                        "e.g. {T4: 2, 'A100/1g.5gb': 1, nvidia_gpu: 8}, or {} to remove the caps"
                    )
                return Queue.update(
                    name,
                    org=cfg.org,
                    domain=domain,
                    project=project,
                    run_concurrency=data.get("run_concurrency"),
                    action_concurrency=data.get("action_concurrency"),
                    depth=data.get("depth"),
                    priority=data.get("priority"),
                    clusters=clusters,
                    cluster_pool=cluster_pool,
                    max_resources=max_resources,
                    max_accelerators=max_accelerators,
                    # "unspecified" (no policy) is shown, not set: leaving it keeps it.
                    scheduling=None
                    if data.get("scheduling") in (None, SCHEDULING_UNSPECIFIED)
                    else data.get("scheduling"),
                )

            result = edit_with_retry(yaml_text, _apply, console=console, noun="queue")
            if result and result != "no_changes":
                console.print(f"[green]✓[/green] Successfully updated queue: [cyan]{name}[/cyan]")
    except Exception as e:
        raise click.ClickException(f"Unable to update queue: {e}") from e


# ---------------------------------------------------------------------------
# delete queue
# ---------------------------------------------------------------------------


@click.command("queue")
@click.argument("name", type=str)
@click.option("--project", type=str, default="", help="Scope to a project")
@click.option("--domain", type=str, default="", help="Scope to a domain")
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def delete_queue(cfg, name: str, project: str, domain: str, yes: bool):
    """Delete a queue.

    The queue must not be accepting work: an active queue is rejected and has
    to be drained first (`flyte update queue NAME --drain`), so deleting a
    serving queue always takes two deliberate steps. A drained queue — already
    confirmed empty — is soft-deleted right away. A queue still draining
    enters the 'deleting' state instead: it stays listed, and becomes
    'deleted' once its remaining work is cleaned up. Deletion cannot be
    cancelled; a deleted queue can be restored with `flyte undelete queue`.

    The delete is a soft delete: the queue stops being scheduled on and drops out
    of the `flyte get queue` listing (fetching it by name still works and shows
    when it was deleted), but it keeps its name reserved — creating a queue with
    the same name is rejected until it is restored with `flyte undelete queue`.

    A queue referenced as run.default_queue in settings at any scope cannot be
    deleted until those settings are updated or unset. The reserved 'default'
    queue is no exception: it can be drained and deleted like any other queue,
    but while it is deleted, runs that name no queue (and have no
    run.default_queue setting) are rejected.

    Examples:

        $ flyte update queue my-queue --drain

        $ flyte delete queue my-queue

        $ flyte delete queue my-queue --yes
    """
    from flyte.cli import _common as common

    from flyteplugins.union.remote import Queue

    cfg.init(project="", domain="")
    console = common.get_console()

    if not yes:
        click.confirm(f"Are you sure you want to delete queue '{name}' in org '{cfg.org}'?", abort=True)

    try:
        queue = Queue.delete(name, org=cfg.org, domain=domain, project=project)
        if queue.status == "deleting":
            console.print(f"[green]✓[/green] Queue [cyan]{name}[/cyan] is now deleting")
            console.print(
                "[dim]It becomes 'deleted' once its remaining work is cleaned up; "
                f"watch it with:[/dim] flyte get queue {name}"
            )
        else:
            console.print(f"[green]✓[/green] Successfully deleted queue: [cyan]{name}[/cyan]")
        console.print("[dim]Restore it with:[/dim] flyte undelete queue " + name)
    except Exception as e:
        raise click.ClickException(f"Unable to delete queue: {e}") from e


# ---------------------------------------------------------------------------
# undelete queue
# ---------------------------------------------------------------------------


# Attached to the top-level `flyte undelete` group in cli/undelete.py.
@click.command("queue")
@click.argument("name", type=str)
@click.option("--project", type=str, default="", help="Scope to a project")
@click.option("--domain", type=str, default="", help="Scope to a domain")
@click.pass_obj
def undelete_queue(cfg, name: str, project: str, domain: str):
    """Restore a soft-deleted queue.

    The queue comes back with the configuration it had when it was deleted,
    always in the 'drained' state — activate it to let it accept work again. A
    queue still 'deleting' cannot be undeleted; its deletion has to finish
    first. List the queues eligible for this with `flyte get queue --deleted`.

    Every cluster the queue routes to must be live and in its pool, and the pool
    must be live too. A cluster's co-named queue therefore cannot be restored
    while its cluster is deleted — `flyte undelete cluster NAME` brings it back
    with the cluster; while the cluster is live, it undeletes like any other
    queue.

    Examples:

        $ flyte get queue --deleted

        $ flyte undelete queue my-queue

        $ flyte update queue my-queue --activate
    """
    from flyte.cli import _common as common

    from flyteplugins.union.remote import Queue

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        queue = Queue.undelete(name, org=cfg.org, domain=domain, project=project)
        console.print(f"[green]✓[/green] Successfully restored queue: [cyan]{name}[/cyan]")
        console.print(common.format(f"Queue {name}", [queue], "json"))
        console.print(f"[dim]The queue is {queue.status}; activate it with:[/dim] flyte update queue {name} --activate")
    except Exception as e:
        raise click.ClickException(f"Unable to undelete queue: {e}") from e
