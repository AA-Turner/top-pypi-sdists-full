import json
from contextlib import contextmanager

import pytest
from fastapi import HTTPException

from cosmosforge import config
from cosmosforge.client.local.submission import pack
from cosmosforge.server import api
from cosmosforge.server.local.routes import submit


@pytest.fixture
def local_root(tmp_path, monkeypatch):
    root = tmp_path / 'state'
    monkeypatch.setattr(config, 'SERVER_ROOT', root)
    monkeypatch.setattr(config, 'USERS_DIR', root / 'users')
    monkeypatch.setattr(config, 'RUNS_DIR', root / 'runs')
    @contextmanager
    def mutation(*args, **kwargs):
        yield 'local'
    monkeypatch.setattr(api, '_mutation', mutation)
    return root


@pytest.mark.parametrize('count', [1, 2])
def test_local_snapshot_admission_retains_task_mapping(local_root, tmp_path, monkeypatch, count):
    source = tmp_path / 'tasks'
    for i in range(count):
        task = source / f'example {i}'
        task.mkdir(parents=True)
        (task / 'task.toml').write_text('version="1.0"')
    archive = tmp_path / 'tasks.tar.gz'
    meta = pack(source, archive)
    def enqueue(user, target, kind, k8s, local, settings, *, metadata):
        assert user == 'local' and not k8s and local and kind == 'eval'
        assert metadata['source_path'] == str(source)
        assert len(metadata['source_tasks']) == count
        for task_id in metadata['source_tasks']:
            assert config.task_payload_dir(user, task_id).joinpath('task.toml').is_file()
        return metadata
    monkeypatch.setattr(api, '_submit', enqueue)
    result = submit(archive, json.dumps(meta), 'format', False, 'test')
    assert list(result['source_tasks'].values()) == [f'example {i}' for i in range(count)]


def test_missing_key_rejected_before_snapshot_install(local_root, monkeypatch):
    monkeypatch.delenv('DEEPSEEK_API_KEY', raising=False)
    meta = {'source_path': '/task', 'resolved_source_path': '/task',
            'source_tasks': {'task-000000': '.'}, 'target_type': 'task'}
    with pytest.raises(HTTPException, match='') as error:
        submit(None, json.dumps(meta), 'rubrics', False, 'test')
    assert error.value.status_code == 422
    assert not local_root.exists()
