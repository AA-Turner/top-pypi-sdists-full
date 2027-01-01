"""Individual run management commands."""

from __future__ import annotations

import json
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import (
    console,
    print_error,
    print_json,
    print_output,
    print_success,
    write_or_print_json,
)

app = typer.Typer(help="View and manage individual evaluation runs.")

COLUMNS = ["id", "scenario_name", "status", "success", "duration", "timestamp"]


@app.command("list")
def list_runs(
    result_id: Optional[int] = typer.Option(None, "--result-id", help="Filter by result/batch ID"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List individual evaluation runs.

    Backend requires at least one of: --result-id, --agent-id, or --project-id.
    """
    try:
        client = get_client()
        params = {}
        if result_id:
            params["result_id"] = result_id
        if agent_id:
            params["agent_id"] = agent_id
        if project_id:
            params["project_id"] = project_id
        if not params:
            print_error("Provide one of --result-id, --agent-id, or --project-id.")
            raise SystemExit(2)
        data = client.runs.list(**params)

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
            console.print("[dim]No runs found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_run(
    id: int = typer.Argument(help="Run ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get run details including transcript and metric results."""
    try:
        client = get_client()
        data = client.runs.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("trace")
def trace(
    id: int = typer.Argument(help="Run ID"),
    output: Optional[str] = typer.Option(
        None, "--output", "-o", help="Write the trace to this file instead of stdout"
    ),
) -> None:
    """Fetch the OpenTelemetry trace for a run.

    Pass the run's integer ID, not its provider call ID or its trace_id. A run
    with an empty trace_id has no trace and this reports not found.
    """
    try:
        client = get_client()
        write_or_print_json(client.runs.get_trace(id), output, "Trace")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("end-call")
def end_call(
    id: int = typer.Argument(help="Run ID"),
) -> None:
    """End an in-progress call for a run."""
    try:
        client = get_client()
        client.runs.end_call(id)
        print_success(f"Call for run {id} ended.")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("mark-metric-vote")
def mark_metric_vote(
    id: int = typer.Argument(help="Run ID"),
    metric_id: int = typer.Option(..., "--metric-id", help="Metric ID to vote on"),
    thumbs_up: Optional[bool] = typer.Option(
        None,
        "--thumbs-up/--thumbs-down",
        help="Vote direction. Use --thumbs-up or --thumbs-down.",
    ),
    expected_value: Optional[str] = typer.Option(
        None,
        "--expected-value",
        help="Expected metric value. Parsed as JSON when possible (e.g. 5, true, \"foo\"). Omit to send null.",
    ),
    feedback: Optional[str] = typer.Option(
        None, "--feedback", help="Optional free-text feedback."
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Vote thumbs up / down on a metric evaluation for a run."""
    try:
        if thumbs_up is None:
            print_error("Specify either --thumbs-up or --thumbs-down.")
            raise SystemExit(2)
        parsed_expected: object = None
        if expected_value is not None:
            try:
                parsed_expected = json.loads(expected_value)
            except json.JSONDecodeError:
                parsed_expected = expected_value
        client = get_client()
        data = client.runs.mark_metric_vote(
            id,
            metric_id=metric_id,
            thumbs_up=thumbs_up,
            expected_value=parsed_expected,
            feedback=feedback,
        )
        print_success(
            f"Vote recorded for metric {metric_id} on run {id}.",
            json_mode=(format == "json"),
        )
        print_output(data, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("listen-url")
def get_listen_url(
    id: int = typer.Argument(help="Run ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get a live listen URL for an in-progress run."""
    try:
        client = get_client()
        data = client.runs.get_listen_url(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("bulk")
def bulk_retrieve(
    ids: str = typer.Option(..., "--ids", help="Comma-separated run IDs"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Retrieve multiple runs by ID in one call."""
    try:
        client = get_client()
        data = client.runs.bulk(ids=",".join(x.strip() for x in ids.split(",")))
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
