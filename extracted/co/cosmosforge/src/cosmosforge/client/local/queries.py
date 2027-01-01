"""Local queries reuse shared reports and progress rendering."""
import json
from concurrent.futures import ThreadPoolExecutor

import httpx
import typer
from rich.console import Console

from .settings import source_path


def runs(limit: int = typer.Option(20, min=1), output: str = typer.Option('table'),
         path: str | None = typer.Option(None, '--path')):
    """List recent local review runs, optionally filtered by source path."""
    from cosmosforge.client.cli import _client, _print_json_or_error
    from cosmosforge.client.formatting.local_runs import print_local_runs
    from cosmosforge.client.config import load_config
    if output not in ('table', 'json'):
        raise typer.BadParameter('Choose table or json')
    with _client(load_config()) as client:
        response = client.get('/runs', params={} if path else {'limit': limit})
        if response.status_code != 200:
            _print_json_or_error(response)
        data = response.json()
        if path:
            target = source_path(path)
            data = {key: run for key, run in data.items()
                    if run.get('meta', {}).get('source_path') == target}
        data = dict(list(data.items())[:limit])
        if output == 'json':
            typer.echo(json.dumps(data, ensure_ascii=False))
            return

        def details(item):
            run_id, run = item
            try:
                response = client.get(f'/runs/{run_id}', params={'include_report': 'false'}, timeout=5)
                if response.is_success and isinstance(detail := response.json(), dict):
                    return run_id, {**run, **detail}
            except (httpx.RequestError, ValueError):
                pass
            return run_id, run

        if data:
            with ThreadPoolExecutor(max_workers=4) as pool:
                data = dict(pool.map(details, data.items()))
    print_local_runs(data, Console())


def status(run_id: str | None = typer.Argument(None), output: str = typer.Option('table')):
    """Show local review progress and host resources."""
    from cosmosforge.client.cli import _client, _print_json_or_error
    from cosmosforge.client.commands.status import print_status
    from cosmosforge.client.config import load_config
    from cosmosforge.client.panels import print_run_results
    if output not in ('table', 'json'):
        raise typer.BadParameter('Choose table or json')
    with _client(load_config()) as client:
        response = client.get(f'/runs/{run_id}' if run_id else '/status')
        if response.status_code != 200:
            _print_json_or_error(response)
        data = response.json()
        if run_id:
            progress = client.get('/status')
            if progress.status_code == 200:
                data['progress'] = next((r for r in progress.json()['active_runs']
                                         if r['run_id'] == run_id), None)
    from .runtime import resources
    data['resources'] = resources()
    if output == 'json':
        typer.echo(json.dumps(data, ensure_ascii=False))
        return
    console = Console()
    console.print('Service: local | Backend: docker')
    info = data['resources']
    console.print(f"Host CPU load (1m): {info['load_1m']:.2f} | Memory available: {info['memory_available_gib']:.1f} GiB | Data disk free: {info['disk_free_gib']:.1f} GiB")
    if run_id:
        print_run_results(run_id, data)
        if data.get('progress'):
            print_status({'user': 'local', 'backends': {}, 'active_runs': [data['progress']]}, console)
    else:
        data['backends'].pop('k8s', None)
        print_status(data, console)
