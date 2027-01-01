"""Integration tests for the optional transactional PostgreSQL scheduler."""

from __future__ import annotations

import json
import os
import shutil
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from pathlib import Path

import pytest
from psycopg.conninfo import conninfo_to_dict

from cosmosforge import config
from cosmosforge.server.queue import postgres_queue, sqlite_queue
from cosmosforge.server.execution import worker_runtime
from cosmosforge.server.views.user_status import status


def _claim_once(limits: tuple[int, int]) -> dict | None:
    return postgres_queue.claim(*limits)


def test_compose_sidecar_memory_blocks_claim_before_host_overcommit(pg_queue, tmp_path, monkeypatch):
    from cosmosforge.server import store
    from cosmosforge.server.queue import capacity

    task = tmp_path / 'compose-task'
    (task / 'environment').mkdir(parents=True)
    (task / 'task.toml').write_text('''version = "1.0"
[environment]
cpus = 4
memory_mb = 16384
storage_mb = 10240
''')
    (task / 'environment' / 'Dockerfile').write_text('FROM ubuntu:24.04\n')
    (task / 'environment' / 'docker-compose.yaml').write_text(
        'services:\n  sim:\n    cpus: 4\n    mem_limit: 12g\n')
    monkeypatch.setattr(store, 'find_task_payload', lambda *args: task)
    monkeypatch.setattr(capacity, 'local_budget', lambda: (16, 40000, 20000, 100000))
    pg_queue.submit('compose-run', 'alice', ['task'], 'eval', {'local': True})
    assert pg_queue.claim() is None  # Main fits, but main plus simulator does not.
    monkeypatch.setattr(capacity, 'local_budget', lambda: (16, 40000, 40000, 100000))
    job = pg_queue.claim()
    assert job['run_id'] == 'compose-run'
    assert job['settings']['local_resources'] == [8, 28672, 20480]


def _old_worker(action, job=None):
    os.environ["COSMOSFORGE_WORKER_GENERATION"] = "old"
    if action == "status":
        return postgres_queue.worker_status()
    if action == "finish":
        args = (job["run_id"], job["task_id"], job["attempt_id"])
        assert postgres_queue.heartbeat(*args)
        return postgres_queue.finish(*args[:2], attempt_id=args[2], report={"passed": True})
    return postgres_queue.try_claim()


@pytest.fixture
def pg_queue(tmp_path: Path, monkeypatch):
    from cosmosforge.server.queue import capacity

    # Scheduler-count tests isolate host resources; resource admission tests
    # explicitly replace this with a constrained real-world budget.
    monkeypatch.setattr(capacity, "local_budget", lambda: (4096, 2**30, 2**30, 2**30))
    dsn = os.environ.get("COSMOSFORGE_TEST_PG_DSN")
    if not dsn:
        pytest.skip("set COSMOSFORGE_TEST_PG_DSN for PostgreSQL integration tests")
    if conninfo_to_dict(dsn).get("dbname") != "cosmosforge_queue_test":
        pytest.fail("integration tests require the isolated cosmosforge_queue_test database")
    monkeypatch.setenv("COSMOSFORGE_DATABASE_URL", dsn)
    monkeypatch.setenv("COSMOSFORGE_ROOT", str(tmp_path))
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(postgres_queue, "DOCKER_START_INTERVAL_SECONDS", 0)
    monkeypatch.setattr(postgres_queue, "K8S_START_WINDOW_SECONDS", 0)
    postgres_queue.initialize()
    with postgres_queue._connect() as db:
        db.execute("TRUNCATE cf_jobs, cf_user_capacity, cf_docker_dispatch")
        db.execute("UPDATE cf_capacity SET active=0 WHERE id=1")
        db.execute("UPDATE cf_scheduler SET last_owner='' WHERE id=1")
        db.execute("UPDATE cf_worker_dispatch SET generation='default' WHERE id=1")
    monkeypatch.delenv("COSMOSFORGE_WORKER_GENERATION", raising=False)
    yield postgres_queue


