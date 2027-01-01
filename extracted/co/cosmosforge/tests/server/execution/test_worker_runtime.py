from cosmosforge import config
from cosmosforge.server.execution import worker_runtime
import json
import subprocess
import sys

import pytest
from psycopg import OperationalError


def test_format_only_attempt_needs_no_docker(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    def unexpected_docker(*args, **kwargs):
        raise AssertionError("Docker should not be queried without Harbor artifacts")
    monkeypatch.setattr(worker_runtime.subprocess, "run", unexpected_docker)
    assert worker_runtime.active_resources("run-format", "task", "attempt") is False


def test_completed_attempt_keeps_result_when_docker_lookup_times_out(tmp_path, monkeypatch):
    from cosmosforge.server.queue import job_queue

    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    key = ("run-review", "task", "attempt")
    worker_runtime.attempt_root(*key).mkdir(parents=True)
    monkeypatch.setattr(worker_runtime, "_attempt_process_groups", lambda *args: set())
    monkeypatch.setattr(job_queue, "attach_runner", lambda *args: True)
    monkeypatch.setattr(job_queue, "poll_cancellation", lambda *args: False)
    result_path = worker_runtime.task_runner.result_path(*key)

    class ExitedRunner:
        pid = 1
        returncode = 0

        def poll(self):
            return self.returncode

    def timeout(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(worker_runtime.subprocess, "run", timeout)

    def popen(*args, **kwargs):
        result_path.write_text('{"report":{"passed":false}}')
        return ExitedRunner()

    monkeypatch.setattr(worker_runtime.subprocess, "Popen", popen)
    job = dict(zip(("run_id", "task_id", "attempt_id"), key), owner="alice", kind="eval")
    with pytest.raises(worker_runtime.UnfencedAttempt):
        worker_runtime.run_isolated(job, {})
    assert json.loads(result_path.read_text()) == {"report": {"passed": False}}


@pytest.mark.parametrize("cancelled", [False, True])
def test_runner_survives_queue_outage_and_honors_recovered_cancellation(
        tmp_path, monkeypatch, cancelled):
    from cosmosforge.server.queue import job_queue

    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    key = ("run-rollout", "task", "attempt")
    job = dict(zip(("run_id", "task_id", "attempt_id"), key), owner="alice", kind="rollout")
    polls, checks, stops = iter([None, None, 0]), iter([OperationalError(), cancelled]), []

    class Runner:
        pid = 1

        def poll(self):
            return next(polls)

        def wait(self, timeout):
            return 0

    def popen(*args, **kwargs):
        worker_runtime.task_runner.result_path(*key).write_text('{"report":{"passed":true}}')
        agent.mkdir(parents=True)
        (agent / "claude-code.partial.jsonl").write_text("temporary")
        (agent / "trajectory.json").write_text(
            '{"steps":[{"step_id":1,"source":"agent","message":"done"}]}')
        return Runner()

    def check(*args):
        result = next(checks)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(worker_runtime.subprocess, "Popen", popen)
    monkeypatch.setattr(worker_runtime.time, "sleep", lambda _: None)
    monkeypatch.setattr(worker_runtime, "active_resources", lambda *args: False)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args, **kwargs: stops.append(args) or True)
    monkeypatch.setattr(job_queue, "connection_errors", (OperationalError,))
    monkeypatch.setattr(job_queue, "attach_runner", lambda *args: True)
    monkeypatch.setattr(job_queue, "poll_cancellation", check)
    agent = worker_runtime.attempt_root(*key) / "cosmosforge-rollout" / "trial" / "agent"
    result = worker_runtime.run_isolated(job, {"k8s": True})
    assert result == ((None, "cancelled by user") if cancelled else ({"passed": True}, None))
    assert stops == ([key] if cancelled else [])
    assert list(agent.iterdir()) == [agent / "trajectory.json"]


@pytest.mark.parametrize('module', ['cosmosforge.server.task_runner',
                                    'cosmosforge.server.execution.task_runner'])
def test_recovery_recognizes_old_and_new_runner_names(tmp_path, monkeypatch, module):
    monkeypatch.setattr(config, 'RUNS_DIR', tmp_path)
    root = worker_runtime.attempt_root('run', 'task', 'attempt')
    spec = json.dumps({'run_id': 'run', 'task_id': 'task', 'attempt_id': 'attempt'})
    process = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)',
                                module, spec], start_new_session=True)
    try:
        assert process.pid in worker_runtime._attempt_process_groups(root, 'attempt')
        assert process.pid not in worker_runtime._attempt_process_groups(root, 'other')
    finally:
        process.terminate()
        process.wait(timeout=5)
