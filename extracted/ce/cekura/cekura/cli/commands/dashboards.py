"""Dashboard and widget commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output, print_success

app = typer.Typer(help="Manage analytics dashboards and widgets.")

DASHBOARD_COLUMNS = ["id", "name", "project", "created_at"]
WIDGET_COLUMNS = ["id", "name", "widget_type", "dashboard", "created_at"]


def _load_data(from_file: Optional[str], json_str: Optional[str]) -> dict:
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


# ---- Dashboards ----

@app.command("list")
def list_dashboards(
    format: str = typer.Option("table", "--format", "-f"),
    project_id: Optional[int] = typer.Option(None, "--project-id"),
) -> None:
    """List dashboards."""
    try:
        client = get_client()
        params = {}
        if project_id:
            params["project_id"] = project_id
        data = client.dashboards.list(**params)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No dashboards found.[/dim]")
            return
        print_output(items, format="table", columns=DASHBOARD_COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_dashboard(
    id: int = typer.Argument(help="Dashboard ID"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Get dashboard details."""
    try:
        client = get_client()
        data = client.dashboards.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create")
def create_dashboard(
    name: Optional[str] = typer.Option(None, "--name"),
    project_id: Optional[int] = typer.Option(None, "--project-id"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create a dashboard."""
    try:
        data = _load_data(from_file, json_str)
        if name:
            data["name"] = name
        if project_id:
            data["project"] = project_id
        if not data:
            print_error("Provide --name or --from-file/--json.")
            raise SystemExit(2)
        client = get_client()
        result = client.dashboards.create(**data)
        print_success("Dashboard created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_dashboard(
    id: int = typer.Argument(help="Dashboard ID"),
    name: Optional[str] = typer.Option(None, "--name"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Partial-update a dashboard."""
    try:
        data = _load_data(from_file, json_str)
        if name:
            data["name"] = name
        if not data:
            print_error("Provide at least one field to update.")
            raise SystemExit(2)
        client = get_client()
        result = client.dashboards.update(id, **data)
        print_success(f"Dashboard {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_dashboard(
    id: int = typer.Argument(help="Dashboard ID"),
    yes: bool = typer.Option(False, "--yes", "-y"),
) -> None:
    """Delete a dashboard."""
    try:
        if not yes:
            typer.confirm(f"Delete dashboard {id}?", abort=True)
        client = get_client()
        client.dashboards.delete(id)
        print_success(f"Dashboard {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("duplicate")
def duplicate_dashboard(
    id: int = typer.Argument(help="Dashboard ID to duplicate"),
    name: Optional[str] = typer.Option(None, "--name", help="Name for the copy"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Duplicate a dashboard."""
    try:
        data = _load_data(from_file, json_str)
        if name:
            data["name"] = name
        client = get_client()
        result = client.dashboards.duplicate(id, **data)
        print_success(f"Dashboard {id} duplicated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("bulk-widgets")
def bulk_widgets(
    id: int = typer.Argument(help="Dashboard ID"),
    from_file: str = typer.Option(..., "--from-file", help="JSON file with widgets list"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Create multiple widgets on a dashboard in one call."""
    try:
        data = _load_data(from_file, None)
        client = get_client()
        result = client.dashboards.bulk_widgets(id, **data)
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


# ---- Widgets ----

@app.command("widgets-list")
def widgets_list(
    format: str = typer.Option("table", "--format", "-f"),
    dashboard_id: Optional[int] = typer.Option(None, "--dashboard-id"),
) -> None:
    """List widgets."""
    try:
        client = get_client()
        params = {}
        if dashboard_id:
            params["dashboard_id"] = dashboard_id
        data = client.dashboards.widgets_list(**params)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No widgets found.[/dim]")
            return
        print_output(items, format="table", columns=WIDGET_COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-get")
def widgets_get(
    id: int = typer.Argument(help="Widget ID"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Get widget details."""
    try:
        client = get_client()
        data = client.dashboards.widgets_get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-create")
def widgets_create(
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create a widget."""
    try:
        data = _load_data(from_file, json_str)
        if not data:
            print_error("Provide widget config via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.dashboards.widgets_create(**data)
        print_success("Widget created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-update")
def widgets_update(
    id: int = typer.Argument(help="Widget ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Partial-update a widget."""
    try:
        data = _load_data(from_file, json_str)
        if not data:
            print_error("Provide fields to update.")
            raise SystemExit(2)
        client = get_client()
        result = client.dashboards.widgets_update(id, **data)
        print_success(f"Widget {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-delete")
def widgets_delete(
    id: int = typer.Argument(help="Widget ID"),
    yes: bool = typer.Option(False, "--yes", "-y"),
) -> None:
    """Delete a widget."""
    try:
        if not yes:
            typer.confirm(f"Delete widget {id}?", abort=True)
        client = get_client()
        client.dashboards.widgets_delete(id)
        print_success(f"Widget {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-data")
def widgets_data(
    id: int = typer.Argument(help="Widget ID"),
    format: str = typer.Option("json", "--format", "-f"),
    from_ts: Optional[str] = typer.Option(None, "--from", help="Start timestamp"),
    to_ts: Optional[str] = typer.Option(None, "--to", help="End timestamp"),
) -> None:
    """Fetch rendered data for a widget."""
    try:
        params = {}
        if from_ts:
            params["from"] = from_ts
        if to_ts:
            params["to"] = to_ts
        client = get_client()
        data = client.dashboards.widget_data(id, **params)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-bulk-data")
def widgets_bulk_data(
    from_file: str = typer.Option(..., "--from-file", help="JSON with widget IDs and filters"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Fetch data for multiple widgets in one call."""
    try:
        data = _load_data(from_file, None)
        client = get_client()
        result = client.dashboards.widgets_bulk_data(**data)
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("widgets-preview-data")
def widgets_preview_data(
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Preview widget data without persisting the widget."""
    try:
        data = _load_data(from_file, json_str)
        if not data:
            print_error("Provide widget config via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.dashboards.widgets_preview_data(**data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
