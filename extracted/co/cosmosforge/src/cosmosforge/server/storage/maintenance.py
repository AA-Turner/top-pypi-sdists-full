"""Single-host durable deletion worker and conservative retention sweep."""
import logging
import os
import threading
import time
from collections import defaultdict
from datetime import datetime
from fastapi import HTTPException
from cosmosforge import config
from . import state, operations, usage

wake = threading.Event()
_guard = threading.Lock()
_started = set()
log=logging.getLogger(__name__)


def start():
    if os.environ.get('COSMOSFORGE_STORAGE_WORKER','1')=='0': return
    key=str(config.SERVER_ROOT)
    with _guard:
        if key in _started: return
        _started.add(key)
        for name, lock, action, wait in (
            ('storage-cleanup', '_storage_worker', process_pending, wait_for_pending),
            ('storage-accounting', '_storage_accounting', reconcile_usage, lambda: time.sleep(60)),
            ('storage-retention', '_storage_retention', sweep, lambda: time.sleep(300)),
        ):
            threading.Thread(target=loop, args=(key, lock, action, wait), daemon=True, name=name).start()


def loop(key, lock, action, wait):
    while str(config.SERVER_ROOT) == key:
        try:
            with state.lock(lock):
                action()
        except Exception:
            log.exception('%s failed; will retry', threading.current_thread().name)
        wait()


def notify():
    start()
    wake.set()


def wait_for_pending():
    wake.wait(10)
    wake.clear()


def process_pending():
    for op in state.operations():
        if op['state'] not in {'completed', 'failed'}:
            operations.process(op['operation_id'])



def reconcile_usage():
    if not config.USERS_DIR.is_dir():
        return
    users = []
    for user in config.USERS_DIR.iterdir():
        if not user.is_dir() or not (user / 'token').is_file():
            continue
        cached = state.read(state.record('usage', user.name), {})
        if not usage.refresh_current(cached):
            users.append((cached.get('measured_at', 0), user.name))
    for _, owner in sorted(users):
        try:
            usage.refresh_snapshot(owner)
        except Exception:
            log.exception('Storage accounting failed for %s', owner)

def terminal_time(rows):
    times=[]
    for r in rows:
        if r['state'] not in {'done','error','cancelled'} or not r.get('finished_at'): return None
        stamp=r['finished_at']
        if isinstance(stamp,str): stamp=datetime.fromisoformat(stamp)
        times.append(stamp.timestamp() if hasattr(stamp,'timestamp') else float(stamp))
    return max(times) if times else None


def sweep():
    policy=usage.policy(); now=time.time()
    activation=state.root()/'retention.json'
    if not activation.exists(): state.write(activation,{'enabled_at':now,'raw_effective_at':now+14*86400})
    enabled=state.read(activation)
    for user in config.USERS_DIR.iterdir() if config.USERS_DIR.exists() else []:
        if not user.is_dir(): continue
        sweep_owner(user, policy, now, enabled)
    # Incoming archives have no consumer after install completes; very old interrupted uploads expire.
    for p in (config.SERVER_ROOT/'incoming').glob('*.tar.gz'):
        if not p.is_symlink() and now-p.stat().st_mtime>6*3600: p.unlink()


def sweep_owner(user, policy, now, enabled):
    grouped=defaultdict(list)
    for row in state.run_jobs(user.name): grouped[row['run_id']].append(row)
    for run_id,rows in grouped.items():
        finished=terminal_time(rows)
        if finished is None: continue
        try:
            # Let active scans publish before cleanup mutates the owner's files.
            with state.lock(user.name, namespace='accounting', timeout=0):
                sweep_run(user, run_id, finished, policy, now, enabled)
        except HTTPException as exc:
            if exc.status_code != 503:
                raise
            break


def sweep_run(user, run_id, finished, policy, now, enabled):
    if now-finished > policy['task_copy_retention_minutes']*60:
        try:
            from .cleanup import clean_run
            clean_run(user.name, run_id, now=now)
        except Exception:
            log.exception('Task copy cleanup skipped %s; will retry', run_id)
    if now-finished>policy['overlay_retention_hours']*3600:
        with state.lock(user.name):
            if state.active(user.name,run_ids=[run_id]): return
            for p in config.run_dir(run_id).glob('harbor/*/*/build/*/overlay/*'):
                if p.name in {'claude','codex','cf-no-network'} and p.is_file() and not p.is_symlink() and now-p.stat().st_ctime>policy['overlay_retention_hours']*3600:
                    p.unlink(); usage.invalidate(user.name)
    if now>=enabled['raw_effective_at'] and now-finished>policy['raw_retention_days']*86400:
        meta=state.read(config.run_dir(run_id)/'meta.json',{})
        if meta.get('storage_state')=='archived': return
        try:
            plan=operations.plan(user.name,'run',[run_id])
            if plan['eligible']:
                operations.execute(user.name, plan['plan_id'])
                wake.set()
        except Exception: log.exception('Retention skipped %s',run_id)
