"""Run commands — launch tests, watch progress, view results. The core CI/CD workflow."""

from __future__ import annotations

import time
from typing import Optional

import typer
from rich.live import Live
from rich.table import Table

from cekura.cli._client import get_client
from cekura.cli._config import get_dashboard_url
from cekura.cli._output import (
    console,
    error_console,
    fetch_all_pages,
    load_json_body,
    print_error,
    print_json,
    print_output,
    print_success,
    print_warning,
    write_or_print_json,
)
from cekura.resources.results import TERMINAL_STATUSES

app = typer.Typer(help="Run evaluations and view results.")

RESULT_COLUMNS = ["id", "name", "agent_name", "status", "success_rate", "total_runs_count", "success_runs_count", "failed_runs_count", "created_at"]


def _require_wait_for_threshold(fail_on_threshold: Optional[float], wait: bool) -> None:
    """--fail-on-threshold only takes effect with --wait; without it the command
    returns before the run finishes and would exit 0 whatever the outcome."""
    if fail_on_threshold is not None and not wait:
        print_error("--fail-on-threshold needs --wait: without it the command returns before the run finishes.")
        raise SystemExit(2)


def _report_run(
    client,
    result: dict,
    *,
    wait: bool,
    timeout: int,
    fail_on_threshold: Optional[float],
    format: str,
) -> None:
    """Announce a launched run and, with --wait, block and report its outcome."""
    result_id = result.get("id") or result.get("result_id")
    if not result_id:
        print_output(result, format=format)
        return

    # With --format json, progress goes to stderr so stdout stays one JSON document.
    status_console = error_console if format == "json" else console
    status_console.print(f"Run started — result ID: [bold cyan]{result_id}[/bold cyan]")

    if not wait:
        if format == "json":
            print_output(result, format="json")
        return

    status_console.print("Waiting for completion...\n")
    final = client.results.wait(result_id, timeout=timeout)
    _print_result_summary(final, format)
    _check_threshold(final, fail_on_threshold)


@app.command("list")
def list_results(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    all: bool = typer.Option(False, "--all", "-a", help="Fetch all pages"),
) -> None:
    """List test results."""
    try:
        from cekura.cli._config import apply_scope_defaults
        client = get_client()
        params = {}
        if agent_id:
            params["agent_id"] = agent_id
        if project_id:
            params["project_id"] = project_id
        apply_scope_defaults(params)

        if format == "json":
            if all:
                items = fetch_all_pages(client, "results.list", **params)
                print_json(items)
            else:
                print_json(client.results.list(**params))
            return

        if all:
            items = fetch_all_pages(client, "results.list", **params)
        else:
            data = client.results.list(**params)
            if isinstance(data, dict) and "results" in data:
                items = data["results"]
                total = data.get("count")
            else:
                items = data if isinstance(data, list) else []
                total = None

        if not items:
            console.print("[dim]No results found.[/dim]")
            return

        print_output(items, format="table", columns=RESULT_COLUMNS)

        if project_id:
            dashboard = get_dashboard_url()
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/{project_id}/results]{dashboard}/{project_id}/results[/link]")
            console.print(f"[dim]View a result:[/dim]   {dashboard}/{project_id}/results/{{result_id}}")

        if not all and total and total > len(items):
            console.print(f"[dim]Showing {len(items)} of {total} results. Use --all to fetch all.[/dim]")

    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("start")
