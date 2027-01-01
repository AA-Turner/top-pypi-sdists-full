"""Preview, fence, and resume owner-authorized deletion operations."""
import time
import uuid
from pathlib import Path

from fastapi import HTTPException
from cosmosforge import config
from cosmosforge.server import store
from . import state, usage, core


def _revision(path, record):
    return [path.stat().st_ino, (path / record).stat().st_mtime_ns]


def resource(owner, kind, ident, cascade=False):
    state.valid(owner)
    if kind == 'run':
        state.valid(ident)
        from cosmosforge.server.views.run_views import owned_run_meta
        meta = owned_run_meta(owner, ident)
        path = config.run_dir(ident)
        tasks = meta.get('task_ids') or [meta.get('task_id')]
        paths = [path / p for p in ('harbor', 'worker')]
        revision = _revision(path, 'meta.json')
    elif kind == 'folder':
        state.valid(ident)
        if ident == 'default':
            state.fail('reserved_folder', 'Delete individual tasks in the default folder')
        path = config.folder_dir(owner, ident)
        if not path.is_dir(): state.fail('not_found', 'Folder not found', 404)
        tasks = store.folder_tasks(owner, ident)
        if tasks and not cascade: state.fail('folder_not_empty', 'Use cascade to delete a non-empty folder')
        paths = [path]
        revision = [path.stat().st_ino, [[task_id, *_revision(config.task_dir(owner, task_id), 'upload.json')]
                                        for task_id in tasks]]
    elif kind == 'task':
        parts = ident.split('/')
        if not 1 <= len(parts) <= 2: state.fail('invalid_identifier', 'Invalid task identifier', 422)
        for part in parts: state.valid(part)
        path = config.task_dir(owner, ident)
        if not path.is_dir(): state.fail('not_found', 'Task not found', 404)
        tasks = [ident]; paths = [path]
        revision = _revision(path, 'upload.json')
    else:
        state.fail('invalid_kind', 'Choose run, task or folder', 422)
    allowed = config.RUNS_DIR if kind == 'run' else config.USERS_DIR / owner
    if not path.resolve().is_relative_to(allowed.resolve()) or any(p.is_symlink() for p in [path, *path.parents] if p != allowed.parent):
        state.fail('unsafe_path', 'Symlink resource roots cannot be deleted')
    return {'kind': kind, 'id': ident, 'cascade': cascade, 'task_ids': tasks,
            'paths': [str(p) for p in paths], 'revision': revision}


def job_filter(target):
    return {'run_ids': [target['id']]} if target['kind'] == 'run' else {'task_ids': target['task_ids']}


def idle(owner, target):
    state.assert_idle(owner, **job_filter(target))


def estimate(targets):
    inodes = {}
    for target in targets:
        for root in target['paths']:
            for p in usage.files(Path(root)):
                try:
                    s = p.stat()
                except FileNotFoundError:
                    continue
                key = (s.st_dev, s.st_ino)
                record = inodes.setdefault(key, [s.st_nlink, s.st_blocks * 512, set()])
                record[2].add(str(p))
    return sum(size for links, size, paths in inodes.values() if len(paths) >= links)


def plan(owner, kind, ids, cascade=False):
    if not ids or len(ids) > 100: state.fail('invalid_targets', 'Specify 1 to 100 targets', 422)
    with state.lock(owner):
        targets = [resource(owner, kind, i, cascade) for i in dict.fromkeys(ids)]
        blockers = []
        for t in targets:
            try: idle(owner, t)
            except HTTPException as exc:
                blockers.append({'id': t['id'], **exc.detail})
        ident = uuid.uuid4().hex
        result = {'plan_id': ident, 'owner': owner, 'targets': targets, 'expires_at': time.time()+600,
                  'eligible': not blockers, 'blockers': blockers,
                  'retained_core_bytes': None,
                  'preserved': ['metadata', 'rubric_reports', 'trial_rewards', 'aggregate_metrics'],
                  'removed': ['trace', 'logs', 'build_artifacts'] if kind == 'run' else ['task_payload'],
                  'mode': 'retain_core'}
    result['estimated_reclaimable_bytes'] = estimate(targets)
    state.write(state.record('plans', ident), result)
    return public(result)


