"""Metric failure-mode insight commands — audit failing metrics and turn a
failure mode into a test scenario."""

from __future__ import annotations

import json
from typing import Any, Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._config import require_project_id
from cekura.cli._output import (
    console,
    load_json_body,
    print_error,
    print_json,
    print_output,
    print_success,
)

app = typer.Typer(help="Audit metric failure modes and generate scenarios from them.")

COLUMNS = ["id", "metric_name", "status", "window_start", "created_at"]
REPRODUCTION_COLUMNS = [
    "id", "insight", "failure_mode_title", "agent", "status", "attempts", "created_at",
]


def _parse_expected_value(raw: str) -> Any:
    """Parse an --expected-value flag into the JSON value the backend expects.

    Accepts JSON literals (true, false, null, 4, 2.5) and falls back to the raw
    string so a label like `partial` still round-trips.
    """
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


@app.command("list")
def list_insights(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    metric_id: Optional[int] = typer.Option(None, "--metric-id", help="Filter by metric"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List metric failure-mode insights."""
    try:
        params = {
            k: v
            for k, v in {"project_id": project_id, "metric_id": metric_id}.items()
            if v is not None
        }
        client = get_client()
        data = client.metric_failure_mode_insights.list(**params)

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
            console.print("[dim]No insights found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_insight(
    id: int = typer.Argument(help="Insight ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get insight details (including failure modes)."""
    try:
        client = get_client()
        data = client.metric_failure_mode_insights.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("available-dates")
def available_dates(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List calendar dates that have a generated insight."""
    try:
        params = {"project_id": project_id} if project_id is not None else {}
        client = get_client()
        data = client.metric_failure_mode_insights.available_dates(**params)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("pricing")
def pricing(
    format: str = typer.Option("json", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Retrieve pricing for generating insights."""
    try:
        client = get_client()
        data = client.metric_failure_mode_insights.pricing()
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate")
def generate(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    metric_id: Optional[int] = typer.Option(None, "--metric-id", help="Metric to audit"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Trigger an insight audit for a single metric."""
    try:
        data = load_json_body(from_file)
        if metric_id is not None:
            data["metric"] = metric_id
        if not data:
            print_error("Provide request data via --from-file or --metric-id.")
            raise SystemExit(2)
        client = get_client()
        result = client.metric_failure_mode_insights.generate(**data)
        print_success("Insight generation queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("bulk-generate")
def bulk_generate(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project to audit"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Trigger insight audits for every eligible metric in the project."""
    try:
        data = load_json_body(from_file)
        if project_id is not None:
            data["project"] = project_id
        client = get_client()
        result = client.metric_failure_mode_insights.bulk_generate(**data)
        print_success("Bulk insight generation queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("failure-mode-agents")
def failure_mode_agents(
    id: int = typer.Argument(help="Insight ID"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Resolve which agents a failure mode's example calls belong to."""
    try:
        client = get_client()
        data = client.metric_failure_mode_insights.failure_mode_agents(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-scenario")
def generate_scenario(
    id: int = typer.Argument(help="Insight ID"),
    failure_mode_index: int = typer.Option(..., "--failure-mode-index", help="Zero-based index of the failure mode within the insight"),
    agent: int = typer.Option(..., "--agent", help="ID of the agent the scenario should target"),
    redact_transcripts: bool = typer.Option(False, "--redact-transcripts", help="Strip personal identifiers from example transcripts"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Turn one failure mode of an insight into a test scenario.

    Returns a progress_id — poll it with `cekura scenarios generate-progress`.
    """
    try:
        client = get_client()
        result = client.metric_failure_mode_insights.generate_scenario(
            id,
            failure_mode_index=failure_mode_index,
            agent=agent,
            redact_transcripts=redact_transcripts,
        )
        print_success("Scenario generation queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("fix-metric")
def fix_metric(
    id: int = typer.Argument(help="Insight ID"),
    failure_mode_index: int = typer.Option(
        ..., "--failure-mode-index", help="Zero-based index of the failure mode within the insight"
    ),
    feedback: str = typer.Option(
        ..., "--feedback", help="Human note attached to each sampled call in Labs"
    ),
    expected_value: Optional[str] = typer.Option(
        None,
        "--expected-value",
        help=(
            "Corrected label to record: true/false for binary metrics, 0-5 for "
            "ratings, a number for numeric metrics, or 'null' for N/A. Omit to "
            "record a pass."
        ),
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Add a failure mode's example calls to Labs for metric improvement."""
    try:
        client = get_client()
        kwargs = {}
        if expected_value is not None:
            kwargs["expected_value"] = _parse_expected_value(expected_value)
        result = client.metric_failure_mode_insights.fix_metric(
            id, failure_mode_index=failure_mode_index, feedback=feedback, **kwargs
        )
        print_success("Example calls added to Labs.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("reproduce")
def reproduce(
    id: int = typer.Argument(help="Insight ID"),
    failure_mode_index: int = typer.Option(
        ..., "--failure-mode-index", help="Zero-based index of the failure mode within the insight"
    ),
    agent: int = typer.Option(..., "--agent", help="ID of the agent to reproduce against"),
    max_attempts: Optional[int] = typer.Option(
        None, "--max-attempts", help="Cap on run attempts. Backend default when omitted."
    ),
    redact_transcripts: bool = typer.Option(
        False, "--redact-transcripts", help="Strip personal identifiers from example transcripts"
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Reproduce a failure mode by running a drafted scenario against an agent.

    Returns a reproduction session — poll it with `cekura insights reproduction`.
    """
    try:
        client = get_client()
        kwargs = {}
        if max_attempts is not None:
            kwargs["max_attempts"] = max_attempts
        result = client.metric_failure_mode_insights.reproduce(
            id,
            failure_mode_index=failure_mode_index,
            agent=agent,
            redact_transcripts=redact_transcripts,
            **kwargs,
        )
        print_success("Reproduction session queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("failure-rates")
def failure_rates(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    metric_name: Optional[str] = typer.Option(
        None, "--metric-name", help="Narrow to one metric"
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Failure rates per metric across the project's insight history."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        data = client.metric_failure_mode_insights.failure_rates(project, metric_name=metric_name)
        print_output(data, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


# --- Accumulating failure categories ---


@app.command("categories")
def categories(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    metric_name: Optional[str] = typer.Option(
        None, "--metric-name", help="Narrow to one metric's accumulator"
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List accumulating failure categories for a project's metrics."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        data = client.metric_failure_mode_insights.categories(project, metric_name=metric_name)
        print_output(data, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("category-calls")
def category_calls(
    category_slug: str = typer.Argument(help="Category slug"),
    metric_id: int = typer.Option(..., "--metric-id", help="Metric holding the accumulator"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    date_from: Optional[str] = typer.Option(None, "--date-from", help="ISO date lower bound"),
    date_to: Optional[str] = typer.Option(None, "--date-to", help="ISO date upper bound"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List the example calls collected under one accumulating category."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        data = client.metric_failure_mode_insights.category_calls(
            category_slug, project, metric_id, date_from=date_from, date_to=date_to
        )
        print_output(data, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("category-delete")
def category_delete(
    category_slug: str = typer.Argument(help="Category slug"),
    metric_id: int = typer.Option(..., "--metric-id", help="Metric holding the accumulator"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete an accumulating failure category."""
    try:
        project = require_project_id(project_id)
        if not yes:
            typer.confirm(f"Delete category '{category_slug}'?", abort=True)
        client = get_client()
        client.metric_failure_mode_insights.category_delete(category_slug, project, metric_id)
        print_success(f"Category '{category_slug}' deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("category-fix-metric")
def category_fix_metric(
    category_slug: str = typer.Argument(help="Category slug"),
    failure_mode_index: int = typer.Option(
        ..., "--failure-mode-index", help="Zero-based index of the failure mode"
    ),
    feedback: str = typer.Option(
        ..., "--feedback", help="Human note attached to each sampled call in Labs"
    ),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    metric_id: Optional[int] = typer.Option(
        None,
        "--metric-id",
        help="Target one metric's accumulator. Omit only when the slug is unique in the project.",
    ),
    expected_value: Optional[str] = typer.Option(
        None,
        "--expected-value",
        help="Corrected label to record. Omit to record a pass; 'null' records N/A.",
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Add an accumulating category's example calls to Labs."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        kwargs = {}
        if expected_value is not None:
            kwargs["expected_value"] = _parse_expected_value(expected_value)
        result = client.metric_failure_mode_insights.category_fix_metric(
            category_slug,
            project,
            failure_mode_index=failure_mode_index,
            feedback=feedback,
            metric_id=metric_id,
            **kwargs,
        )
        print_success("Example calls added to Labs.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


# --- Reproduction sessions (created by `insights reproduce`) ---


@app.command("reproductions")
def reproductions(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    insight: Optional[int] = typer.Option(None, "--insight", help="Narrow to one insight"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List insight reproduction sessions."""
    try:
        project = require_project_id(project_id)
        client = get_client()
        data = client.insight_reproduction_sessions.list(project, insight=insight)

        if format == "json":
            print_json(data)
            return

        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No reproduction sessions found.[/dim]")
            return
        print_output(items, format="table", columns=REPRODUCTION_COLUMNS)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("reproduction")
def reproduction(
    id: int = typer.Argument(help="Reproduction session ID"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project scope"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get one insight reproduction session.

    Status is 'reproduced' once a run failed the insight's metric (see
    reproducing_result), or 'exhausted' once the attempt budget ran out.
    """
    try:
        project = require_project_id(project_id)
        client = get_client()
        data = client.insight_reproduction_sessions.get(id, project=project)
        print_output(data, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_insight(
    id: int = typer.Argument(help="Insight ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete an insight."""
    try:
        if not yes:
            typer.confirm(f"Delete insight {id}?", abort=True)
        client = get_client()
        client.metric_failure_mode_insights.delete(id)
        print_success(f"Insight {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
