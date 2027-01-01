import pytest
import yaml

from cosmosforge.server.queue.admission.compose import footprint


def definition(tmp_path, services):
    (tmp_path / 'docker-compose.yaml').write_text(yaml.safe_dump({'services': services}))
    return tmp_path


def test_tamp_simulator_is_counted_beside_main(tmp_path):
    path = definition(tmp_path, {'main': {}, 'sim': {'cpus': 4, 'mem_limit': '12g'}})
    assert footprint(path, [4, 16384, 10240]) == [8, 28672, 20480]


def test_auxiliary_only_overlay_still_has_harbor_main(tmp_path):
    path = definition(tmp_path, {'evaluator': {'cpus': '${CPUS:-4}',
                                             'mem_limit': '${MEMORY:-4096M}'}})
    assert footprint(path, [2, 2048, 1024]) == [6, 6144, 2048]


def test_missing_limits_reserve_role_defaults(tmp_path):
    path = definition(tmp_path, {'main': {}, 'broker': {}})
    assert footprint(path, [2, 4096, 1024]) == [4, 8192, 2048]


def test_deploy_limits_and_replicas(tmp_path):
    path = definition(tmp_path, {'helper': {'deploy': {'replicas': 3,
        'resources': {'limits': {'cpus': '0.5', 'memory': '512MiB'}}}}})
    assert footprint(path, [2, 4096, 1024]) == [3.5, 5632, 4096]


def test_main_override_does_not_double_count(tmp_path):
    path = definition(tmp_path, {'main': {'cpus': 8, 'mem_limit': '2G'}})
    assert footprint(path, [4, 4096, 1024]) == [8, 4096, 1024]


@pytest.mark.parametrize('memory,expected', [(1048576, 1), ('1G', 1024),
                                            ('1024k', 1), ('1.5GiB', 1536)])
def test_memory_units(tmp_path, memory, expected):
    path = definition(tmp_path, {'helper': {'mem_limit': memory, 'cpus': 1}})
    assert footprint(path, [1, 1024, 1024])[1] == 1024 + expected


@pytest.mark.parametrize('service', [{'cpus': 'nan'}, {'mem_limit': '${UNKNOWN}'},
    {'deploy': {'replicas': 1.5}}, {'extends': {'file': 'other.yml'}}])
def test_unaccountable_definitions_fail_explicitly(tmp_path, service):
    with pytest.raises(ValueError):
        footprint(definition(tmp_path, {'helper': service}), [1, 1024, 1024])


@pytest.mark.parametrize('kind,settings,expected', [
    ('eval', {'local': True}, [11, 34816, 24576]),
    ('eval', {'local': True, 'checks': ['rubrics']}, [2, 4096, 4096]),
    ('eval', {'local': True, 'checks': ['format', 'ngrams', 'rubrics']}, [2, 4096, 4096]),
    ('eval', {'local': True, 'checks': ['oracle-nop', 'rubrics']}, [11, 34816, 24576]),
    ('eval', {'local': True, 'checks': ['oracle-nop']}, [8, 28672, 24576]),
    ('rollout', {'local': True}, [8, 28672, 24576]),
])
def test_submission_counts_separate_verifier_compose(tmp_path, monkeypatch, kind, settings, expected):
    from cosmosforge.server import store
    from cosmosforge.server.queue import capacity

    (tmp_path / 'task.toml').write_text('''version = "1.0"
[environment]
cpus = 4
memory_mb = 16384
storage_mb = 10240
[verifier]
environment_mode = "separate"
[verifier.environment]
cpus = 2
memory_mb = 4096
storage_mb = 2048
''')
    for directory in ('environment', 'tests'):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / 'Dockerfile').write_text('FROM ubuntu:24.04\n')
    definition(tmp_path / 'environment', {'sim': {'cpus': 4, 'mem_limit': '12g'}})
    definition(tmp_path / 'tests', {'helper': {'cpus': 1, 'mem_limit': '2g'}})
    monkeypatch.setenv('COSMOSFORGE_DATABASE_URL', 'test')
    monkeypatch.setattr(store, 'find_task_payload', lambda *args: tmp_path)
    result = capacity.prepare('alice', 'tamp', kind, settings)
    assert result['local_resources'] == expected
