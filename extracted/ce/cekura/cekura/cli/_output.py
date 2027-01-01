"""Output formatting — table (Rich) and JSON modes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table

console = Console()
error_console = Console(stderr=True)

SKIP_DETAIL_FIELDS = {"organization", "project", "organization_id", "project_id"}
SKIP_SUFFIXES = ("_api_key", "_secret", "_configured")
MAX_CELL_WIDTH = 50
MAX_DETAIL_WIDTH = 80

LANGUAGE_NAMES = {
    "af": "Afrikaans", "ar": "Arabic", "bn": "Bengali", "bg": "Bulgarian",
    "zh": "Chinese", "cs": "Czech", "da": "Danish", "nl": "Dutch",
    "en": "English", "et": "Estonian", "fi": "Finnish", "fr": "French",
    "de": "German", "el": "Greek", "gu": "Gujarati", "hi": "Hindi",
    "he": "Hebrew", "hu": "Hungarian", "id": "Indonesian", "it": "Italian",
    "ja": "Japanese", "kn": "Kannada", "ko": "Korean", "ms": "Malay",
    "ml": "Malayalam", "mr": "Marathi", "multi": "Multilingual",
    "no": "Norwegian", "pl": "Polish", "pa": "Punjabi", "pt": "Portuguese",
    "ro": "Romanian", "ru": "Russian", "sk": "Slovak", "es": "Spanish",
    "sv": "Swedish", "th": "Thai", "tr": "Turkish", "ta": "Tamil",
    "te": "Telugu", "uk": "Ukrainian", "vi": "Vietnamese",
}

LANGUAGE_FIELDS = {"language", "scenario_language"}

COL_LABELS = {
    "assistant_provider": "PROVIDER",
    "contact_number": "PHONE",
    "phone_number": "PHONE",
    "customer_number": "CUSTOMER",
    "total_runs_count": "TOTAL",
    "success_runs_count": "PASSED",
    "failed_runs_count": "FAILED",
    "success_rate": "PASS RATE",
    "overall_score": "SCORE",
    "personality_name": "PERSONALITY",
    "scenario_type": "TYPE",
    "scenario_language": "LANG",
    "agent_name": "AGENT",
    "eval_type": "EVAL TYPE",
    "call_id": "CALL ID",
}


def _is_paginated(data: Any) -> bool:
    return isinstance(data, dict) and "results" in data and isinstance(data["results"], list)


def _extract_list(data: Any) -> tuple:
    if _is_paginated(data):
        return data["results"], data.get("count")
    if isinstance(data, list):
        return data, None
    return None, None


def _format_cell(value: Any, col: str = "") -> str:
    if value is None:
        return ""
    if col in LANGUAGE_FIELDS and isinstance(value, str):
        return LANGUAGE_NAMES.get(value, value)
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, list):
        items = [str(v) for v in value[:5]]
        text = ", ".join(items)
        if len(value) > 5:
            text += f" (+{len(value) - 5})"
        return _truncate(text, MAX_CELL_WIDTH)
    if isinstance(value, dict):
        return _truncate(str(value), MAX_CELL_WIDTH)
    return _truncate(str(value), MAX_CELL_WIDTH)


def _truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def _is_empty_nested(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return True
    if isinstance(value, str) and not value.strip():
        return True
    if isinstance(value, (int, float)) and value == 0:
        return True
    if isinstance(value, dict) and not value:
        return True
    if isinstance(value, dict) and all(_is_empty_nested(v) for v in value.values()):
        return True
    if isinstance(value, list) and not value:
        return True
    if isinstance(value, list) and all(_is_empty_nested(v) for v in value):
        return True
    return False


def _is_empty_value(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    if isinstance(value, (list, dict)) and not value:
        return True
    if isinstance(value, dict) and all(_is_empty_nested(v) for v in value.values()):
        return True
    if isinstance(value, list) and all(_is_empty_nested(v) for v in value):
        return True
    return False


def _should_skip_detail_field(key: str, value: Any) -> bool:
    if key in SKIP_DETAIL_FIELDS:
        return True
    if any(key.endswith(s) for s in SKIP_SUFFIXES):
        return True
    if _is_empty_value(value):
        return True
    return False


def print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, default=str))


def write_or_print_json(data: Any, output: Optional[str], label: str = "Output") -> None:
    """Write `data` to `output` as JSON, or print it when no path is given."""
    if output:
        Path(output).write_text(json.dumps(data, indent=2, default=str) + "\n")
        print_success(f"{label} written to {output}")
        return
    print_json(data)


def _format_detail_value(value: Any) -> str:
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, str):
        return _truncate(value, MAX_DETAIL_WIDTH)
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        lines = []
        for k, v in value.items():
            if _is_empty_nested(v):
                continue
            if isinstance(v, list):
                lines.append(f"  {k}: ({len(v)} items)")
                for item in v[:3]:
                    if isinstance(item, dict) and "name" in item:
                        desc = item.get("description", "")
                        lines.append(f"    - {item['name']}: {_truncate(desc, 60)}")
                    else:
                        lines.append(f"    - {_truncate(str(item), 70)}")
                if len(v) > 3:
                    lines.append(f"    ... +{len(v) - 3} more")
            elif isinstance(v, dict):
                lines.append(f"  {k}: {_truncate(str(v), 60)}")
            else:
                lines.append(f"  {k}: {_truncate(str(v), 60)}")
        return "\n".join(lines) if lines else _truncate(str(value), MAX_DETAIL_WIDTH)
    if isinstance(value, list):
        if not value:
            return ""
        if all(isinstance(v, (int, float, str)) for v in value):
            items = [str(v) for v in value[:5]]
            text = ", ".join(items)
            if len(value) > 5:
                text += f" (+{len(value) - 5})"
            return text
        lines = [f"({len(value)} items)"]
        for item in value[:3]:
            if isinstance(item, dict) and "name" in item:
                desc = item.get("description", "")
                lines.append(f"  - {item['name']}: {_truncate(desc, 60)}")
            else:
                lines.append(f"  - {_truncate(str(item), 70)}")
        if len(value) > 3:
            lines.append(f"  ... +{len(value) - 3} more")
        return "\n".join(lines)
    return _truncate(str(value), MAX_DETAIL_WIDTH)


def print_detail(data: dict) -> None:
    table = Table(show_header=False, show_lines=False, pad_edge=False)
    table.add_column("Field", style="bold", min_width=20, vertical="top")
    table.add_column("Value")

    for key, value in data.items():
        if _should_skip_detail_field(key, value):
            continue
        display_val = _format_detail_value(value)
        table.add_row(key, display_val)

    console.print(table)


def print_table(data: Any, columns: Optional[List[str]] = None, title: Optional[str] = None) -> None:
    items, total_count = _extract_list(data)

    if items is None:
        if isinstance(data, dict):
            print_detail(data)
            return
        console.print(data)
        return

    if not items:
        console.print("[dim]No results found.[/dim]")
        return

    if not columns:
        columns = list(items[0].keys()) if isinstance(items[0], dict) else ["value"]

    table = Table(title=title, show_lines=False)
    for col in columns:
        style = "cyan" if col == "id" else ("green" if col == "success" else None)
        label = COL_LABELS.get(col, col.replace("_", " ").upper())
        table.add_column(label, style=style)

    for row in items:
        if isinstance(row, dict):
            table.add_row(*[_format_cell(row.get(col), col) for col in columns])
        else:
            table.add_row(str(row))

    console.print(table)

    if total_count and total_count > len(items):
        console.print(f"[dim]Showing {len(items)} of {total_count} results[/dim]")


def print_grouped_table(
    items: List[Dict[str, Any]],
    group_by: str,
    label_map: Dict[Any, str],
    columns: List[str],
    item_name: str = "items",
) -> None:
    grouped: Dict[Any, List] = {}
    for item in items:
        key = item.get(group_by)
        grouped.setdefault(key, []).append(item)

    for group_key, group_items in grouped.items():
        label = label_map.get(group_key, str(group_key) if group_key else "Unknown")
        id_part = f", project_id: {group_key}" if group_key and isinstance(group_key, int) else ""
        console.print(f"\n[bold]── {label} ({len(group_items)} {item_name}{id_part}) ──[/bold]")

        table = Table(show_lines=False, show_header=True)
        for col in columns:
            style = "cyan" if col == "id" else None
            label = COL_LABELS.get(col, col.replace("_", " ").upper())
            table.add_column(label, style=style)

        for row in group_items:
            table.add_row(*[_format_cell(row.get(col), col) for col in columns])

        console.print(table)

    console.print()


def fetch_all_pages(client: Any, method: str, **params: Any) -> List[Dict[str, Any]]:

    all_items: List[Dict[str, Any]] = []
    resource, method_name = method.rsplit(".", 1)
    resource_obj = getattr(client, resource)
    fn = getattr(resource_obj, method_name)

    data = fn(**params)
    if isinstance(data, list):
        return data
    if not _is_paginated(data):
        return [data] if isinstance(data, dict) else []

    all_items.extend(data["results"])
    next_url = data.get("next")

    while next_url:
        response = client._http._client.get(next_url)
        if response.status_code != 200:
            break
        page = response.json()
        all_items.extend(page.get("results", []))
        next_url = page.get("next")

    return all_items


def print_output(data: Any, format: str = "table", columns: Optional[List[str]] = None) -> None:
    if format == "json":
        print_json(data)
    else:
        print_table(data, columns=columns)


def print_error(message: str) -> None:
    error_console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str, json_mode: bool = False) -> None:
    """Print success message. In json_mode, sends to stderr so stdout stays clean JSON."""
    if json_mode:
        error_console.print(f"[bold green]{message}[/bold green]")
    else:
        console.print(f"[bold green]{message}[/bold green]")


def print_warning(message: str) -> None:
    console.print(f"[bold yellow]{message}[/bold yellow]")


def load_json_body(from_file: Optional[str]) -> Any:
    """Load a JSON request body from a file.

    Returns an empty dict when no file is given. Exits (code 2) if the path
    does not exist. The parsed value may be a dict or a list.
    """
    if not from_file:
        return {}
    path = Path(from_file)
    if not path.exists():
        print_error(f"File not found: {from_file}")
        raise SystemExit(2)
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as e:
        print_error(f"{from_file} is not valid JSON: {e}")
        raise SystemExit(2) from None


def progress_params(progress_id: Optional[str]) -> Dict[str, str]:
    """Build query params for a *-progress endpoint from an optional progress_id."""
    return {"progress_id": progress_id} if progress_id else {}
