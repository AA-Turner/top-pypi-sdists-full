
import pytest
import yaml

from cosmosforge.core.environment.networking import relay


@pytest.mark.parametrize('network', [{}, {'internal': True, 'external': True},
                                     {'internal': True, 'name': 'shared'}])
def test_nonlocal_networks_are_not_rewritten(tmp_path, monkeypatch, network):
    work = tmp_path / 'environment'
    work.mkdir()
    (work / 'docker-compose.yaml').write_text(yaml.safe_dump({
        'services': {'main': {'networks': ['lab']}}, 'networks': {'lab': network}}))
    monkeypatch.setattr(relay, 'relay_image', lambda: pytest.fail('unexpected build'))
    assert relay.inference_relay(tmp_path, tmp_path, 'http://172.17.0.1:1234/v1') == (
        'http://172.17.0.1:1234/v1', None)


def test_relay_preserves_agent_network_and_endpoint_path(tmp_path, monkeypatch):
    work = tmp_path / 'environment'
    work.mkdir()
    original = 'services:\n  main:\n    networks: [lab]\nnetworks:\n  lab: {internal: true}\n'
    (work / 'docker-compose.yaml').write_text(original)
    monkeypatch.setattr(relay, 'relay_image', lambda: 'cached-gost')
    endpoint, path = relay.inference_relay(tmp_path, tmp_path, 'http://172.17.0.1:1234/v1')
    assert endpoint == 'http://cf-inference-relay:18081/v1'
    services = yaml.safe_load(path.read_text())['services']
    assert 'networks' not in services['main']
    assert services[relay.SERVICE]['command'] == ['-L', 'tcp://:18081/172.17.0.1:1234']
    assert services[relay.SERVICE]['cap_drop'] == ['ALL']
    assert (work / 'docker-compose.yaml').read_text() == original
