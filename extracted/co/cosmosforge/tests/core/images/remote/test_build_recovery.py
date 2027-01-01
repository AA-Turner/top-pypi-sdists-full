import subprocess
from types import SimpleNamespace

import pytest

from cosmosforge.core.images import builder, tasks
from cosmosforge.core.images.policy.recovery import ImageInfrastructureError
from cosmosforge.core.images.remote.health import require_capacity
from cosmosforge.core.k8s.capacity_wait import CapacityWait
from cosmosforge.core.k8s.review import _retry_check


def test_remote_connection_loss_retries_inside_original_budget(tmp_path, monkeypatch):
    calls = []
    elapsed = [0]
    monkeypatch.setattr(builder, 'monotonic', lambda: elapsed[0])
    monkeypatch.setattr(builder, 'sleep', lambda delay: elapsed.__setitem__(0, elapsed[0] + delay))
    def run(args, log, stream, *, timeout, env):
        calls.append(timeout)
        elapsed[0] += 5
        if len(calls) == 1:
            stream.write(b'ERROR: failed to build: rpc error: code = Canceled desc = grpc: the client connection is closing\n')
            return SimpleNamespace(returncode=130)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(builder, 'monitored_run', run)
    builder.run(['docker', 'build', '.'], tmp_path / 'build.log', timeout=30)
    assert calls == [30, 24]


def test_permanent_build_error_is_not_retried(tmp_path, monkeypatch):
    calls = []
    def run(args, log, stream, **kwargs):
        calls.append(args)
        stream.write(b'ERROR: process pip install invalid-package exit code: 1\n')
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(builder, 'monitored_run', run)
    with pytest.raises(RuntimeError, match='Environment preparation failed'):
        builder.run(['docker', 'build', '.'], tmp_path / 'build.log')
    assert len(calls) == 1


def test_builder_outage_requeues_review_without_consuming_review_retries(tmp_path, monkeypatch):
    calls = []
    def prepare(*args, **kwargs):
        calls.append(True)
        raise ImageInfrastructureError('builder connection unavailable')
    monkeypatch.setattr(tasks, '_prepare', prepare)
    with pytest.raises(CapacityWait, match='builder'):
        _retry_check(tmp_path, 'oracle-nop', {}, lambda output: tasks.prepare({}, 'jiangdazhi', tmp_path, output))
    assert len(calls) == 1
    assert 'connection unavailable' in (tmp_path / 'oracle-nop/builder-unavailable.log').read_text()


@pytest.mark.parametrize('status', [
    {'docker_active': False, 'memory_available_bytes': 8 * 1024**3, 'disks': {'/mnt/hot': {'available_bytes': 80 * 1024**3}}},
    {'docker_active': True, 'memory_available_bytes': 1024**3, 'disks': {'/mnt/hot': {'available_bytes': 80 * 1024**3}}},
    {'docker_active': True, 'memory_available_bytes': 8 * 1024**3, 'disks': {'/mnt/hot': {'available_bytes': 1024**3}}},
])
def test_unhealthy_remote_builder_waits_before_building(monkeypatch, status):
    import json
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kw: SimpleNamespace(stdout=json.dumps(status)))
    with pytest.raises(ImageInfrastructureError):
        require_capacity({'health_command': ['operator-builder-health']})


def test_sustained_transport_failure_is_distinct_from_task_failure(tmp_path, monkeypatch):
    calls = []
    def run(args, log, stream, **kwargs):
        calls.append(True)
        stream.write(b'ERROR: failed to build: error reading server preface: use of closed network connection\n')
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(builder, 'monitored_run', run)
    monkeypatch.setattr(builder, 'sleep', lambda _: None)
    with pytest.raises(ImageInfrastructureError):
        builder.run(['docker', 'build', '.'], tmp_path / 'build.log')
    assert len(calls) == 3
