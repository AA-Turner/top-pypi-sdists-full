"""Immutable, path-aware task snapshots for local submissions."""
import json
import os
import stat
import tarfile
import tempfile
from pathlib import Path

import typer

from .settings import source_path


def discover(path):
    root = Path(source_path(path))
    if not root.is_dir():
        raise ValueError(f'Not a directory: {root}')
    if (root / 'task.toml').is_file():
        return root, [root]
    tasks = sorted(p for p in root.iterdir() if p.is_dir() and (p / 'task.toml').is_file())
    if any(task.is_symlink() for task in tasks):
        raise ValueError("Folder task entries must be directories, without symlinks.")
    if not tasks:
        raise ValueError('Expected a Harbor task or a folder containing Harbor tasks directly.')
    return root, tasks


def inventory(root):
    entries = {}
    def inaccessible(error):
        raise error

    for directory, dirs, files in os.walk(root, followlinks=False, onerror=inaccessible):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            info = path.lstat()
            if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
                raise ValueError(f'Snapshot supports regular files/directories only: {path}')
            entries[path.relative_to(root).as_posix()] = (
                info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_mode)
    return entries


def pack(path, archive):
    root, tasks = discover(path)
    metadata = {'source_path': str(root), 'resolved_source_path': str(root.resolve()),
                'target_type': 'task' if tasks == [root] else 'folder', 'source_tasks': {}}
    before = {task: inventory(task) for task in tasks}
    with tarfile.open(archive, 'w:gz') as tar:
        for index, task in enumerate(tasks):
            name = f'task-{index:06d}'
            metadata['source_tasks'][name] = '.' if task == root else task.name
            tar.add(task.resolve(), arcname=name, recursive=False)
            for relative in before[task]:
                tar.add(task / relative, arcname=f'{name}/{relative}', recursive=False)
    if any(inventory(task) != before[task] for task in tasks) or discover(root)[1] != tasks:
        raise ValueError('Source changed while snapshotting; retry the submission.')
    return metadata


def review(path: Path = typer.Argument(..., help='Harbor task or folder on this machine.'),
           check: list[str] = typer.Option(None, '--check'),
           detach: bool = typer.Option(False, '--detach'),
           mirrors: bool = typer.Option(True, '--mirrors/--no-mirrors'),
           concurrency: int | None = typer.Option(None, '--concurrency', min=1)):
    """Review a local Harbor task or folder using Docker."""
    from cosmosforge.client.cli import _client, _wait_for_run
    from cosmosforge.client.config import load_config
    from cosmosforge.core.checks import parse_checks

    try:
        selected = parse_checks(check)
        with tempfile.TemporaryDirectory(prefix='cf-local-submit-') as temporary:
            archive = Path(temporary) / 'tasks.tar.gz'
            metadata = pack(path, archive)
            typer.echo(f"Service: local | Backend: docker\nPath: {metadata['source_path']}")
            with _client(load_config()) as client, archive.open('rb') as stream:
                response = client.post('/local/review',
                    files={'file': ('tasks.tar.gz', stream, 'application/gzip')},
                    data={'metadata': json.dumps(metadata), 'checks': ','.join(selected),
                          'mirrors': str(mirrors).lower(),
                          **({'concurrency': concurrency} if concurrency is not None else {})})
                if response.status_code != 202:
                    typer.echo(f'Review submission failed: {response.text}', err=True)
                    raise typer.Exit(2)
                run_id = response.json()['run_id']
                typer.echo(f'RUN_ID={run_id}')
                if not detach:
                    _wait_for_run(client, run_id)
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc


def tbs_analyze(path: Path = typer.Argument(..., help="Local Harbor task or folder."),
                detach: bool = typer.Option(False, "--detach"),
                mirrors: bool = typer.Option(True, "--mirrors/--no-mirrors"),
                concurrency: int | None = typer.Option(None, "--concurrency", min=1)):
    """Analyze a fresh local snapshot using Docker."""
    review(path, ["tbs-analyze"], detach, mirrors, concurrency)
