"""Compact train catalog views; verbose operation records remain opt-in."""
import json
from datetime import datetime, timezone

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from cosmosforge.client.formatting.timestamps import format_timestamp


def listing(result, folder=None, output='table', names_only=False, sort='uploaded', *, limit=None):
    rows = sorted(result['items'], key=lambda row: row['name'])
    if sort == 'uploaded':
        rows.sort(key=lambda row: (row.get('operation') or {}).get('updated_at') or 0, reverse=True)
    rows = rows[:limit]
    if names_only:
        typer.echo(json.dumps([row['name'] for row in rows]))
        return
    if output == 'json':
        typer.echo(json.dumps({**result, 'items': rows}, indent=2))
        return
    console = Console()
    if not rows:
        console.print('No tasks found.' if folder else 'No folders found.')
        return
    table = Table(box=None, pad_edge=False)
    table.add_column('Task' if folder else 'Folder', overflow='fold')
    table.add_column('Size (MB)', justify='right', no_wrap=True)
    table.add_column('Status', no_wrap=True)
    table.add_column('Updated (UTC+8)', no_wrap=True)
    for row in rows:
        operation = row.get('operation') or (result.get('operation') if folder else None) or {}
        state = operation.get('state', 'unmanaged')
        if folder:
            if row['name'] in operation.get('incomplete_tasks', []):
                state = 'incomplete'
            elif row['name'] in operation.get('completed_tasks', []):
                state = 'completed'
            else:
                state = 'unmanaged'
        stamp = operation.get('updated_at')
        try:
            stamp = datetime.fromtimestamp(stamp, timezone.utc).isoformat() if stamp else None
        except (ValueError, TypeError, OverflowError):
            stamp = None
        style = {'completed': 'green', 'failed': 'red', 'incomplete': 'red',
                 'running': 'cyan', 'interrupted': 'yellow'}.get(state, 'dim')
        size = row.get('size_bytes')
        size_label = f'{size / 1_000_000:,.2f}' if size is not None else '-'
        table.add_row(Text(row['name']), Text(size_label), Text(state, style=style),
                      Text(format_timestamp(stamp, timespec='minutes')))
    console.print(table)
    console.print(f"{len(rows)} {'tasks' if folder else 'folders'}", markup=False)
    if folder:
        console.print(result.get('path', ''), style='dim', markup=False)
        console.print('Updated times reflect the latest folder operation.', style='dim')


def upload_result(result):
    typer.echo(f"{result.get('state', 'unknown')}: {len(result.get('completed_tasks', []))} tasks stored")
    if result.get('path'):
        typer.echo(result['path'])
    warnings = result.get('permission_warnings') or {}
    if warnings:
        typer.echo(f"Permission differences on {len(warnings)} tasks; file paths and sizes verified. "
                   f"Details: cf train operation {result.get('operation_id', '')}")
