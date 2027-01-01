import asyncio
import subprocess
from types import SimpleNamespace

import pytest

from cosmosforge.core.images.policy import phases


def environment(tmp_path, name):
    return SimpleNamespace(trial_paths=SimpleNamespace(trial_dir=tmp_path),
                           session_id=name, _engine_cmd=lambda *args: ['docker', *args])


def test_failed_cleanup_blocks_verifier_before_docker_calls(tmp_path, monkeypatch):
    agent = environment(tmp_path, 'trial__env')
    verifier = environment(tmp_path, 'trial__verifier__trial')
    monkeypatch.setattr(phases.subprocess, 'run', lambda *a, **k: pytest.fail('Must not query'))
    asyncio.run(phases.enter(agent))
    with pytest.raises(RuntimeError, match='did not finish cleanup'):
        asyncio.run(phases.enter(verifier))


def test_complete_cleanup_allows_next_stage(tmp_path, monkeypatch):
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=b'')
    monkeypatch.setattr(phases.subprocess, 'run', run)
    agent = environment(tmp_path, 'Trial__env')
    verifier = environment(tmp_path, 'trial__verifier__trial')
    asyncio.run(phases.enter(agent))
    asyncio.run(phases.stopped(agent))
    asyncio.run(phases.enter(verifier))
    assert len(calls) == 2
    assert all('label=com.docker.compose.project=trial__env' in c for c in calls)
    assert verifier._resource_phase is not agent._resource_phase
    assert not verifier._resource_phase.stopped


@pytest.mark.parametrize('failure', ['container', 'timeout', 'daemon'])
def test_uncertain_or_incomplete_cleanup_is_never_success(tmp_path, monkeypatch, failure):
    def run(command, **kwargs):
        if failure == 'timeout':
            raise subprocess.TimeoutExpired(command, 20)
        if failure == 'daemon':
            raise subprocess.CalledProcessError(1, command)
        return subprocess.CompletedProcess(command, 0, stdout=b'leftover-sidecar\n')
    monkeypatch.setattr(phases.subprocess, 'run', run)
    agent = environment(tmp_path, 'trial__env')
    asyncio.run(phases.enter(agent))
    with pytest.raises(RuntimeError):
        asyncio.run(phases.stopped(agent))
    assert not agent._resource_phase.stopped
    with pytest.raises(RuntimeError):
        asyncio.run(phases.enter(environment(tmp_path, 'trial__verifier__trial')))


def test_late_container_reappearance_blocks_next_phase(tmp_path, monkeypatch):
    responses = iter([b'', b'late-container'])
    monkeypatch.setattr(phases.subprocess, 'run', lambda c, **k:
                        subprocess.CompletedProcess(c, 0, stdout=next(responses)))
    agent = environment(tmp_path, 'trial__env')
    asyncio.run(phases.enter(agent))
    asyncio.run(phases.stopped(agent))
    with pytest.raises(RuntimeError, match='still has containers'):
        asyncio.run(phases.enter(environment(tmp_path, 'trial__verifier__trial')))


def test_download_environment_blocks_start_after_harbor_swallows_stop_error(tmp_path, monkeypatch):
    from cosmosforge.core.images.docker import DownloadEnvironment
    from harbor.environments.docker.docker import DockerEnvironment

    agent = DownloadEnvironment.__new__(DownloadEnvironment)
    agent.trial_paths = SimpleNamespace(trial_dir=tmp_path)
    agent.session_id = 'trial__env'
    agent._sequential_stages = True
    agent._upstream_compose_aliases = []
    async def fail_stop(*args, **kwargs):
        raise RuntimeError('daemon cleanup failed')
    monkeypatch.setattr(DockerEnvironment, 'stop', fail_stop)
    asyncio.run(phases.enter(agent))
    with pytest.raises(RuntimeError, match='daemon cleanup failed'):
        asyncio.run(agent.stop(True))
    verifier = DownloadEnvironment.__new__(DownloadEnvironment)
    verifier.trial_paths = agent.trial_paths
    verifier.session_id = 'trial__verifier__trial'
    verifier._sequential_stages = True
    # No build/start fields exist: the phase fence must run before any build.
    with pytest.raises(RuntimeError, match='did not finish cleanup'):
        asyncio.run(verifier.start())
