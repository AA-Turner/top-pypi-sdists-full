import fcntl
import os
import subprocess
import sys

import pytest

from cosmosforge import config
from cosmosforge.core.images.policy.cache_lease import execution_lease, lock_path


def test_sequential_trials_and_parallel_tasks_keep_collection_fenced(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'SERVER_ROOT', tmp_path)
    with execution_lease(), execution_lease():
        with lock_path().open('a') as collector:
            for _ in ('oracle', 'between trials', 'nop'):
                with pytest.raises(BlockingIOError):
                    fcntl.flock(collector, fcntl.LOCK_EX | fcntl.LOCK_NB)
    with lock_path().open('a') as collector:
        fcntl.flock(collector, fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_new_execution_waits_until_collection_finishes(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'SERVER_ROOT', tmp_path)
    from pathlib import Path
    source = Path(__file__).resolve().parents[4] / 'src'
    script = '''
import sys
from cosmosforge.core.images.policy.cache_lease import execution_lease
print('waiting', flush=True)
with execution_lease():
    print('executing', flush=True)
    sys.stdin.read()
'''
    env = {**os.environ, 'COSMOSFORGE_ROOT': str(tmp_path), 'PYTHONPATH': str(source)}
    with lock_path().open('a') as collector:
        fcntl.flock(collector, fcntl.LOCK_EX)
        process = subprocess.Popen([sys.executable, '-c', script], env=env,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            import select
            assert process.stdout.readline().strip() == 'waiting'
            assert not select.select([process.stdout], [], [], .1)[0]
            fcntl.flock(collector, fcntl.LOCK_UN)
            assert select.select([process.stdout], [], [], 5)[0]
            assert process.stdout.readline().strip() == 'executing'
            with pytest.raises(BlockingIOError):
                fcntl.flock(collector, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            process.kill()
            process.communicate(timeout=5)
        # A killed execution must not leave the collector permanently blocked.
        fcntl.flock(collector, fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_deployed_collector_script_defers_without_running_removal(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.setattr(config, 'SERVER_ROOT', tmp_path)
    script = Path(__file__).resolve().parents[4] / 'deploy/maintenance/harbor-cache-lock.sh'
    command = ['bash', '-c', 'source "$1"; printf "collection-started\\n"', 'probe', str(script)]
    env = {**os.environ, 'COSMOSFORGE_ROOT': str(tmp_path)}
    with execution_lease():
        result = subprocess.run(command, env=env, capture_output=True, text=True, check=True, timeout=5)
        assert 'deferred' in result.stdout and 'collection-started' not in result.stdout
    result = subprocess.run(command, env=env, capture_output=True, text=True, check=True, timeout=5)
    assert result.stdout == 'collection-started\n'
