"""Lifecycle of a user-owned Compose service; data survives shutdown."""
import json
import os
import platform
import secrets
import shutil
import subprocess
from pathlib import Path
from typing import Annotated

import httpx
import typer

from . import settings


def command(args, *, capture=False):
    try:
        result = subprocess.run(args, check=True, text=True, capture_output=capture)
        return result.stdout if capture else None
    except (OSError, subprocess.CalledProcessError) as exc:
        raise typer.BadParameter(f'Command failed: {" ".join(args[:3])}. {exc}') from exc


def docker_socket():
    if platform.system() != 'Linux' or platform.machine() not in ('x86_64', 'AMD64'):
        raise typer.BadParameter('Local review currently supports Linux x86_64 only.')
    host = os.environ.get('DOCKER_HOST')
    if not host:
        context = json.loads(command(['docker', 'context', 'inspect'], capture=True))[0]
        host = context['Endpoints']['docker']['Host']
    if not host.startswith('unix://'):
        raise typer.BadParameter('Local review requires a local Docker Unix socket.')
    path = host.removeprefix('unix://')
    info = json.loads(command(['docker', 'info', '--format', '{{json .}}'], capture=True))
    if (info.get('OSType') != 'linux' or 'rootless' in str(info.get('SecurityOptions'))
            or 'docker desktop' in info.get('OperatingSystem', '').lower()):
        raise typer.BadParameter('A rootful Linux Docker Engine is required.')
    command(['docker', 'compose', 'version'], capture=True)
    return path


def compose(cfg, *args):
    return command(['docker', '--host', 'unix://' + cfg['socket'], 'compose',
                    '-p', cfg['project'], '-f', str(Path(cfg['root']) / 'compose.yaml'), *args])


def init(data_dir: Path = typer.Option(Path.home() / '.cosmosforge/local', '--data-dir'),
         port: int = typer.Option(18089, min=1024, max=65535),
         corpus: Path | None = typer.Option(None, help='Existing instruction corpus directory.'),
         concurrency: int = typer.Option(1, '--concurrency', min=1, help='Maximum concurrent local tasks.')):
    """Configure local storage and a Docker service; never touch cloud configuration."""
    if settings.config_path().exists():
        raise typer.BadParameter('Already initialized. Existing local configuration is preserved.')
    sock = docker_socket()
    root = data_dir.expanduser().resolve()
    if root.exists() and any(root.iterdir()):
        raise typer.BadParameter('Choose an empty data directory.')
    if corpus and not list(corpus.rglob('instruction.md')):
        raise typer.BadParameter('Corpus contains no instruction.md files.')
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    root.chmod(0o700)
    for directory in ('state/users/local', 'home', 'tmp', 'assets', 'corpus'):
        (root / directory).mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    cfg = {'root': str(root), 'port': port, 'token': token, 'socket': sock,
           'project': 'cf-local-' + secrets.token_hex(4), 'db_password': secrets.token_hex(24)}
    (root / 'state/users/local/token').write_text(token)
    (root / 'state/users/local/token').chmod(0o600)
    settings.private_json(root / 'credentials.json', {})
    settings.private_json(root / 'state/scheduler.json', {'priority_users': [], 'users': {},
        'pools': {'docker': {'global': concurrency, 'default_user': concurrency},
                  'k8s': {'global': 1, 'default_user': 1}}})
    if corpus:
        for path in corpus.rglob('instruction.md'):
            destination = root / 'corpus' / path.relative_to(corpus)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)
    settings.private_json(settings.config_path(), cfg)
    from .compose import render
    render(cfg)
    typer.echo(f'Local service configured: {root}\nRun `cf local up`.')
    if not corpus:
        typer.echo(f'For ngrams, place the pinned instruction corpus under {root / "corpus"}.')


def doctor():
    """Check Docker access and report local storage capacity."""
    sock = docker_socket()
    typer.echo(f'Docker socket: {sock}')
    cfg = settings.read()
    if cfg['socket'] != sock:
        raise typer.BadParameter('Docker context differs from the configured local daemon.')
    usage = shutil.disk_usage(cfg['root'])
    typer.echo(f"Data: {cfg['root']} | Free: {usage.free / 2**30:.1f} GiB")
    typer.echo('Ngrams corpus: ' + ('available' if list((Path(cfg['root']) / 'corpus').rglob('instruction.md')) else 'missing'))