def test_k8s_start_window_is_host_scoped_and_survives_cutover(pg_queue, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setattr(pg_queue, "K8S_START_WINDOW_SECONDS", 30)
    monkeypatch.setattr(pg_queue, "K8S_START_LIMIT", 3)
    pg_queue.submit("burst", "alice", [f"task-{i}" for i in range(10)], "eval", {"k8s": True})
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [j for j in pool.map(lambda _: pg_queue.claim(), range(10)) if j]
    assert len(jobs) == 3
    pg_queue.activate_workers("next", expected="default")
    monkeypatch.setenv("COSMOSFORGE_WORKER_GENERATION", "next")
    pg_queue.submit("other", "bob", ["task"], "rollout", {"k8s": True})
    assert pg_queue.try_claim() is None
    pg_queue.submit("local", "bob", ["task"], "eval", {"local": True})
    assert pg_queue.claim()["run_id"] == "local"
    with monkeypatch.context() as remote:
        remote.setattr(pg_queue.socket, "gethostname", lambda: "second-host")
        assert pg_queue.claim()["settings"]["k8s"]
    assert pg_queue.claim() is None
    with pg_queue._connect() as db:
        db.execute("UPDATE cf_jobs SET claimed_at=now()-interval '31 seconds' WHERE attempt_id=%s",
                   (jobs[0]["attempt_id"],))
    assert pg_queue.claim()["settings"]["k8s"]
    assert pg_queue.claim() is None
    assert pg_queue.finish(jobs[1]["run_id"], jobs[1]["task_id"],
                           attempt_id=jobs[1]["attempt_id"], report={"passed": True})
    assert pg_queue.claim()["settings"]["k8s"]


def test_switch_worker_generation_without_interrupting_a_running_attempt(pg_queue, monkeypatch):
    pg_queue.activate_workers("old", expected="default")
    pg_queue.submit("run-old", "alice", ["task"], "eval", {})
    with ProcessPoolExecutor(max_workers=1) as pool:
        old_job = pool.submit(_old_worker, "claim").result(timeout=10)
        monkeypatch.setenv("COSMOSFORGE_WORKER_GENERATION", "new")
        pg_queue.submit("run-queued", "alice", ["task"], "eval", {})
        assert pg_queue.try_claim() is None
        assert not pg_queue.worker_status()["claiming"]

        pg_queue.activate_workers("new", expected="old")
        with pytest.raises(ValueError, match="no longer"):
            pg_queue.activate_workers("wrong", expected="old")
        assert pool.submit(_old_worker, "status").result(timeout=10) == {
            "generation": "old", "active_generation": "new", "claiming": False, "running": 1,
        }
        pg_queue.submit("run-new", "alice", ["task"], "eval", {})
        assert pool.submit(_old_worker, "claim").result(timeout=10) is None
        assert pg_queue.claim()["run_id"] == "run-queued"
        assert pg_queue.claim()["run_id"] == "run-new"

        assert pool.submit(_old_worker, "finish", old_job).result(timeout=10)
        assert pool.submit(_old_worker, "status").result(timeout=10)["running"] == 0
        assert pg_queue.snapshot("run-old")["passed"] is True

        pg_queue.activate_workers("old", expected="new")
        pg_queue.submit("run-rollback", "alice", ["task"], "eval", {})
        assert pg_queue.try_claim() is None
        assert pool.submit(_old_worker, "claim").result(timeout=10)["run_id"] == "run-rollback"


def test_burst_of_100_reviews_and_100_rollouts_is_bounded_and_drains(pg_queue, tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    (tmp_path / "scheduler.json").write_text(json.dumps({
        "priority_users": [], "users": {},
        "pools": {"docker": {"global": 4, "default_user": 4},
                  "k8s": {"global": 16, "default_user": 16}},
        "rollout": {"global": 8, "per_user": 8},
    }))
    jobs = [(f"burst-{kind}-{i}", kind, i) for kind in ("eval", "rollout") for i in range(100)]
    def submit(item):
        run, kind, i = item
        pg_queue.submit(run, f"owner-{i % 5}", ["task"], kind,
                        {"k8s": True, "checks": ["oracle-nop"], "n": 1})
    completed = set()
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(submit, jobs))
        while len(completed) < 200:
            batch = [job for job in pool.map(lambda _: pg_queue.claim(), range(32)) if job]
            assert batch and len(batch) <= 20
            settings = [job["settings"] if isinstance(job["settings"], dict)
                        else json.loads(job["settings"]) for job in batch]
            assert sum(bool(item.get("k8s")) for item in settings) <= 16
            assert sum(not item.get("k8s") for item in settings) <= 4
            assert sum(job["kind"] == "rollout" for job in batch) <= 8
            for job in batch:
                key = (job["run_id"], job["task_id"])
                assert key not in completed
                assert pg_queue.finish(*key, attempt_id=job["attempt_id"], report={"passed": True})
                completed.add(key)
    assert len(completed) == 200
    assert pg_queue.claim() is None
    with pg_queue._connect() as db:
        assert db.execute("SELECT count(*) AS n FROM cf_jobs WHERE state='done'").fetchone()["n"] == 200
        assert db.execute("SELECT active FROM cf_capacity WHERE id=1").fetchone()["active"] == 0


def test_rollout_caps_span_backends_and_allow_reviews(pg_queue, tmp_path):
    policy = {
        "priority_users": ["alice"],
        "pools": {backend: {"global": 8, "default_user": 8} for backend in ("docker", "k8s")},
        "users": {},
        "rollout": {"global": 3, "per_user": 2},
    }
    (tmp_path / "scheduler.json").write_text(json.dumps(policy))
    pg_queue.submit("alice-docker", "alice", ["task"], "rollout", {"n": 2})
    first, second = (pg_queue.claim() for _ in range(2))
    assert [job["run_id"] for job in (first, second)] == ["alice-docker", "alice-docker"]
    pg_queue.submit("alice-k8s", "alice", ["task"], "rollout", {"k8s": True})
    pg_queue.submit("bob-k8s", "bob", ["task"], "rollout", {"n": 2, "k8s": True})
    pg_queue.submit("alice-review", "alice", ["task"], "eval", {"k8s": True})

    assert pg_queue.claim()["run_id"] == "alice-review"
    assert pg_queue.claim()["run_id"] == "bob-k8s"
    assert pg_queue.claim() is None
    pg_queue.submit("bob-review", "bob", ["task"], "eval", {"k8s": True})
    assert pg_queue.claim()["run_id"] == "bob-review"
    pg_queue.finish(first["run_id"], first["task_id"], attempt_id=first["attempt_id"],
                    report={"passed": True})
    assert pg_queue.claim()["run_id"] == "alice-k8s"
    assert pg_queue.claim() is None


@pytest.mark.parametrize("backend", ["postgres", "sqlite"])
def test_qwen_rollouts_skip_rollout_caps_but_use_backend_slots(
        backend, request, tmp_path, monkeypatch):
    if backend == "postgres":
        queue = request.getfixturevalue("pg_queue")
    else:
        queue = sqlite_queue
        monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    (tmp_path / "scheduler.json").write_text(json.dumps({
        "priority_users": [],
        "users": {},
        "pools": {"docker": {"global": 2, "default_user": 2},
                  "k8s": {"global": 2, "default_user": 2}},
        "rollout": {"global": 2, "per_user": 1},
    }))
    queue.submit("qwen-first", "alice", ["task"], "rollout", {"model": "qwen4-35b"})
    assert queue.claim()["run_id"] == "qwen-first"

    queue.submit("alice-counted", "alice", ["task"], "rollout", {"k8s": True})
    assert queue.claim()["run_id"] == "alice-counted"
    queue.submit("alice-blocked", "alice", ["task"], "rollout", {"k8s": True})
    assert queue.claim() is None

    queue.submit("bob-counted", "bob", ["task"], "rollout", {})
    assert queue.claim()["run_id"] == "bob-counted"
    queue.submit("charlie-blocked", "charlie", ["task"], "rollout", {"k8s": True})
    assert queue.claim() is None

    queue.submit("qwen-docker-full", "alice", ["task"], "rollout", {"model": "qwen4-35b"})
    assert queue.claim() is None
    queue.submit("qwen-ack", "alice", ["task"], "rollout", {
        "model": "qwen4-35b", "k8s": True,
    })
    assert queue.claim()["run_id"] == "qwen-ack"
    assert queue.claim() is None


def test_manual_retry_queues_only_selected_failed_trial(pg_queue, monkeypatch):
    from cosmosforge.server import api, store
    from cosmosforge.server.execution.manual_retry import retry_trial
    from cosmosforge.server.storage import admission, usage

    run_id, task_id = "run-retry-source", "batch/task"
    provenance = [{"task_id": task_id, "upload": {"uploaded_at": "original"}}]
    monkeypatch.setattr(admission, "provenance", lambda *_: provenance)
    monkeypatch.setattr(usage, "reserve", lambda *_, **__: None)
    monkeypatch.setattr(api, "job_queue", pg_queue)
    monkeypatch.setattr(api, "_submission_tasks", lambda *_: [task_id])
    monkeypatch.setattr(api, "backend_plan", lambda *_, **__: {"backend": "k8s"})
    monkeypatch.setattr(api, "_require_k8s", lambda **_: None)
    store.save_run_meta(run_id, {"kind": "rollout", "user": "alice", "task_provenance": provenance})
    pg_queue.submit(run_id, "alice", [task_id], "rollout",
                    {"n": 2, "k8s": True, "harness": "claude-code", "model": "kimi-k3.1-pro"})
    first, second = pg_queue.claim(), pg_queue.claim()
    assert first["settings"]["trial_index"] == 1
    assert second["settings"]["trial_index"] == 2
    for job, trial in ((first, {"index": 1, "reward": 0.0}),
                       (second, {"index": 1, "reward": None, "error": "task container missing"})):
        pg_queue.finish(run_id, job["task_id"], attempt_id=job["attempt_id"],
                        report={"kind": "rollout", "trials": [trial], "error": trial.get("error")})
    with pytest.raises(ValueError, match="failed execution report"):
        retry_trial(run_id, task_id, 1)
    original = pg_queue.snapshot(run_id)
    result = retry_trial(run_id, task_id, 2)
    assert retry_trial(run_id, task_id, 2)["run_id"] == result["run_id"]
    assert pg_queue.snapshot(run_id) == original
    claimed = pg_queue.claim()
    assert claimed["run_id"] == result["run_id"]
    assert claimed["owner"] == "alice"
    assert claimed["settings"]["n"] == 1
    assert claimed["settings"]["k8s"]
    assert "capacity_fallback" not in claimed["settings"]
    assert store.load_run_meta(result["run_id"])["manual_retry_of"] == {
        "run_id": run_id, "task_id": task_id, "trial_index": 2,
    }


def test_planned_restart_preserves_queue_results_and_retry_budget(pg_queue, monkeypatch):
    pg_queue.submit("run-restart", "alice", ["finished", "interrupted", "waiting"], "eval", {})
    first, second = (pg_queue.claim(2, 2) for _ in range(2))
    path = worker_runtime.task_runner.result_path("run-restart", "finished", first["attempt_id"])
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"report": {"passed": True}}))
    with pytest.raises(ValueError, match="stopped local process"):
        pg_queue.recover_stopped_worker(os.getpid())
    with pg_queue._connect() as db:
        db.execute("UPDATE cf_jobs SET retries=%s WHERE state='running'", (pg_queue.MAX_RETRIES,))
    monkeypatch.setattr(pg_queue, "_worker_alive", lambda *args: False)
    monkeypatch.setattr(worker_runtime, "active_resources", lambda *args: False)
    monkeypatch.setattr(worker_runtime, "cleanup_networks", lambda _: True)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: False)
    assert pg_queue.recover_stopped_worker(os.getpid()) == 2
    assert pg_queue.reconcile_expired() == 1
    assert pg_queue.counts() == (1, 1)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: True)
    assert pg_queue.reconcile_expired() == 1
    assert pg_queue.counts() == (2, 0)
    resumed = pg_queue.claim(2, 2)
    assert resumed["task_id"] == "interrupted"
    assert resumed["attempt_id"] != second["attempt_id"]
    assert resumed["retries"] == pg_queue.MAX_RETRIES
    assert pg_queue.claim(2, 2)["task_id"] == "waiting"
    assert pg_queue.snapshot("run-restart")["completed"] == 1


