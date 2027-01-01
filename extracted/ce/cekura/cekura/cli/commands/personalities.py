"""Personality management commands."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import (
    console,
    print_error,
    print_json,
    print_output,
)

app = typer.Typer(help="Manage caller personalities.")

COLUMNS = ["id", "name", "language"]


@app.command("list")
def list_personalities(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    language: Optional[str] = typer.Option(None, "--language", help="Filter by language"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
) -> None:
    """List available personalities."""
    try:
        client = get_client()
        params = {}
        if language:
            params["language"] = language
        if project_id:
            params["project_id"] = project_id

        data = client.personalities.list(**params)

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
            console.print("[dim]No personalities found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)

    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_personality(
    id: int = typer.Argument(help="Personality ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get personality details."""
    try:
        client = get_client()
        data = client.personalities.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


def _parse_id_list(s: str) -> list:
    return [int(x.strip()) for x in s.split(",") if x.strip()]


@app.command("enable-for-project")
def enable_for_project(
    project_id: int = typer.Argument(help="Project ID"),
    personalities: str = typer.Option(..., "--personalities", help='Comma-separated personality IDs, or "all"'),
    language: Optional[str] = typer.Option(None, "--language", help="ISO 639-1 filter (e.g. en, es)"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Enable one or more personalities on an entire project."""
    try:
        ids = personalities if personalities == "all" else _parse_id_list(personalities)
        client = get_client()
        kwargs = {"personalities": ids}
        if language:
            kwargs["language"] = language
        result = client.personalities.enable_for_project(project_id, **kwargs)
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("disable-for-project")
def disable_for_project(
    project_id: int = typer.Argument(help="Project ID"),
    personalities: str = typer.Option(..., "--personalities", help='Comma-separated personality IDs, or "all"'),
    language: Optional[str] = typer.Option(None, "--language", help="ISO 639-1 filter (e.g. en, es)"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Disable one or more personalities on an entire project."""
    try:
        ids = personalities if personalities == "all" else _parse_id_list(personalities)
        client = get_client()
        kwargs = {"personalities": ids}
        if language:
            kwargs["language"] = language
        result = client.personalities.disable_for_project(project_id, **kwargs)
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
