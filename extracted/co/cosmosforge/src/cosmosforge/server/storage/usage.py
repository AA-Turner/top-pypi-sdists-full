"""Account allocated inodes once per owner, including shared run links."""
import os
import shutil
import stat
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from cosmosforge import config
from cosmosforge.server import store
from . import state

GiB = 1024 ** 3
REFRESH_AFTER_SECONDS = 30 * 60
DIRTY_REFRESH_AFTER_SECONDS = 5 * 60


def policy(owner=None):
    defaults = {'quota_bytes': 100 * GiB, 'warning_bytes': 80 * GiB,
                'upload_bytes': 2 * GiB, 'expanded_bytes': 10 * GiB,
                'upload_entries': 100000, 'job_reservation_bytes': 512 * 1024 ** 2,
                'free_reserve_bytes': 20 * GiB, 'raw_retention_days': 14,
                'overlay_retention_hours': 12, 'task_copy_retention_minutes': 5}
    limits = {**defaults, **state.read(config.SERVER_ROOT / 'storage-policy.json', {})}
    if owner is not None:
        state.valid(owner)
        override = state.read(config.USERS_DIR / owner / 'storage-quota.json', {})
        if 'quota_bytes' in override:
            quota = override['quota_bytes']
            if type(quota) is not int or quota <= 0:
                raise ValueError('Account storage quota must be a positive integer')
            limits['quota_bytes'] = quota
    return limits


def _entries(root, *, prune=(), ignore_unreadable=False):
    pending = [os.fspath(root)]
    while pending:
        try:
            with os.scandir(pending.pop()) as children:
                directories = []
                for entry in children:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name not in prune:
                            directories.append(entry.path)
                    elif not entry.is_symlink():
                        yield entry
                # Preserve directory order for core manifests and their file IDs.
                pending.extend(reversed(directories))
        except FileNotFoundError:
            continue
        except OSError:
            if not ignore_unreadable:
                raise


def files(path, *, prune=(), follow_root=False):
    if (not follow_root and path.is_symlink()) or not path.exists():
        return
    if path.is_file():
        yield path
    else:
        yield from (Path(entry.path) for entry in _entries(path, prune=prune, ignore_unreadable=True))