def test_status_uses_actual_backend_and_shared_capacity(pg_queue, monkeypatch):
    from cosmosforge.server.queue import limits

    policy = limits.policy(1, 1)
    monkeypatch.setattr(limits, "policy", lambda *args: policy)
    pg_queue.submit("run-docker", "bob", ["example"], "eval", {})
    assert pg_queue.claim()["run_id"] == "run-docker"
    pg_queue.submit("run-mixed", "alice", ["batch/a", "batch/b"], "rollout",
                    {"k8s": True, "n": 1, "task_backends": {"batch/b": {"backend": "docker"}}})
    running = pg_queue.claim()
    assert running["task_id"] == "batch/a"
    data = status("alice")
    assert data["backends"]["docker"]["slots"] == {
        "used": 0, "limit": 1, "global_used": 1, "global_limit": 1,
        "global_free": 0, "available": 0}
    assert data["backends"]["docker"]["runs"]["queued"] == 1
    assert data["backends"]["k8s"]["runs"]["running"] == 1
    assert [run["run_id"] for run in data["active_runs"]] == ["run-mixed"]
    assert pg_queue.finish("run-mixed", "batch/a", attempt_id=running["attempt_id"], error="test error")
    assert status("alice")["backends"]["k8s"]["runs"]["error"] == 1


def test_parallel_claims_respect_global_and_user_caps(pg_queue):
    for user in ("alice", "bob", "carol", "dave", "erin", "frank"):
        pg_queue.submit(f"run-{user}", user, [f"task-{i:02d}" for i in range(20)],
                        "eval", {"checks": ["oracle-nop"]})
    with ProcessPoolExecutor(max_workers=12) as pool:
        claims = list(pool.map(_claim_once, [(20, 4)] * 35))
    running = [job for job in claims if job]
    assert len(running) == 20
    assert len({(job["run_id"], job["task_id"]) for job in running}) == 20
    assert max(sum(job["owner"] == user for job in running)
               for user in ("alice", "bob", "carol", "dave", "erin", "frank")) <= 4
    assert pg_queue.counts() == (100, 20)
    for job in running:
        assert pg_queue.finish(job["run_id"], job["task_id"],
                               attempt_id=job["attempt_id"], report={"passed": True})
    assert pg_queue.counts() == (100, 0)


def test_worker_skips_busy_claim_lock_and_can_claim_after_release(pg_queue, monkeypatch):
    pg_queue.submit("run-1", "alice", ["task-a"], "eval", {})
    with pg_queue._connect() as lock:
        lock.execute("SELECT active FROM cf_capacity WHERE id=1 FOR UPDATE")
        with pg_queue._connect() as contender:
            contender.execute("SET LOCAL lock_timeout = '750ms'")
            with monkeypatch.context() as patch:
                patch.setattr(pg_queue, "_connect", lambda: nullcontext(contender))
                assert pg_queue.try_claim() is None
    assert pg_queue.counts() == (1, 0)
    assert pg_queue.try_claim()["task_id"] == "task-a"


def test_rollout_concurrency_limits_one_run_only(pg_queue):
    pg_queue.submit("run-limited", "alice", ["a", "b", "c"], "rollout",
                    {"n": 2, "concurrency": 1})
    pg_queue.submit("run-other", "alice", ["x"], "eval", {"checks": ["format"]})
    first = pg_queue.claim(4, 4)
    second = pg_queue.claim(4, 4)
    assert (first["run_id"], second["run_id"]) == ("run-limited", "run-other")
    assert pg_queue.claim(4, 4) is None
    assert pg_queue.finish(first["run_id"], first["task_id"],
                           attempt_id=first["attempt_id"], report={"passed": True})
    assert pg_queue.claim(4, 4)["run_id"] == "run-limited"


def test_round_robin_and_attempt_fencing(pg_queue):
    for user in ("alice", "bob", "carol"):
        pg_queue.submit(f"run-{user}", user, [f"task-{i}" for i in range(5)],
                        "eval", {"checks": ["oracle-nop"]})
    claims = [pg_queue.claim(3, 2) for _ in range(3)]
    assert [job["owner"] for job in claims] == ["alice", "bob", "carol"]
    assert pg_queue.claim(3, 2) is None
    first = claims[0]
    assert pg_queue.heartbeat(first["run_id"], first["task_id"], first["attempt_id"])
    assert not pg_queue.finish(first["run_id"], first["task_id"],
                               attempt_id="00000000-0000-0000-0000-000000000000",
                               report={"passed": True})
    assert pg_queue.counts() == (12, 3)
    assert pg_queue.finish(first["run_id"], first["task_id"],
                           attempt_id=first["attempt_id"], report={"passed": False})
    assert not pg_queue.finish(first["run_id"], first["task_id"],
                               attempt_id=first["attempt_id"], report={"passed": True})
    assert pg_queue.counts() == (12, 2)
    assert pg_queue.snapshot(first["run_id"], include_report=False)["completed"] == 1


def test_sqlite_migration_keeps_reports_and_rejects_active_jobs(pg_queue):
    sqlite_queue.submit("run-old", "alice", ["task-a", "task-b"],
                        "eval", {"checks": ["oracle-nop"]})
    first = sqlite_queue.claim(2, 2)
    sqlite_queue.finish(first["run_id"], first["task_id"],
                        report={"task_id": "task-a", "passed": True})
    assert pg_queue.migrate_sqlite() == 2
    assert pg_queue.migrate_sqlite() == 0
    snapshot = pg_queue.snapshot("run-old")
    assert snapshot["completed"] == 1 and snapshot["queued"] == 1
    assert snapshot["report"] == {
        "tasks": [{"task_id": "task-a", "passed": True}], "passed": None, "errors": []}
    assert pg_queue.snapshot("run-old", include_report=False)["report"] is None
    assert pg_queue.claim(2, 2)["task_id"] == "task-b"


def test_sqlite_migration_refuses_running_job(pg_queue):
    sqlite_queue.submit("run-active", "alice", ["task"], "eval", {})
    assert sqlite_queue.claim(1, 1)
    with pytest.raises(RuntimeError, match="running jobs"):
        pg_queue.migrate_sqlite()
    assert pg_queue.counts() == (0, 0)


def test_reconcile_releases_only_fenced_expired_attempt(pg_queue, monkeypatch):
    pg_queue.submit("run-lost", "alice", ["task"], "eval", {})
    job = pg_queue.claim(1, 1)
    with pg_queue._connect() as db:
        db.execute("""UPDATE cf_jobs SET lease_expires_at=now()-interval '1 minute'
            WHERE run_id='run-lost'""")
    monkeypatch.setattr(pg_queue, "_worker_alive", lambda pid, tid, host: False)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: False)
    assert pg_queue.reconcile_expired() == 0
    assert pg_queue.expired_count() == 1
    assert pg_queue.counts() == (0, 1)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: True)
    assert pg_queue.reconcile_expired() == 1
    assert pg_queue.reconcile_expired() == 0
    assert pg_queue.counts() == (1, 0)
    assert pg_queue.snapshot("run-lost")["state"] == "queued"
    assert not pg_queue.finish("run-lost", "task", attempt_id=job["attempt_id"],
                               report={"passed": True})
    retried = pg_queue.claim(1, 1)
    assert retried["attempt_id"] != job["attempt_id"]
    assert pg_queue.finish("run-lost", "task", attempt_id=retried["attempt_id"],
                           report={"passed": True})
    assert pg_queue.counts() == (0, 0)


