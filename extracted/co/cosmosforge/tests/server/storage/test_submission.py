"""Admission must never enqueue after returning a retryable rejection."""
import threading
import time

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.server import api, store
from cosmosforge.server.storage import admission, state, usage


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, '_auth', lambda _: 'alice')
    monkeypatch.setattr(store, 'find_task_payload', lambda *a: config.SERVER_ROOT)
    monkeypatch.setattr(api, 'backend_plan', lambda *a, **k: {'backend': 'k8s'})
    monkeypatch.setattr(api, '_require_k8s', lambda **k: None)
    state.write(config.SERVER_ROOT / 'storage-policy.json', {'free_reserve_bytes': 0})
    return TestClient(api.app)


@pytest.mark.parametrize('endpoint', ['/eval/k8s', '/rollout/k8s'])
@pytest.mark.parametrize('cached', [False, True])
def test_submission_does_not_wait_for_accounting(client, monkeypatch, endpoint, cached):
    from concurrent.futures import ThreadPoolExecutor

    if cached:
        usage.scan('alice')
        usage.invalidate('alice')
    entered, finish = threading.Event(), threading.Event()
    original = usage.measure

    def slow(owner):
        entered.set()
        assert finish.wait(5)
        return original(owner)

    monkeypatch.setattr(usage, 'measure', slow)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(usage.refresh_snapshot, 'alice', force=True)
        try:
            assert entered.wait(2)
            response = client.post(endpoint, data={'task_id': 'task-one'})
            assert response.status_code == 202, response.text
            assert response.json()['run_id'] in store.list_runs()
            assert not future.done()
        finally:
            finish.set()
        future.result(timeout=3)


def test_fresh_accounting_is_reused_and_reservations_count(client, monkeypatch):
    usage.scan('alice')
    monkeypatch.setattr(usage, 'scan', lambda _: pytest.fail('submission rescanned history'))
    first = client.post('/eval/k8s', data={'task_id': 'task-one'})
    second = client.post('/eval/k8s', data={'task_id': 'task-one'})
    assert first.status_code == second.status_code == 202
    data = state.read(state.record('reservations', 'alice'))
    assert sum(v['bytes'] for v in data.values()) == 2 * usage.policy()['job_reservation_bytes']


def test_owner_lock_wait_is_bounded(client):
    entered, release = threading.Event(), threading.Event()

    def holder():
        with state.lock('alice'):
            entered.set()
            release.wait(5)

    thread = threading.Thread(target=holder)
    thread.start()
    assert entered.wait(5)
    try:
        started = time.monotonic()
        with pytest.raises(HTTPException) as error:
            with state.lock('alice', timeout=0.03):
                pytest.fail('must not enter a locked mutation')
        assert error.value.status_code == 503
        assert time.monotonic() - started < 1
    finally:
        release.set()
        thread.join()


def test_cached_usage_still_enforces_quota(client):
    snapshot = usage.scan('alice')
    state.write(config.SERVER_ROOT / 'storage-policy.json', {
        'quota_bytes': snapshot['charged_bytes'] + 10, 'free_reserve_bytes': 0})
    usage.invalidate('alice')
    usage.reserve('alice', 'first', 8)
    with pytest.raises(HTTPException) as error:
        usage.reserve('alice', 'second', 8)
    assert error.value.status_code == 409


def test_pool_timeout_rejects_waiter_but_preserves_started_response():
    import asyncio
    import httpx
    from anyio import CapacityLimiter
    from fastapi import FastAPI

    entered, release = threading.Event(), threading.Event()
    app = FastAPI()
    calls = []

    @api._pooled_route(app.post('/submit'), CapacityLimiter(1), wait_timeout=0.03)
    def submit():
        calls.append(1)
        entered.set()
        assert release.wait(5)
        return {'accepted': True}

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as c:
            first = asyncio.create_task(c.post('/submit'))
            try:
                assert await asyncio.to_thread(entered.wait, 5)
                second = await c.post('/submit')
                assert second.status_code == 503
            finally:
                release.set()
            response = await first
            assert response.status_code == 200
            assert response.json() == {'accepted': True}
            assert len(calls) == 1
    asyncio.run(scenario())


