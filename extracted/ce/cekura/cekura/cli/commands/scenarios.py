"""Scenario (evaluator) management commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._config import get_dashboard_url
from cekura.cli._output import (
    console,
    fetch_all_pages,
    load_json_body,
    print_error,
    print_grouped_table,
    print_json,
    print_output,
    print_success,
    progress_params,
)

app = typer.Typer(help="Manage test scenarios (evaluators).")

COLUMNS = ["id", "name", "scenario_type", "personality_name", "tags"]
COLUMNS_FLAT = ["id", "name", "agent_name", "scenario_type", "personality_name", "tags"]


@app.command("list")
def list_scenarios(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    tags: Optional[str] = typer.Option(None, "--tags", help="Filter by tags (comma-separated)"),
    all: bool = typer.Option(False, "--all", "-a", help="Fetch all pages"),
) -> None:
    """List all scenarios, grouped by agent."""
    try:
        from cekura.cli._config import apply_scope_defaults
        client = get_client()
        params = {}
        if agent_id:
            params["agent_id"] = agent_id
        if project_id:
            params["project_id"] = project_id
        if tags:
            params["tags"] = tags
        apply_scope_defaults(params)

        if format == "json":
            if all:
                items = fetch_all_pages(client, "scenarios.list", **params)
                print_json(items)
            else:
                print_json(client.scenarios.list(**params))
            return

        if all:
            items = fetch_all_pages(client, "scenarios.list", **params)
        else:
            data = client.scenarios.list(**params)
            if isinstance(data, dict) and "results" in data:
                items = data["results"]
                total = data.get("count")
            else:
                items = data if isinstance(data, list) else []
                total = None

        if not items:
            console.print("[dim]No scenarios found.[/dim]")
            return

        if agent_id:
            print_output(items, format="table", columns=COLUMNS)
        elif project_id:
            folder_map = {}
            for item in items:
                fp = item.get("folder_path") or "/"
                folder_map[fp] = fp
            print_grouped_table(items, group_by="folder_path", label_map=folder_map, columns=COLUMNS, item_name="scenarios")
        else:
            scope_params = apply_scope_defaults({})
            try:
                agents_data = client.agents.list(**scope_params)
                agent_items = agents_data.get("results", agents_data) if isinstance(agents_data, dict) else agents_data
                agent_to_project = {a["id"]: a.get("project") for a in agent_items} if isinstance(agent_items, list) else {}
            except Exception:
                agent_to_project = {}

            try:
                projects_data = client.projects.list(**scope_params)
                if isinstance(projects_data, dict) and "results" in projects_data:
                    project_map = {p["id"]: p["name"] for p in projects_data["results"]}
                elif isinstance(projects_data, list):
                    project_map = {p["id"]: p["name"] for p in projects_data}
                else:
                    project_map = {}
            except Exception:
                project_map = {}

            for item in items:
                item["_project"] = agent_to_project.get(item.get("agent"))

            print_grouped_table(items, group_by="_project", label_map=project_map, columns=COLUMNS, item_name="scenarios")

        if not all and total and total > len(items):
            console.print(f"[dim]Showing {len(items)} of {total} scenarios. Use --all to fetch all.[/dim]")

    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_scenario(
    id: int = typer.Argument(help="Scenario ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get scenario details."""
    try:
        client = get_client()
        data = client.scenarios.get(id)
        print_output(data, format=format)
        if format != "json":
            dashboard = get_dashboard_url()
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/test-case/{id}]{dashboard}/test-case/{id}[/link]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate")
def generate_scenarios(
    agent_id: int = typer.Option(..., "--agent-id", help="Agent ID to generate scenarios for"),
    num_scenarios: int = typer.Option(
        5, "--num-scenarios", "-n", min=1, max=100, help="How many scenarios to generate (1-100)"
    ),
    extra_instructions: Optional[str] = typer.Option(
        None, "--extra-instructions", help="Extra guidance for the generator"
    ),
    skip_clarification: bool = typer.Option(
        False,
        "--skip-clarification",
        help="Skip the clarification step and generate straight from the instructions.",
    ),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """AI-generate scenarios from agent description.

    Runs in the background — the synchronous endpoint was removed from the API.
    Poll the returned progress_id with `cekura scenarios generate-progress`.
    """
    try:
        client = get_client()
        data = client.scenarios.generate_bg(
            agent_id=agent_id,
            num_scenarios=num_scenarios,
            skip_clarification=skip_clarification,
            **({"extra_instructions": extra_instructions} if extra_instructions else {}),
        )
        print_success("Scenario generation queued.", json_mode=(format == "json"))
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_scenario(
    id: int = typer.Argument(help="Scenario ID"),
) -> None:
    """Delete a scenario."""
    try:
        client = get_client()
        client.scenarios.delete(id)
        print_success(f"Scenario {id} deleted.")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


VALID_SCENARIO_TYPES = ["instruction", "conditional_actions"]
VALID_TOOL_IDS = ["dtmf", "receive_dtmf", "end_call", "end_call_only_on_transfer", "send_sms_tool_call"]


def _validate_scenario_data(data: dict) -> List[str]:
    errors = []
    if not data.get("personality"):
        errors.append("personality (Personality ID) is required")
    if not data.get("agent") and not data.get("project"):
        errors.append("Either agent or project is required")
    name = data.get("name", "")
    if name and len(name) > 80:
        errors.append("name must be at most 80 characters")
    st = data.get("scenario_type")
    if st and st not in VALID_SCENARIO_TYPES:
        errors.append(f"scenario_type must be one of: {', '.join(VALID_SCENARIO_TYPES)}")
    duration = data.get("max_duration")
    if duration is not None:
        try:
            d = int(duration)
            if d < 10 or d > 3600:
                errors.append("max_duration must be between 10 and 3600 seconds")
        except (ValueError, TypeError):
            errors.append("max_duration must be a number")
    tools = data.get("tool_ids", [])
    if "dtmf" in tools and "receive_dtmf" in tools:
        errors.append("Cannot use both 'dtmf' and 'receive_dtmf' together")
    for t in tools:
        if t not in VALID_TOOL_IDS:
            errors.append(f"Invalid tool_id '{t}'. Valid: {', '.join(VALID_TOOL_IDS)}")
    return errors


def _parse_comma_list(value: str) -> List[str]:
    if not value.strip():
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _parse_int_list(value: str) -> List[int]:
    if not value.strip():
        return []
    items = []
    for v in value.split(","):
        v = v.strip()
        if v:
            items.append(int(v))
    return items


@app.command("create")
def create_scenario(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with scenario data"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create a new scenario. Interactive by default, or use --from-file."""
    try:
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        else:
            data = {}
            data["name"] = typer.prompt("Scenario name")
            data["agent"] = int(typer.prompt("Agent ID"))
            data["personality"] = int(typer.prompt("Personality ID"))

            scenario_type = typer.prompt(
                "Scenario type (instruction / conditional_actions)",
                default="instruction",
            )
            data["scenario_type"] = scenario_type

            if scenario_type == "conditional_actions":
                console.print("[dim]Enter instructions as JSON string (role + conditions), or path to .json file:[/dim]")
                instructions_input = typer.prompt("Instructions (JSON or file path)")
                if Path(instructions_input).exists():
                    instructions_input = Path(instructions_input).read_text()
                try:
                    json.loads(instructions_input)
                except json.JSONDecodeError:
                    print_error("Instructions must be valid JSON for conditional_actions type")
                    raise SystemExit(2)
                data["instructions"] = instructions_input
            else:
                data["instructions"] = typer.prompt("Instructions")

            project_input = typer.prompt("Project ID (press enter to skip)", default="")
            if project_input:
                data["project"] = int(project_input)

            data["folder_path"] = typer.prompt("Folder path", default="")
            data["first_message"] = typer.prompt("First message", default="Hello")

            tags_input = typer.prompt("Tags (comma-separated, enter to skip)", default="")
            if tags_input:
                data["tags"] = _parse_comma_list(tags_input)

            expected = typer.prompt("Expected outcome prompt (enter to skip)", default="")
            if expected:
                data["expected_outcome_prompt"] = expected

            tools_input = typer.prompt(
                f"Tool IDs (comma-separated, enter to skip)\n  Available: {', '.join(VALID_TOOL_IDS)}",
                default="",
            )
            if tools_input:
                data["tool_ids"] = _parse_comma_list(tools_input)

            metrics_input = typer.prompt("Metric IDs (comma-separated, enter to skip)", default="")
            if metrics_input:
                data["metrics"] = _parse_int_list(metrics_input)

            errors = _validate_scenario_data(data)
            if errors:
                for err in errors:
                    print_error(err)
                raise SystemExit(2)

        client = get_client()
        result = client.scenarios.create(**data)
        print_success("Scenario created successfully!")
        print_output(result, format=format)
        if format != "json":
            dashboard = get_dashboard_url()
            scenario_id = result.get("id", "")
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/test-case/{scenario_id}]{dashboard}/test-case/{scenario_id}[/link]")
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("bulk-update")
def bulk_update(
    from_file: str = typer.Option(..., "--from-file", help="JSON with bulk update payload"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Bulk-update scenarios in one call (advanced update)."""
    try:
        path = Path(from_file)
        if not path.exists():
            print_error(f"File not found: {from_file}")
            raise SystemExit(2)
        data = json.loads(path.read_text())
        if not isinstance(data, dict):
            print_error(
                "Bulk-update payload must be a JSON object, e.g. "
                '{"scenarios": [{"id": 1, ...}], "metric_ids_to_add": [...]}. '
                "Got a top-level "
                + type(data).__name__
                + "."
            )
            raise SystemExit(2)
        client = get_client()
        result = client.scenarios.bulk_update(**data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("run-chirp")
def run_chirp(
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Run scenarios using the Chirp provider."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if json_str:
            data.update(json.loads(json_str))
        if not data:
            print_error("Provide a run config via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.scenarios.run_chirp(**data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("run-agora")
def run_agora(
    from_file: str = typer.Option(..., "--from-file", help="JSON with run config"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Run scenarios using the Agora provider."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.scenarios.run_agora(**data)
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-bg")
def generate_bg(
    from_file: str = typer.Option(..., "--from-file", help="JSON with generation config"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """AI-generate scenarios in the background."""
    try:
        client = get_client()
        result = client.scenarios.generate_bg(**load_json_body(from_file))
        print_success("Background scenario generation queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-progress")
def generate_progress(
    progress_id: str = typer.Option(..., "--progress-id", help="Progress ID from generate-bg"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Check progress of a background scenario generation job."""
    try:
        client = get_client()
        print_output(client.scenarios.generate_progress(progress_id=progress_id), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("generate-instructions")
def generate_instructions(
    from_file: str = typer.Option(..., "--from-file", help="JSON with instruction-generation config"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """AI-generate scenario instructions from a description."""
    try:
        client = get_client()
        result = client.scenarios.generate_instructions(**load_json_body(from_file))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("improve-instructions")
def improve_instructions(
    from_file: str = typer.Option(..., "--from-file", help="JSON with instruction-improvement config"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """AI-improve scenario instructions."""
    try:
        client = get_client()
        result = client.scenarios.improve_instructions(**load_json_body(from_file))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("instructions-progress")
def instructions_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", help="Progress ID"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Check progress of a generate/improve-instructions job."""
    try:
        client = get_client()
        print_output(client.scenarios.instructions_progress(**progress_params(progress_id)), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("scenario-agent")
def scenario_agent(
    from_file: str = typer.Option(..., "--from-file", help="JSON with scenario-agent config"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Run the scenario agent to auto-build a scenario."""
    try:
        client = get_client()
        result = client.scenarios.scenario_agent(**load_json_body(from_file))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("scenario-agent-progress")
def scenario_agent_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", help="Progress ID"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Check progress of a background scenario-agent job."""
    try:
        client = get_client()
        print_output(client.scenarios.scenario_agent_progress(**progress_params(progress_id)), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create-from-transcript-bg")
def create_from_transcript_bg(
    from_file: str = typer.Option(..., "--from-file", help="JSON with transcript + scenario config"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Create a scenario from a transcript in the background."""
    try:
        client = get_client()
        result = client.scenarios.create_from_transcript_bg(**load_json_body(from_file))
        print_success("Background create-from-transcript queued.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create-from-transcript-progress")
def create_from_transcript_progress(
    progress_id: Optional[str] = typer.Option(None, "--progress-id", help="Progress ID"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Check progress of a background create-from-transcript job."""
    try:
        client = get_client()
        print_output(
            client.scenarios.create_from_transcript_progress(**progress_params(progress_id)),
            format=format,
        )
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update-with-transcript")
def update_with_transcript(
    id: int = typer.Argument(help="Scenario ID"),
    from_file: str = typer.Option(..., "--from-file", help="JSON with the new transcript"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Update a scenario from a new transcript."""
    try:
        client = get_client()
        result = client.scenarios.update_with_transcript(id, **load_json_body(from_file))
        print_success(f"Scenario {id} updated from transcript.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("bulk-delete")
def bulk_delete(
    scenario_ids: Optional[str] = typer.Option(None, "--scenario-ids", help="Comma-separated scenario IDs"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="JSON with delete payload"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Delete multiple scenarios at once."""
    try:
        data: dict = {}
        if from_file:
            data = load_json_body(from_file)
        if scenario_ids:
            data["scenario_ids"] = _parse_int_list(scenario_ids)
        if not data:
            print_error("Provide --scenario-ids or --from-file.")
            raise SystemExit(2)
        if not yes:
            typer.confirm("Delete the selected scenarios?", abort=True)
        client = get_client()
        result = client.scenarios.delete_bulk(**data)
        print_output(result, format=format)
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("folders")
def list_folders(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """List scenario folders."""
    try:
        params = {k: v for k, v in {"project_id": project_id}.items() if v is not None}
        client = get_client()
        print_output(client.scenarios.list_folders(**params), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("folder-create")
def folder_create(
    from_file: str = typer.Option(..., "--from-file", help="JSON with folder data"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Create a new scenario folder."""
    try:
        client = get_client()
        result = client.scenarios.create_folder(**load_json_body(from_file))
        print_success("Folder created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("folder-delete")
def folder_delete(
    path: str = typer.Option(..., "--path", help="Folder path (e.g. 'Sales.Inbound')"),
    project_id: int = typer.Option(..., "--project-id", help="Project the folder belongs to"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete a scenario folder (and all its contents)."""
    try:
        if not yes:
            typer.confirm(f"Delete folder '{path}' and its contents?", abort=True)
        client = get_client()
        client.scenarios.delete_folder(path, project_id)
        print_success(f"Folder '{path}' deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("folder-move")
def folder_move(
    path: str = typer.Option(..., "--path", help="Current folder path"),
    project_id: int = typer.Option(..., "--project-id", help="Project the folder belongs to"),
    new_parent_path: Optional[str] = typer.Option(None, "--new-parent-path", help="New parent path (empty for root)"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Move a folder to a new parent."""
    try:
        client = get_client()
        result = client.scenarios.move_folder(path, project_id, new_parent_path)
        print_success(f"Folder '{path}' moved.", json_mode=(format == "json"))
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("folder-rename")
def folder_rename(
    path: str = typer.Option(..., "--path", help="Current folder path"),
    name: str = typer.Option(..., "--name", help="New leaf name"),
    project_id: int = typer.Option(..., "--project-id", help="Project the folder belongs to"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Rename a scenario folder."""
    try:
        client = get_client()
        result = client.scenarios.rename_folder(path, name, project_id)
        print_success(f"Folder '{path}' renamed to '{name}'.", json_mode=(format == "json"))
        print_output(result, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