def start(
    agent_id: int = typer.Option(..., "--agent-id", help="Agent ID to test"),
    scenario_ids: Optional[str] = typer.Option(
        None, "--scenario-ids", help="Comma-separated scenario IDs"
    ),
    tags: Optional[str] = typer.Option(None, "--tags", help="Run scenarios matching these tags"),
    folder_path: Optional[str] = typer.Option(
        None,
        "--folder-path",
        help='Dot-separated scenario folder (e.g. "Sales.Inbound"). Requires --project-id. Mutually exclusive with --scenario-ids and --tags.',
    ),
    project_id: Optional[int] = typer.Option(
        None, "--project-id", help="Project ID (required when using --folder-path)."
    ),
    mode: str = typer.Option(
        "voice", "--mode", "-m",
        help="Execution mode: voice, text, websocket, pipecat, livekit, retell, vapi, elevenlabs, sip, email",
    ),
    frequency: int = typer.Option(1, "--frequency", help="Run each scenario N times"),
    concurrency_limit: Optional[int] = typer.Option(
        None,
        "--concurrency-limit",
        help="Cap on parallel runs. Useful for provider rate-limits on large folders.",
    ),
    personality_ids: Optional[str] = typer.Option(
        None,
        "--personality-ids",
        help="Comma-separated personality IDs to override per run. Multiplies total run count.",
    ),
    test_profile_ids: Optional[str] = typer.Option(
        None,
        "--test-profile-ids",
        help="Comma-separated test-profile IDs to override per run. Multiplies total run count.",
    ),
    agent_number: Optional[str] = typer.Option(
        None,
        "--agent-number",
        help="Override the agent's contact number (E.164) for this run. Inbound agents may require this.",
    ),
    outbound_phone_number: Optional[str] = typer.Option(
        None,
        "--outbound-phone-number",
        help="Override the outbound number dialed (voice) or SMS contact number (text). E.164 format.",
    ),
    name: Optional[str] = typer.Option(None, "--name", help="Label for the result in the dashboard."),
    wait: bool = typer.Option(False, "--wait", "-w", help="Block until the run finishes; exit 1 unless every run passed"),
    fail_on_threshold: Optional[float] = typer.Option(
        None, "--fail-on-threshold", min=0.0, max=1.0,
        help="With --wait, pass at this pass rate (0.0-1.0) instead of requiring every run to pass",
    ),
    timeout: int = typer.Option(3600, "--timeout", help="Timeout in seconds when using --wait"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Launch a test run. Use --wait to block until complete (ideal for CI/CD)."""
    try:
        _require_wait_for_threshold(fail_on_threshold, wait)
        client = get_client()

        if folder_path and not project_id:
            print_error("--project-id is required when using --folder-path.")
            raise SystemExit(2)

        run_data = {"agent_id": agent_id, "frequency": frequency}
        if scenario_ids:
            run_data["scenarios"] = [int(x.strip()) for x in scenario_ids.split(",")]
        if tags:
            run_data["tags"] = [t.strip() for t in tags.split(",")]
        if folder_path:
            run_data["folder_path"] = folder_path
        if project_id:
            run_data["project_id"] = project_id
        if concurrency_limit is not None:
            run_data["concurrency_limit"] = concurrency_limit
        if personality_ids:
            run_data["personality_ids"] = [int(x.strip()) for x in personality_ids.split(",")]
        if test_profile_ids:
            run_data["test_profile_ids"] = [int(x.strip()) for x in test_profile_ids.split(",")]
        if agent_number:
            run_data["agent_number"] = agent_number
        if outbound_phone_number:
            run_data["outbound_phone_number"] = outbound_phone_number
        if name:
            run_data["name"] = name

        run_methods = {
            "voice": client.scenarios.run,
            "text": client.scenarios.run_text,
            "websocket": client.scenarios.run_websocket,
            "pipecat": client.scenarios.run_pipecat_v2,
            "livekit": client.scenarios.run_livekit_v2,
            "retell": client.scenarios.run_retell,
            "vapi": client.scenarios.run_vapi,
            "elevenlabs": client.scenarios.run_elevenlabs,
            "sip": client.scenarios.run_sip,
            "email": client.scenarios.run_email,
        }
        run_method = run_methods.get(mode)
        if not run_method:
            valid = ", ".join(sorted(run_methods))
            print_error(f"Unknown mode: {mode}. Valid modes: {valid}")
            raise SystemExit(2)

        result = run_method(**run_data)
        _report_run(
            client, result, wait=wait, timeout=timeout,
            fail_on_threshold=fail_on_threshold, format=format,
        )

    except SystemExit:
        raise
    except TimeoutError:
        print_error(f"Run did not complete within {timeout}s")
        raise SystemExit(2)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("spec")
def spec(
    spec_file: str = typer.Argument(help="Path to the JSON spec file"),
    agent_id: Optional[int] = typer.Option(
        None, "--agent-id", help="Agent to run the spec against"
    ),
    channel: str = typer.Option(
        "voice", "--channel", "-c", help="Target channel: voice, text, or elevenlabs"
    ),
    name: Optional[str] = typer.Option(
        None, "--name", help="Label for the result in the dashboard."
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Validate and price the spec without running or charging anything.",
    ),
    wait: bool = typer.Option(False, "--wait", "-w", help="Block until the run finishes; exit 1 unless every run passed"),
    fail_on_threshold: Optional[float] = typer.Option(
        None, "--fail-on-threshold", min=0.0, max=1.0,
        help="With --wait, pass at this pass rate (0.0-1.0) instead of requiring every run to pass",
    ),
    timeout: int = typer.Option(3600, "--timeout", help="Timeout in seconds when using --wait"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Run test cases from a JSON spec file, without creating evaluators.

    Keep the spec in your repository and run it from CI. The file describes only
    what to test; --agent-id and --channel pick the target, so one file runs
    unchanged against any agent or environment.

    Use --dry-run on every commit to validate and price the spec for free, and
    the real run on the branches you want tested. Fetch the schema the file must
    satisfy with `cekura run spec-schema`.
    """
    try:
        if not dry_run:
            _require_wait_for_threshold(fail_on_threshold, wait)
        client = get_client()

        document = load_json_body(spec_file)

        result = client.scenarios.run_json(
            document,
            agent_id=agent_id,
            channel=channel,
            name=name,
            dry_run=dry_run,
        )

        if dry_run:
            if format == "json":
                print_output(result, format="json")
                return
            plan = result.get("plan", {})
            print_success("Spec is valid. Nothing was run or charged.")
            print_output(plan, format="table")
            return

        _report_run(
            client, result, wait=wait, timeout=timeout,
            fail_on_threshold=fail_on_threshold, format=format,
        )

    except SystemExit:
        raise
    except TimeoutError:
        print_error(f"Run did not complete within {timeout}s")
        raise SystemExit(2)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("spec-schema")
def spec_schema(
    version: Optional[str] = typer.Option(
        None, "--version", help="Spec version to fetch. Defaults to the current version."
    ),
    output: Optional[str] = typer.Option(
        None, "--output", "-o", help="Write the schema to this file instead of stdout"
    ),
) -> None:
    """Fetch the JSON Schema that a `cekura run spec` file must satisfy.

    Save it next to your specs and reference it as `$schema` to get editor
    validation and autocomplete while authoring.
    """
    try:
        client = get_client()
        document = client.scenarios.json_schema(version=version)

        write_or_print_json(document, output, "Schema")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("watch")
def watch(
    result_id: int = typer.Argument(help="Result ID to watch"),
    poll_interval: int = typer.Option(5, "--interval", help="Poll interval in seconds"),
) -> None:
    """Watch a running evaluation with live progress updates."""
    try:
        client = get_client()

        with Live(console=console, refresh_per_second=1) as live:
            while True:
                result = client.results.get(result_id)
                status = result.get("status", "UNKNOWN").upper()
                table = _build_progress_table(result)
                live.update(table)

                if status in TERMINAL_STATUSES:
                    break
                time.sleep(poll_interval)

        console.print()
        _print_result_summary(result, "table")

    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("status")
def status(
    result_id: int = typer.Argument(help="Result ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Quick status check on a result."""
    try:
        client = get_client()
        result = client.results.get(result_id)
        if format == "json":
            print_output(result, format="json")
        else:
            status_val = result.get("status", "UNKNOWN")
            total = result.get("total_runs_count", 0)
            passed = result.get("success_runs_count", 0)
            failed = result.get("failed_runs_count", 0)
            success_rate = result.get("success_rate")
            console.print(f"[bold]Status:[/bold] {status_val}")
            console.print(f"[bold]Total:[/bold] {total}  [green]Passed:[/green] {passed}  [red]Failed:[/red] {failed}")
            if success_rate is not None:
                rate = float(success_rate)
                color = "green" if rate >= 80 else "yellow" if rate >= 50 else "red"
                console.print(f"[bold]Pass Rate:[/bold] [{color}]{rate:.1f}%[/{color}]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("results")
def results(
    result_id: int = typer.Argument(help="Result ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """View detailed results for a completed run."""
    try:
        client = get_client()
        result = client.results.get(result_id)
        print_output(result, format=format)
        if format != "json":
            agent_id = result.get("agent")
            if agent_id:
                agent = client.agents.get(agent_id)
                project = agent.get("project")
                if project:
                    dashboard = get_dashboard_url()
                    console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/{project}/results/{result_id}]{dashboard}/{project}/results/{result_id}[/link]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


def _build_progress_table(result: dict) -> Table:
    status = result.get("status", "UNKNOWN")
    total = result.get("total_runs_count", 0)
    completed = result.get("completed_runs_count", 0)
    passed = result.get("success_runs_count", 0)
    failed = result.get("failed_runs_count", 0)
    success_rate = result.get("success_rate")

    table = Table(title=f"Run {result.get('id', '?')} — {status}", show_lines=False)
    table.add_column("Metric", style="bold")
    table.add_column("Value")
    table.add_row("Status", status)
    table.add_row("Progress", f"{completed}/{total}")
    table.add_row("Passed", f"[green]{passed}[/green]")
    table.add_row("Failed", f"[red]{failed}[/red]")
    if success_rate is not None:
        rate = float(success_rate)
        color = "green" if rate >= 80 else "yellow" if rate >= 50 else "red"
        table.add_row("Pass Rate", f"[{color}]{rate:.1f}%[/{color}]")
    return table


def _print_result_summary(result: dict, format: str) -> None:
    if format == "json":
        print_output(result, format="json")
        return

    status = result.get("status", "UNKNOWN")
    total = result.get("total_runs_count", 0)
    passed = result.get("success_runs_count", 0)

    if _all_runs_passed(result):
        print_success(f"All {total} runs passed.")
    elif status.upper() == "COMPLETED":
        print_warning(f"{passed}/{total} passed, {total - passed} did not pass.")
    else:
        print_error(f"Run ended with status: {status} ({passed}/{total} passed)")


def _all_runs_passed(result: dict) -> bool:
    # A result turns terminal once every run has ended, and is then `completed`
    # if any run completed, whether or not runs passed. failed_runs_count leaves
    # out runs that errored, timed out, or were cancelled — so compare passes to
    # the total.
    total = result.get("total_runs_count", 0)
    return (
        result.get("status", "").upper() == "COMPLETED"
        and total > 0
        and result.get("success_runs_count", 0) == total
    )


def _check_threshold(result: dict, threshold: Optional[float]) -> None:
    """Exit 1 unless the result passes: every run by default, or a pass rate
    of at least `threshold` (0.0-1.0) when one is given."""
    if threshold is None:
        if not _all_runs_passed(result):
            raise SystemExit(1)
        return
    if result.get("status", "").upper() != "COMPLETED":
        # _print_result_summary already reported the status.
        raise SystemExit(1)
    success_rate = result.get("success_rate")
    if success_rate is None:
        total = result.get("total_runs_count", 0)
        passed = result.get("success_runs_count", 0)
        if total == 0:
            print_error("No runs completed — cannot check threshold.")
            raise SystemExit(1)
        rate_pct = (passed / total) * 100
    else:
        rate_pct = float(success_rate)
    threshold_pct = threshold * 100
    if rate_pct < threshold_pct:
        print_error(f"Pass rate {rate_pct:.1f}% is below threshold {threshold_pct:.1f}%")
        raise SystemExit(1)
