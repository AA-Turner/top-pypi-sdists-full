"""Deep Research commands — project-wide audits over a window of recent calls.

Distinct from `cekura insights`, which audits one metric's failing calls.
"""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._config import require_project_id
from cekura.cli._output import (
    console,
    print_error,
    print_json,
    print_output,
    print_success,
)

app = typer.Typer(help="Run and review project-wide Deep Research audits.")

COLUMNS = ["id", "status", "window_days", "max_calls", "created_at"]


@app.command("list")
def list_insights(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List Deep Research audits."""
    try:
        client = get_client()
        data = client.deep_research_insights.list(project=project_id)

        if format == "json":
            print_json(data)
            return

        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No Deep Research audits found.[/dim]")
            return
        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_insight(
    id: int = typer.Argument(help="Deep Research insight ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get one audit, including its failure modes."""
    try:
        client = get_client()
        print_output(client.deep_research_insights.get(id), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("pricing")
def pricing(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Credit cost of running a Deep Research audit."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        print_output(client.deep_research_insights.pricing(project), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate")
def generate(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project to audit"),
    window_days: Optional[int] = typer.Option(
        None, "--window-days", help="Days of call history to audit (1-30). Backend default: 7."
    ),
    max_calls: Optional[int] = typer.Option(
        None, "--max-calls", help="Cap on calls read (10-1000). Backend default: 500."
    ),
    focus: Optional[str] = typer.Option(
        None, "--focus", help="Free-text research focus, passed to the audit verbatim"
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Kick off a Deep Research audit. Check the cost first with `pricing`."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        result = client.deep_research_insights.generate(
            project, window_days=window_days, max_calls=max_calls, focus=focus
        )
        print_success("Deep Research audit queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("dismiss-mode")
def dismiss_mode(
    title: str = typer.Option(..., "--title", help="Exact title of the failure mode to suppress"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    insight: Optional[int] = typer.Option(
        None, "--insight", help="Deep Research insight the mode was seen on"
    ),
    note: Optional[str] = typer.Option(None, "--note", help="Optional reason for the dismissal"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Suppress a Deep Research failure mode project-wide."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        result = client.deep_research_insights.dismiss_mode(
            project, title, insight=insight, note=note
        )
        print_success("Failure mode dismissed.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_insight(
    id: int = typer.Argument(help="Deep Research insight ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete a Deep Research audit."""
    try:
        if not yes:
            typer.confirm(f"Delete Deep Research audit {id}?", abort=True)
        client = get_client()
        client.deep_research_insights.delete(id)
        print_success(f"Deep Research audit {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
