"""Standalone standard-library helper sent over authenticated SSH; no installation."""
import fcntl
import json
import os
import pwd
import re
import shutil
import stat
import sys
import tarfile
import tempfile
import time
from pathlib import Path

STORAGE = Path('/mnt/oss-datasets')
HOME = Path.home()
MAX_BYTES = 100 * 1024**3
MAX_FILES = 100000


def valid(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', value):
        raise ValueError('Invalid storage name.')
    return value


def safe(path):
    """Never traverse a symlink, including an ancestor of an allowed directory."""
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise ValueError('Symlinks are not supported in storage paths.')
    return path


def inventory(root):
    safe(root)
    result = []
    if not root.is_dir():
        raise ValueError('Task directory does not exist.')
    for parent, dirs, files in os.walk(root, followlinks=False):
        for filename in sorted(dirs + files):
            path = Path(parent) / filename
            mode = path.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise ValueError('Only regular files and directories are supported.')
            result.append({'path': path.relative_to(root).as_posix(),
                           'directory': stat.S_ISDIR(mode),
                           'bytes': path.stat().st_size if stat.S_ISREG(mode) else 0,
                           'executable': bool(mode & 0o111) if stat.S_ISREG(mode) else False})
    return sorted(result, key=lambda row: row['path'])


def directory_bytes(root):
    """Sum logical file bytes without following links or hiding scan errors."""
    safe(root)
    total = 0
    def fail(error):
        raise error
    for parent, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        for label in dirs + files:
            info = (Path(parent) / label).lstat()
            if stat.S_ISREG(info.st_mode):
                total += info.st_size
            elif not stat.S_ISDIR(info.st_mode):
                raise ValueError('Only regular files and directories are supported.')
    return total


def verify_stored(root, expected):
    """OSS mounts may synthesize modes; validate paths, kinds and lengths separately."""
    actual = {row['path']: row for row in inventory(root)}
    wanted = {row['path']: row for row in expected}
    missing, extra = sorted(wanted.keys() - actual.keys()), sorted(actual.keys() - wanted.keys())
    if missing or extra:
        raise ValueError(f'Stored task path mismatch: missing={missing[:5]}, unexpected={extra[:5]}')
    modes = []
    for path, row in wanted.items():
        observed = actual[path]
        for field in ('directory', 'bytes'):
            if row[field] != observed[field]:
                raise ValueError(f'Stored task mismatch at {path}: {field} expected {row[field]}, got {observed[field]}')
        if row['executable'] != observed['executable']:
            modes.append(path)
    return modes


def write_record(path, data):
    safe(path)
    temporary = safe(path.with_suffix('.tmp'))
    with open(temporary, 'w') as handle:
        json.dump(data, handle)
        handle.flush(); os.fsync(handle.fileno())
    os.replace(temporary, path)


def unpack(stream, destination, tasks, manifests):
    total = count = 0
    expected_bytes = sum(row['bytes'] for rows in manifests.values() for row in rows)
    seen = set()
    with tarfile.open(fileobj=stream, mode='r|') as archive:
        for member in archive:
            count += 1
            parts = member.name.split('/')
            if (count > MAX_FILES or not parts or parts[0] not in tasks
                    or any(p in {'', '.', '..'} for p in parts)
                    or '\\' in member.name or member.name in seen
                    or not (member.isdir() or member.isfile())):
                raise ValueError('Unsafe or oversized upload archive.')
            seen.add(member.name)
            total += member.size
            if total > MAX_BYTES:
                raise ValueError('Upload exceeds 100 GiB expanded limit.')
            if total > expected_bytes:
                raise ValueError('Incomplete upload: content exceeds the declared inventory.')
            target = safe(destination.joinpath(*parts))
            target.parent.mkdir(parents=True, exist_ok=True)
            if member.isdir():
                target.mkdir(exist_ok=True)
            else:
                with archive.extractfile(member) as source, target.open('xb') as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
                target.chmod(0o755 if member.mode & 0o111 else 0o644)
    if set(manifests) != set(tasks):
        raise ValueError('Upload manifest does not match selected tasks.')
    for task in tasks:
        root = destination / task
        if not (root / 'task.toml').is_file():
            raise ValueError('Upload is missing task.toml.')
        if inventory(root) != manifests[task]:
            raise ValueError('Incomplete upload: task inventory does not match the source.')
    return total


def copy_files(source, destination, expected, copied, total_files, task, progress):
    for entry in expected:
        dest = destination / entry['path']
        if entry['directory']:
            dest.mkdir(parents=True, exist_ok=True)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / entry['path'], dest)
            dest.chmod((source / entry['path']).stat().st_mode & 0o777)
            copied += 1
            progress('copy', copied, total_files, f"{task}/{entry['path']}")
    return verify_stored(destination, expected), copied


