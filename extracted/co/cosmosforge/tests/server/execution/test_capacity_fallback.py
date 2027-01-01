from cosmosforge.server.queue import capacity
from cosmosforge.core.k8s import cluster
from cosmosforge.server.execution import routing


def test_docker_to_k8s_requires_compatible_task_and_owner(tmp_path, monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_DATABASE_URL', 'test')
    guard = tmp_path / 'guard'; guard.touch()
    credentials = tmp_path / 'credentials'; credentials.touch()
    cfg = {'build': {'network_guard': str(guard)}, 'registry': {'owners': {}}}
    monkeypatch.setattr(cluster, 'settings', lambda: cfg)
    monkeypatch.setattr(routing, 'backend_plan', lambda *a, **kw: {'backend': 'k8s'})
    settings = {'checks': ['oracle-nop']}
    assert 'capacity_fallback' not in capacity.prepare('alice', 't', 'eval', settings)
    cfg['registry']['owners']['alice'] = {'prefix': 'users/alice', 'credentials': str(credentials)}
    assert capacity.prepare('alice', 't', 'eval', settings)['capacity_fallback'] == 'k8s'
    monkeypatch.setattr(routing, 'backend_plan', lambda *a, **kw: {'backend': 'docker'})
    assert 'capacity_fallback' not in capacity.prepare('alice', 't', 'eval', settings)


def test_k8s_to_docker_and_sqlite_guard(monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_DATABASE_URL', 'test')
    assert capacity.prepare('alice', 't', 'eval', {'k8s': True})['capacity_fallback'] == 'docker'
    monkeypatch.delenv('COSMOSFORGE_DATABASE_URL')
    assert 'capacity_fallback' not in capacity.prepare('alice', 't', 'eval', {'capacity_fallback': 'k8s'})


def test_controller_admission_reserves_memory(monkeypatch):
    from cosmosforge.server.queue import capacity
    monkeypatch.setattr(capacity.Path, "read_text", lambda self: "MemAvailable: 6291455 kB\n")
    monkeypatch.setattr(capacity.os, "sched_getaffinity", lambda _: set(range(32)))
    monkeypatch.setattr(capacity.os, "getloadavg", lambda: (1, 1, 1))
    assert not capacity.controller_ready()
    monkeypatch.setattr(capacity.Path, "read_text", lambda self: "MemAvailable: 6291456 kB\n")
    assert capacity.controller_ready()
    monkeypatch.setattr(capacity.os, "getloadavg", lambda: (64, 64, 64))
    assert not capacity.controller_ready()
