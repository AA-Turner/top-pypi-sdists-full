"""Calls (observability) commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import (
    load_json_body,
    print_error,
    print_output,
    print_success,
    progress_params,
    write_or_print_json,
)

app = typer.Typer(help="View and manage production calls.")

COLUMNS = ["id", "call_id", "agent_name", "customer_number", "duration", "status", "success", "created_at"]


@app.command("list")
def list_calls(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
) -> None:
    """List production calls."""
    try:
        from cekura.cli._config import apply_scope_defaults
        client = get_client()
        params = {}
        if agent_id:
            params["agent_id"] = agent_id
        apply_scope_defaults(params)
        data = client.calls.list(**params)
        print_output(data, format=format, columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_call(
    id: int = typer.Argument(help="Call ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get call details."""
    try:
        client = get_client()
        data = client.calls.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("trace")
def trace(
    id: int = typer.Argument(help="Call ID"),
    output: Optional[str] = typer.Option(
        None, "--output", "-o", help="Write the trace to this file instead of stdout"
    ),
) -> None:
    """Fetch the OpenTelemetry trace for a call log.

    A call log with no trace_id, or whose trace has expired from the trace
    backend, reports not found.
    """
    try:
        client = get_client()
        write_or_print_json(client.calls.get_trace(id), output, "Trace")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("evaluate")
def evaluate_call(
    id: int = typer.Argument(help="Call ID"),
    metric_ids: str = typer.Option(..., "--metric-ids", help="Comma-separated metric IDs"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Run metrics on a call."""
    try:
        client = get_client()
        ids = [int(x.strip()) for x in metric_ids.split(",")]
        data = client.calls.evaluate_metrics(call_log_ids=[id], metric_ids=ids)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("mark-metric-vote")
def mark_metric_vote(
    id: int = typer.Argument(help="Call log ID"),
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
    """Vote thumbs up / down on a metric evaluation for a call log."""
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
        data = client.calls.mark_metric_vote(
            id,
            metric_id=metric_id,
            thumbs_up=thumbs_up,
            expected_value=parsed_expected,
            feedback=feedback,
        )
        print_success(
            f"Vote recorded for metric {metric_id} on call {id}.",
            json_mode=(format == "json"),
        )
        print_output(data, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("send")
def send_call(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with call data"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Agent ID"),
    call_id: Optional[str] = typer.Option(None, "--call-id", help="External call identifier"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Ingest a production call for Cekura evaluation."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if agent_id:
            data["agent_id"] = agent_id
        if call_id:
            data["call_id"] = call_id

        if not data:
            print_error("Provide call data via --from-file or flags.")
            raise SystemExit(2)

        client = get_client()
        result = client.calls.send(**data)
        print_success("Call ingested successfully.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("rerun-evaluation")
def rerun_evaluation(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Re-run metric evaluation on one or more call logs."""
    try:
        data = load_json_body(from_file)
        if not data:
            print_error("Provide request data via --from-file.")
            raise SystemExit(2)
        client = get_client()
        result = client.calls.rerun_evaluation(**data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create-scenarios")
def create_scenarios(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Generate test scenarios from one or more production call logs (background)."""
    try:
        data = load_json_body(from_file)
        if not data:
            print_error("Provide request data via --from-file.")
            raise SystemExit(2)
        client = get_client()
        result = client.calls.create_scenarios(**data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create-scenarios-progress")
def create_scenarios_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", "-p", help="Progress ID to poll"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Check progress of a background create-scenarios job."""
    try:
        params = progress_params(progress_id)
        client = get_client()
        data = client.calls.create_scenarios_progress(**params)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
