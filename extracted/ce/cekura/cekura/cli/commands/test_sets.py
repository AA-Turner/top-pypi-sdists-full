"""Test set commands — create test sets from runs or call logs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import print_error, print_output, print_success

app = typer.Typer(help="Create and manage test sets.")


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


@app.command("create-from-run")
def create_from_run(
    run_id: Optional[int] = typer.Option(None, "--run-id"),
    name: Optional[str] = typer.Option(None, "--name"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create a test set from a scenario run."""
    try:
        data = _load(from_file, json_str)
        if run_id:
            data["run_id"] = run_id
        if name:
            data["name"] = name
        if not data:
            print_error("Provide --run-id (and optionally --name) or --from-file/--json.")
            raise SystemExit(2)
        client = get_client()
        result = client.test_sets.create_from_run(**data)
        print_success("Test set created from run.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create-from-call-log")
def create_from_call_log(
    call_log_id: Optional[str] = typer.Option(None, "--call-log-id"),
    name: Optional[str] = typer.Option(None, "--name"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create a test set from a production call log."""
    try:
        data = _load(from_file, json_str)
        if call_log_id:
            data["call_log_id"] = call_log_id
        if name:
            data["name"] = name
        if not data:
            print_error("Provide --call-log-id (and optionally --name) or --from-file/--json.")
            raise SystemExit(2)
        client = get_client()
        result = client.test_sets.create_from_call_log(**data)
        print_success("Test set created from call log.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
