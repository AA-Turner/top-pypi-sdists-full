"""Local snapshots admitted through the existing Harbor queue."""
import json
import shutil
import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, Header, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from cosmosforge import config
from cosmosforge.core.checks import parse_checks
from cosmosforge.server import store
from cosmosforge.server.upload import write_upload

router = APIRouter()


def submit(archive, metadata, checks, mirrors, token, concurrency=None):
    from cosmosforge.server.api import _mutation, _submit
    from cosmosforge.server.execution.model_channels import require_credentials
    from cosmosforge.server.storage import usage

    try:
        meta = json.loads(metadata)
        if set(meta) != {'source_path', 'resolved_source_path', 'target_type', 'source_tasks'}:
            raise ValueError('Invalid source metadata')
        if any(not isinstance(meta[k], str) or not Path(meta[k]).is_absolute()
               for k in ('source_path', 'resolved_source_path')):
            raise ValueError('Source paths must be absolute')
        selected = parse_checks([checks])
        mapping = meta['source_tasks']
        if not isinstance(mapping, dict) or not mapping or meta['target_type'] not in ('task', 'folder'):
            raise ValueError('Invalid task mapping')
        for key, value in mapping.items():
            store.validate_name(key)
            if not isinstance(value, str) or (value != '.' and (Path(value).name != value or value == '..')):
                raise ValueError('Invalid relative task path')
        if meta['target_type'] == 'task' and list(mapping.values()) != ['.']:
            raise ValueError('Single task must have one source path')
        if {'rubrics', 'tbs-analyze', 'trace-audit'}.intersection(selected):
            from cosmosforge.core.providers.deepseek import admission_model
            require_credentials(admission_model('deepseek-flash', 'review'))
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(422, str(exc)) from exc
    folder = 'local-' + uuid.uuid4().hex
    with _mutation(token, local=True) as user:
        destination = config.folder_dir(user, folder)
        store.create_folder(user, folder)
        try:
            staging = destination / 'staging'
            staging.mkdir()
            payload = store.unpack_upload(archive, staging)
            # unpack_upload removes one enclosing directory for single-task archives.
            roots = {next(iter(mapping)): payload} if len(mapping) == 1 else {
                name: payload / name for name in mapping}
            for name, root in roots.items():
                if not (root / 'task.toml').is_file():
                    raise HTTPException(422, f'Missing task.toml for {name}')
                if any(p.is_symlink() for p in root.rglob('*')):
                    raise HTTPException(422, 'Snapshot links are not supported')
                base = config.task_dir(user, f'{folder}/{name}')
                base.mkdir(parents=True)
                root.rename(base / 'task')
                store.record_upload(base, user, f'{folder}/{name}', mapping[name])
            shutil.rmtree(staging)
            allocated_bytes, logical_bytes = usage.allocated([destination])
            usage.charge_upload(user, allocated_bytes, logical_bytes)
            target = f'{folder}/{next(iter(mapping))}' if meta['target_type'] == 'task' else folder
            meta['source_tasks'] = {f'{folder}/{key}': value for key, value in mapping.items()}
            return _submit(user, target, 'eval', False, True,
                           {'checks': selected, 'mirrors': mirrors,
                            'model': 'deepseek-flash', 'harness': 'codex',
                            **({'concurrency': concurrency} if concurrency is not None else {})}, metadata=meta)
        except BaseException:
            # Once queue admission is ambiguous, retain the snapshot for recovery.
            if not any(m.get('task_id', '').startswith(folder) for _, m in store.owner_runs(user)):
                shutil.rmtree(destination, ignore_errors=True)
                usage.invalidate(user)
            raise


@router.post('/local/review')
async def review(file: UploadFile = File(...), metadata: str = Form(...),
                 checks: str = Form('oracle-nop'), mirrors: bool = Form(True),
                 concurrency: int | None = Form(None, ge=1), x_token: str = Header(default='')):
    from cosmosforge.server.api import _auth
    _auth(x_token)
    incoming = config.SERVER_ROOT / 'incoming'
    incoming.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=incoming) as temporary:
        archive = Path(temporary) / 'tasks.tar.gz'
        await write_upload(file, archive)
        return await run_in_threadpool(submit, archive, metadata, checks, mirrors, x_token, concurrency)


@router.get('/local/identity')
def identity(x_token: str = Header(default='')):
    import os

    from cosmosforge import __version__
    from cosmosforge.server.api import _auth
    _auth(x_token)
    return {'root': os.environ.get('CF_LOCAL_ROOT'), 'version': __version__, 'live_concurrency': True}
