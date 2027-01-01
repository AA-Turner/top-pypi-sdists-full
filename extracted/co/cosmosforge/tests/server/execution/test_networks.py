import json
from types import SimpleNamespace

from cosmosforge.server.execution import networks


def test_cleanup_only_owned_empty_networks(tmp_path, monkeypatch):
    trial = tmp_path / 'cosmosforge-rollout/trial-1/trial.log'
    trial.parent.mkdir(parents=True)
    trial.touch()
    nets = [
        {'Id': 'legacy', 'Labels': {'com.docker.compose.project': 'trial-1__env'}, 'Containers': {}},
        {'Id': 'owned', 'Labels': {'com.cosmosforge.attempt-root': str(tmp_path)}, 'Containers': {}},
        {'Id': 'busy', 'Labels': {'com.cosmosforge.attempt-root': str(tmp_path)}, 'Containers': {'x': {}}},
        {'Id': 'unrelated', 'Labels': {}, 'Containers': {}},
    ]
    removed = []
    def docker(*args):
        if args[1] == 'ls': return SimpleNamespace(returncode=0, stdout='ids')
        if args[1] == 'inspect': return SimpleNamespace(returncode=0, stdout=json.dumps(nets))
        removed.append(args[-1])
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(networks, '_docker', docker)
    assert not networks.cleanup(tmp_path)
    assert removed == ['legacy', 'owned']


def test_network_overlap_retry_and_restore(tmp_path, monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_NETWORK_POOL', '10.240.0.0/23')
    monkeypatch.delenv('COSMOSFORGE_ATTEMPT_NETWORK', raising=False)
    created = []
    cleaned = []
    def docker(*args):
        created.append(args)
        return SimpleNamespace(returncode=int(len(created) == 1), stderr='Pool overlaps')
    monkeypatch.setattr(networks, '_docker', docker)
    monkeypatch.setattr(networks, 'cleanup', lambda root: cleaned.append(root))
    import os
    with networks.attempt_network(tmp_path):
        assert os.environ['COSMOSFORGE_ATTEMPT_NETWORK'].startswith('cf-')
    assert 'COSMOSFORGE_ATTEMPT_NETWORK' not in os.environ
    assert len(created) == 2
    assert cleaned == [tmp_path]
