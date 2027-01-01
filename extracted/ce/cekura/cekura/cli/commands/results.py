"""Result commands — view and act on evaluation run results (test sets)."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import (
    console,
    load_json_body,
    print_error,
    print_json,
    print_output,
    print_success,
)

app = typer.Typer(help="View and manage evaluation results.")

COLUMNS = ["id", "name", "status", "agent_name", "total_runs_count", "created_at"]


@app.command("list")
def list_results(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List evaluation results."""
    try:
        params = {
            k: v
            for k, v in {"project_id": project_id, "agent_id": agent_id}.items()
            if v is not None
        }
        client = get_client()
        data = client.results.list(**params)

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
            console.print("[dim]No results found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_result(
    id: int = typer.Argument(help="Result ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get result details."""
    try:
        client = get_client()
        data = client.results.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("evaluate-metrics")
def evaluate_metrics(
    id: int = typer.Argument(help="Result ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Re-evaluate metrics on a result."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.results.evaluate_metrics(id, **data)
        print_success(f"Metric evaluation queued for result {id}.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("rerun")
def rerun(
    id: int = typer.Argument(help="Result ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Rerun failed/specific runs in a result."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.results.rerun(id, **data)
        print_success(f"Rerun queued for result {id}.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("ask-about-failures")
def ask_about_failures(
    id: int = typer.Argument(help="Result ID"),
    question: Optional[str] = typer.Option(None, "--question", help="Question to ask about the failures"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Ask an AI question about why runs in this result failed."""
    try:
        data = load_json_body(from_file)
        if question:
            data["question"] = question
        client = get_client()
        result = client.results.ask_about_failures(id, **data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("shareable-link")
def shareable_link(
    id: int = typer.Argument(help="Result ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Generate a shareable link token for this result."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.results.create_shareable_link_token(id, **data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete-runs")
def delete_runs(
    id: int = typer.Argument(help="Result ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with run IDs to delete"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Delete specific runs from a result."""
    try:
        if not yes:
            typer.confirm(f"Delete runs from result {id}?", abort=True)
        data = load_json_body(from_file)
        client = get_client()
        result = client.results.delete_runs(id, **data)
        print_success(f"Runs deleted from result {id}.", json_mode=(format == "json"))
        print_output(result, format=format)
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("end-calls")
def end_calls(
    id: int = typer.Argument(help="Result ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """End any in-progress calls for a result."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.results.end_calls(id, **data)
        print_success(f"End-calls requested for result {id}.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
