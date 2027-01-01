"""User-owned concurrency policy, updated without restarting local tasks."""
import json
import os
import tempfile
from pathlib import Path

import httpx
import typer

from .settings import read


def configure(concurrency: int | None = typer.Option(None, '--concurrency', min=1)):
    """Show or change the maximum concurrently running tasks across local runs."""
    cfg = read()
    path = Path(cfg['root']) / 'state/scheduler.json'
    policy = json.loads(path.read_text())
    if concurrency is None:
        typer.echo(f"Local task concurrency: {policy['pools']['docker']['global']}")
        return
    # Old workers have a fixed thread pool. Do not report a larger effective
    # limit until the runtime can actually grow it.
    try:
        response = httpx.get(f"http://127.0.0.1:{cfg['port']}/local/identity",
                             headers={'X-Token': cfg['token']}, timeout=5, trust_env=False)
        if not response.is_success or response.json().get('root') != cfg['root']:
            raise typer.BadParameter('Local service identity could not be verified.')
        if not response.json().get('live_concurrency'):
            raise typer.BadParameter('The running service needs an upgrade. Run `cf local down` '
                '(drains active work), then `cf local up`, and retry this command. Queued work is preserved.')
    except httpx.ConnectError:
        pass  # A stopped service will read the new limit on startup.
    except httpx.RequestError as exc:
        raise typer.BadParameter('Cannot verify the local service; retry after it responds.') from exc
    policy['pools']['docker'] = {'global': concurrency, 'default_user': concurrency}
    for user, limits in policy['users'].items():
        if 'docker' in limits:
            limits['docker'] = min(limits['docker'], concurrency)
    policy['users'].setdefault('local', {})['docker'] = concurrency
    # Readers see a complete old or new policy, including during dispatch.
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, prefix='.scheduler-',
                                     delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(policy, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    typer.echo(f'Local task concurrency: {concurrency}. Applies to future dispatch; '
               'running tasks continue. A lower limit takes effect as they finish.')
