"""Queue fairness, limits, recovery and terminal aggregation."""

from cosmosforge import config
from cosmosforge.server.queue import job_queue


def test_fair_claim_and_terminal_reports(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    job_queue.submit("run-a", "alice", [f"task-{i}" for i in range(6)],
                     "eval", {"checks": ["oracle-nop"]})
    job_queue.submit("run-b", "bob", [f"task-{i}" for i in range(3)],
                     "eval", {"checks": ["oracle-nop"]})
    claimed = [job_queue.claim(5, 4) for _ in range(5)]
    assert [row["owner"] for row in claimed] == ["alice", "bob", "alice", "bob", "alice"]
    assert job_queue.claim(5, 4) is None
    for row in claimed:
        job_queue.finish(row["run_id"], row["task_id"],
                         report={"task_id": row["task_id"], "passed": True})
    while row := job_queue.claim(5, 4):
        job_queue.finish(row["run_id"], row["task_id"],
                         report={"task_id": row["task_id"], "passed": True})
    assert job_queue.snapshot("run-a")["state"] == "done"
    assert job_queue.snapshot("run-a")["completed"] == 6
    assert job_queue.snapshot("run-b")["passed"]
    assert (tmp_path / "runs/run-a/reports/000000.json").is_file()
    with job_queue._connect() as db:
        row = db.execute("SELECT report, report_path FROM jobs WHERE run_id='run-a' LIMIT 1").fetchone()
    assert row["report"] is None
    assert row["report_path"] == "reports/000000.json"


def test_per_user_cap_and_error_converges(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    job_queue.submit("run-a", "alice", [str(i) for i in range(4)],
                     "eval", {"checks": ["oracle-nop"]})
    first = job_queue.claim(20, 2)
    second = job_queue.claim(20, 2)
    assert first and second
    assert job_queue.claim(20, 2) is None
    job_queue.finish(first["run_id"], first["task_id"], error="Harbor failed")
    job_queue.finish(second["run_id"], second["task_id"], report={"passed": True})
    for row in (job_queue.claim(20, 2), job_queue.claim(20, 2)):
        job_queue.finish(row["run_id"], row["task_id"], report={"passed": True})
    snapshot = job_queue.snapshot("run-a")
    assert snapshot["state"] == "done"
    assert snapshot["error"] == 1
    assert snapshot["passed"] is False


def test_priority_user_can_fill_global_capacity(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    job_queue.submit("run-other", "alice", ["other"], "eval", {})
    job_queue.submit("run-priority", "jiangdazhi", [str(i) for i in range(16)],
                     "eval", {})
    active = [job_queue.claim(16, 4) for _ in range(16)]
    assert all(job["owner"] == "jiangdazhi" for job in active)
    assert job_queue.claim(16, 4) is None


def test_legacy_report_is_moved_to_run_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    job_queue.submit("run-old", "alice", ["task"], "eval", {"checks": ["rubrics"]})
    with job_queue._connect() as db:
        db.execute("""UPDATE jobs SET state='done', passed=1, report=?
            WHERE run_id='run-old'""", ('{"task_id":"task","passed":true}',))
    assert job_queue.migrate_reports() == 1
    assert job_queue.migrate_reports() == 0
    assert (tmp_path / "runs/run-old/reports/000000.json").is_file()
    assert job_queue.snapshot("run-old")["report"]["task_id"] == "task"


def test_two_hundred_task_batch_respects_slots_and_completes(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    task_ids = [f"task-{index:03d}" for index in range(200)]
    job_queue.submit("run-batch", "alice", task_ids, "eval",
                     {"checks": ["oracle-nop"]})
    assert job_queue.snapshot("run-batch", include_report=False)["queued"] == 200
    completed = []
    while len(completed) < 200:
        active = [job_queue.claim(20, 4) for _ in range(4)]
        assert all(active)
        assert job_queue.claim(20, 4) is None
        for job in active:
            completed.append(job["task_id"])
            job_queue.finish(job["run_id"], job["task_id"],
                             report={"task_id": job["task_id"], "passed": True})
    assert completed == task_ids
    snapshot = job_queue.snapshot("run-batch", include_report=False)
    assert (snapshot["state"], snapshot["queued"], snapshot["completed"],
            snapshot["passed"]) == ("done", 0, 200, True)
    assert len(list((tmp_path / "runs/run-batch/reports").glob("*.json"))) == 200


def test_backend_pools_have_independent_global_and_owner_caps(tmp_path, monkeypatch):
    import json
    policy = {"priority_users": ["jiangdazhi"], "pools": {
        "docker": {"global": 30, "default_user": 10},
        "k8s": {"global": 60, "default_user": 10}},
        "users": {"jiangdazhi": {"docker": 30, "k8s": 30}}}
    (tmp_path / 'scheduler.json').write_text(json.dumps(policy))

    from collections import Counter
    import json

    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    for k8s in (False, True):
        for owner in ("jiangdazhi", "alice", "bob", "carol", "dave"):
            job_queue.submit(f"run-{k8s}-{owner}", owner,
                             [str(i) for i in range(40)], "eval",
                             {"k8s": True} if k8s else {})
    active = []
    while job := job_queue.claim(30, 10):
        active.append(job)
    counts = Counter((bool(json.loads(job["settings"]).get("k8s")), job["owner"])
                     for job in active)
    assert len(active) == 90
    assert counts[False, "jiangdazhi"] == counts[True, "jiangdazhi"] == 30
    assert sum(n for (k8s, _), n in counts.items() if k8s) == 60
    assert all(n <= 10 for (_, owner), n in counts.items() if owner != "jiangdazhi")
    released = next(job for job in active if json.loads(job["settings"]).get("k8s"))
    job_queue.finish(released["run_id"], released["task_id"], error="test failure")
    replacement = job_queue.claim(30, 10)
    assert json.loads(replacement["settings"])["k8s"]
    assert job_queue.claim(30, 10) is None


def test_rollout_execution_error_counts_as_error_and_preserves_report(tmp_path, monkeypatch):
    monkeypatch.delenv('COSMOSFORGE_DATABASE_URL', raising=False)
    monkeypatch.setattr(config, 'SERVER_ROOT', tmp_path)
    monkeypatch.setattr(config, 'RUNS_DIR', tmp_path / 'runs')
    job_queue.submit('run-broken', 'alice', ['task'], 'rollout', {})
    assert job_queue.claim(2, 2)
    report = {'kind': 'rollout', 'task_id': 'task', 'passed': False,
              'error': 'Verifier execution failed', 'trials': [{'reward': None}]}
    job_queue.finish('run-broken', 'task', report=report)
    status = job_queue.snapshot('run-broken')
    assert status['error'] == 1
    assert status['completed'] == 0
    assert status['report']['tasks'][0] == report


def test_review_execution_error_is_queue_error_but_quality_failure_is_done(tmp_path,monkeypatch):
    monkeypatch.setattr(config,'SERVER_ROOT',tmp_path)
    monkeypatch.setattr(config,'RUNS_DIR',tmp_path/'runs')
    for status in ['error','failed']:
        ident='run-review-'+status
        job_queue.submit(ident,'alice',['task'],'eval',{})
        assert job_queue.claim(2,2)
        job_queue.finish(ident,'task',report={'passed':False,'checks':[{'name':'rubrics','status':status,'details':['test detail']}]})
        snapshot=job_queue.snapshot(ident)
        assert snapshot['error']==int(status=='error')
        assert snapshot['report']['tasks'][0]['checks'][0]['status']==status if status=='error' else snapshot['report']['checks'][0]['status']==status
