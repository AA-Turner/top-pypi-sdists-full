from types import SimpleNamespace
import subprocess
import copy
from pathlib import Path

import pytest
import yaml

from cosmosforge.core.k8s.capacity_wait import check_wait
from cosmosforge.core.rollouts import retry
from cosmosforge.core import rollout


@pytest.mark.parametrize("exception,reward,should_retry", [
    ("AgentTimeoutError", 0.0, False),
    ("AgentTimeoutError", 1.0, False),
    ("AgentTimeoutError", None, True),
    ("AgentTimeoutError", float("nan"), True),
    ("UnknownApiError", 0.0, False),
    ("UnknownApiError", None, True),
    ("RuntimeError", 0.0, True),
])
def test_agent_timeout_with_verifier_reward_finishes_trial(
    tmp_path, monkeypatch, exception, reward, should_retry,
):
    from harbor.models.trial.result import TrialResult

    job = tmp_path / "rollout" / "trial"
    job.mkdir(parents=True)
    (job / "result.json").write_text("{}")
    monkeypatch.setattr(TrialResult, "model_validate_json", lambda _: SimpleNamespace(
        exception_info=SimpleNamespace(exception_type=exception, exception_message="agent error"),
        verifier_result=SimpleNamespace(rewards={"reward": reward}) if reward is not None else None,
        agent_result=None,
    ))
    reservations = []

    def reject_retry(limit):
        reservations.append(limit)
        return False

    result = retry.recover("task", tmp_path, 1, {"harness": "pi", "model": "qwen4-35b"},
                           {"job_name": "rollout"}, SimpleNamespace(returncode=0, stderr=""),
                           99, reserve_retry=reject_retry)
    assert bool(reservations) is should_retry
    assert bool(result["error"]) is should_retry
    if not should_retry:
        assert result["mean_at_n"] == reward
        diagnostic = "agent_timeout" if exception == "AgentTimeoutError" else "agent_error"
        assert exception in result["trials"][0][diagnostic]


def report(rewards):
    return {'trials': [{'index': i, 'reward': r, 'error': 'network' if r is None else None,
                        'trace': None} for i, r in enumerate(rewards, 1)],
            'error': 'network' if None in rewards else None}


def test_partial_rerolls_keep_rewards_and_use_a_separate_budget(tmp_path, monkeypatch):
    initial = report([1, None])
    partial = report([0])
    for trial in (initial['trials'][0], partial['trials'][0]):
        trial['agent_usage'] = {'partial': True}
    # The ordinary retry runs between the first and second partial rerolls.
    responses = iter([initial, partial, report([1]), *[copy.deepcopy(partial) for _ in range(3)]])
    monkeypatch.setattr(rollout, 'rollout_result', lambda *args: next(responses))
    proc = SimpleNamespace(returncode=0, stderr='')
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: proc)
    result = retry.recover('task', tmp_path, 2, {}, {'job_name': 'rollout'}, proc, 99)
    assert result['partial_retries_used'] == 4
    assert result['retries_used'] == 1
    assert [t['reward'] for t in result['trials']] == [0, 1]
    assert [a['reward'] for a in result['trials'][0]['attempts']] == [1, 0, 0, 0, 0]
    assert result['mean_at_n'] == .5


@pytest.mark.parametrize('initial,replacements,expected,calls', [
    ([0, 1], [], [0, 1], 0),
    ([0, None, 1], [0], [0, 0, 1], 1),
    ([None, None, 1], [1, 0], [1, 0, 1], 2),
    ([None, None, None], [1, 1], [1, 1, None], 2),
    ([None], [None, None], [None], 2),
    ([None], [None, 1], [1], 2),
])
def test_shared_budget_and_no_reward_cherry_picking(tmp_path, monkeypatch, initial, replacements, expected, calls):
    responses = [report(initial)] + [report([r]) for r in replacements]
    monkeypatch.setattr(rollout, 'rollout_result', lambda *a: copy.deepcopy(responses.pop(0)))
    executed = []
    def run(command, **kwargs):
        import yaml
        payload = yaml.safe_load(__import__('pathlib').Path(command[command.index('-c')+1]).read_text())
        executed.append(payload)
        return SimpleNamespace(returncode=0, stderr='')
    monkeypatch.setattr(subprocess, 'run', run)
    result = retry.recover('task', tmp_path, len(initial), {}, {'job_name': 'cosmosforge-rollout', 'n_attempts': len(initial)},
                           SimpleNamespace(returncode=0, stderr=''), 99)
    assert len(executed) == calls
    assert all(p['n_attempts'] == 1 for p in executed)
    assert [t['reward'] for t in result['trials']] == expected
    assert result['retries_used'] == calls
    assert sum(len(t['attempts'])-1 for t in result['trials']) == calls
    assert result['retrying_trial'] is None
    if None not in expected:
        assert result['error'] is None
        assert result['mean_at_n'] == sum(expected)/len(expected)
    else:
        assert result['error']
        assert result['mean_at_n'] is None