def test_reconcile_persists_finished_attempt_with_live_worker_thread(pg_queue, monkeypatch):
    pg_queue.submit("run-finished", "alice", ["task"], "rollout", {"n": 1})
    job = pg_queue.claim(1, 1)
    result_path = worker_runtime.task_runner.result_path(
        job["run_id"], job["task_id"], job["attempt_id"])
    result_path.parent.mkdir(parents=True)
    result_path.write_text(json.dumps({"report": {"passed": False, "trials": [
        {"reward": 0.0, "error": None}]}}))
    with pg_queue._connect() as db:
        db.execute("""UPDATE cf_jobs SET lease_expires_at=now()-interval '1 minute'
            WHERE run_id='run-finished'""")
    monkeypatch.setattr(pg_queue, "_worker_alive", lambda *args: True)
    monkeypatch.setattr(worker_runtime, "active_resources", lambda *args: False)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: (
        pytest.fail("Completed attempt must not be stopped")))
    assert pg_queue.reconcile_expired() == 1
    assert pg_queue.expired_count() == 0
    assert pg_queue.counts() == (0, 0)
    report = pg_queue.snapshot("run-finished")["report"]
    assert report["trials"] == [{"reward": 0.0, "error": None}]


def test_reconcile_reuses_report_after_docker_recovers(pg_queue, monkeypatch):
    from cosmosforge.server.execution import recovery
    monkeypatch.setattr(recovery, "preserve", lambda root: True)
    pg_queue.submit("run-review", "alice", ["task"], "eval", {})
    job = pg_queue.claim(1, 1)
    result_path = worker_runtime.task_runner.result_path("run-review", "task", job["attempt_id"])
    result_path.parent.mkdir(parents=True)
    result_path.write_text(json.dumps({"report": {"passed": False, "checks": []}}))
    with pg_queue._connect() as db:
        db.execute("UPDATE cf_jobs SET lease_expires_at=now()-interval '1 minute'")

    monkeypatch.setattr(pg_queue, "_worker_alive", lambda *args: False)
    monkeypatch.setattr(worker_runtime, "active_resources", lambda *args: None)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: False)
    assert pg_queue.reconcile_expired() == 0
    assert pg_queue.counts() == (0, 1)

    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: True)
    assert pg_queue.reconcile_expired() == 1
    assert pg_queue.counts() == (0, 0)
    snapshot = pg_queue.snapshot("run-review")
    assert snapshot["error"] == 0 and snapshot["completed"] == 1
    assert snapshot["report"] == {"passed": False, "checks": []}


def test_reconcile_cleans_completed_attempt_even_when_pool_thread_is_reused(pg_queue, monkeypatch):
    from cosmosforge.server.execution import recovery
    pg_queue.submit("run-orphan", "alice", ["task"], "rollout", {"n": 1})
    job = pg_queue.claim()
    key = ("run-orphan", "task", job["attempt_id"])
    result = worker_runtime.task_runner.result_path(*key)
    result.parent.mkdir(parents=True)
    report = {"kind": "rollout", "passed": False, "trials": [{"reward": 0, "trace": "saved"}]}
    result.write_text(json.dumps({"report": report}))
    with pg_queue._connect() as db:
        db.execute("UPDATE cf_jobs SET lease_expires_at=now()-interval '1 minute'")
    events = []
    monkeypatch.setattr(pg_queue, "_worker_alive", lambda *args: True)
    monkeypatch.setattr(worker_runtime, "active_resources", lambda *args: True)
    monkeypatch.setattr(worker_runtime, "_attempt_process_groups", lambda *args: set())
    monkeypatch.setattr(recovery, "preserve", lambda root: events.append("preserve") or False)
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: events.append("stop") or True)
    assert pg_queue.reconcile_expired() == 0
    assert events == ["preserve"]
    events.clear()
    monkeypatch.setattr(recovery, "preserve", lambda root: events.append("preserve") or True)
    assert pg_queue.reconcile_expired() == 1
    assert events == ["preserve", "stop"]
    assert pg_queue.snapshot("run-orphan")["report"] == report


def test_reconcile_exhausted_retry_becomes_error(pg_queue, monkeypatch):
    pg_queue.submit("run-exhausted", "alice", ["task"], "eval", {})
    pg_queue.claim(1, 1)
    with pg_queue._connect() as db:
        db.execute("""UPDATE cf_jobs SET retries=1, worker_pid=999999999,
            lease_expires_at=now()-interval '1 minute'
            WHERE run_id='run-exhausted'""")
    monkeypatch.setattr(worker_runtime, "stop_attempt", lambda *args: True)
    assert pg_queue.reconcile_expired() == 1
    snapshot = pg_queue.snapshot("run-exhausted")
    assert snapshot["state"] == "done" and snapshot["error"] == 1
    assert pg_queue.counts() == (0, 0)


def test_cancel_queued_and_running_jobs(pg_queue):
    pg_queue.submit("run-cancel", "alice", ["a", "b", "c"], "eval", {})
    active = pg_queue.claim(1, 1)
    result = pg_queue.cancel_run("run-cancel", "alice")
    assert result == {"cancelled": 2, "stopping": 1, "state": "cancelling", "cancel_requested": True}
    assert pg_queue.snapshot("run-cancel")["state"] == "cancelling"
    assert pg_queue.cancellation_requested("run-cancel", active["task_id"],
                                           active["attempt_id"])
    assert pg_queue.finish("run-cancel", active["task_id"],
                           attempt_id=active["attempt_id"], error="cancelled by user")
    snapshot = pg_queue.snapshot("run-cancel")
    assert snapshot["state"] == "cancelled"
    assert snapshot["cancelled"] == 3
    assert pg_queue.counts() == (0, 0)


def test_worker_poll_reads_all_pending_cancellations(pg_queue, monkeypatch):
    monkeypatch.setattr(pg_queue, "_cancel_poll_due", 0)
    monkeypatch.setattr(pg_queue, "_cancel_keys", frozenset())
    pg_queue.submit("run-batch-cancel", "alice", ["a", "b", "c"], "eval", {})
    jobs = [pg_queue.claim() for _ in range(3)]
    pg_queue.cancel_run("run-batch-cancel", "alice")
    assert pg_queue.poll_cancellation("run-batch-cancel", "a", jobs[0]["attempt_id"])
    original = pg_queue._connect
    with monkeypatch.context() as patch:
        def unexpected_connection():
            pytest.fail("one poll should serve all attempts in this worker")

        patch.setattr(pg_queue, "_connect", unexpected_connection)
        patch.setattr(pg_queue, "_cancel_poll_due", float("inf"))
        assert pg_queue.poll_cancellation("run-batch-cancel", "b", jobs[1]["attempt_id"])
        assert not pg_queue.poll_cancellation("run-batch-cancel", "c", jobs[0]["attempt_id"])
    assert pg_queue._connect is original


