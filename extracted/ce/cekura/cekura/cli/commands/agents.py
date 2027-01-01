"""Agent management commands."""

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
)

app = typer.Typer(help="Manage AI voice agents.")

COLUMNS = ["id", "name", "provider", "phone_number", "inbound", "language"]


def _get_project_map(client) -> dict:
    from cekura.cli._config import apply_scope_defaults
    params = apply_scope_defaults({})
    try:
        projects = client.projects.list(**params)
    except Exception:
        return {}
    if isinstance(projects, dict) and "results" in projects:
        return {p["id"]: p["name"] for p in projects["results"]}
    if isinstance(projects, list):
        return {p["id"]: p["name"] for p in projects}
    return {}


@app.command("list")
def list_agents(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    all: bool = typer.Option(False, "--all", "-a", help="Fetch all pages"),
) -> None:
    """List all agents, grouped by project."""
    try:
        from cekura.cli._config import apply_scope_defaults
        client = get_client()
        params = {}
        if project_id:
            params["project_id"] = project_id
        apply_scope_defaults(params)

        if format == "json":
            if all:
                items = fetch_all_pages(client, "agents.list", **params)
                print_json(items)
            else:
                print_json(client.agents.list(**params))
            return

        if all:
            items = fetch_all_pages(client, "agents.list", **params)
        else:
            data = client.agents.list(**params)
            if isinstance(data, dict) and "results" in data:
                items = data["results"]
                total = data.get("count")
            else:
                items = data if isinstance(data, list) else []
                total = None

        if not items:
            console.print("[dim]No agents found.[/dim]")
            return

        # v2 read shape nests phone/inbound under telephony and returns provider
        # as an object; flatten to scalars for the flat table renderer.
        for item in items:
            tel = item.get("telephony") or {}
            item.setdefault("phone_number", tel.get("phone_number"))
            item.setdefault("inbound", tel.get("inbound"))
            prov = item.get("provider")
            if isinstance(prov, dict):
                item["provider"] = prov.get("type")

        project_map = _get_project_map(client)
        print_grouped_table(items, group_by="project", label_map=project_map, columns=COLUMNS, item_name="agents")

        if not all and total and total > len(items):
            console.print(f"[dim]Showing {len(items)} of {total} agents. Use --all to fetch all.[/dim]")

    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_agent(
    id: int = typer.Argument(help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get agent details."""
    try:
        client = get_client()
        data = client.agents.get(id)
        print_output(data, format=format)
        if format != "json":
            dashboard = get_dashboard_url()
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/agents/{id}]{dashboard}/agents/{id}[/link]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


# Mirrors AssistantProviderChoices in the backend. `scripts/check_api_drift.py`
# flags this list when the API enum moves.
VALID_PROVIDERS = [
    "vapi", "retell", "elevenlabs", "vocera", "sms", "whatsapp",
    "self_hosted", "agentforce", "cisco", "bland", "livekit",
    "pipecat", "synthflow", "agora", "koreai", "genesys",
    "amazon_connect", "telnyx", "sierra",
]

PROVIDER_FIELDS = {
    "retell": [
        ("assistant_id", "Retell Assistant ID"),
        ("retell_api_key", "Retell API Key"),
        ("chat_assistant_id", "Retell Chat Assistant ID"),
    ],
    "vapi": [
        ("assistant_id", "Vapi Assistant ID"),
        ("vapi_api_key", "Vapi API Key"),
    ],
    "elevenlabs": [
        ("assistant_id", "ElevenLabs Agent ID"),
        ("elevenlabs_api_key", "ElevenLabs API Key"),
    ],
    "bland": [
        ("assistant_id", "Bland Pathway ID"),
        ("bland_api_key", "Bland API Key"),
    ],
    "livekit": [
        ("livekit_api_key", "LiveKit API Key"),
    ],
    "self_hosted": [
        ("websocket_url", "WebSocket URL (ws:// or wss://)"),
    ],
    "pipecat": [
        ("assistant_id", "Pipecat Assistant ID"),
        ("pipecat_api_key", "Pipecat API Key"),
    ],
    "synthflow": [
        ("assistant_id", "Synthflow Assistant ID"),
        ("synthflow_api_key", "Synthflow API Key"),
    ],
    "telnyx": [
        ("assistant_id", "Telnyx Assistant ID"),
        ("telnyx_api_key", "Telnyx API Key"),
    ],
    "agora": [
        ("agora_api_key", "Secret for the Agora session endpoint (X-Cekura-Secret header)"),
    ],
    "koreai": [
        ("assistant_id", "Kore.ai Bot ID"),
        # v2 takes a single provider.credentials.api_key and for koreai that is the
        # client secret — there is no slot for a separate koreai_api_key, so
        # prompting for one would collect a value the translation must discard.
        ("koreai_client_secret", "Kore.ai Client Secret"),
    ],
    "genesys": [
        ("assistant_id", "Genesys Deployment ID"),
        ("genesys_client_secret", "Genesys Cloud Client Secret"),
    ],
    "sierra": [
        ("sierra_agent_token", "Sierra Headless API agent token"),
    ],
    "amazon_connect": [
        ("amazon_connect_security_token", "Amazon Connect x-amz-security-token"),
    ],
}

# Providers whose remaining setup is a free-form `<provider>_data` object (host,
# region, snippet ids). Too nested to prompt for field-by-field.
PROVIDERS_NEEDING_DATA = {
    "agora", "amazon_connect", "genesys", "koreai", "sierra", "synthflow",
}


# v2 writes take nested `telephony` and `provider` blocks and expand them into
# the flat v1 column names server-side; a flat payload is silently dropped and
# comes back as "At least one configuration method must be provided". The CLI
# keeps its flat prompts and flat --from-file documents, and translates here.
_TELEPHONY_KEYS = {
    "contact_number": "phone_number",
    "inbound": "inbound",
    "sip_endpoint": "sip_uri",
    "sip_auth": "sip_auth",
    "websocket_voice_url": "websocket_url",
    "websocket_auth": "websocket_auth",
    "outbound_numbers": "outbound_numbers",
}

# Channels the v2 provider block rejects — they are chat, not voice, and belong
# in provider.chat_agent_details.type.
_TEXT_ONLY_PROVIDERS = {"sms", "whatsapp", "agentforce", "sierra"}

# Credential field per provider, where it is not `<provider>_api_key`.
_CREDENTIAL_FIELDS = {
    "koreai": "koreai_client_secret",
    "genesys": "genesys_client_secret",
    "sierra": "sierra_agent_token",
    "amazon_connect": "amazon_connect_security_token",
}

# Flat keys that are renamed rather than nested. Dict order matters: a payload
# carrying both `agent_name` and `name` resolves to `name`.
_RENAMED_KEYS = {
    "agent_name": "name",
    "name": "name",
    "agent_gives_first_message": "agent_speaks_first",
}


def _consumed_keys(data: dict) -> set:
    """Flat keys this translation reads, and so must not also forward verbatim."""
    consumed = set(_TELEPHONY_KEYS) | set(_RENAMED_KEYS) | {
        "assistant_provider", "assistant_id", "chat_assistant_id", "websocket_url",
    }
    provider = data.get("assistant_provider")
    if provider:
        consumed |= {
            _CREDENTIAL_FIELDS.get(provider, f"{provider}_api_key"),
            f"{provider}_data",
        }
    return consumed


def _to_v2_payload(data: dict) -> dict:
    """Translate the CLI's flat agent fields into the v2 nested write shape.

    A payload that already carries `telephony` or `provider` is passed through
    untouched, so a file written against the v2 API still works.

    Anything the translation does not consume is forwarded as-is. An allowlist
    here used to drop valid v2 fields (`mock_tools`, `dynamic_variables`,
    `knowledge_base_files`, `predefined_metrics`, `email_id`) without a word;
    they now reach the serializer and are validated. Genuinely unknown keys are
    ignored by DRF either way — the point is that valid ones get through.
    """
    if "telephony" in data or "provider" in data:
        return data

    consumed = _consumed_keys(data)
    out: dict = {k: v for k, v in data.items() if k not in consumed}
    out.update({
        v2_key: data[flat_key]
        for flat_key, v2_key in _RENAMED_KEYS.items()
        if flat_key in data
    })

    telephony = {
        v2_key: data[flat_key]
        for flat_key, v2_key in _TELEPHONY_KEYS.items()
        if flat_key in data
    }

    provider_type = data.get("assistant_provider")
    provider: dict = {}

    if provider_type in _TEXT_ONLY_PROVIDERS:
        # Voice slot stays empty; the channel moves to the chat block.
        provider["type"] = "custom"
        chat: dict = {"type": provider_type}
        if data.get("assistant_id"):
            chat["config"] = {"agent_id": data["assistant_id"]}
        provider["chat_agent_details"] = chat
    elif provider_type == "self_hosted":
        # A websocket voice agent you host yourself: 'custom' voice type with the
        # endpoint on telephony, per the provider.type help text.
        provider["type"] = "custom"
        if data.get("websocket_url"):
            telephony["websocket_url"] = data["websocket_url"]
    elif provider_type:
        provider["type"] = provider_type
        if data.get("assistant_id"):
            provider["agent_id"] = data["assistant_id"]

    if provider_type:
        credential_key = _CREDENTIAL_FIELDS.get(provider_type, f"{provider_type}_api_key")
        credentials = {
            slot: data[key]
            for slot, key in (("api_key", credential_key), ("config", f"{provider_type}_data"))
            if data.get(key)
        }
        if credentials:
            provider["credentials"] = credentials
        if data.get("chat_assistant_id"):
            provider.setdefault("chat_agent_details", {}).setdefault(
                "config", {}
            )["agent_id"] = data["chat_assistant_id"]
    if telephony:
        out["telephony"] = telephony
    if provider:
        out["provider"] = provider
    return out


def _validate_agent_data(data: dict) -> List[str]:
    errors = []
    name = data.get("agent_name", "")
    if not name or len(str(name)) < 3:
        errors.append("agent_name must be at least 3 characters")
    if not data.get("description"):
        errors.append("description is required")
    if not data.get("project"):
        errors.append("project (Project ID) is required")
    if "inbound" not in data:
        errors.append("inbound (true/false) is required")

    contact = data.get("contact_number")
    if contact:
        if not str(contact).startswith("+") or len(str(contact)) < 8:
            errors.append("contact_number must start with '+' and be at least 8 characters")

    if data.get("inbound") is False and not contact:
        errors.append("contact_number is required for outbound agents")

    ws_url = data.get("websocket_url")
    if ws_url and not (str(ws_url).startswith("ws://") or str(ws_url).startswith("wss://")):
        errors.append("websocket_url must start with ws:// or wss://")

    provider = data.get("assistant_provider")
    if provider and provider not in VALID_PROVIDERS:
        errors.append(f"assistant_provider must be one of: {', '.join(VALID_PROVIDERS)}")

    return errors


@app.command("create")
def create_agent(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with agent data"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Project ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create a new agent. Interactive by default, or use --from-file."""
    try:
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
            if project_id:
                data["project"] = project_id
        else:
            data = {}
            data["agent_name"] = typer.prompt("Agent name (min 3 chars)")
            data["description"] = typer.prompt("Description")
            data["project"] = project_id or int(typer.prompt("Project ID"))
            data["inbound"] = typer.confirm("Is this an inbound agent?")
            data["language"] = typer.prompt("Language code (e.g. en, es, fr)", default="en")

            if not data["inbound"]:
                data["contact_number"] = typer.prompt("Contact number (e.g. +1234567890)")

            provider = typer.prompt(
                f"Assistant provider (enter to skip)\n  Available: {', '.join(VALID_PROVIDERS)}",
                default="",
            )
            if provider:
                data["assistant_provider"] = provider
                fields = PROVIDER_FIELDS.get(provider, [])
                for field_key, field_label in fields:
                    value = typer.prompt(field_label)
                    data[field_key] = value
                if provider == "livekit":
                    data["livekit_data"] = {
                        "url": typer.prompt("LiveKit URL"),
                        "api_secret": typer.prompt("LiveKit API Secret"),
                        "agent_name": typer.prompt("LiveKit Agent Name"),
                    }
                elif provider == "pipecat":
                    data["pipecat_data"] = {"pipecat_agent_name": typer.prompt("Pipecat Agent Name")}
                elif provider in PROVIDERS_NEEDING_DATA:
                    field = f"{provider}_data"
                    console.print(
                        f"[dim]{provider} also needs a '{field}' object (host, region, "
                        f"base URL, and similar). Add it with 'cekura agents update "
                        f"<id> --from-file'.[/dim]"
                    )
            elif not data.get("contact_number"):
                data["contact_number"] = typer.prompt("Contact number (required when no provider)\n  e.g. +1234567890")

            errors = _validate_agent_data(data)
            if errors:
                for err in errors:
                    print_error(err)
                raise SystemExit(2)

        client = get_client()
        result = client.agents.create(**_to_v2_payload(data))
        print_success("Agent created successfully!", json_mode=(format == "json"))
        print_output(result, format=format)
        if format != "json":
            dashboard = get_dashboard_url()
            agent_id = result.get("id", "")
            console.print(f"\n[dim]View on dashboard:[/dim] [link={dashboard}/agents/{agent_id}]{dashboard}/agents/{agent_id}[/link]")
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_agent(
    id: int = typer.Argument(help="Agent ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with fields to update"),
    json_payload: Optional[str] = typer.Option(None, "--json", help="Inline JSON object with fields to update"),
    name: Optional[str] = typer.Option(None, "--name", help="New agent name"),
    description: Optional[str] = typer.Option(None, "--description", help="New description"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Update an existing agent (partial update)."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if json_payload:
            inline = json.loads(json_payload)
            if not isinstance(inline, dict):
                print_error("--json must be a JSON object.")
                raise SystemExit(2)
            data.update(inline)
        if name:
            data["agent_name"] = name
        if description:
            data["description"] = description

        if not data:
            print_error("Provide at least one field to update (--name, --description, --json, or --from-file).")
            raise SystemExit(2)

        client = get_client()
        result = client.agents.update(id, **_to_v2_payload(data))
        print_success(f"Agent {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_agent(
    id: int = typer.Argument(help="Agent ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete an agent."""
    try:
        if not yes:
            typer.confirm(f"Delete agent {id}?", abort=True)
        client = get_client()
        client.agents.delete(id)
        print_success(f"Agent {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


# ---- Mock tools / dynamic variables / MCP / full update ----

def _load_tool_data(from_file: Optional[str], json_str: Optional[str]) -> dict:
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


TOOL_COLUMNS = ["name", "description", "type", "is_mock"]


@app.command("tools-list")
def tools_list(
    agent_id: int = typer.Argument(help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """List mock tools configured on an agent."""
    try:
        client = get_client()
        data = client.agents.tools_list(agent_id)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No tools found.[/dim]")
            return
        print_output(items, format="table", columns=TOOL_COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("tools-create")
def tools_create(
    agent_id: int = typer.Argument(help="Agent ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create a mock tool on an agent."""
    try:
        data = _load_tool_data(from_file, json_str)
        if not data:
            print_error("Provide tool config via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.agents.tools_create(agent_id, **data)
        print_success("Tool created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("tool-get")
def tool_get(
    agent_id: int = typer.Argument(help="Agent ID"),
    tool_name: str = typer.Argument(help="Tool name"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Get a mock tool by name."""
    try:
        client = get_client()
        data = client.agents.tool_get(agent_id, tool_name)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("tool-create")
def tool_create(
    agent_id: int = typer.Argument(help="Agent ID"),
    tool_name: str = typer.Argument(help="Tool name"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create or overwrite a specific mock tool by name."""
    try:
        data = _load_tool_data(from_file, json_str)
        if not data:
            print_error("Provide tool config via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.agents.tool_create(agent_id, tool_name, **data)
        print_success(f"Tool '{tool_name}' created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("tool-update")
def tool_update(
    agent_id: int = typer.Argument(help="Agent ID"),
    tool_name: str = typer.Argument(help="Tool name"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Partial-update a mock tool."""
    try:
        data = _load_tool_data(from_file, json_str)
        if not data:
            print_error("Provide fields to update.")
            raise SystemExit(2)
        client = get_client()
        result = client.agents.tool_update(agent_id, tool_name, **data)
        print_success(f"Tool '{tool_name}' updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("tool-delete")
def tool_delete(
    agent_id: int = typer.Argument(help="Agent ID"),
    tool_name: str = typer.Argument(help="Tool name"),
    yes: bool = typer.Option(False, "--yes", "-y"),
) -> None:
    """Delete a mock tool by name."""
    try:
        if not yes:
            typer.confirm(f"Delete tool '{tool_name}' on agent {agent_id}?", abort=True)
        client = get_client()
        client.agents.tool_delete(agent_id, tool_name)
        print_success(f"Tool '{tool_name}' deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("mcp-create")
def mcp_create(
    agent_id: int = typer.Argument(help="Agent ID"),
    mock_index: int = typer.Argument(help="Mock-call index"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Create an MCP mock-call path entry on an agent."""
    try:
        data = _load_tool_data(from_file, json_str)
        if not data:
            print_error("Provide mock-call config via --from-file or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.agents.mcp_create(agent_id, mock_index, **data)
        print_success("MCP mock-call created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("replace")
def replace_agent(
    id: int = typer.Argument(help="Agent ID"),
    from_file: str = typer.Option(..., "--from-file", help="JSON file with full agent config"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Full update of an agent (PUT). Use update for partial PATCH."""
    try:
        path = Path(from_file)
        if not path.exists():
            print_error(f"File not found: {from_file}")
            raise SystemExit(2)
        data = json.loads(path.read_text())
        client = get_client()
        result = client.agents.replace(id, **_to_v2_payload(data))
        print_success(f"Agent {id} replaced.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("short-list")
def short_list(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Lightweight agent list (id/name) for pickers."""
    try:
        params = {"project_id": project_id} if project_id else {}
        client = get_client()
        data = client.agents.short_list(**params)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No agents found.[/dim]")
            return
        print_output(items, format="table")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("duplicate")
def duplicate_agent(
    id: int = typer.Argument(help="Agent ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Duplicate an agent."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.agents.duplicate(id, **data)
        print_success(f"Agent {id} duplicated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("auto-fetch")
def auto_fetch(
    id: int = typer.Argument(help="Agent ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Queue an auto-fetch of the agent's config from its provider."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.agents.auto_fetch(id, **data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("auto-fetch-progress")
def auto_fetch_progress(
    id: int = typer.Argument(help="Agent ID"),
    progress_id: str = typer.Option(..., "--progress-id", help="progress_id returned by 'agents auto-fetch'"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Check progress of a background auto-fetch job."""
    try:
        client = get_client()
        print_output(client.agents.auto_fetch_progress(id, progress_id=progress_id), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("personalities")
def personalities(
    id: int = typer.Argument(help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List personalities enabled for an agent."""
    try:
        client = get_client()
        data = client.agents.get_personalities(id)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No personalities enabled.[/dim]")
            return
        print_output(items, format="table")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("enable-personalities")
def enable_personalities(
    id: int = typer.Argument(help="Agent ID"),
    personality_ids: Optional[str] = typer.Option(None, "--personality-ids", help="Comma-separated personality IDs"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Enable one or more personalities for an agent."""
    try:
        data = load_json_body(from_file)
        if personality_ids:
            data["personality_ids"] = [int(x.strip()) for x in personality_ids.split(",")]
        if not data:
            print_error("Provide --personality-ids or --from-file.")
            raise SystemExit(2)
        client = get_client()
        print_output(client.agents.enable_personalities(id, **data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("disable-personalities")
def disable_personalities(
    id: int = typer.Argument(help="Agent ID"),
    personality_ids: Optional[str] = typer.Option(None, "--personality-ids", help="Comma-separated personality IDs"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Disable one or more personalities for an agent."""
    try:
        data = load_json_body(from_file)
        if personality_ids:
            data["personality_ids"] = [int(x.strip()) for x in personality_ids.split(",")]
        if not data:
            print_error("Provide --personality-ids or --from-file.")
            raise SystemExit(2)
        client = get_client()
        print_output(client.agents.disable_personalities(id, **data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("knowledge-base")
def knowledge_base(
    id: int = typer.Argument(help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Retrieve knowledge base metadata for an agent."""
    try:
        client = get_client()
        print_output(client.agents.get_knowledge_base(id), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("upload-knowledge-base")
def upload_knowledge_base(
    id: int = typer.Argument(help="Agent ID"),
    from_file: str = typer.Option(..., "--from-file", help='JSON file with {"files": [{"name","content_base64"}]}'),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Upload knowledge base files for an agent (base64-encoded content)."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        print_output(client.agents.upload_knowledge_base(id, **data), format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete-knowledge-base")
def delete_knowledge_base(
    id: int = typer.Argument(help="Agent ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Remove the knowledge base from an agent."""
    try:
        if not yes:
            typer.confirm(f"Delete knowledge base for agent {id}?", abort=True)
        client = get_client()
        client.agents.delete_knowledge_base(id)
        print_success(f"Knowledge base removed from agent {id}.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("runs-overview")
def runs_overview(
    id: int = typer.Argument(help="Agent ID"),
    from_date: str = typer.Option(..., "--from", help="Start date (e.g. 2026-01-01)"),
    to_date: Optional[str] = typer.Option(None, "--to", help="End date (optional)"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get a runs overview for a specific agent."""
    try:
        client = get_client()
        print_output(client.agents.runs_overview(id, from_date=from_date, to_date=to_date), format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("history")
def history(
    id: int = typer.Argument(help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List the edit history for an agent."""
    try:
        client = get_client()
        data = client.agents.history(id)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No history found.[/dim]")
            return
        print_output(items, format="table")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("restore")
def restore(
    id: int = typer.Argument(help="Agent ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Restore an agent to a previous version from its history."""
    try:
        data = load_json_body(from_file)
        client = get_client()
        result = client.agents.restore(id, **data)
        print_success(f"Agent {id} restored.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
