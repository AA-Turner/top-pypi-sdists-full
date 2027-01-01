import json

import yaml

from cosmosforge.client.local import compose, runtime, settings


def test_compose_preserves_paths_and_isolates_services(tmp_path, monkeypatch):
    root = tmp_path / 'space $value'
    root.mkdir()
    sock = tmp_path / 'docker.sock'
    sock.touch()
    cfg = {'root': str(root), 'socket': str(sock), 'port': 18089,
           'project': 'cf-local-test', 'db_password': 'secret'}
    compose.render(cfg)
    text = (root / 'compose.yaml').read_text()
    assert '$$value' in text
    data = yaml.safe_load(text.replace('$$', '$'))
    services = data['services']
    assert services['api']['ports'] == ['127.0.0.1:18089:18080']
    assert 'ports' not in services['db']
    assert all(v['target'] != '/var/run/docker.sock' for v in services['api']['volumes'])
    assert services['worker']['volumes'][0]['source'] == str(root)
    assert services['worker']['volumes'][0]['target'] == str(root)
    assert services['worker']['pid'] == 'host'
    assert (root / 'runtime/cosmosforge/data/ds.toml').is_file()
    assert (root / 'compose.yaml').stat().st_mode & 0o077 == 0


def test_private_configuration_is_not_world_readable(tmp_path):
    path = tmp_path / 'credentials.json'
    settings.private_json(path, {'key': 'value'})
    assert path.stat().st_mode & 0o077 == 0
    assert json.loads(path.read_text()) == {'key': 'value'}


def test_up_reuses_versioned_image_without_rebuilding(monkeypatch, tmp_path):
    from types import SimpleNamespace

    import httpx
    cfg = {'root': str(tmp_path), 'port': 18089, 'token': 'test',
           'project': 'local-test', 'socket': '/var/run/docker.sock'}
    monkeypatch.setattr(settings, 'read', lambda: cfg)
    monkeypatch.setattr(runtime, 'doctor', lambda: None)
    monkeypatch.setattr(runtime, 'command', lambda *a, **k: '')
    monkeypatch.setattr(compose, 'render', lambda cfg, **options: None)
    monkeypatch.setattr(runtime.subprocess, 'run', lambda *a, **k: SimpleNamespace(returncode=0))
    def disconnected(*a, **k):
        raise httpx.ConnectError('offline')
    monkeypatch.setattr(runtime.httpx, 'get', disconnected)
    calls = []
    monkeypatch.setattr(runtime, 'compose', lambda cfg, *args: calls.append(args))
    runtime.up()
    assert len(calls) == 1
    assert '--no-build' in calls[0]


def test_bootstrap_mirrors_are_opt_in(tmp_path, monkeypatch):
    socket = tmp_path / "docker.sock"
    socket.touch()
    cfg = {"root": str(tmp_path), "socket": str(socket), "port": 18089,
           "project": "cf-local-test", "db_password": "secret"}
    monkeypatch.setenv("COSMOSFORGE_DOCKER_MIRROR", "mirror.example")
    compose.render(cfg, bootstrap_mirrors=True)
    services = yaml.safe_load((tmp_path / "compose.yaml").read_text())["services"]
    assert services["worker"]["build"]["args"]["REGISTRY_PREFIX"] == "mirror.example/library/"
    assert services["db"]["image"] == "mirror.example/library/postgres:17-bookworm"
    compose.render(cfg)
    services = yaml.safe_load((tmp_path / "compose.yaml").read_text())["services"]
    assert services["db"]["image"] == "postgres:17-bookworm"
    assert services["worker"]["build"]["args"] == {}