def test_isolated_runner_reports_format_check(pg_queue):
    source = Path(__file__).resolve().parents[2] / "workspace" / "hello-task"
    task = config.SERVER_ROOT / "users/alice/folders/default/tasks/hello-task/task"
    shutil.copytree(source, task)
    pg_queue.submit("run-isolated", "alice", ["default/hello-task"],
                    "eval", {"checks": ["format"]})
    job = pg_queue.claim(1, 1)
    report, error = worker_runtime.run_isolated(job, {"checks": ["format"]})
    assert error is None
    assert report["checks"][0]["status"] == "passed"
    assert pg_queue.finish(job["run_id"], job["task_id"],
                           attempt_id=job["attempt_id"], report=report)
    assert pg_queue.snapshot("run-isolated")["passed"]


def test_parallel_backend_pools_and_released_capacity(pg_queue):
    from collections import Counter

    for k8s in (False, True):
        for owner in ("jiangdazhi", "alice", "bob", "carol", "dave"):
            pg_queue.submit(f"run-{k8s}-{owner}", owner,
                            [str(i) for i in range(40)], "eval",
                            {"k8s": True} if k8s else {})
    with ProcessPoolExecutor(max_workers=12) as pool:
        active = [job for job in pool.map(_claim_once, [(30, 10)] * 110) if job]
    counts = Counter((bool(job["settings"].get("k8s")), job["owner"]) for job in active)
    assert len(active) == 110
    assert counts[False, "jiangdazhi"] == 30
    assert counts[True, "jiangdazhi"] == 40
    assert sum(n for (k8s, _), n in counts.items() if k8s) == 80
    assert all(n <= 10 for (k8s, owner), n in counts.items() if not k8s and owner != "jiangdazhi")
    released = next(job for job in active if job["settings"].get("k8s"))
    assert pg_queue.finish(released["run_id"], released["task_id"],
                           attempt_id=released["attempt_id"], error="test failure")
    assert pg_queue.claim(30, 10)["settings"]["k8s"]
    assert pg_queue.claim(30, 10)["settings"]["k8s"]


@pytest.mark.parametrize("k8s", [False, True])
def test_rollout_window_persists_trials_and_refills(pg_queue, k8s):
    from cosmosforge.server.queue.rollout_trials import release_retry, reserve_retry

    pg_queue.submit("run-window", "alice", ["folder/task"], "rollout", {"n": 6, "k8s": k8s})
    first = [pg_queue.claim() for _ in range(4)]
    assert [job["settings"]["trial_index"] for job in first] == [1, 2, 3, 4]
    assert pg_queue.claim() is None
    assert status("alice")["backends"]["k8s" if k8s else "docker"]["slots"]["used"] == 4
    for job in first[:2]:
        assert reserve_retry("run-window", job["task_id"], job["attempt_id"], "folder/task", 2)
    assert not reserve_retry("run-window", first[2]["task_id"], first[2]["attempt_id"], "folder/task", 2)
    job = first[1]
    assert not release_retry("run-window", job["task_id"], first[0]["attempt_id"], "folder/task")
    assert release_retry("run-window", job["task_id"], job["attempt_id"], "folder/task")
    assert not release_retry("run-window", job["task_id"], job["attempt_id"], "folder/task")
    assert reserve_retry("run-window", job["task_id"], job["attempt_id"], "folder/task", 2)
    for active in first:
        assert reserve_retry("run-window", active["task_id"], active["attempt_id"], "folder/task",
                             4, truncated=True)
    assert not reserve_retry("run-window", job["task_id"], job["attempt_id"], "folder/task",
                             4, truncated=True)
    assert release_retry("run-window", job["task_id"], job["attempt_id"], "folder/task", truncated=True)

    def finish(job, reward):
        assert pg_queue.finish("run-window", job["task_id"], attempt_id=job["attempt_id"],
                               report={"kind": "rollout", "passed": reward == 1,
                                       "trials": [{"index": 1, "reward": reward}]})

    finish(first[2], 1)
    partial = pg_queue.snapshot("run-window")
    assert partial["report"]["tasks"][0]["trials"][0]["index"] == 3
    fifth = pg_queue.claim()
    assert fifth["settings"]["trial_index"] == 5
    assert pg_queue.claim() is None
    finish(first[0], 0)
    sixth = pg_queue.claim()
    assert sixth["settings"]["trial_index"] == 6
    for job in [first[1], first[3], fifth, sixth]:
        finish(job, 0)
    final = pg_queue.snapshot("run-window")
    assert final["completed"] == 6 and final["passed"]
    assert [trial["index"] for trial in final["report"]["trials"]] == list(range(1, 7))
    assert final["report"]["mean_at_n"] == 1 / 6
    assert final["report"]["retries_used"] == 2
    assert final["report"]["partial_retries_used"] == 3


@pytest.mark.parametrize("k8s", [False, True])
def test_folder_rollout_has_a_window_for_each_task(pg_queue, k8s):
    pg_queue.submit("run-folder", "alice", ["folder/a", "folder/b"], "rollout", {
        "k8s": k8s, "n": 6,
    })
    claimed = [pg_queue.claim() for _ in range(8)]
    assert [(job["settings"]["rollout_task_id"], job["settings"]["trial_index"])
            for job in claimed] == [(task, index) for task in ("folder/a", "folder/b")
                                    for index in range(1, 5)]
    assert pg_queue.claim() is None
    first = claimed[0]
    assert pg_queue.finish(first["run_id"], first["task_id"],
                           attempt_id=first["attempt_id"], error="trial failed")
    next_trial = pg_queue.claim()["settings"]
    assert (next_trial["rollout_task_id"], next_trial["trial_index"]) == ("folder/a", 5)
    assert pg_queue.claim() is None


def test_mixed_folder_counts_trials_and_keeps_docker_fallback_reason(pg_queue):
    pg_queue.submit("run-mixed", "alice", ["folder/a", "folder/b"], "rollout", {
        "k8s": True, "n": 4, "task_backends": {"folder/b": {
            "backend": "docker", "requested_backend": "k8s", "fallback_reason": "Docker required",
        }},
    })
    jobs = [pg_queue.claim() for _ in range(8)]
    assert pg_queue.claim() is None
    for job in jobs:
        fails = job["settings"]["rollout_task_id"] == "folder/b" and job["settings"]["trial_index"] == 2
        pg_queue.finish("run-mixed", job["task_id"], attempt_id=job["attempt_id"],
                        report=None if fails else {"passed": True, "trials": [{"reward": 1}]},
                        error="failed" if fails else None)
    result = pg_queue.snapshot("run-mixed")
    assert (result["total"], result["completed"], result["error"]) == (8, 7, 1)
    docker = next(task for task in result["report"]["tasks"] if task["task_id"] == "folder/b")
    assert docker["backend"] == "docker" and docker["fallback_reason"] == "Docker required"
    assert [trial["reward"] for trial in docker["trials"]] == [1, None, 1, 1]


def test_explicit_run_cap_still_applies_across_tasks(pg_queue):
    pg_queue.submit("run-capped", "alice", ["folder/a", "folder/b"], "rollout", {
        "k8s": True, "n": 6, "concurrency": 5,
    })
    claimed = [pg_queue.claim()["settings"]["rollout_task_id"] for _ in range(5)]
    assert claimed == ["folder/a"] * 4 + ["folder/b"]
    assert pg_queue.claim() is None


