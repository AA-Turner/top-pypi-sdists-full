import threading

import pytest


@pytest.fixture(autouse=True)
def healthy_controller(monkeypatch):
    monkeypatch.setattr(consumer.capacity, "controller_ready", lambda: True)

from psycopg import OperationalError

from cosmosforge.server.execution import consumer


def test_worker_finishes_claimed_task_after_drain(monkeypatch):
    stop = threading.Event()
    claims, finishes = [], []
    job = {"run_id": "run-example", "task_id": "example", "attempt_id": "attempt",
           "settings": {}}

    def claim():
        claims.append(job)
        return job

    def execute(claimed, settings):
        assert claimed == job
        stop.set()
        return {"passed": True}, None

    monkeypatch.setattr(consumer.job_queue, "try_claim", claim)
    monkeypatch.setattr(consumer, "run_isolated", execute)
    monkeypatch.setattr(consumer.job_queue, "finish",
                        lambda *args, **kwargs: finishes.append((args, kwargs)))
    consumer._worker(stop, threading.Lock())
    assert claims == [job]
    assert finishes == [(("run-example", "example"), {"report": {"passed": True},
                                                       "attempt_id": "attempt"})]


def test_queue_outage_retries_saving_original_result(monkeypatch):
    job = {"run_id": "run-example", "task_id": "example"}
    writes = []

    def finish(*args, **kwargs):
        writes.append(kwargs)
        if len(writes) == 1:
            raise OperationalError("too many clients")

    monkeypatch.setattr(consumer.job_queue, "connection_errors", (OperationalError,))
    monkeypatch.setattr(consumer.job_queue, "finish", finish)
    monkeypatch.setattr(consumer.time, "sleep", lambda _: None)
    consumer._finish(job, "attempt", report={"passed": True})
    assert writes == [{"attempt_id": "attempt", "report": {"passed": True}}] * 2


def test_local_review_preserves_attempt_path_and_model_options(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cosmosforge import config

    stop, writes, observed = threading.Event(), [], {}
    job = {"run_id": "run-local", "task_id": "folder/task", "owner": "alice",
           "kind": "eval", "settings": '{"checks":["format"],"mirrors":false,"harness":"codex","model":"deepseek-flash"}'}
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(consumer.job_queue, "try_claim", lambda: job)
    monkeypatch.setattr(consumer.store, "find_task_payload", lambda *args: tmp_path / "payload")

    def evaluate(task_id, payload, artifacts, checks, **options):
        observed.update(task_id=task_id, payload=payload, artifacts=artifacts, checks=checks, **options)
        stop.set()
        return SimpleNamespace(to_json=lambda: '{"passed":true}')

    monkeypatch.setattr(consumer.task_runner, "evaluate_task", evaluate)
    monkeypatch.setattr(consumer.job_queue, "finish", lambda *args, **kwargs: writes.append(kwargs))
    consumer._worker(stop, threading.Lock())
    assert observed == {
        "task_id": "folder/task", "payload": tmp_path / "payload",
        "artifacts": tmp_path / "run-local/harbor/folder__task/local",
        "checks": ["format"], "mirrors": False, "harness": "codex", "model": "deepseek-flash",
    }
    assert writes == [{"attempt_id": None, "report": {"passed": True}}]


def test_local_rollout_keeps_historical_models_and_artifact_layout(tmp_path, monkeypatch):
    from cosmosforge import config

    stop, writes, observed = threading.Event(), [], {}
    job = {"run_id": "run-local", "task_id": "folder/task", "owner": "alice",
           "kind": "rollout", "settings": '{"n":2,"mirrors":false,"harness":"codex","model":"deepseek-flash"}'}
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(consumer.job_queue, "try_claim", lambda: job)
    monkeypatch.setattr(consumer.store, "find_task_payload", lambda *args: tmp_path / "payload")

    def rollout(task_id, payload, artifacts, n, **options):
        observed.update(task_id=task_id, payload=payload, artifacts=artifacts, n=n, **options)
        stop.set()
        return {"passed": True, "kind": "rollout"}

    monkeypatch.setattr(consumer.task_runner, "run_rollout", rollout)
    monkeypatch.setattr(consumer.job_queue, "finish", lambda *args, **kwargs: writes.append(kwargs))
    consumer._worker(stop, threading.Lock())
    assert observed == {
        "task_id": "folder/task", "payload": tmp_path / "payload",
        "artifacts": tmp_path / "run-local/harbor/folder__task",
        "n": 2, "mirrors": False, "harness": "codex", "model": "deepseek-flash", "reserve_retry": None,
    }
    assert writes == [{"attempt_id": None, "report": {"passed": True, "kind": "rollout"}}]


def test_pool_timeout_retries_original_result(monkeypatch):
    from psycopg_pool import PoolTimeout
    writes = []
    def finish(*args, **kwargs):
        writes.append(kwargs)
        if len(writes) == 1:
            raise PoolTimeout("pool busy")
    monkeypatch.setattr(consumer.job_queue, "connection_errors", (OperationalError, PoolTimeout))
    monkeypatch.setattr(consumer.job_queue, "finish", finish)
    monkeypatch.setattr(consumer.time, "sleep", lambda _: None)
    consumer._finish({"run_id": "run-example", "task_id": "example"}, "attempt", report={"reward": 1})
    assert writes == [{"attempt_id": "attempt", "report": {"reward": 1}}] * 2