def public(value):
    return {k: v for k, v in value.items() if k not in {'owner', 'targets', 'key'}}


def execute(owner, plan_id, key=None, expected=None):
    if key and len(key) > 128: state.fail('invalid_key', 'Idempotency key is too long', 422)
    with state.lock(owner):
        p = state.owned('plans', plan_id, owner)
        if expected and [(t['kind'], t['id']) for t in p['targets']] != [expected]:
            state.fail('plan_mismatch', 'Plan does not match the requested resource')
        prior = None
        if key:
            for op in state.operations(owner):
                if op.get('key') == key:
                    if op['plan_id'] != plan_id:
                        state.fail('idempotency_conflict', 'Key already used for another request')
                    if prior is None:
                        prior = op
        if p.get('operation_id'):
            return public(state.owned('operations', p['operation_id'], owner))
        if prior:
            return public(prior)
        if time.time() > p['expires_at']: state.fail('plan_expired', 'Create a fresh deletion preview')
        for t in p['targets']:
            current = resource(owner, t['kind'], t['id'], t['cascade'])
            if current['revision'] != t['revision']:
                state.fail('resource_changed', 'Resource changed after the preview')
            idle(owner, t)
            state.assert_available(owner, target=t)
        ident = uuid.uuid4().hex
        op = {'operation_id': ident, 'plan_id': plan_id, 'owner': owner, 'key': key,
              'state': 'pending', 'created_at': time.time(), 'targets': p['targets'],
              'reclaimed_bytes': 0, 'deleted_files': 0, 'completed_targets': []}
        state.write(state.record('operations', ident), op)
        p['operation_id'] = ident; state.write(state.record('plans', plan_id), p)
        return public(op)


def process(ident):
    op = state.read(state.record('operations', ident))
    if not op or op['state'] == 'completed': return
    owner = op['owner']
    with state.lock(owner, namespace='accounting'), state.lock(owner, namespace='deletion'):
        # The durable pending operation fences these targets while slow file
        # preservation and deletion proceed without the account mutation lock.
        with state.lock(owner):
            op = state.read(state.record('operations', ident))
            if op['state'] == 'completed':
                return
            op['state'] = 'preserving'
            state.write(state.record('operations', ident), op)
        try:
            for t in op['targets']:
                marker = t['kind'] + ':' + t['id']
                if marker in op['completed_targets']: continue
                idle(owner, t)
                if t['kind'] == 'run':
                    core.preserve(owner, t['id'])
                else:
                    task_ids = set(t['task_ids'])
                    for r, meta in store.owner_runs(owner):
                        if task_ids.intersection(meta.get('task_ids') or [meta.get('task_id')]):
                            core.preserve(owner, r)
                    # Keep upload/config metadata even for never-evaluated tasks.
                    tombstone = {'target': t, 'deleted_at': time.time(),
                                 'tasks': [state.task_record(owner, task_id) for task_id in t['task_ids']]}
                    tombstone_path = state.root()/'tombstones'/ident/(str(len(op['completed_targets']))+'.json')
                    if not tombstone_path.exists():
                        state.write(tombstone_path, tombstone)
                op['state']='deleting'; state.write(state.record('operations',ident),op)
                for raw in t['paths']:
                    path = Path(raw)
                    # Unlink individually so shared inodes are credited only on their last link.
                    if path.is_symlink(): state.fail('unsafe_path', 'Resource became a symlink')
                    if not path.exists(): continue
                    for info in state.unlink_tree(path):
                        op['deleted_files'] += 1
                        if info.st_nlink == 1:
                            op['reclaimed_bytes'] += info.st_blocks * 512
                if t['kind']=='run':
                    store.update_run_meta(t['id'], storage_state='archived', archived_at=time.time(), deletion_operation_id=ident)
                op['completed_targets'].append(marker)
                state.write(state.record('operations',ident),op)
            op['state']='completed'; op['finished_at']=time.time(); op.pop('error',None)
        except Exception as e:
            op['state']='failed'; op['error']=getattr(e,'detail',None) or str(e)
        finally:
            with state.lock(owner):
                usage.invalidate(owner)
                state.write(state.record('operations', ident), op)