@pytest.mark.parametrize("reason", ["nodes", "quota", "builder"])
def test_capacity_wait_requeues_then_falls_back_only_for_node_shortage(pg_queue, monkeypatch, reason):
    from cosmosforge.server.queue import capacity

    monkeypatch.setattr(capacity, "prepare", lambda owner, task, kind, settings: {
        **settings, "capacity_fallback": "docker", "local_resources": [2, 2048, 1024]})
    monkeypatch.setattr(capacity, "docker_fallback_enabled", lambda: True)
    monkeypatch.setattr(capacity, "local_budget", lambda: (4, 8192, 1024, 8192))
    pg_queue.submit("run-capacity-wait", "alice", ["folder/task"], "rollout",
                    {"k8s": True, "n": 2})
    jobs = [pg_queue.claim() for _ in range(2)]
    job = jobs[0]
    key = (job["run_id"], job["task_id"], job["attempt_id"])
    assert pg_queue.defer_capacity(*key, reason)
    assert not pg_queue.defer_capacity(*key, reason)
    assert pg_queue.claim() is None
    queued = pg_queue.snapshot(job["run_id"])
    assert queued["queued"] == 1 and queued["error"] == 0
    monkeypatch.setattr(capacity, "local_budget", lambda: (4, 8192, 8192, 8192))
    if reason != "nodes":
        assert pg_queue.claim() is None
        with pg_queue._connect() as db:
            db.execute("""UPDATE cf_jobs SET settings=settings-'capacity_retry_at'
                WHERE run_id=%s AND task_id=%s""", key[:2])
    claimed = pg_queue.claim()
    assert claimed["task_id"] == key[1] and claimed["attempt_id"] != key[2]
    assert claimed["settings"]["trial_index"] == 1
    assert claimed["settings"]["k8s"] is (reason != "nodes")
    assert claimed["retries"] == 0 and "trial_retries" not in claimed["settings"]


def test_mixed_submission_claims_actual_backend_pools(pg_queue):
    pg_queue.submit('run-mixed', 'alice', ['kube', 'fallback'], 'rollout', {
        'n': 1, 'k8s': True, 'task_backends': {
            'kube': {'backend': 'k8s'},
            'fallback': {'backend': 'docker', 'fallback_reason': 'requires Compose'},
        }})
    with pg_queue._connect() as db:
        rows = list(db.execute('SELECT task_id, settings, ordinal FROM cf_jobs ORDER BY ordinal'))
    assert [row['settings']['k8s'] for row in rows] == [True, False]
    assert [row['ordinal'] for row in rows] == [0, 1]
    jobs = [pg_queue.claim(), pg_queue.claim()]
    assert {job['settings']['backend'] for job in jobs} == {'docker', 'k8s'}
    assert all('task_backends' not in job['settings'] for job in jobs)


def test_rollout_report_error_is_counted_and_report_retained(pg_queue):
    pg_queue.submit('run-broken', 'alice', ['task'], 'rollout', {})
    job = pg_queue.claim(2, 2)
    report = {'kind': 'rollout', 'task_id': 'task', 'passed': False,
              'error': 'Verifier execution failed', 'trials': [{'reward': None}]}
    assert pg_queue.finish('run-broken', 'task', attempt_id=job['attempt_id'], report=report)
    status = pg_queue.snapshot('run-broken')
    assert status['error'] == 1 and status['completed'] == 0
    assert status['report']['tasks'][0] == report


@pytest.mark.parametrize('preferred', [False, True])
def test_capacity_fallback_is_atomic_and_preserves_limit(pg_queue, monkeypatch, preferred):
    from cosmosforge.server.queue import capacity, limits
    policy = {'priority_users': [], 'rollout': limits.DEFAULT_ROLLOUT,
              'pools': {'docker': {'global': 2, 'default_user': 1},
              'k8s': {'global': 2, 'default_user': 1}}, 'users': {}}
    monkeypatch.setattr(limits, 'policy', lambda *args: policy)
    monkeypatch.setattr(capacity, 'prepare', lambda owner, task, kind, settings:
                        {**settings, 'capacity_fallback': 'docker' if settings.get('k8s') else 'k8s'})
    pg_queue.submit('capacity', 'alice', ['first', 'second', 'third'], 'rollout', {'k8s': preferred})
    first = pg_queue.claim()
    assert first['settings']['k8s'] == preferred
    second = pg_queue.claim()
    assert second['settings']['k8s'] != preferred
    assert second['settings']['requested_backend'] == ('k8s' if preferred else 'docker')
    assert 'capacity exhausted' in second['settings']['fallback_reason']
    assert pg_queue.claim() is None
    snapshot = pg_queue.snapshot('capacity')
    assert snapshot['tasks'][1]['backend'] == ('docker' if preferred else 'k8s')
    pg_queue.finish(first['run_id'], first['task_id'], attempt_id=first['attempt_id'], report={'passed': True})
    assert pg_queue.claim()['settings']['k8s'] == preferred


@pytest.mark.parametrize("kind,n", [("eval", 1), ("rollout", 2)])
def test_local_jobs_wait_for_docker_while_k8s_has_room(pg_queue, monkeypatch, kind, n):
    from cosmosforge.server.queue import limits

    monkeypatch.setattr(limits, "policy", lambda *args: {
        "priority_users": [], "users": {}, "rollout": limits.DEFAULT_ROLLOUT,
        "pools": {"docker": {"global": 1, "default_user": 1},
                  "k8s": {"global": 2, "default_user": 2}},
    })
    pg_queue.submit("busy", "bob", ["task"], "eval", {"local": True})
    busy = pg_queue.claim()
    pg_queue.submit("local", "alice", ["task"], kind, {
        "local": True, "backend": "docker", "n": n, "capacity_fallback": "k8s",
    })
    assert pg_queue.claim() is None
    assert pg_queue.finish("busy", "task", attempt_id=busy["attempt_id"], report={"passed": True})
    for _ in range(n):
        job = pg_queue.claim()
        assert job["run_id"] == "local"
        assert job["settings"]["backend"] == "docker"
        assert not job["settings"].get("k8s")
        assert pg_queue.claim() is None
        assert pg_queue.finish("local", job["task_id"], attempt_id=job["attempt_id"],
                               report={"passed": True, "trials": []})


def test_capacity_fallback_respects_run_concurrency_and_eligibility(pg_queue, monkeypatch):
    from cosmosforge.server.queue import capacity, limits
    policy = {'priority_users': [], 'rollout': limits.DEFAULT_ROLLOUT,
              'pools': {'docker': {'global': 2, 'default_user': 1},
              'k8s': {'global': 2, 'default_user': 1}}, 'users': {}}
    monkeypatch.setattr(limits, 'policy', lambda *args: policy)
    monkeypatch.setattr(capacity, 'prepare', lambda owner, task, kind, settings:
                        {**settings, **({'capacity_fallback': 'k8s'} if task != 'incompatible' else {})})
    pg_queue.submit('serial', 'alice', ['first', 'second'], 'rollout', {'concurrency': 1})
    assert pg_queue.claim()
    pg_queue.submit('ineligible', 'alice', ['incompatible'], 'rollout', {})
    assert pg_queue.claim() is None


def test_parallel_capacity_fallback_claims_do_not_overbook(pg_queue, monkeypatch, tmp_path):
    from cosmosforge.server.queue import capacity
    path = tmp_path / 'scheduler.json'
    path.write_text(json.dumps({'priority_users': [], 'pools': {
        'docker': {'global': 2, 'default_user': 2},
        'k8s': {'global': 2, 'default_user': 2}}, 'users': {}}))
    monkeypatch.setenv('COSMOSFORGE_SCHEDULER_CONFIG', str(path))
    monkeypatch.setattr(capacity, 'prepare', lambda *args: {'k8s': True, 'capacity_fallback': 'docker'})
    pg_queue.submit('parallel-fallback', 'alice', [str(i) for i in range(12)], 'eval', {})
    with ProcessPoolExecutor(max_workers=4) as pool:
        claimed = [r for r in pool.map(_claim_once, [(None, None)] * 12) if r]
    assert len(claimed) == 4
    assert sum(bool(r['settings']['k8s']) for r in claimed) == 2
    assert len({r['task_id'] for r in claimed}) == 4


