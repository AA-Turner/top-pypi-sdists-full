"""Durable control records and process-safe owner serialization."""
import fcntl
import json
import logging
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from fastapi import HTTPException
from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.queue.reads import queue

_local = threading.local()
_log = logging.getLogger(__name__)


def root():
    path = config.SERVER_ROOT / 'storage'
    path.mkdir(parents=True, exist_ok=True)
    return path


def fail(code, message, status=409):
    raise HTTPException(status, detail={'code': code, 'message': message})


def valid(value):
    try:
        return store.validate_name(value)
    except ValueError:
        fail('invalid_identifier', 'Invalid resource identifier', 422)


def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp-' + str(threading.get_ident()))
    with tmp.open('w') as f:
        json.dump(value, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def lock(owner, *, timeout=None, namespace="lock"):
    if owner not in {"_storage_capacity", "_storage_worker", "_storage_retention", "_storage_accounting"}:
        valid(owner)
    key = (str(config.SERVER_ROOT), namespace, owner)
    held = getattr(_local, 'held', set())
    if key in held:
        yield
        return
    with (root() / (namespace + "-" + owner)).open('a') as f:
        started = time.monotonic()
        deadline = None if timeout is None else started + timeout
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | (fcntl.LOCK_NB if deadline is not None else 0))
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    reason = "storage_lock" if owner.startswith("_storage_") else "owner_lock"
                    if timeout:
                        _log.warning("API busy reason=%s namespace=%s wait_ms=%d", reason, namespace,
                                     (time.monotonic() - started) * 1000)
                    raise HTTPException(503, detail="Storage is busy; request was not queued; retry shortly",
                                        headers={"Retry-After": "2", "X-Cosmosforge-Not-Queued": "true",
                                                 "X-Cosmosforge-Rejection": reason})
                time.sleep(0.02)
        _local.held = held | {key}
        try:
            yield
        finally:
            _local.held = held


def record(kind, ident):
    return root() / kind / (valid(ident) + '.json')


def owned(kind, ident, owner):
    value = read(record(kind, ident))
    if not value or value.get('owner') != owner:
        fail('not_found', 'Resource not found', 404)
    return value


def _owner_jobs(owner, columns, *, sqlite_columns=None, run_id=None):
    with queue() as (db, postgres, table, param, _):
        if not postgres and sqlite_columns:
            columns = sqlite_columns
        sql = f"SELECT {columns} FROM {table} WHERE owner={param}"
        args = (owner,)
        if run_id is not None:
            sql += f" AND run_id={param}"
            args += (run_id,)
        rows = [dict(row) for row in db.execute(sql, args)]
    if not postgres and sqlite_columns == '*':
        for row in rows:
            row['settings'] = json.loads(row['settings'])
    return rows


def jobs(owner, run_id):
    """Read one run's queue evidence, including synthetic rollout trial keys."""
    return _owner_jobs(owner, 'run_id,task_id,state,settings,report_path,attempt_id,finished_at',
                       sqlite_columns='*', run_id=run_id)


def run_jobs(owner, run_id=None):
    """Small projection for retention or one run's cleanup fence."""
    return _owner_jobs(owner, 'run_id,state,finished_at', run_id=run_id)


def active(owner, *, run_ids=(), task_ids=()):
    runs, tasks = list(run_ids), list(task_ids)
    if not runs and not tasks:
        return False
    # Check only for blockers; the deletion fence needs no job payloads.
    with queue() as (db, postgres, table, param, _):
        if postgres:
            match = "run_id=ANY(%s) OR COALESCE(settings->>'rollout_task_id',task_id)=ANY(%s)"
            args = (owner, runs, tasks)
        else:
            match = ("run_id IN (SELECT value FROM json_each(?)) OR "
                     "COALESCE(json_extract(settings,'$.rollout_task_id'),task_id) IN (SELECT value FROM json_each(?))")
            args = (owner, json.dumps(runs), json.dumps(tasks))
        return db.execute(
            f"SELECT 1 FROM {table} WHERE owner={param} AND state NOT IN ('done','error','cancelled') "
            f"AND ({match}) LIMIT 1", args).fetchone() is not None


def job_states(owner, run_ids):
    """Limit the reservation lookup to jobs with reservation records."""
    with queue() as (db, postgres, table, param, _):
        match = "run_id=ANY(%s)" if postgres else "run_id IN (SELECT value FROM json_each(?))"
        keys = list(run_ids)
        return db.execute(f"SELECT run_id,state,finished_at FROM {table} WHERE owner={param} AND {match}",
                          (owner, keys if postgres else json.dumps(keys))).fetchall()


def assert_idle(owner, **targets):
    if active(owner, **targets):
        fail('resource_in_use', 'Queued, running or retrying work still references this resource')


def operations(owner=None):
    for path in (root() / 'operations').glob('*.json'):
        op = read(path)
        if owner is None or op['owner'] == owner:
            yield op


def pending(owner):
    return (op for op in operations(owner) if op['state'] != 'completed')


def unlink_tree(root):
    """Unlink a tree without following symlinks and yield each removed file's stat."""
    for directory, dirs, files in os.walk(root, topdown=False, followlinks=False):
        parent = Path(directory)
        for name in files:
            path = parent / name
            info = path.lstat()
            path.unlink()
            yield info
        for name in dirs:
            path = parent / name
            if path.is_symlink():
                path.unlink()
            else:
                path.rmdir()
    root.rmdir()


def task_record(owner, task_id):
    task = config.task_dir(owner, task_id)
    record = {'task_id': task_id, 'upload': read(task / 'upload.json', {})}
    for name in ('task.toml', 'instruction.md'):
        path = task / 'task' / name
        if path.is_file() and not path.is_symlink():
            record[name] = path.read_text()
    return record


def pending_targets(owner):
    """Snapshot deletion fences once for a read-only batch."""
    return [entry for op in pending(owner) for entry in op['targets']]


def assert_available(owner, *, folder=None, task_ids=(), target=None, pending_snapshot=None):
    others = pending_targets(owner) if pending_snapshot is None else pending_snapshot
    if target is not None:
        kind, ident = target['kind'], target['id']
        if any(entry['kind'] == kind and entry['id'] == ident for entry in others):
            fail('resource_deleting', 'Resource already has a deletion operation')
        folder = ident if kind == 'folder' else None
        task_ids = target['task_ids'] if kind != 'run' else ()
    tasks = set(task_ids)
    if any((folder and entry['kind'] == 'folder' and entry['id'] == folder)
           or tasks.intersection(entry.get('task_ids', [])) for entry in others):
        fail('resource_deleting', 'This resource has a pending deletion')
