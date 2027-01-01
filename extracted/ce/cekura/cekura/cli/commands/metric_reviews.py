"""Metric review commands — labs feedback workflow."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import print_error, print_output, print_success

app = typer.Typer(help="Process metric review feedbacks (labs pipeline).")


def _load(from_file: Optional[str], json_str: Optional[str]) -> dict:
    data: dict = {}
    if from_file:
        path = Path(from_file)
        if not path.exists():
            print_error(f"File not found: {from_file}")
            raise SystemExit(2)
        data = json.loads(path.read_text())
    if json_str:
        data.update(json.loads(json_str))
    return data


@app.command("process-feedbacks")
def process_feedbacks(
    metric_id: Optional[int] = typer.Option(None, "--metric-id"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Kick off processing of accumulated feedbacks."""
    try:
        data = _load(from_file, json_str)
        if metric_id:
            data["metric_id"] = metric_id
        client = get_client()
        result = client.metric_reviews.process_feedbacks(**data)
        print_success("Feedback processing started.", json_mode=(format == "json"))
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("progress")
def progress(
    job_id: Optional[str] = typer.Option(None, "--job-id"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Poll progress of a feedback-processing job."""
    try:
        params = {}
        if job_id:
            params["job_id"] = job_id
        client = get_client()
        data = client.metric_reviews.process_feedbacks_progress(**params)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update(
    id: int = typer.Argument(help="Metric review ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Partial-update a metric review entry."""
    try:
        data = _load(from_file, json_str)
        if not data:
            print_error("Provide fields via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.metric_reviews.update(id, **data)
        print_success(f"Metric review {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
