import json
import os
from pathlib import Path

import pytest
import toml
import yaml

from cosmosforge.core.environment.download_proxy import download_proxy, proxy_env
from cosmosforge.core.environment.mirror_task import stage_task


def test_private_docker_config_preserves_auth_and_restores_on_error(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_DOWNLOAD_PROXY", "http://proxy.test:3128")
    source = tmp_path / 'docker'
    source.mkdir()
    original = {'auths': {'registry.test': {'auth': 'secret'}},
                'proxies': {'tcp://daemon:2376': {'httpProxy': 'old'}}}
    (source / 'config.json').write_text(json.dumps(original))
    (source / 'contexts').mkdir()
    monkeypatch.setenv('DOCKER_CONFIG', str(source))
    with pytest.raises(RuntimeError):
        with download_proxy():
            temporary = Path(os.environ['DOCKER_CONFIG'])
            config = json.loads((temporary / 'config.json').read_text())
            assert config['auths'] == original['auths']
            assert config['proxies']['default'] == config['proxies']['tcp://daemon:2376']
            assert config['proxies']['default']['httpsProxy'] == proxy_env()['HTTPS_PROXY']
            assert (temporary / 'contexts').resolve() == source / 'contexts'
            assert (temporary / 'config.json').stat().st_mode & 0o777 == 0o600
            raise RuntimeError()
    assert not temporary.exists()
    assert os.environ['DOCKER_CONFIG'] == str(source)
    assert json.loads((source / 'config.json').read_text()) == original


def test_stage_preserves_sources_and_isolation_and_proxies_all_services(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_DOWNLOAD_PROXY", "http://proxy.test:3128")
    source = tmp_path / 'task'
    (source / 'environment').mkdir(parents=True)
    dockerfile = 'FROM ubuntu:24.04\nRUN curl https://huggingface.co/example\n'
    (source / 'environment/Dockerfile').write_text(dockerfile)
    original = {'environment': {'docker_image': 'ubuntu:24.04'},
                'verifier': {'environment': {'docker_image': 'python:3.12',
                                             'network_mode': 'no-network'}}}
    (source / 'task.toml').write_text(toml.dumps(original))
    compose = {'services': {'main': {'build': '.'}, 'helper': {
        'build': {'context': 'helper', 'args': ['KEEP=yes', 'HTTP_PROXY=old']},
        'environment': ['KEEP=yes', 'HTTPS_PROXY=old']}}}
    (source / 'environment/compose.yaml').write_text(yaml.safe_dump(compose))
    staged = stage_task(source, tmp_path / 'staged', mirrors=False)
    config = toml.loads((staged / 'task.toml').read_text())
    assert config['verifier']['environment']['network_mode'] == 'no-network'
    assert config['verifier']['environment']['env']['HTTPS_PROXY'] == proxy_env()['HTTPS_PROXY']
    assert config['environment']['docker_image'] == 'ubuntu:24.04'
    assert (staged / 'environment/Dockerfile').read_text() == dockerfile
    assert toml.loads((source / 'task.toml').read_text()) == original
    services = yaml.safe_load((staged / 'environment/compose.yaml').read_text())['services']
    for service in services.values():
        assert service['environment']['HTTPS_PROXY'] == proxy_env()['HTTPS_PROXY']
        assert service['build']['args']['http_proxy'] == proxy_env()['HTTP_PROXY']
    assert services['helper']['environment']['KEEP'] == 'yes'
    assert services['helper']['build']['args']['KEEP'] == 'yes'


def test_proxy_can_be_disabled(monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_DOWNLOAD_PROXY', '')
    assert proxy_env() == {}
    before = os.environ.get('DOCKER_CONFIG')
    with download_proxy():
        assert os.environ.get('DOCKER_CONFIG') == before