def test_storage_archive_preserves_split_trial_rewards(pg_queue, monkeypatch, tmp_path):
    from cosmosforge.server import store
    from cosmosforge.server.queue import job_queue
    from cosmosforge.server.storage import operations, state
    from cosmosforge.server.views import run_views
    monkeypatch.setattr(config, 'USERS_DIR', tmp_path / 'users')
    monkeypatch.setattr(job_queue, 'snapshot', pg_queue.snapshot)
    store.save_run_meta('run-storage', {'user': 'alice', 'task_id': 'batch/task',
        'task_ids': ['batch/task'], 'kind': 'rollout', 'n': 2})
    pg_queue.submit('run-storage', 'alice', ['batch/task'], 'rollout', {'n': 2, 'k8s': True})
    blocked = operations.plan('alice', 'run', ['run-storage'])
    assert not blocked['eligible']
    for reward in (0.0, 1.0):
        job = pg_queue.claim()
        assert job
        pg_queue.finish('run-storage', job['task_id'], attempt_id=job['attempt_id'], report={
            'task_id': 'batch/task', 'kind': 'rollout', 'passed': bool(reward),
            'trials': [{'index': 1, 'reward': reward, 'trace': None}],
            'best_at_n': reward, 'mean_at_n': reward, 'pass_at_n': int(reward)})
    before = pg_queue.snapshot('run-storage')['report']
    artifact = config.run_dir('run-storage') / 'harbor/log.txt'
    artifact.parent.mkdir(parents=True); artifact.write_text('temporary log')
    plan = operations.plan('alice', 'run', ['run-storage'])
    op = operations.execute('alice', plan['plan_id'])
    operations.process(op['operation_id'])
    assert state.owned('operations', op['operation_id'], 'alice')['state'] == 'completed'
    after = run_views.get_run('alice', 'run-storage')['report']
    assert after == before
    assert [t['reward'] for t in after['trials']] == [0.0, 1.0]
    assert after['mean_at_n'] == 0.5


def test_review_errors_reach_queue_without_relabeling_quality_failures(pg_queue):
    for verdict in ('error','failed'):
        run_id='run-review-'+verdict
        pg_queue.submit(run_id,'alice',['task'],'eval',{})
        job=pg_queue.claim()
        pg_queue.finish(run_id,'task',attempt_id=job['attempt_id'],report={
            'passed':False,'checks':[{'name':'rubrics','status':verdict,'details':['test failure']}]})
        result=pg_queue.snapshot(run_id)
        assert result['error']==int(verdict=='error')
        with pg_queue._connect() as db:
            row=db.execute('SELECT state,error FROM cf_jobs WHERE run_id=%s',(run_id,)).fetchone()
        assert row['state']==('error' if verdict=='error' else 'done')


def test_individual_rollout_budget_across_backends(pg_queue, tmp_path):
    policy = {
        'priority_users': ['alice'],
        'pools': {b: {'global': 8, 'default_user': 8} for b in ('docker', 'k8s')},
        'users': {'alice': {'rollout': 3}},
        'rollout': {'global': 4, 'per_user': 1},
    }
    (tmp_path / 'scheduler.json').write_text(json.dumps(policy))
    pg_queue.submit('alice-docker', 'alice', ['a'], 'rollout', {'n': 2})
    pg_queue.submit('alice-k8s', 'alice', ['b'], 'rollout', {'n': 2, 'k8s': True})
    pg_queue.submit('bob-k8s', 'bob', ['b'], 'rollout', {'n': 2, 'k8s': True})
    claimed = [pg_queue.claim() for _ in range(4)]
    assert sum(j['owner'] == 'alice' for j in claimed) == 3
    assert sum(j['owner'] == 'bob' for j in claimed) == 1
    assert pg_queue.claim() is None


@pytest.mark.parametrize('route', ['docker', 'capacity-fallback'])
def test_heavy_docker_jobs_reserve_memory_on_every_route(pg_queue, monkeypatch, tmp_path, route):
    from concurrent.futures import ThreadPoolExecutor
    from cosmosforge.server.queue import capacity

    (tmp_path / 'scheduler.json').write_text(json.dumps({
        'priority_users': ['jiangdazhi'], 'users': {'jiangdazhi': {'docker': 16, 'k8s': 1}},
        'pools': {'docker': {'global': 16, 'default_user': 16},
                  'k8s': {'global': 1, 'default_user': 1}},
        'rollout': {'global': 64, 'per_user': 48},
    }))
    monkeypatch.setattr(capacity, 'local_budget', lambda: (30, 20 * 1024, 20 * 1024, 100 * 1024))
    monkeypatch.setattr(capacity, 'prepare', lambda owner, task, kind, settings: {
        **settings, 'local_resources': [4, 8192, 11264],
        **({'capacity_fallback': 'docker'} if route == 'capacity-fallback' else {}),
    })
    pg_queue.submit('heavy-tbs', 'jiangdazhi', [f'task-{i}' for i in range(100)], 'eval',
                    {'k8s': route == 'capacity-fallback', 'checks': ['oracle-nop']})
    with ThreadPoolExecutor(max_workers=16) as pool:
        jobs = [job for job in pool.map(lambda _: pg_queue.claim(), range(32)) if job]
    local = [job for job in jobs if not job['settings'].get('k8s')]
    assert len(local) == 2
    assert len(jobs) == 2 + (route == 'capacity-fallback')
    assert pg_queue.claim() is None
    job = local[0]
    assert pg_queue.finish(job['run_id'], job['task_id'], attempt_id=job['attempt_id'], report={'passed': True})
    assert not pg_queue.claim()['settings'].get('k8s')
    assert pg_queue.claim() is None


def test_unreadable_local_resources_do_not_block_kubernetes(pg_queue, monkeypatch):
    from cosmosforge.server.queue import capacity
    monkeypatch.setattr(capacity, 'local_budget', lambda: (_ for _ in ()).throw(OSError('probe failed')))
    pg_queue.submit('docker-waits', 'jiangdazhi', ['task'], 'eval', {})
    pg_queue.submit('kubernetes-runs', 'jiangdazhi', ['task'], 'eval', {'k8s': True})
    assert pg_queue.claim()['run_id'] == 'kubernetes-runs'
    assert pg_queue.claim() is None


def _aging_setup(pg_queue, tmp_path, monkeypatch):
    from cosmosforge.server.queue import capacity
    (tmp_path / 'scheduler.json').write_text(json.dumps({
        'priority_users': ['jiangdazhi'], 'users': {},
        'pools': {b: {'global': 8, 'default_user': 4} for b in ('docker', 'k8s')},
        'rollout': {'global': 2, 'per_user': 1},
    }))
    monkeypatch.setattr(capacity, 'prepare', lambda owner, task, kind, settings: dict(settings))
    monkeypatch.setattr(capacity, 'local_budget', lambda: (16, 32768, 32768, 102400))


def _age_job(pg_queue, run):
    with pg_queue._connect() as db:
        db.execute("UPDATE cf_jobs SET submitted_at=now()-interval '1 hour' WHERE run_id=%s", (run,))