def up(bootstrap_mirrors: Annotated[bool, typer.Option(
        '--bootstrap-mirrors', help='Use Docker and npm mirrors, with APT and PyPI mirrors as fallbacks.')] = False):
    """Build the bundled runtime and start the local API, worker and database."""
    doctor()
    cfg = settings.read()
    from .compose import render
    # Never recreate live workers as a side effect of running up again.
    try:
        response = httpx.get(f"http://127.0.0.1:{cfg['port']}/local/identity",
                            headers={'X-Token': cfg['token']}, timeout=2, trust_env=False)
        if response.is_success and response.json().get('root') == cfg['root']:
            from cosmosforge import __version__

            if response.json().get('version') != __version__:
                raise typer.BadParameter('An older service is running. Drain it with `cf local down` first.')
            try:
                compose(cfg, 'start', '--wait', '--wait-timeout', '120', 'worker')
            except typer.BadParameter as exc:
                raise typer.BadParameter('Local API is running but its worker is unavailable. '
                                         'Check `cf local logs` before restarting.') from exc
            typer.echo('Local service is running.')
            return
        raise typer.BadParameter('Configured port belongs to another service; refusing to replace it.')
    except httpx.RequestError:
        pass
    running = command(['docker', '--host', 'unix://' + cfg['socket'], 'compose',
                       '-p', cfg['project'], '-f', str(Path(cfg['root']) / 'compose.yaml'),
                       'ps', '--status', 'running', '-q', 'worker'], capture=True).strip()
    if running:
        raise typer.BadParameter('A worker is still running. Drain it with `cf local down` before upgrading.')
    render(cfg, bootstrap_mirrors=bootstrap_mirrors)
    from cosmosforge import __version__
    image = subprocess.run(['docker', '--host', 'unix://' + cfg['socket'], 'image',
                            'inspect', f'cosmosforge-local:{__version__}'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    try:
        if image.returncode:
            compose(cfg, 'build', 'worker')
        compose(cfg, 'up', '-d', '--no-build', '--wait', '--wait-timeout', '120')
    except typer.BadParameter as exc:
        retry = 'without --bootstrap-mirrors' if bootstrap_mirrors else 'with --bootstrap-mirrors'
        raise typer.BadParameter(f'{exc} Inspect Docker output or run `cf local logs`. '
                                 f'For download errors, retry {retry}.') from exc
    typer.echo('Local service started. Use `cf local review PATH`.')


def down(force: bool = typer.Option(False, "--force", help="Interrupt active tasks and remove their containers.")):
    """Drain running work, stop services, and preserve all data and queued work."""
    cfg = settings.read()
    if force:
        from .lifecycle.force import stop
        stop(cfg)
        return
    compose(cfg, 'stop', 'api')
    compose(cfg, 'stop', 'worker')
    compose(cfg, 'down')
    typer.echo('Local service stopped. Data and queued work are retained.')


def logs():
    """Show recent service logs."""
    compose(settings.read(), 'logs', '--tail', '100')


def credentials(provider: str = typer.Argument(..., help='deepseek')):
    """Save a local provider key using a hidden prompt."""
    if provider != 'deepseek':
        raise typer.BadParameter('Local review currently supports deepseek.')
    cfg = settings.read()
    key = typer.prompt('DeepSeek API key', hide_input=True).strip()
    if not key:
        raise typer.BadParameter('API key must not be empty.')
    settings.private_json(Path(cfg['root']) / 'credentials.json', {'DEEPSEEK_API_KEY': key})
    typer.echo('Credential saved locally. Restart a running service after it drains to load the new key.')


def resources():
    cfg = settings.read()
    available = 0
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):
            available = int(line.split()[1]) * 1024
    return {'load_1m': os.getloadavg()[0], 'cpu_count': os.cpu_count(),
            'memory_available_gib': available / 2**30,
            'data_path': cfg['root'], 'disk_free_gib': shutil.disk_usage(cfg['root']).free / 2**30}
