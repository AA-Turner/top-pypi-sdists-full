"""Storage usage and explicit owner deletion with previews."""
import json
import time
import uuid
from heapq import nsmallest

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text
from cosmosforge.client.commands.catalog import size_text
from cosmosforge.client.formatting.timestamps import TIMEZONE_LABEL, format_timestamp

app = typer.Typer(invoke_without_command=True)
delete_app = typer.Typer(
    no_args_is_help=True,
    help="Preview and delete uploaded tasks, folders, or run artifacts.",
)


def request(method, path, **kwargs):
    from cosmosforge.client.cli import _client, load_config
    with _client(load_config()) as client:
        return _request(client, method, path, **kwargs)


def _request(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code >= 400:
        typer.echo(response.text, err=True)
        raise typer.Exit(1)
    return response.json()


@app.callback()
def storage(ctx: typer.Context, output: str=typer.Option('table'), refresh: bool=False):
    """Show your storage usage and 100 GiB default allowance."""
    if ctx.invoked_subcommand: return
    if output not in {'table','json'}: raise typer.BadParameter('Choose table or json')
    value=request('GET','/storage',params={'refresh':refresh})
    if output=='json': typer.echo(json.dumps(value,indent=2)); return
    typer.echo(f"Used {size_text(value['charged_bytes'])} / {size_text(value['quota_bytes'])}; reserved {size_text(value['reserved_bytes'])}")
    typer.echo(f"Tasks {size_text(value['task_bytes'])}; run artifacts {size_text(value['artifact_bytes'])}; preserved results {size_text(value['core_bytes'])}")
    if value.get('stale'): typer.echo('Usage changed since measurement; use cf storage --refresh for an exact rescan.')
    if value['warning']: typer.echo('Storage is nearly full. Delete unused tasks or run artifacts.')


@app.command('resources')
def resources(kind: str=typer.Option('task'), limit: int=typer.Option(50,min=1,max=100), cursor: int=0):
    """List task, folder or run storage sizes as JSON."""
    typer.echo(json.dumps(request('GET','/storage/resources',params={'kind':kind,'limit':limit,'cursor':cursor}),indent=2))


def _resource_rows(client, kind):
    cursor = 0
    while cursor is not None:
        page = _request(client, 'GET', '/storage/resources',
                        params={'kind': kind, 'limit': 100, 'cursor': cursor})
        yield from page['items']
        cursor = page['next_cursor']


def _task_folder(task_id):
    return task_id.rpartition('/')[0] or 'default'


@app.command('top')
def top(kind: str = typer.Option('run', help='Resource type: run or task.'),
        limit: int = typer.Option(10, '--limit', '-k', min=1, help='Number of rows to show.')):
    """Show the largest runs or tasks by allocated storage."""
    from cosmosforge.client.cli import _client, load_config

    if kind not in {'run', 'task'}:
        raise typer.BadParameter('Choose run or task', param_hint='--kind')
    console = Console()
    label = 'Submitted' if kind == 'run' else 'Uploaded'
    table = Table(kind.title() + ' ID', 'Folder', f'{label} ({TIMEZONE_LABEL})',
                  box=None, pad_edge=False)
    table.add_column('Size (MB)', justify='right', no_wrap=True)
    with _client(load_config()) as client:
        rows = nsmallest(limit, _resource_rows(client, kind),
                         key=lambda row: (-row['allocated_bytes'], row['id']))
        if not rows:
            console.print(f'No {kind}s found.')
            return
        uploads = {}
        if kind == 'task':
            uploads = {task['task_id']: task.get('uploaded_at')
                       for task in _request(client, 'GET', '/tasks') if isinstance(task, dict)}
        for row in rows:
            ident = row['id']
            if kind == 'run':
                meta = _request(client, 'GET', f'/runs/{ident}', params={'include_report': False})['meta']
                members = meta.get('task_ids') or [meta.get('task_id')]
                folder = ', '.join(sorted({_task_folder(task) for task in members if task})) or '-'
                stamp = meta.get('started_at')
            else:
                folder = _task_folder(ident)
                stamp = uploads.get(ident)
            table.add_row(Text(ident), Text(folder), format_timestamp(stamp), f"{row['allocated_bytes'] / 1_000_000:,.2f}")
    console.print(table)


@app.command('operation')
def operation(operation_id: str):
    """Show deletion progress."""
    typer.echo(json.dumps(request('GET','/storage/operations/'+operation_id),indent=2))


@app.command('retry')
def retry(operation_id: str):
    """Retry a failed cleanup after its blocker has been resolved."""
    typer.echo(json.dumps(request('POST','/storage/operations/'+operation_id+'/retry'),indent=2))


def remove(kind, ident, cascade, yes, dry_run, wait):
    preview=request('POST','/storage/deletion-plans',json={'kind':kind,'ids':[ident],'cascade':cascade})
    typer.echo(json.dumps(preview,indent=2))
    if dry_run: return
    if not preview['eligible']:
        typer.echo('Deletion is blocked; resolve the listed active references first.',err=True)
        raise typer.Exit(1)
    if not yes:
        typer.confirm('Delete the listed data? Core results remain available; removed files cannot be restored.',abort=True)
    result=request('POST','/storage/deletions',json={'plan_id':preview['plan_id']},headers={'Idempotency-Key':uuid.uuid4().hex})
    typer.echo('OPERATION_ID='+result['operation_id'])
    if wait:
        while result['state'] not in {'completed','failed'}:
            time.sleep(2)
            result=request('GET','/storage/operations/'+result['operation_id'])
        typer.echo(json.dumps(result,indent=2))
        if result['state']=='failed': raise typer.Exit(1)


@delete_app.command('run')
def run(run_id: str, yes: bool=typer.Option(False,'--yes','-y'), dry_run: bool=False, wait: bool=False):
    """Delete a finished run's artifacts; preserve its reports and trial scores."""
    remove('run',run_id,False,yes,dry_run,wait)


@delete_app.command('task')
def task(task_id: str, yes: bool=typer.Option(False,'--yes','-y'), dry_run: bool=False, wait: bool=False):
    """Delete an unused task payload; preserve historical results."""
    remove('task',task_id,False,yes,dry_run,wait)


@delete_app.command('folder')
def folder(name: str, cascade: bool=False, yes: bool=typer.Option(False,'--yes','-y'), dry_run: bool=False, wait: bool=False):
    """Delete a folder; --cascade also removes its tasks."""
    remove('folder',name,cascade,yes,dry_run,wait)
