"""Reserve growth and serialize submissions with deletion fences."""
from contextlib import contextmanager
from . import state, usage


@contextmanager
def run(owner, run_id, task_ids, trials=1, *, uploads=None):
    with state.lock(owner, timeout=5):
        state.assert_available(owner, task_ids=task_ids)
        if uploads is not None and uploads != upload_snapshot(owner, task_ids):
            state.fail("resource_changed", "A task upload changed during submission. Submit again.")
        usage.reserve(owner, run_id, usage.policy()['job_reservation_bytes'] * len(task_ids) * trials)
        try:
            yield
        except BaseException:
            usage.release(owner, run_id, invalidate_usage=False)
            raise


def upload_snapshot(owner, task_ids):
    from cosmosforge import config
    snapshot = []
    for task in task_ids:
        path = config.task_dir(owner, task)
        try:
            inode = path.stat().st_ino
        except FileNotFoundError:
            inode = None
        snapshot.append((inode, state.read(path / "upload.json")))
    return snapshot


def check_upload(owner, folder, name):
    state.assert_available(owner,folder=folder,task_ids=[folder+'/'+name])


def deduplicate(owner, payload, fingerprint, exclude):
    """Share immutable uploaded payloads across folders, leaving metadata independent."""
    import shutil
    from cosmosforge import config
    from cosmosforge.core.task_content import content_hash
    from cosmosforge.core.environment.harbor_task import copy_task
    # The already recorded fingerprint narrows candidates; verify the selected source before reuse.
    for meta_path in (config.USERS_DIR/owner).glob('folders/*/tasks/*/upload.json'):
        if meta_path.parent == exclude: continue
        meta=state.read(meta_path,{})
        if meta.get('content_hash') != fingerprint: continue
        original=meta_path.parent/'task'
        if original.is_symlink() or not original.is_dir(): continue
        if content_hash(original)!=fingerprint: continue
        replacement=payload.with_name('shared-payload')
        copy_task(original,replacement)
        shutil.rmtree(payload)
        replacement.rename(payload)
        return


def provenance(owner, task_ids):
    return [{**state.task_record(owner, task_id), 'provenance_source': 'submission'}
            for task_id in task_ids]
