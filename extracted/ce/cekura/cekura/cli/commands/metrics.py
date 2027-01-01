"""Metrics management commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._config import get_dashboard_url
from cekura.cli._output import (
    console,
    load_json_body,
    print_error,
    print_grouped_table,
    print_json,
    print_output,
    print_success,
    progress_params,
)

app = typer.Typer(help="Manage evaluation metrics.")

COLUMNS = ["id", "name", "agent_names", "type", "eval_type", "overall_score"]


@app.command("list")
def list_metrics(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
) -> None:
    """List all metrics, grouped by project."""
    try:
        from cekura.cli._config import apply_scope_defaults
        client = get_client()
        params = {}
        if agent_id:
            params["agent_id"] = agent_id
        if project_id:
            params["project_id"] = project_id
        apply_scope_defaults(params)
        data = client.metrics.list(**params)

        if format == "json":
            print_json(data)
            return

        if isinstance(data, dict) and "results" in data:
            items = data["results"]
        elif isinstance(data, list):
            items = data
        else:
            items = []

        if not items:
            console.print("[dim]No metrics found.[/dim]")
            return

        project_map = {}
        try:
            proj_params = apply_scope_defaults({})
            projects = client.projects.list(**proj_params)
            if isinstance(projects, dict) and "results" in projects:
                project_map = {p["id"]: p["name"] for p in projects["results"]}
            elif isinstance(projects, list):
                project_map = {p["id"]: p["name"] for p in projects}
        except Exception:
            pass

        print_grouped_table(items, group_by="project", label_map=project_map, columns=COLUMNS, item_name="metrics")

    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_metric(
    id: int = typer.Argument(help="Metric ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get metric details."""
    try:
        client = get_client()
        data = client.metrics.get(id)
        print_output(data, format=format)
        if format != "json":
            dashboard = get_dashboard_url()
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/metrics/edit/{id}]{dashboard}/metrics/edit/{id}[/link]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate")
def generate_metrics(
    agent_id: int = typer.Option(..., "--agent-id", help="Agent ID to generate metrics for"),
    num_metrics: int = typer.Option(5, "--num-metrics", "-n", help="Number of metrics to generate (default: 5)"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """AI-generate metrics from agent description (async — polls for completion)."""
    import time
    try:
        client = get_client()
        result = client.metrics.generate(agent_id=agent_id, num_metrics=num_metrics)
        progress_id = result.get("progress_id")
        if not progress_id:
            print_output(result, format=format)
            return

        console.print(f"[dim]Generation queued (progress_id: {progress_id}). Polling...[/dim]")
        for _ in range(30):
            time.sleep(5)
            try:
                prog = client.metrics.generate_progress(progress_id=progress_id)
                status = prog.get("status", "")
                if status not in ("queued", "in_progress"):
                    metrics = prog.get("metrics", [])
                    print_success(f"Generated {len(metrics)} metrics.")
                    print_output(metrics or prog, format=format)
                    return
                console.print(f"[dim]  status={status}...[/dim]")
            except Exception:
                pass

        console.print("[yellow]Timed out polling. Check dashboard for results.[/yellow]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create")
def create_metric(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with metric data"),
    name: Optional[str] = typer.Option(None, "--name", help="Metric name"),
    metric_type: Optional[str] = typer.Option(None, "--type", help="Metric type (llm_judge, custom_code)"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project ID"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create a new metric manually."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if name:
            data["name"] = name
        if metric_type:
            data["type"] = metric_type
        if project_id:
            data["project"] = project_id
        if agent_id:
            data.setdefault("agents", [agent_id])

        if not data:
            print_error("Provide metric data via --from-file or flags.")
            raise SystemExit(2)

        client = get_client()
        result = client.metrics.create(**data)
        print_success("Metric created.", json_mode=(format == "json"))
        print_output(result, format=format)
        if format != "json":
            dashboard = get_dashboard_url()
            metric_id = result.get("id", "")
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/metrics/edit/{metric_id}]{dashboard}/metrics/edit/{metric_id}[/link]")
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_metric(
    id: int = typer.Argument(help="Metric ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with fields to update"),
    name: Optional[str] = typer.Option(None, "--name", help="New metric name"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Update an existing metric (partial update)."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if name:
            data["name"] = name

        if not data:
            print_error("Provide at least one field to update (--name or --from-file).")
            raise SystemExit(2)

        client = get_client()
        result = client.metrics.update(id, **data)
        print_success(f"Metric {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_metric(
    id: int = typer.Argument(help="Metric ID"),
) -> None:
    """Delete a metric."""
    try:
        client = get_client()
        client.metrics.delete(id)
        print_success(f"Metric {id} deleted.")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("bulk-create")
def bulk_create(
    from_file: str = typer.Option(..., "--from-file", help="Path to a JSON file with a list of metric objects"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create multiple metrics at once from a JSON list."""
    try:
        path = Path(from_file)
        if not path.exists():
            print_error(f"File not found: {from_file}")
            raise SystemExit(2)
        metrics = json.loads(path.read_text())
        if not isinstance(metrics, list):
            print_error("--from-file must contain a JSON list of metric objects.")
            raise SystemExit(2)
        client = get_client()
        result = client.metrics.bulk_create(metrics)
        print_success(f"Created {len(metrics)} metric(s).", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("preview")
def preview(
    from_file: str = typer.Option(..., "--from-file", help='JSON file with {"metric_data": {...}, ...params}'),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Preview a metric evaluation on sample data."""
    try:
        data = load_json_body(from_file)
        if "metric_data" not in data:
            print_error('--from-file must contain a "metric_data" object.')
            raise SystemExit(2)
        metric_data = data.pop("metric_data")
        client = get_client()
        result = client.metrics.preview(metric_data, **data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("preview-progress")
def preview_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", "-p", help="Progress ID to poll"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Check progress of a background metric preview job."""
    try:
        params = progress_params(progress_id)
        client = get_client()
        print_output(client.metrics.preview_progress(**params), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("run-reviews")
def run_reviews(
    id: int = typer.Argument(help="Metric ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Run the labs metric-improvement pipeline for a metric."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.metrics.run_reviews(id, **data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("run-reviews-progress")
def run_reviews_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", "-p", help="Progress ID to poll"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Check progress of a labs improvement job."""
    try:
        params = progress_params(progress_id)
        client = get_client()
        print_output(client.metrics.run_reviews_progress(**params), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("simplify-prompt")
def simplify_prompt(
    from_file: str = typer.Option(..., "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Simplify a metric's LLM-judge prompt."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.metrics.simplify_prompt(**data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("simplify-prompt-progress")
def simplify_prompt_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", "-p", help="Progress ID to poll"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Check progress of a background prompt-simplification job."""
    try:
        params = progress_params(progress_id)
        client = get_client()
        print_output(client.metrics.simplify_prompt_progress(**params), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-clean-description")
def generate_clean_description(
    from_file: str = typer.Option(..., "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """AI-generate a cleaned description for a metric."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.metrics.generate_clean_description(**data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-clean-description-bg")
def generate_clean_description_bg(
    from_file: str = typer.Option(..., "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """AI-generate a cleaned metric description in the background."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.metrics.generate_clean_description_bg(**data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-clean-description-progress")
def generate_clean_description_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", "-p", help="Progress ID to poll"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Check progress of a background clean-description job."""
    try:
        params = progress_params(progress_id)
        client = get_client()
        print_output(client.metrics.generate_clean_description_progress(**params), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-evaluation-trigger")
def generate_evaluation_trigger(
    from_file: str = typer.Option(..., "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """AI-generate an evaluation-trigger condition for a metric."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.metrics.generate_evaluation_trigger(**data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
