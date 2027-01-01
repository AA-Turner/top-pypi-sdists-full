import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from harbor.models.task.verifier_mode import VerifierEnvironmentMode

from cosmosforge.core.rollouts.harbor_runner import AGENT_FAILURE, run_trial


@pytest.mark.parametrize("reason,reward", [
    ("task OOMKilled", 0.75), ("HTTP 500", 0), ("task OOMKilled", None),
])
def test_agent_failure_still_runs_harbor_verification(tmp_path, monkeypatch, reason, reward):
    import harbor.models.task.verifier_mode as modes

    monkeypatch.setattr(modes, "resolve_task_verifier_mode", lambda _: VerifierEnvironmentMode.SEPARATE)
    result = SimpleNamespace(agent_execution=object(), exception_info=None, verifier_result=None)

    async def verify():
        assert trial._collect_artifacts.await_count == 1
        assert trial._stop_agent_environment.await_count == 1
        if reward is not None:
            result.verifier_result = SimpleNamespace(rewards={"reward": reward})

    def record(exc):
        result.exception_info = SimpleNamespace(exception_type=type(exc).__name__, exception_message=str(exc))

    trial = SimpleNamespace(
        task=SimpleNamespace(config=object()), paths=SimpleNamespace(trial_dir=tmp_path),
        result=result, logger=Mock(), _record_exception=record,
        _run_agent=AsyncMock(side_effect=RuntimeError(reason)),
        _upload_agent_logs=AsyncMock(side_effect=RuntimeError("logs unavailable")),
        _collect_artifacts=AsyncMock(), _stop_agent_environment=AsyncMock(), _run_verifier=verify,
    )
    asyncio.run(run_trial(trial))
    assert json.loads((tmp_path / AGENT_FAILURE).read_text())["message"] == reason
    assert (result.exception_info is None) == (reward is not None)
    assert (result.verifier_result.rewards["reward"] if result.verifier_result else None) == reward


@pytest.mark.parametrize("label", [None, "Harbor", "Harbor retry"])
def test_rollout_timeout_preserves_command_and_backend_policy(tmp_path, monkeypatch, label):
    import subprocess

    from cosmosforge.core.rollouts.harbor_runner import command, run_job

    path = tmp_path / "job.yaml"
    args = command(path, tmp_path)

    def timeout(actual, **options):
        assert actual == args
        assert options["timeout"] == 15
        raise subprocess.TimeoutExpired(actual, 15)

    monkeypatch.setattr(subprocess, "run", timeout)
    if label is None:
        with pytest.raises(subprocess.TimeoutExpired):
            run_job(path, {}, 15)
    else:
        result = run_job(path, {}, 15, timeout_label=label)
        assert result.args == args
        assert result.returncode == 124
        assert result.stderr == f"{label} timed out after 15s"