@pytest.mark.parametrize('capacity', ['available', 'before-agent', 'after-agent'])
def test_k8s_retry_uses_its_own_capacity_state(tmp_path, monkeypatch, capacity):
    initial = report([None])
    initial['trials'][0].update(error='model HTTP 500', trace='original-trace')
    replacement = report([1] if capacity == 'available' else [None])
    responses = iter([initial, replacement])
    monkeypatch.setattr(rollout, 'rollout_result', lambda *args: next(responses))
    (tmp_path / 'agent-started').touch()
    reservations = []

    def run(command, **kwargs):
        retry_config = yaml.safe_load(Path(command[command.index('-c') + 1]).read_text())
        env = retry_config['environment']['kwargs']
        retry_path = Path(env['capacity_path'])
        assert env['wait_for_retry_capacity'] and retry_path != tmp_path
        if capacity != 'available':
            (retry_path / 'capacity-wait').write_text('reserved')
        if capacity == 'after-agent':
            (retry_path / 'agent-started').touch()
        return SimpleNamespace(returncode=int(capacity != 'available'), stderr='')

    def reserve(limit):
        reservations.append(limit)
        return True

    def release():
        reservations.pop()
        return True

    monkeypatch.setattr(subprocess, 'run', run)
    result = retry.recover('task', tmp_path, 1, {}, {
        'job_name': 'cosmosforge-rollout', 'environment': {'kwargs': {'capacity_path': str(tmp_path)}},
    }, SimpleNamespace(returncode=1, stderr=''), 99, reserve_retry=reserve,
        release_retry=release, capacity_check=check_wait)
    assert len(result['trials'][0]['attempts']) == 2
    assert result['retries_used'] == len(reservations)
    if capacity == 'available':
        assert result['best_at_n'] == 1
    elif capacity == 'before-agent':
        assert not reservations
        assert 'before the retry agent started' in result['error']
        assert 'model HTTP 500' in result['error']
        assert result['trials'][0]['trace'] == 'original-trace'
    else:
        assert reservations
        assert 'after the agent started' in result['error']


def test_cuda_rejection_does_not_consume_retry_budget(tmp_path, monkeypatch):
    from cosmosforge.core.images.policy.gpu import MESSAGE
    initial = report([None])
    initial['trials'][0]['error'] = MESSAGE
    monkeypatch.setattr(rollout, 'rollout_result', lambda *args: initial)
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: pytest.fail('CUDA retry'))
    result = retry.recover('task', tmp_path, 1, {}, {'job_name': 'cosmosforge-rollout'},
                           SimpleNamespace(returncode=1, stderr=''), 99,
                           reserve_retry=lambda *a: pytest.fail('CUDA reservation'))
    assert result['trials'][0]['error'] == MESSAGE


def test_dependency_failure_does_not_consume_retry_budget(tmp_path, monkeypatch):
    initial = report([None])
    message = "BuildDependencyError: Missing Python module 'requests'."
    initial["trials"][0]["error"] = message
    monkeypatch.setattr(rollout, "rollout_result", lambda *args: initial)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("unexpected retry"))
    result = retry.recover("task", tmp_path, 1, {}, {"job_name": "cosmosforge-rollout"},
                           SimpleNamespace(returncode=1, stderr=""), 99)
    assert result["retries_used"] == 0
    assert message in result["error"]


@pytest.mark.parametrize("implicit", [False, True])
def test_ephemeral_storage_retry_only_increases_platform_default(tmp_path, monkeypatch, implicit):
    import yaml
    from pathlib import Path

    detail = 'DownloadVerifierDirError (Evicted: Pod ephemeral local storage usage exceeds the total limit of containers 1Gi.)'
    first = {"index": 1, "reward": None, "error": detail,
             **({"retry_verifier_storage_mb": 2048} if implicit else {})}
    responses = iter(({"trials": [first]}, {"trials": [{"index": 1, "reward": 1, "error": None}]}))
    monkeypatch.setattr(rollout, "rollout_result", lambda *args: next(responses))

    def run(command, **kwargs):
        assert implicit
        config = yaml.safe_load(Path(command[command.index("-c") + 1]).read_text())
        assert config["environment"]["kwargs"]["verifier_storage_mb"] == 2048
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    report = retry.recover("task", tmp_path, 1, {}, {
        "job_name": "first", "environment": {"kwargs": {}}},
        SimpleNamespace(returncode=1, stderr=""), 10)
    assert report["retries_used"] == int(implicit)
    assert report["error"] is None if implicit else "ephemeral storage limit" in report["error"]
