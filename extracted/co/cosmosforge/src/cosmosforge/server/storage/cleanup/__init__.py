"""Remove terminal runs' staged tasks without touching execution evidence."""
import os
import shutil
import stat
import time
from pathlib import Path

from cosmosforge import config
from .. import state, usage

COPY_NAMES = {'mirror-task', 'normalized-task'}
# These trees contain user outputs or agent evidence, never service staging.
SKIP = {'agent', 'verifier', 'artifacts', 'sessions', 'task-configs',
        'environment', 'tests', 'solution', 'steps', '.git', 'node_modules'}


def copies(root):
    if not root.is_dir() or root.is_symlink():
        return
    for directory, dirs, _ in os.walk(root, followlinks=False):
        base = Path(directory)
        descend = []
        for name in dirs:
            path = base / name
            if path.is_symlink():
                continue
            if name in COPY_NAMES:
                yield path
            elif name not in SKIP:
                descend.append(name)
        dirs[:] = descend


def preserve_configs(source, destination):
    """Keep the files staging can rewrite, not the datasets and task payload."""
    names = {'task.toml', 'instruction.md', 'docker-compose.yaml',
             'docker-compose.yml', 'compose.yaml', 'compose.yml', 'fetch_assets.py'}
    for path in usage.files(source):
        name = path.name
        if not path.is_file() or (name not in names and not name.startswith('Dockerfile') and not
                                 (name.startswith('requirements') and name.endswith('.txt'))):
            continue
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        # A completed copy survives interrupted cleanup.
        if not target.exists():
            temporary = target.with_name(target.name + '.tmp')
            shutil.copyfile(path, temporary)
            with temporary.open('rb') as stream:
                os.fsync(stream.fileno())
            temporary.replace(target)


def remove_copy(path):
    """Count only blocks actually released by the last hard-link removal."""
    return sum(info.st_blocks * 512 for info in state.unlink_tree(path)
               if stat.S_ISREG(info.st_mode) and info.st_nlink == 1)


def clean_run(owner, run_id, *, now=None):
    """Recheck queue state under the submission fence before deleting anything."""
    from ..maintenance import terminal_time

    now = time.time() if now is None else now
    base = config.run_dir(run_id)
    if base.is_symlink() or base.resolve().parent != config.RUNS_DIR.resolve():
        return None
    marker = base / 'task-copy-cleanup.json'
    if marker.exists():
        return None
    with state.lock(owner, timeout=0):
        if state.read(base / 'meta.json', {}).get('user') != owner:
            return None
        # Query just this run; never trust a stale retention-loop snapshot.
        from ..state import run_jobs
        rows = run_jobs(owner, run_id)
        finished = terminal_time(rows)
        if finished is None or now - finished < usage.policy()['task_copy_retention_minutes'] * 60:
            return None
        if state.active(owner, run_ids=[run_id]):
            return None
        root = base / 'harbor'
        if root.is_symlink():
            return None
        removed = []
        released = 0
        changed = False
        try:
            for path in copies(root):
                relative = path.relative_to(root)
                changed = True
                preserve_configs(path, root / 'task-configs' / relative)
                released += remove_copy(path)
                removed.append(str(relative))
            result = {'finished_at': now, 'removed': removed,
                      'released_file_bytes': released, 'preserved_configs': 'harbor/task-configs'}
            state.write(marker, result)
            return result
        finally:
            if changed:
                usage.invalidate(owner)
