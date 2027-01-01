import pytest

from cosmosforge.core.environment.harbor_task import load_task_config, stage_harbor_task
from cosmosforge.core.environment.harbor_timeouts import task_timeouts


def test_missing_agent_timeout_defaults_to_two_hours(tmp_path):
    (tmp_path / "task.toml").write_text('schema_version = "1.4"\n')
    agent, declared, job = task_timeouts(tmp_path, attempts=2)
    assert agent == 7200
    assert not declared
    assert job > 2 * agent


def test_declared_agent_timeout_extends_outer_budget(tmp_path):
    (tmp_path / "task.toml").write_text('schema_version = "1.4"\n'
        '[agent]\ntimeout_sec = 28800\n'
        '[verifier]\ntimeout_sec = 900\n'
        '[verifier.environment]\nbuild_timeout_sec = 1800\n'
        '[environment]\nbuild_timeout_sec = 1800\n')
    agent, declared, job = task_timeouts(tmp_path, attempts=3)
    assert agent == 28800
    assert declared
    assert job > 3 * agent


def test_verifier_dockerfile_build_is_included(tmp_path):
    (tmp_path / "task.toml").write_text('schema_version = "1.4"\n')
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "Dockerfile").write_text("FROM python:3.12-slim\n")
    _, _, job = task_timeouts(tmp_path)
    assert job == 7200 + 600 + 600 + 600 + 900 + 600


def test_negative_timeout_is_rejected(tmp_path):
    (tmp_path / "task.toml").write_text('[agent]\ntimeout_sec = -1\n')
    with pytest.raises(ValueError):
        task_timeouts(tmp_path)


@pytest.mark.parametrize(("verifier_timeout", "expected"), [("", 7200), ("build_timeout_sec = 900\n", 900)])
def test_separate_verifier_inherits_long_build_budget(tmp_path, verifier_timeout, expected):
    original = tmp_path / "original"
    original.mkdir()
    submitted = ('schema_version = "1.4"\n[environment]\nbuild_timeout_sec = 7200\n'
                 '[verifier]\nenvironment_mode = "separate"\n[verifier.environment]\n' + verifier_timeout)
    (original / "task.toml").write_text(submitted)

    staged = stage_harbor_task(original, tmp_path / "staged")
    assert load_task_config(original).verifier.environment.build_timeout_sec == expected
    assert f"build_timeout_sec = {expected}" in (staged / "task.toml").read_text().split("[verifier.environment]")[1]
    assert task_timeouts(staged)[2] == 7200 + 600 + 7200 + expected + 900 + 600
    assert (original / "task.toml").read_text() == submitted


@pytest.mark.parametrize('overrides,expected', [('', (4, 16384, 10240)),
    ('cpus = 2\nmemory_mb = 8192\nstorage_mb = 2048\n', (2, 8192, 2048))])
def test_network_only_verifier_keeps_resource_bounds(tmp_path, overrides, expected):
    from harbor.models.task.config import TaskConfig
    import tomllib

    original = tmp_path / 'original'
    original.mkdir()
    submitted = ('schema_version = "1.4"\n[environment]\n'
        'cpus = 4\nmemory_mb = 16384\nstorage_mb = 10240\nnetwork_mode = "public"\n'
        '[verifier]\nenvironment_mode = "separate"\n'
        '[verifier.environment]\nnetwork_mode = "no-network"\n' + overrides)
    (original / 'task.toml').write_text(submitted)
    staged = stage_harbor_task(original, tmp_path / 'staged')
    # Read through Harbor itself: the persisted execution config must agree
    # with the service loader used by queue resource admission.
    harbor = TaskConfig.model_validate(tomllib.loads((staged / 'task.toml').read_text()))
    service = load_task_config(original)
    for task in (harbor, service):
        env = task.verifier.environment
        assert (env.cpus, env.memory_mb, env.storage_mb) == expected
        assert env.network_mode == 'no-network'
        assert task.environment.network_mode == 'public'
    assert (original / 'task.toml').read_text() == submitted
