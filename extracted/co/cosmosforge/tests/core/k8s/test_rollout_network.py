import pytest

from cosmosforge.core.environment.harbor_task import load_task_config, stage_harbor_task
from cosmosforge.core.k8s.rollout_network import network_fallback_reason


@pytest.mark.parametrize(
    ("policy", "expected"),
    [
        ("public", "public task network access"),
        ("no-network", "cannot enforce the task agent 'no-network'"),
        ("allowlist", "cannot enforce the task agent 'allowlist'"),
    ],
)
def test_k8s_routes_unenforceable_agent_policies_to_docker(tmp_path, policy, expected):
    source = tmp_path / "upload"
    source.mkdir()
    submitted = f'[environment]\nnetwork_mode = "{policy}"\n'
    (source / "task.toml").write_text(submitted)
    assert expected in network_fallback_reason(load_task_config(source))
    staged = stage_harbor_task(source, tmp_path / "run" / "task")
    assert (staged / "task.toml").read_text() == submitted
    assert (source / "task.toml").read_text() == submitted


def test_route_reason_names_actual_network_mode(tmp_path):
    source = tmp_path / "task"
    source.mkdir()
    (source / "task.toml").write_text(
        '[environment]\nnetwork_mode="allowlist"\nallowed_hosts=["example.com"]\n'
    )
    assert "allowlist" in network_fallback_reason(load_task_config(source))


def test_ack_review_keeps_offline_support_without_routing_offline_rollouts(tmp_path):
    (tmp_path / "task.toml").write_text('[environment]\nnetwork_mode = "no-network"\n')
    task = load_task_config(tmp_path)
    proxy = "http://ack-proxy:3128"

    assert network_fallback_reason(task, public_proxy=proxy, review=True) is None
    assert "local model bridge" in network_fallback_reason(task, public_proxy=proxy)


@pytest.mark.parametrize("extra", ["", '[agent]\nnetwork_mode="public"\n',
                                  '[verifier.environment]\nnetwork_mode="public"\n'])
def test_only_fully_offline_tasks_use_model_firewall(tmp_path, extra):
    (tmp_path / "task.toml").write_text('[environment]\nnetwork_mode="no-network"\n' + extra)
    task = load_task_config(tmp_path)
    assert (network_fallback_reason(task, offline_model_egress=True) is None) == (not extra)


def test_temporary_override_preserves_upload_and_verifier(tmp_path):
    from cosmosforge.core.k8s.rollout_network import override_transform, override_eligible
    source = tmp_path / 'source'
    source.mkdir()
    original = ('[environment]\nnetwork_mode="no-network"\n'
                '[agent]\nnetwork_mode="no-network"\n'
                '[verifier]\nenvironment_mode="separate"\n'
                '[verifier.environment]\nnetwork_mode="no-network"\n')
    (source / 'task.toml').write_text(original)
    task = load_task_config(source)
    assert override_eligible(task)
    assert network_fallback_reason(task, public_proxy='http://proxy', override_no_network=True) is None
    assert network_fallback_reason(task, public_proxy='http://proxy') is not None
    staged = stage_harbor_task(source, tmp_path / 'copy', transform=override_transform)
    changed = load_task_config(staged)
    assert changed.environment.network_mode == 'public'
    assert changed.agent.network_mode == 'public'
    assert changed.verifier.environment.network_mode == 'no-network'
    assert (source / 'task.toml').read_text() == original


def test_shared_offline_verifier_is_not_silently_relaxed(tmp_path):
    from cosmosforge.core.k8s.rollout_network import override_eligible
    (tmp_path / 'task.toml').write_text('[environment]\nnetwork_mode="no-network"\n'
                                        '[verifier]\nenvironment_mode="shared"\n')
    task = load_task_config(tmp_path)
    assert not override_eligible(task)
    assert network_fallback_reason(task, public_proxy='http://proxy', override_no_network=True)