def run(request, stream):
    action = request['action']
    def progress(phase, completed=0, total=None, detail=''):
        if request.get('progress'):
            print('CF_PROGRESS ' + json.dumps(dict(phase=phase, completed=completed,
                                                  total=total, detail=detail)), file=sys.stderr, flush=True)
    owner = valid(pwd.getpwuid(os.getuid()).pw_name)
    collected = request.get('collect') is True
    if collected and (action != 'upload' or owner != request.get('owner') or request.get('replace')):
        raise ValueError('Collected uploads require the matching SSH owner and cannot replace tasks.')
    if not STORAGE.is_mount():
        raise ValueError('Storage mount is unavailable; refusing to write to the system disk.')
    root = safe(STORAGE / owner)
    control = safe(HOME / '.cosmosforge-train')
    control.mkdir(mode=0o700, parents=True, exist_ok=True)
    control.chmod(0o700)
    folders_state = safe(control / 'folders')
    folders_state.mkdir(mode=0o700, exist_ok=True)
    operations = safe(control / 'operations')
    operations.mkdir(mode=0o700, exist_ok=True)
    if action == 'operation':
        path = safe(operations / (valid(request['operation_id']) + '.json'))
        result = json.loads(path.read_text())
        # A running record without a live lock owner means the worker was interrupted.
        if result.get('state') == 'running':
            with safe(control / 'lock').open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    result['state'] = 'interrupted'
                except BlockingIOError:
                    pass
        return result
    # OS-owned lock survives client failures and is released only when the worker exits.
    lock_path = safe(control / 'lock')
    with lock_path.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Another train operation is active; retry after it finishes.') from None
        if action == 'check':
            return {'user': owner, 'root': str(root), 'staging': str(control),
                    'free_staging_bytes': shutil.disk_usage(control).free}
        folder = valid(request['folder']) if request.get('folder') else None
        target = safe(root / folder) if folder else root
        if action == 'list':
            rows = []
            if target.exists():
                for entry in sorted(target.iterdir()):
                    safe(entry)
                    if entry.is_dir():
                        row = {'name': entry.name, 'path': str(entry)}
                        if request.get('include_sizes', True):
                            row['size_bytes'] = directory_bytes(entry)
                        rows.append(row)
            def status(label):
                record = safe(folders_state / (label + '.json'))
                value = json.loads(record.read_text()) if record.exists() else {'state': 'unmanaged'}
                if value.get('state') == 'running':
                    value['state'] = 'interrupted'
                return value
            if not folder:
                for row in rows:
                    row['operation'] = status(row['name'])
            return {'path': str(target), 'items': rows,
                    'operation': status(folder) if folder else None}
        if action not in {'upload', 'delete', 'preview'} or not folder:
            raise ValueError('Invalid train operation.')
        tasks = [valid(x) for x in request.get('tasks', [])]
        if collected and len(tasks) != 1:
            raise ValueError('Collect must publish exactly one task.')
        if len(tasks) != len(set(tasks)):
            raise ValueError('Duplicate task names.')
        if action in {'delete', 'preview'}:
            selection = [safe(target / task) for task in tasks] if tasks else [target]
            rows = [{'path': str(item), 'files': inventory(item)} for item in selection]
            # Compare exact names, sizes and mtimes at confirmation time under the same lock.
            revision = [(str(p), p.lstat().st_mtime_ns, p.lstat().st_size)
                        for item in selection for p in [item, *sorted(item.rglob('*'))]]
            if action == 'preview':
                return {'targets': rows, 'revision': revision}
            if json.loads(json.dumps(revision)) != request.get('revision'):
                raise ValueError('Deletion target changed; preview again.')
        else:
            if not tasks:
                raise ValueError('No tasks selected.')
            for task in tasks:
                path = safe(target / task)
                if path.exists() and not request.get('replace'):
                    manifest = safe(path / 'collect-manifest.json')
                    if collected and request.get('receipt') and manifest.is_file():
                        if json.loads(manifest.read_text()) == request['receipt']:
                            verify_stored(path, request['manifests'][task])
                            operation = valid(request['operation_id'])
                            result = {'operation_id': operation, 'state': 'completed', 'path': str(target),
                                      'completed_tasks': [task], 'folder': folder, 'reused': True}
                            write_record(safe(operations / (operation + '.json')), result)
                            return result
                    suffix = 'choose a different destination.' if collected else 'use --replace explicitly.'
                    raise ValueError(f'Task already exists: {task}; {suffix}')
                if path.exists():
                    inventory(path)
        operation = valid(request['operation_id'])
        record_path = safe(operations / (operation + '.json'))
        if record_path.exists():
            raise ValueError('Operation ID already used; inspect its status.')
        record = {'operation_id': operation, 'action': action, 'folder': folder,
                  'tasks': tasks, 'state': 'running', 'started_at': time.time(),
                  'path': str(target), 'completed_tasks': []}
        write_record(record_path, record)
        folder_state = safe(folders_state / (folder + '.json'))
        previous = json.loads(folder_state.read_text()) if folder_state.exists() else {}
        if previous.get('state') in {'running', 'failed'}:
            pending = set(previous.get('incomplete_tasks', previous.get('tasks', [])))
        else:
            pending = set()
        if action == 'upload':
            pending.update(tasks)
        record['incomplete_tasks'] = sorted(pending)
        write_record(folder_state, record)
        try:
            if action == 'delete':
                for item in selection:
                    shutil.rmtree(item)
                    if item.exists():
                        raise ValueError('Deletion could not be verified.')
            else:
                with tempfile.TemporaryDirectory(prefix='upload-', dir=control) as tmp:
                    staged = Path(tmp)
                    needed = int(request.get('bytes', 0))
                    if needed < 0 or needed > MAX_BYTES or shutil.disk_usage(control).free < needed + 1024**3:
                        raise ValueError('Insufficient staging space or upload exceeds limit.')
                    progress('staging', detail='Receiving and checking file inventory')
                    record['bytes'] = unpack(stream, staged, tasks, request.get('manifests', {}))
                    progress('staging', 1, 1)
                    copied = 0
                    total_files = sum(not row['directory'] for rows in request['manifests'].values() for row in rows)
                    progress('copy', 0, total_files)
                    target.mkdir(parents=True, exist_ok=True)
                    for task in tasks:
                        source, destination = staged / task, safe(target / task)
                        expected = inventory(source)
                        if destination.exists():
                            if collected:
                                raise ValueError(f'Task already exists: {task}')
                            shutil.rmtree(destination)
                        published_path = destination
                        if collected:
                            destination = safe(target / ('.collect-' + operation))
                        destination.mkdir()
                        try:
                            mode_differences, copied = copy_files(
                                source, destination, expected, copied, total_files, task, progress,
                            )
                            if collected:
                                destination.rename(published_path)
                        finally:
                            if collected and destination.exists():
                                shutil.rmtree(destination)
                        progress('verify', len(record['completed_tasks']), len(tasks), task)
                        if mode_differences:
                            record.setdefault('permission_warnings', {})[task] = mode_differences
                            record.setdefault('source_executable_files', {})[task] = [
                                row['path'] for row in expected if row['executable']]
                            print(f'Warning: {task}: storage mount reports different executable permissions; '
                                  'file paths and sizes verified. See operation permission_warnings.',
                                  file=sys.stderr, flush=True)
                        record['completed_tasks'].append(task)
                        progress('verify', len(record['completed_tasks']), len(tasks), task)
                        pending.discard(task)
                        record['incomplete_tasks'] = sorted(pending)
                        write_record(record_path, record)
                        write_record(folder_state, record)
            if action == 'delete':
                pending.difference_update(tasks) if tasks else pending.clear()
                record['incomplete_tasks'] = sorted(pending)
            record['state'] = 'completed'
            progress('done', 1, 1)
        except Exception as exc:
            record.update(state='failed', error=str(exc))
            raise
        finally:
            record['updated_at'] = time.time()
            write_record(record_path, record)
            folder_record = dict(record)
            if pending:
                folder_record['state'] = 'failed'
            write_record(folder_state, folder_record)
        return record


if __name__ == '__main__':
    try:
        header = sys.stdin.buffer.readline(32 * 1024 * 1024 + 1)
        if len(header) > 32 * 1024 * 1024 or not header.endswith(b'\n'):
            raise ValueError('Upload metadata exceeds limit.')
        print(json.dumps(run(json.loads(header), sys.stdin.buffer)))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