def file_stats(path):
    """Use directory-entry type information and stat each regular file once."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISREG(info.st_mode):
        yield info
    elif stat.S_ISDIR(info.st_mode):
        for entry in _entries(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    yield entry.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue


def _account(groups):
    seen, totals, logical = set(), defaultdict(int), 0
    for category, path in groups:
        for info in file_stats(path):
            logical += info.st_size
            key = (info.st_dev, info.st_ino)
            if key not in seen:
                seen.add(key)
                totals[category] += info.st_blocks * 512
    return totals, logical


def allocated(paths):
    totals, logical = _account((None, path) for path in paths)
    return totals[None], logical


def measure(owner):
    started = time.time()
    groups = [('tasks', config.USERS_DIR / owner / part) for part in ('tasks', 'folders')]
    run_ids = [r for r, _ in store.owner_runs(owner)]
    groups += [('artifacts', config.run_dir(r) / part) for r in run_ids for part in ('harbor', 'worker')]
    totals, logical = _account(groups)
    core_paths = [config.run_dir(r) / part for r in run_ids
                  for part in ('meta.json', 'reports', 'report.json', 'core')]
    result = {'charged_bytes': sum(totals.values()), 'task_bytes': totals['tasks'],
              'artifact_bytes': totals['artifacts'], 'logical_bytes': logical,
              'core_bytes': allocated(core_paths)[0], 'measured_at': time.time(),
              'scan_started_at': started, 'stale': False}
    return result


def scan(owner):
    """Measure synchronously when the caller already holds the mutation lock."""
    result = measure(owner)
    state.write(state.record('usage', owner), result)
    return result


def refresh_snapshot(owner, *, force=False):
    """Publish a scan only if no storage mutation invalidated its baseline."""
    path = state.record('usage', owner)
    with state.lock(owner, namespace='accounting'):
        while True:
            with state.lock(owner):
                before = state.read(path)
                if not force and refresh_current(before):
                    return before
            result = measure(owner)
            with state.lock(owner):
                current = state.read(path)
                if before == current:
                    state.write(path, result)
                    return result
                if not force:
                    # Yield to other accounts if an upload changed the estimate.
                    return current


def reservations(owner):
    path = state.record('reservations', owner)
    data = state.read(path, {})
    if not data:
        return {}
    rows = state.job_states(owner, data)
    known = {r['run_id'] for r in rows}
    snapshot = state.read(state.record('usage', owner), {})
    baseline = snapshot.get('scan_started_at', snapshot.get('measured_at', 0))
    live = set()
    for row in rows:
        finished = row['finished_at']
        if isinstance(finished, str):
            finished = datetime.fromisoformat(finished)
        if hasattr(finished, 'timestamp'):
            finished = finished.timestamp()
        # Completed output is unmeasured until a subsequent scan covers it.
        if row['state'] not in {'done', 'error', 'cancelled'} or not finished or finished > baseline:
            live.add(row['run_id'])
    return {k: v for k, v in data.items() if k in live or (k not in known and v['expires_at'] > time.time())}


def _reserved_bytes(owner):
    return sum(item['bytes'] for item in reservations(owner).values())


def summary(owner, refresh=False):
    # Cached reads must not wait behind a large upload/admission scan for the same owner.
    cached = state.read(state.record('usage', owner))
    cached = refresh_snapshot(owner, force=True) if refresh else estimate(cached)
    limits = policy(owner)
    reserved = _reserved_bytes(owner)
    used = cached['charged_bytes'] + reserved
    return {**cached, 'quota_bytes': limits['quota_bytes'], 'warning_bytes': limits['warning_bytes'],
            'reserved_bytes': reserved, 'available_bytes': max(0, limits['quota_bytes'] - used),
            'over_quota': used >= limits['quota_bytes'], 'warning': used >= limits['warning_bytes'],
            'unit': 'bytes', 'retention': {'core': 'indefinite', 'raw_days': limits['raw_retention_days'],
            'overlay_hours': limits['overlay_retention_hours'],
            **state.read(state.root() / 'retention.json', {})}}


def reserve(owner, ident, amount, *, partial=False):
    with state.lock(owner):
        cached = estimate(state.read(state.record('usage', owner)))
        data = reservations(owner)
        available = policy(owner)['quota_bytes'] - cached['charged_bytes'] - sum(
            item['bytes'] for item in data.values()
        )
        if partial:
            amount = min(amount, available)
        if amount <= 0 or amount > available:
            state.fail('storage_quota_exceeded', 'Storage quota exceeded; delete unused tasks or run artifacts')
        with state.lock('_storage_capacity', timeout=5):
            headroom = shutil.disk_usage(config.SERVER_ROOT).free - amount - policy()['free_reserve_bytes']
            paths = list((state.root() / 'reservations').glob('*.json'))
            # A cheap upper bound is sufficient when the volume has room.
            outstanding = sum(item['bytes'] for path in paths
                              for item in state.read(path, {}).values())
            if headroom < outstanding:
                outstanding = sum(_reserved_bytes(path.stem) for path in paths)
                if headroom < outstanding:
                    state.fail('storage_capacity_low', 'Storage capacity is temporarily low', 503)
            data[ident] = {'bytes': amount, 'expires_at': time.time() + 6 * 3600}
            state.write(state.record('reservations', owner), data)
            return amount

def release(owner, ident, *, invalidate_usage=True):
    with state.lock(owner):
        path = state.record('reservations', owner)
        data = state.read(path, {}); data.pop(ident, None)
        state.write(path, data)
        if invalidate_usage:
            invalidate(owner)



def charge_upload(owner, amount, logical):
    """Conservatively charge committed uploads until the next exact scan."""
    path = state.record('usage', owner)
    cached = estimate(state.read(path))
    state.write(path, {**cached,
                       'charged_bytes': cached['charged_bytes'] + amount,
                       'task_bytes': cached.get('task_bytes', 0) + amount,
                       'logical_bytes': cached.get('logical_bytes', 0) + logical,
                       'updated_at': time.time_ns()})


def invalidate(owner):
    path = state.record('usage', owner)
    cached = state.read(path, {})
    state.write(path, {**cached, 'stale': True, 'invalidated_at': time.time_ns()})


def estimate(cached):
    return {'charged_bytes': 0, 'task_bytes': 0, 'artifact_bytes': 0,
            'logical_bytes': 0, 'core_bytes': 0, 'measured_at': 0, 'stale': True,
            **(cached or {})}


def refresh_current(cached):
    if not cached or not cached.get('measured_at'):
        return False
    interval = DIRTY_REFRESH_AFTER_SECONDS if cached.get('stale') else REFRESH_AFTER_SECONDS
    return time.time() - cached['measured_at'] < interval
