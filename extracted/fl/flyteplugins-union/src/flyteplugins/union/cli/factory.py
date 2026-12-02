"""``flyte factory``: deploy, materialize, and inspect factories.

Top-level group entry point. ``flyte.cli._common`` is imported inside command bodies:
importing it at module top re-enters the plugin loader while this module is loading.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import rich_click as click


@click.group("factory")
def factory() -> None:
    """Factories: graphs of artifacts wired by deployed tasks, materialized on demand.

    A factory deploys as a task of type ``factory``. Running that task for a target artifact
    and a partition selector is a materialization; a range selector is a backfill.
    """


# -------------------------------------------------------------------------------------------
# helpers
# -------------------------------------------------------------------------------------------


def _load_factories(path: Path, only: Optional[str]) -> List[Any]:
    from flyteplugins.union.factory import Factory

    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise click.ClickException(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    found = [v for v in vars(module).values() if isinstance(v, Factory)]
    if only:
        found = [f for f in found if f.name == only]
    if not found:
        raise click.ClickException(f"No Factory objects found in {path}" + (f" named {only}" if only else ""))
    return found


def _parse_versions(items: Tuple[str, ...]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for item in items:
        name, sep, version = item.partition("=")
        if not sep or not name.strip() or not version.strip():
            raise click.ClickException(f"--version expects artifact=version; got {item!r}")
        out[name.strip()] = version.strip()
    return out


def _parse_partitions(items: Tuple[str, ...]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise click.ClickException(f"--partition expects dim=value, dim=a..b, or dim=a,b; got {item!r}")
        k, v = item.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _parse_params(items: Tuple[str, ...]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for item in items:
        if "=" not in item or "." not in item.split("=", 1)[0]:
            raise click.ClickException(f"--param expects task.name=value; got {item!r}")
        key, raw = item.split("=", 1)
        task, param = key.rsplit(".", 1)
        try:
            value: Any = json.loads(raw)
        except json.JSONDecodeError:
            value = raw
        out.setdefault(task, {})[param] = value
    return out


def _print_plan(console: Any, plan: Dict[str, Any]) -> None:
    from rich.table import Table

    table = Table(title=f"Plan for {plan.get('target')}", show_lines=False)
    table.add_column("Artifact")
    table.add_column("Instances", justify="right")
    table.add_column("States")
    counts = plan.get("counts", {})
    for node in plan.get("order", []):
        c = counts.get(node, {})
        table.add_row(node, str(sum(c.values())), ", ".join(f"{v} {k}" for k, v in sorted(c.items())))
    console.print(table)
    existing = [i for i in plan.get("instances", []) if i.get("state") == "existing"]
    if existing:
        console.print(f"[green]Already in the registry ({len(existing)}):[/green]")
        for i in existing[:25]:
            console.print(
                f"  {i['artifact']}[{i['key']}] version {i.get('version', '')}", markup=False, highlight=False
            )
        if len(existing) > 25:
            console.print(f"  ... and {len(existing) - 25} more", markup=False)
    failed = [i for i in plan.get("instances", []) if i.get("state") in ("failed", "missing", "blocked")]
    if failed:
        console.print("[red]Problems:[/red]")
        for i in failed[:25]:
            console.print(
                f"  {i['artifact']}[{i['key']}] {i['state']}: {i.get('reason', '')}", markup=False, highlight=False
            )


def _outputs_with_retry(run: Any, attempts: int = 10, delay: float = 1.5) -> Any:
    """Outputs can lag the terminal phase by a moment on some control planes; retry briefly."""
    import time

    last: Exception | None = None
    for _ in range(attempts):
        try:
            return run.outputs()
        except Exception as e:
            last = e
            time.sleep(delay)
    raise click.ClickException(f"Run {run.name} finished but outputs are not available yet: {last}")


# -------------------------------------------------------------------------------------------
# commands
# -------------------------------------------------------------------------------------------


@factory.command("deploy")
@click.argument("file", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--name", "only", type=str, default=None, help="Deploy only the factory with this name")
@click.option("--dry-run", is_flag=True, default=False, help="Validate and compile without registering")
@click.option("--version", "version", type=str, default=None, help="Explicit version; default is a graph hash")
@click.option("--project", type=str, default=None)
@click.option("--domain", type=str, default=None)
@click.pass_obj
def deploy(
    cfg: Any,
    file: Path,
    only: Optional[str],
    dry_run: bool,
    version: Optional[str],
    project: Optional[str],
    domain: Optional[str],
) -> None:
    """Validate a factory module against its deployed tasks and register it as a task of type factory.

    Examples:

        $ flyte factory deploy factories/analytics.py

        $ flyte factory deploy factories/analytics.py --name analytics --dry-run
    """
    from flyte.cli import _common as common

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    for f in _load_factories(file, only):
        try:
            deployments = f.deploy(dryrun=dry_run, version=version)
        except Exception as e:
            raise click.ClickException(f"Unable to deploy factory {f.name}: {e}") from e
        console.print(f"[green]Deployed factory[/green] {f.name} as task {f.name}.materialize")
        for d in deployments or []:
            try:
                console.print(d.summary_repr())
            except Exception:
                pass
        console.print(f.graph(), markup=False, highlight=False)


@factory.command("materialize")
@click.argument("factory_name", type=str)
@click.argument("artifact", type=str)
@click.option(
    "--partition",
    "partitions",
    multiple=True,
    help="dim=value, dim=a..b (range), dim=a,b (list), or dim=* (every partition in the registry)",
)
@click.option(
    "--version",
    "versions",
    multiple=True,
    help=(
        "artifact=version: read that version instead of the latest (a source) or of building it "
        "(a built artifact; rolls an endpoint back)"
    ),
)
@click.option(
    "--param", "params", multiple=True, help="artifact.param=value (or task.param=value) override for one build"
)
@click.option(
    "--rebuild", "rebuild", multiple=True, help="Artifact or task name; treat every instance of that build as stale"
)
@click.option("--rebuild-all", is_flag=True, default=False, help="Ignore the cache everywhere")
@click.option("--downstream", is_flag=True, default=False, help="Also refresh downstream instances")
@click.option("--plan", "plan_only", is_flag=True, default=False, help="Plan only; launch nothing")
@click.option("--concurrency", type=int, default=0, help="Max instances building at once per node")
@click.option("--queue", type=str, default=None, help="Run the materialization and every build on this queue")
@click.option("--wait", is_flag=True, default=False, help="Wait for the run and print the plan with results")
@click.option("--name", "run_name", type=str, default=None, help="Run name")
@click.option("--project", type=str, default=None)
@click.option("--domain", type=str, default=None)
@click.pass_obj
def materialize(
    cfg: Any,
    factory_name: str,
    artifact: str,
    partitions: Tuple[str, ...],
    versions: Tuple[str, ...],
    params: Tuple[str, ...],
    rebuild: Tuple[str, ...],
    rebuild_all: bool,
    downstream: bool,
    plan_only: bool,
    concurrency: int,
    queue: Optional[str],
    wait: bool,
    run_name: Optional[str],
    project: Optional[str],
    domain: Optional[str],
) -> None:
    """Materialize ARTIFACT through FACTORY_NAME for the selected partitions.

    Examples:

        $ flyte factory materialize analytics daily_report --partition date=2026-08-01..2026-08-31

        $ flyte factory materialize analytics daily_report --partition date=2026-09-08 --plan --wait

        $ flyte factory materialize analytics events --partition date=2026-08-01..31 --partition region=us,eu \\
              --rebuild ingest.clean --concurrency 50 --queue gpu-spot

        $ flyte factory materialize models model --version tracks=v2 --version labels=v1
    """
    from flyte.cli import _common as common

    from flyteplugins.union.factory import materialize as _materialize

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    try:
        run = _materialize(
            factory_name,
            artifact,
            partitions=_parse_partitions(partitions),
            versions=_parse_versions(versions),
            params=_parse_params(params),
            rebuild=list(rebuild),
            rebuild_all=rebuild_all,
            downstream=downstream,
            plan_only=plan_only,
            concurrency=concurrency,
            queue=queue,
            run_name=run_name,
        )
    except Exception as e:
        raise click.ClickException(f"Unable to materialize: {e}") from e
    console.print(f"[green]Materialization run[/green] {run.name}")
    console.print(run.url)
    if wait or plan_only:
        run.wait(quiet=True)
        if run.phase not in ("succeeded", "recovered"):
            msg = ""
            try:
                info = asyncio.run(run.action.details()).error_info
                msg = info.message if info and info.message else ""
            except Exception:
                pass
            raise click.ClickException(f"Run {run.name} ended in phase {run.phase}. {msg}".strip())
        outs = _outputs_with_retry(run)
        try:
            _print_plan(console, json.loads(outs[0]))
        except Exception:
            console.print(outs[0])


@factory.command("plan")
@click.argument("factory_name", type=str)
@click.argument("artifact", type=str)
@click.option("--partition", "partitions", multiple=True)
@click.option("--version", "versions", multiple=True, help="artifact=version: pin an artifact to a version")
@click.option("--project", type=str, default=None)
@click.option("--domain", type=str, default=None)
@click.pass_context
def plan(
    ctx: click.Context,
    factory_name: str,
    artifact: str,
    partitions: Tuple[str, ...],
    versions: Tuple[str, ...],
    project,
    domain,
) -> None:
    """Short for ``materialize --plan --wait``: show what would be reused and built."""
    ctx.invoke(
        materialize,
        factory_name=factory_name,
        artifact=artifact,
        partitions=partitions,
        versions=versions,
        params=(),
        rebuild=(),
        rebuild_all=False,
        downstream=False,
        plan_only=True,
        concurrency=0,
        queue=None,
        wait=True,
        run_name=None,
        project=project,
        domain=domain,
    )


@factory.command("get")
@click.argument("name", type=str, required=False)
@click.option("--graph", "show_graph", is_flag=True, default=False, help="Print the definition as Mermaid")
@click.option("--limit", type=int, default=200)
@click.option("--project", type=str, default=None)
@click.option("--domain", type=str, default=None)
@click.pass_obj
def get(
    cfg: Any, name: Optional[str], show_graph: bool, limit: int, project: Optional[str], domain: Optional[str]
) -> None:
    """List factories in the project, or show one factory's definition.

    Examples:

        $ flyte factory get

        $ flyte factory get analytics --graph
    """
    from flyte.cli import _common as common
    from flyte.remote import Task
    from rich.table import Table

    from flyteplugins.union.factory._internal.task import (
        FACTORY_FUNCTION_NAME,
        FACTORY_TASK_TYPE,
        factory_task_name,
        graph_from_task_details,
    )

    cfg.init(project=project, domain=domain)
    console = common.get_console()

    if name:
        details = Task.get(factory_task_name(name), auto_version="latest").fetch()
        g = graph_from_task_details(details)
        console.print(f"[bold]{g.name}[/bold] v{details.version}  produces: {', '.join(g.produces)}")
        table = Table(title="Builds")
        table.add_column("Builds")
        table.add_column("Task")
        table.add_column("Version")
        table.add_column("Arguments")
        for e in g.edges:
            ins = ", ".join(_describe_argument(k, v) for k, v in e.inputs.items())
            made = ", ".join(e.outputs) if len(e.outputs) > 1 else e.id
            table.add_row(made, e.task.name, e.task.version or "latest", ins)
        console.print(table)
        if show_graph:
            console.print(g.to_mermaid(), markup=False, highlight=False)
        return

    rows = []
    suffix = "." + FACTORY_FUNCTION_NAME
    for t in Task.listall(limit=limit):
        if not t.name.endswith(suffix):
            continue
        try:
            details = Task.get(t.name, auto_version="latest").fetch()
        except Exception:
            continue
        if details.task_type != FACTORY_TASK_TYPE:
            continue
        g = graph_from_task_details(details)
        rows.append((g.name, details.version, ", ".join(g.produces), str(len(g.nodes)), str(len(g.edges))))
    if not rows:
        console.print("[yellow]No factories found.[/yellow]")
        return
    table = Table(title="Factories")
    for col in ("Factory", "Version", "Produces", "Artifacts", "Builds"):
        table.add_column(col)
    for r in rows:
        table.add_row(*r)
    console.print(table)


def _describe_argument(param: str, value: Any) -> str:
    from flyteplugins.union.factory._internal.handle import Query
    from flyteplugins.union.factory._partition import PartitionValue

    if isinstance(value, Query):
        return f"{param}={value.handle.name}:{value.describe()}"
    if isinstance(value, PartitionValue):
        return f"{param}=partition({value.dim})"
    return f"{param}={value!r}"
