"""User-facing direct storage operations."""
import json
import subprocess
import tarfile
import tempfile
import uuid
import zipfile
from pathlib import Path

import typer

from . import config, transport
from cosmosforge.core.structure import check_structure

app = typer.Typer(no_args_is_help=True, help="Configure and inspect training storage over SSH.")


def invoke(request, stream=None, progress=None):
    try:
        return transport.call(request, stream, **({"progress": progress} if progress else {}))
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        raise typer.BadParameter(str(exc)) from None


def emit(value):
    typer.echo(json.dumps(value, indent=2))


@app.command()
def configure(bundle: Path):
    """Import your SSH access ZIP locally; no evaluation server is contacted."""
    try:
        cfg = config.configure(bundle)
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        raise typer.BadParameter(str(exc)) from None
    typer.echo(f"Configured train storage for {cfg['user']}@{cfg['host']}.")
    typer.echo('Checking SSH access; confirm an unknown host only after verifying its fingerprint.')
    try:
        emit(transport.call({'action': 'check'}, confirm_host=True))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        typer.echo('Configuration saved. Resolve the SSH error, then run cf train check.', err=True)
        raise typer.BadParameter(str(exc)) from None


@app.command()
def check():
    """Check SSH authentication, Python and the storage mount."""
    emit(invoke({'action': 'check'}))


@app.command()
def operation(operation_id: str):
    """Inspect a recorded remote operation after a disconnect."""
    emit(invoke({'action': 'operation', 'operation_id': operation_id}))


def upload(paths, folder, replace=False, dry_run=False):
    try:
        config.name(folder)
        if not paths:
            raise ValueError('No task directories found.')
        names = [config.name(p.name) for p in paths]
        if len(set(names)) != len(names):
            raise ValueError('Duplicate task directory names.')
        total = count = 0
        manifests = {}
        for path in paths:
            if path.is_symlink():
                raise ValueError('Symlink task directories are not supported.')
            errors = check_structure(path)
            if errors:
                raise ValueError(f'{path}: ' + '; '.join(errors))
            from .payload import inventory
            entries = inventory(path)
            manifests[path.name] = entries
            total += sum(row['bytes'] for row in entries)
            count += len(entries) + 1
        if total > 100 * 1024**3 or count > 100000:
            raise ValueError('Upload exceeds 100 GiB or 100,000 entries.')
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from None
    if dry_run:
        emit({'folder': folder, 'tasks': names, 'bytes': total, 'files': count,
              'replace': replace, 'dry_run': True})
        return
    operation_id = uuid.uuid4().hex
    typer.echo('OPERATION_ID=' + operation_id)
    # Transport archive is temporary and extracted only on the remote hot disk.
    from .progress import UploadProgress
    with UploadProgress() as progress, tempfile.TemporaryFile() as stream:
        progress.update("packing", 0, len(paths))
        with tarfile.open(fileobj=stream, mode='w') as archive:
            for index, path in enumerate(paths, 1):
                archive.add(path, arcname=path.name)
                progress.update("packing", index, len(paths), path.name)
        stream.seek(0)
        result = invoke({'action': 'upload', 'folder': folder, 'tasks': names,
                     'replace': replace, 'operation_id': operation_id, 'bytes': total,
                     'manifests': manifests, 'progress': True}, stream, progress.update)
    from .display import upload_result
    upload_result(result)


def remove(folder, task, train, yes, dry_run):
    if not train:
        raise typer.BadParameter('This command requires --train; use cf delete for evaluation storage.')
    request = {'action': 'preview', 'folder': folder, 'tasks': [task] if task else []}
    preview = invoke(request)
    emit({'targets': preview['targets']})
    if dry_run:
        return
    if not yes:
        typer.confirm('Permanently delete these stored task files?', abort=True)
    operation_id = uuid.uuid4().hex
    typer.echo('OPERATION_ID=' + operation_id)
    emit(invoke({**request, 'action': 'delete', 'revision': preview['revision'],
                 'operation_id': operation_id}))


def delete_folder(name: str = typer.Option(..., '--name'), train: bool = False,
                  yes: bool = typer.Option(False, '--yes', '-y'), dry_run: bool = False):
    """Delete your training folder directly over SSH."""
    remove(name, None, train, yes, dry_run)


def delete_task(name: str = typer.Option(..., '--name'),
                taskname: str = typer.Option(..., '--taskname'), train: bool = False,
                yes: bool = typer.Option(False, '--yes', '-y'), dry_run: bool = False):
    """Delete one task from your training folder directly over SSH."""
    remove(name, taskname, train, yes, dry_run)


def listing(folder=None, names_only=False, output='table', sort='uploaded', *, limit=None):
    result = invoke({'action': 'list', 'folder': folder, 'include_sizes': not names_only})
    from .display import listing as display_listing
    display_listing(result, folder, output, names_only, sort, limit=limit)
