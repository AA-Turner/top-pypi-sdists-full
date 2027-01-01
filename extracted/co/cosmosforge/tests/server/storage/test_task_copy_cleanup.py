import os
import time

import pytest

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.storage import state
from cosmosforge.server.storage.cleanup import clean_run


@pytest.fixture
def finished(tmp_path, monkeypatch):
    root = tmp_path / 'server'
    monkeypatch.setattr(config, 'SERVER_ROOT', root)
    monkeypatch.setattr(config, 'USERS_DIR', root / 'users')
    monkeypatch.setattr(config, 'RUNS_DIR', root / 'runs')
    store.save_run_meta('run-one', {'user': 'alice'})
    monkeypatch.setattr(state, 'run_jobs', lambda *a: [{'state': 'done', 'finished_at': time.time()-600}])
    monkeypatch.setattr(state, 'active', lambda *a, **kw: [])
    return config.run_dir('run-one')


def put(root, name, content='keep'):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def test_clean_copies_preserves_evidence_and_original_hardlinks(finished):
    original = put(config.USERS_DIR, 'alice/tasks/task/data', 'original dataset')
    for location in ['task/attempt/build/mirror-task',
                     'task/attempt/oracle-nop/normalized-task',
                     'task/attempt/retries/rubrics/attempt-2/mirror-task']:
        copy = finished / 'harbor' / location
        put(copy, 'task.toml', 'rewritten config')
        put(copy, 'environment/Dockerfile', 'rewritten Dockerfile')
        os.link(original, copy / 'data')
    evidence = [put(finished / 'harbor', p) for p in [
        'task/attempt/build/agent/build-mirrors.log', 'task/attempt/build/images.json',
        'task/attempt/trial/agent/trajectory.json', 'task/attempt/trial/verifier/reward.txt',
        'task/attempt/trial/artifacts/mirror-task/user-output',
        'task/attempt/trial/agent/sessions/mirror-task/session.jsonl']]
    result = clean_run('alice', 'run-one')
    assert len(result['removed']) == 3
    assert original.read_text() == 'original dataset'
    assert original.stat().st_nlink == 1
    assert all(p.read_text() == 'keep' for p in evidence)
    assert (finished / 'harbor/task-configs/task/attempt/build/mirror-task/task.toml').read_text() == 'rewritten config'
    assert clean_run('alice', 'run-one') is None


@pytest.mark.parametrize('status', ['queued', 'running', 'retrying', 'cancelling'])
def test_active_or_retrying_run_is_never_cleaned(finished, monkeypatch, status):
    copy = put(finished / 'harbor/task/attempt/mirror-task', 'data')
    monkeypatch.setattr(state, 'run_jobs', lambda *a: [{'state': status, 'finished_at': 1}])
    assert clean_run('alice', 'run-one') is None
    assert copy.exists()


def test_grace_period_and_current_activity_are_respected(finished, monkeypatch):
    copy = put(finished / 'harbor/task/attempt/mirror-task', 'data')
    monkeypatch.setattr(state, 'run_jobs', lambda *a: [{'state': 'done', 'finished_at': time.time()}])
    assert clean_run('alice', 'run-one') is None
    monkeypatch.setattr(state, 'run_jobs', lambda *a: [{'state': 'done', 'finished_at': 1}])
    monkeypatch.setattr(state, 'active', lambda *a, **kw: [{'state': 'running'}])
    assert clean_run('alice', 'run-one') is None
    assert copy.exists()


def test_failed_config_preservation_does_not_delete_copy(finished, monkeypatch):
    from cosmosforge.server.storage import cleanup
    copy = put(finished / 'harbor/task/attempt/mirror-task', 'task.toml')
    def failed(*args):
        raise OSError('disk full')
    monkeypatch.setattr(cleanup.shutil, 'copyfile', failed)
    with pytest.raises(OSError):
        clean_run('alice', 'run-one')
    assert copy.exists()
    assert not (finished / 'task-copy-cleanup.json').exists()


def test_symlink_copy_and_user_symlink_are_not_followed(finished, tmp_path):
    outside = put(tmp_path / 'outside', 'data')
    attempt = finished / 'harbor/task/attempt'
    attempt.mkdir(parents=True)
    (attempt / 'mirror-task').symlink_to(outside.parent, target_is_directory=True)
    copy = attempt / 'normalized-task'
    copy.mkdir()
    (copy / 'data').symlink_to(outside)
    result = clean_run('alice', 'run-one')
    assert len(result['removed']) == 1
    assert outside.read_text() == 'keep'
    assert (attempt / 'mirror-task').is_symlink()


def test_wrong_owner_cannot_clean(finished):
    copy = put(finished / 'harbor/task/attempt/mirror-task', 'data')
    assert clean_run('bob', 'run-one') is None
    assert copy.exists()