def test_aged_large_job_drains_resources_without_blocking_k8s(pg_queue, tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    _aging_setup(pg_queue, tmp_path, monkeypatch)
    pg_queue.submit('already-running', 'bob', ['task'], 'eval', {'local_resources': [4, 16384, 1024]})
    active = pg_queue.claim()
    pg_queue.submit('old-large', 'jiangdazhi', ['task'], 'eval', {'local_resources': [8, 24576, 1024]})
    _age_job(pg_queue, 'old-large')
    pg_queue.submit('new-small', 'carol', ['task'], 'eval', {'local_resources': [1, 1024, 1024]})
    pg_queue.submit('k8s-independent', 'carol', ['task'], 'eval', {'k8s': True})
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [j for j in pool.map(lambda _: pg_queue.claim(), range(16)) if j]
    assert [j['run_id'] for j in jobs] == ['k8s-independent']
    with pg_queue._connect() as db:
        row = db.execute("SELECT attempt_id,state FROM cf_jobs WHERE run_id='already-running'").fetchone()
        assert str(row['attempt_id']) == active['attempt_id'] and row['state'] == 'running'
    pg_queue.finish(active['run_id'], active['task_id'], attempt_id=active['attempt_id'], report={'passed': True})
    assert pg_queue.claim()['run_id'] == 'old-large'
    assert pg_queue.claim()['run_id'] == 'new-small'


@pytest.mark.parametrize('blocked', ['too-large', 'cancelled', 'backoff', 'rollout-cap', 'run-cap'])
def test_ineligible_aged_job_does_not_reserve_capacity(pg_queue, tmp_path, monkeypatch, blocked):
    _aging_setup(pg_queue, tmp_path, monkeypatch)
    options = {'local_resources': [8, 24576, 1024]}
    kind = 'rollout' if blocked == 'rollout-cap' else 'eval'
    if blocked == 'too-large':
        options['local_resources'][1] = 65536
    if blocked in ('rollout-cap', 'run-cap'):
        pg_queue.submit('blocker', 'jiangdazhi', ['active'], kind, {'k8s': True})
        assert pg_queue.claim()
    if blocked == 'run-cap':
        options['run_concurrency'] = 1
        # Same run has an active item and a new queued item.
        pg_queue.submit('blocker', 'jiangdazhi', ['waiting'], kind, options)
        old_run = 'blocker'
    else:
        old_run = 'old-job'
        pg_queue.submit(old_run, 'jiangdazhi', ['task'], kind, options)
    _age_job(pg_queue, old_run)
    with pg_queue._connect() as db:
        if blocked == 'cancelled':
            db.execute("UPDATE cf_jobs SET cancel_requested=true WHERE run_id=%s", (old_run,))
        elif blocked == 'backoff':
            db.execute("""UPDATE cf_jobs SET settings=settings ||
                jsonb_build_object('capacity_retry_at',extract(epoch FROM now())+600)
                WHERE run_id=%s""", (old_run,))
    pg_queue.submit('new-feasible', 'bob', ['task'], 'eval', {'local_resources': [1, 1024, 1024]})
    # Keep the old large candidate unfittable even when cancellation or caps
    # exclude it from reservation.
    from cosmosforge.server.queue import capacity
    monkeypatch.setattr(capacity, 'local_budget', lambda: (16, 32768, 4096, 102400))
    assert pg_queue.claim()['run_id'] == 'new-feasible'


def test_cancelling_reservation_unblocks_later_jobs(pg_queue, tmp_path, monkeypatch):
    _aging_setup(pg_queue, tmp_path, monkeypatch)
    from cosmosforge.server.queue import capacity
    monkeypatch.setattr(capacity, 'local_budget', lambda: (16, 32768, 4096, 102400))
    pg_queue.submit('old-large', 'jiangdazhi', ['task'], 'eval', {'local_resources': [8, 24576, 1024]})
    _age_job(pg_queue, 'old-large')
    pg_queue.submit('small', 'bob', ['task'], 'eval', {'local_resources': [1, 1024, 1024]})
    assert pg_queue.claim() is None
    pg_queue.cancel_run('old-large', 'jiangdazhi')
    assert pg_queue.claim()['run_id'] == 'small'


@pytest.mark.parametrize("backend", ["postgres", "sqlite"])
def test_tbs_shared_capacity_and_release(backend, request, tmp_path, monkeypatch):
    if backend == "postgres":
        queue = request.getfixturevalue("pg_queue")
    else:
        queue = sqlite_queue
        monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
        monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "scheduler.json").write_text(json.dumps({
        "priority_users": [], "users": {},
        "pools": {k: {"global": 2, "default_user": 1} for k in ("docker", "k8s")},
        "tbs": {"global": 3, "per_user": 2, "default_run": 1},
    }))
    settings = {"checks": ["rubrics", "tbs-analyze"], "concurrency": 1}
    queue.submit("one", "alice", ["a", "b"], "eval", settings)
    first = queue.claim()
    assert first["run_id"] == "one"
    assert queue.claim() is None
    queue.submit("two", "alice", ["c"], "eval", {**settings, "k8s": True})
    assert queue.claim()["run_id"] == "two"
    queue.submit("three", "alice", ["d"], "eval", settings)
    assert queue.claim() is None
    queue.submit("four", "bob", ["e"], "eval", settings)
    assert queue.claim()["run_id"] == "four"
    queue.submit("five", "charlie", ["f"], "eval", {**settings, "local": True})
    assert queue.claim() is None
    queue.submit("other", "bob", ["g"], "eval", {"checks": ["rubrics"], "k8s": True})
    assert queue.claim()["run_id"] == "other"
    opts = {"attempt_id": first["attempt_id"]} if backend == "postgres" else {}
    queue.finish("one", first["task_id"], report={"passed": True}, **opts)
    assert queue.claim()["run_id"] in {"one", "three", "five"}
    assert queue.claim() is None


def test_shared_providers_and_recovery(pg_queue, monkeypatch, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from cosmosforge.core.providers import deepseek as ds
    from cosmosforge.core.k8s.capacity_wait import CapacityWait
    from cosmosforge.server.queue.admission import providers as p, probes
    from cosmosforge.server import store

    monkeypatch.setenv("COSMOSFORGE_BINGXING_CONCURRENCY", "2")
    with pg_queue._connect() as db:
        db.execute("UPDATE cf_providers SET policy='{}'")
    for run in ("r1", "r2"):
        pg_queue.submit(run, "alice", ["t"], "rollout", dict(k8s=True, n=4, model=ds.ROLLOUT))
    jobs = [pg_queue.claim() for _ in range(5)]
    def reserve(job):
        return p.reserve(job["attempt_id"], "bingxing", p.NAMES)
    with ThreadPoolExecutor(5) as pool:
        selected = list(pool.map(reserve, jobs))
    assert selected.count(ds.ROLLOUT) == 2 and selected.count(ds.PRIMARY) == 3
    job = jobs[selected.index(ds.PRIMARY)]
    p.observe(ds.PRIMARY, "balance", "")
    with pytest.raises(CapacityWait):
        reserve(job)
    assert pg_queue.claim() is None
    with p.connect() as db:
        report = p.status(db)
        assert report["waiting"] == 3 and report["channels"]["bingxing"]["active"] == 2
    p.release(jobs[selected.index(ds.ROLLOUT)]["attempt_id"])
    assert reserve(job) == ds.ROLLOUT
    root = store.harbor_dir(job["run_id"], job["task_id"], job["attempt_id"])
    root.mkdir(parents=True)
    trial = dict(provider_fault="balance", provider="deepseek", attempts=[{"verifier_reward": 0}])
    with pytest.raises(CapacityWait):
        p.finish_rollout(job, {"trials": [trial]}, root)
    assert pg_queue.defer_capacity(job["run_id"], job["task_id"], job["attempt_id"], p.WAIT)
    with p.connect() as db:
        db.execute("UPDATE cf_jobs SET settings=settings-'capacity_retry_at' WHERE run_id=%s AND task_id=%s",
                   (job["run_id"], job["task_id"]))
    new = pg_queue.claim()
    assert new["task_id"] == job["task_id"] and reserve(new) == ds.ROLLOUT
    final = {"trials": [{"attempts": [{"reward": 1}]}]}
    p.finish_rollout(new, final, root)
    assert final["trials"][0]["attempts"] == [{"verifier_reward": 0}, {"reward": 1}]
    checks = []
    monkeypatch.setattr(probes, "check", lambda name, reason: checks.append(name))
    with p.locked() as (_, data):
        data["deepseek"]["until"] = 1
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(probes.probe, ["deepseek"]*4))
    assert checks == ["deepseek"]