def test_slow_upload_does_not_block_owner_submission(client, monkeypatch, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from cosmosforge.server import upload
    entered, release = threading.Event(), threading.Event()

    def unpack(archive, staged, **kwargs):
        entered.set()
        assert release.wait(5)
        payload = staged / 'task'
        payload.mkdir()
        return payload

    monkeypatch.setattr(store, 'unpack_upload', unpack)
    monkeypatch.setattr(upload, 'check_structure', lambda _: [])
    monkeypatch.setattr(upload, 'content_hash', lambda _: 'content')
    monkeypatch.setattr(admission, 'deduplicate', lambda *a: None)
    usage.scan('alice')
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(upload.install_upload, tmp_path/'bundle', 'alice', 'default', 'new-task', None, None)
        try:
            assert entered.wait(5)
            response = client.post('/eval/k8s', data={'task_id': 'task-one'})
            assert response.status_code == 202, response.text
            assert not pending.done()
        finally:
            release.set()
        assert pending.result()['task_id'] == 'default/new-task'


def test_upload_rechecks_deletion_fence_after_staging(client, monkeypatch, tmp_path):
    from cosmosforge.server import upload

    def unpack(archive, staged, **kwargs):
        state.write(state.record('operations', 'deleting'), {
            'owner': 'alice', 'state': 'pending',
            'targets': [{'kind': 'task', 'id': 'default/new-task', 'task_ids': ['default/new-task']}]})
        payload = staged/'task'; payload.mkdir()
        return payload

    monkeypatch.setattr(store, 'unpack_upload', unpack)
    monkeypatch.setattr(upload, 'check_structure', lambda _: [])
    monkeypatch.setattr(upload, 'content_hash', lambda _: 'content')
    with pytest.raises(HTTPException) as error:
        upload.install_upload(tmp_path/'bundle', 'alice', 'default', 'new-task', None, None)
    assert error.value.status_code == 409
    assert not config.task_dir('alice', 'default/new-task').exists()


def test_fast_accounting_deduplicates_hardlinks_and_ignores_symlinks(tmp_path):
    import os
    root = tmp_path/'files';root.mkdir()
    regular = root/'data';regular.write_bytes(b'x' * 10000)
    os.link(regular, root/'hardlink')
    (root/'link').symlink_to(regular)
    (root/'cycle').symlink_to(root, target_is_directory=True)
    os.mkfifo(root/'fifo')
    assert usage.allocated([root]) == (regular.stat().st_blocks*512, 20000)


def test_refresh_does_not_hold_mutation_lock_and_retries_invalidated_scan(client, monkeypatch):
    entered, finish = threading.Event(), threading.Event()
    original = usage.measure
    calls = []

    def measure(owner):
        result = original(owner)
        calls.append(result)
        if len(calls) == 1:
            entered.set()
            assert finish.wait(5)
        return result

    monkeypatch.setattr(usage, 'measure', measure)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(usage.refresh_snapshot, 'alice', force=True)
        try:
            assert entered.wait(2)
            with state.lock('alice', timeout=0.1):
                payload = config.USERS_DIR / 'alice/tasks/new'
                payload.mkdir(parents=True)
                (payload / 'data').write_bytes(b'x' * 8192)
                usage.invalidate('alice')
        finally:
            finish.set()
        result = future.result(timeout=3)
    assert len(calls) == 2
    assert result['charged_bytes'] >= 8192
    assert not result['stale']


def test_retention_skips_owner_during_accounting(monkeypatch):
    from cosmosforge.server.storage import maintenance

    owner_dir = config.USERS_DIR / 'alice'
    owner_dir.mkdir(parents=True)
    monkeypatch.setattr(state, 'run_jobs', lambda _: [
        {'run_id': 'run-one', 'state': 'done', 'finished_at': 1},
    ])
    calls = []
    monkeypatch.setattr(maintenance, 'sweep_run', lambda *args: calls.append(args[1]))
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(1) as pool, state.lock('alice', namespace='accounting'):
        pool.submit(maintenance.sweep).result(timeout=3)
    assert not calls
    maintenance.sweep()
    assert calls == ['run-one']


def test_preflight_releases_owner_lock_and_rechecks_upload(client, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    entered, finish = threading.Event(), threading.Event()
    path = config.task_dir('alice', 'default/task-one') / 'upload.json'
    state.write(path, {'uploaded_at': 'original'})

    def slow_plan(*args, **kwargs):
        entered.set()
        assert finish.wait(5)
        return {'backend': 'k8s'}

    monkeypatch.setattr(api, 'backend_plan', slow_plan)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(client.post, '/eval/k8s', data={'task_id': 'default/task-one'})
        try:
            assert entered.wait(2)
            with state.lock('alice', timeout=0):
                state.write(path, {'uploaded_at': 'replacement'})
        finally:
            finish.set()
        response = future.result(timeout=3)
    assert response.status_code == 409
    assert response.json()['detail']['code'] == 'resource_changed'
    assert not store.list_runs()
