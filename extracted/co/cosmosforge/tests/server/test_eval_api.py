import json

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from cosmosforge.server import api
from cosmosforge.server.views import run_views
from cosmosforge.server import store
from cosmosforge import config


def test_eval_api_enqueues_selected_checks(monkeypatch, tmp_path):
    saved = []
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(api.store, "find_task_payload", lambda user, task: tmp_path)
    monkeypatch.setattr(api.store, "save_run_meta", lambda run_id, meta: saved.append(meta))
    response = api.start_eval("task-1", "format,ngrams", True, "token", "deepseek-flash", "codex", k8s=False)
    assert response.status_code == 202
    assert saved[0]["checks"] == ["format", "ngrams"]
    snapshot = api.job_queue.snapshot(json.loads(response.body)["run_id"])
    assert snapshot["queued"] == 1


def test_eval_api_rejects_unknown_check(monkeypatch):
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    with pytest.raises(HTTPException) as error:
        api.start_eval("task-1", "unknown", True, "token", "deepseek-flash", "codex")
    assert error.value.status_code == 422


def test_eval_api_enqueues_k8s_backend(monkeypatch, tmp_path):
    from cosmosforge.core.k8s import cluster

    from contextlib import nullcontext
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "users")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api.admission, "run", lambda *a, **k: nullcontext())
    monkeypatch.setattr(api.store, "update_run_meta", lambda *a, **k: None)
    monkeypatch.setenv("COSMOSFORGE_DATABASE_URL", "test")
    monkeypatch.setattr(cluster, "settings", lambda: {
        "docker_fallback": True,
        "review_image": "review", "model_bridge": {"image": "bridge"},
        "public_proxy": "http://ack-public.example:3128",
        "rubric_images": {"agent": "rubric", "verifier": "verifier", "guarded": ["verifier"]},
        "images": {"alice": {"default/task": {"agent": "a", "verifier": "v"}}},
    })
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(api.store, "find_task_payload", lambda *args: tmp_path)
    task_toml = tmp_path / "task.toml"
    submitted = '[task]\nname = "arkode-root-events"\n'
    task_toml.write_text(submitted)
    monkeypatch.setattr(api.store, "save_run_meta", lambda *args: None)
    queued = []
    monkeypatch.setattr(api.job_queue, "submit_prepared", lambda *args: queued.append(args))
    client = TestClient(api.app)
    response = client.post("/eval/k8s", data={
        "task_id": "default/task", "checks": "format,ngrams,oracle-nop,rubrics",
        "mirrors": True, "model": "deepseek-flash", "harness": "codex",
    }, headers={"X-Token": "token"})
    assert response.status_code == 202
    assert response.json()["backend"] == "k8s"
    assert queued[0][-1][0][1]["k8s"] is True
    assert queued[0][-1][0][1]["checks"] == ["format", "ngrams", "oracle-nop", "rubrics"]
    response = client.post("/rollout/k8s", data={
        "task_id": "default/task", "n": 2, "mirrors": True,
        "harness": "claude-code", "model": "kimi-k3.1-pro",
    }, headers={"X-Token": "token"})
    assert response.status_code == 202
    assert response.json()["backend"] == "k8s"
    assert queued[1][-2] == "rollout"
    assert queued[1][-1][0][1]["k8s"] is True
    assert task_toml.read_text() == submitted


@pytest.mark.parametrize("docker_fallback, expected_status", [(True, 202), (False, 503)])
def test_rollout_without_review_or_registered_images(monkeypatch, tmp_path, docker_fallback,
                                                     expected_status):
    from contextlib import nullcontext
    from cosmosforge.core.k8s import cluster

    (tmp_path / "environment").mkdir()
    (tmp_path / "environment" / "Dockerfile").write_text("FROM debian:bookworm\n")
    (tmp_path / "task.toml").write_text('[task]\nname = "new-task"\n')
    monkeypatch.setenv("COSMOSFORGE_DATABASE_URL", "test")
    monkeypatch.setattr(cluster, "settings", lambda: {
        "docker_fallback": docker_fallback,
        "model_bridge": {"image": "bridge"},
        "public_proxy": "http://proxy:3128",
        "build": {"network_guard": "guard"},
        "registry": {"owners": {}},
    })
    monkeypatch.setattr(api, "_auth", lambda token: "new-user")
    monkeypatch.setattr(api.store, "find_task_payload", lambda *args: tmp_path)
    monkeypatch.setattr(api.store, "save_run_meta", lambda *args: None)
    monkeypatch.setattr(api.store, "update_run_meta", lambda *args: None)
    monkeypatch.setattr(api.admission, "run", lambda *args, **kwargs: nullcontext())
    queued = []
    monkeypatch.setattr(api.job_queue, "submit_prepared", lambda *args: queued.append(args))

    response = TestClient(api.app).post("/rollout/k8s", data={
        "task_id": "default/new-task", "harness": "pi", "model": "kimi-k3.1-pro",
    }, headers={"X-Token": "token"})

    assert response.status_code == expected_status
    if docker_fallback:
        assert response.json()["backend"] == "docker"
        assert queued[0][-2] == "rollout"
        plan = queued[0][-1][0][1]
        assert plan["backend"] == "docker"
        assert "images are unregistered" in plan["fallback_reason"]
    else:
        assert "images are unregistered" in response.json()["detail"]
        assert not queued


def test_eval_api_rejects_kimi_model(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    with pytest.raises(HTTPException) as error:
        api.start_eval("task", "rubrics", True, "token", "kimi-k3.1-pro", "codex")
    assert error.value.status_code == 422
    assert not store.list_runs()


def test_run_lookup_is_owner_scoped(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    store.save_run_meta("run-1", {"user": "alice"})
    with pytest.raises(HTTPException) as error:
        run_views.get_run("bob", "run-1")
    assert error.value.status_code == 404


def test_unfinished_eval_is_requeued_on_restart(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    store.save_run_meta("run-2", {"user": "alice", "task_id": "default/t",
                                  "task_ids": ["default/t"], "checks": ["format"],
                                  "kind": "eval", "state": "running"})
    api.job_queue.submit("run-2", "alice", ["default/t"], "eval", {"checks": ["format"]})
    assert api.job_queue.snapshot("run-2")["queued"] == 1


def test_run_metadata_uses_current_queue_state(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    store.save_run_meta("run-current", {"user": "alice", "task_id": "task",
                                        "state": "queued"})
    api.job_queue.submit("run-current", "alice", ["task"], "eval", {})
    job = api.job_queue.claim(1, 1)
    api.job_queue.finish(job["run_id"], job["task_id"], report={"passed": True})
    run = run_views.get_run("alice", "run-current")
    assert run["state"] == run["meta"]["state"] == "done"
    assert run["report"] == {"passed": True}
    assert store.load_run_meta("run-current")["state"] == "queued"


def test_legacy_report_parsing_and_plain_text_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    store.save_run_meta("run-json", {"user": "alice", "state": "unknown"})
    store.save_report("run-json", '{"passed": true, "checks": []}')
    structured = run_views.get_run("alice", "run-json")
    assert structured["report"] == {"passed": True, "checks": []}
    assert structured["meta"]["state"] == "done"

    store.save_run_meta("run-text", {"user": "alice", "state": "unknown"})
    store.save_report("run-text", "Harbor returned invalid output")
    plain = run_views.get_run("alice", "run-text")
    assert plain["report"] == {"content": "Harbor returned invalid output"}


def test_running_run_exposes_agent_activity_not_setup_time(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    store.save_run_meta("run-active", {"user": "alice", "task_id": "batch",
                                        "kind": "rollout", "state": "queued"})
    monkeypatch.setattr(run_views.job_queue, "snapshot", lambda *args, **kwargs: {
        "state": "running", "total": 2,
        "tasks": [{"task_id": "batch/a", "state": "running", "attempt_id": "current"},
                  {"task_id": "batch/b", "state": "done"}]})
    observed = []

    def activity(run_id, tasks):
        observed.append((run_id, tasks))
        return "2026-11-14T09:13:00+00:00"

    monkeypatch.setattr(run_views.agent_activity, "last_active_at", activity)
    run = run_views.get_run("alice", "run-active")
    assert run["last_agent_active_at"] == "2026-11-14T09:13:00+00:00"
    assert observed == [("run-active", [{"task_id": "batch/a", "state": "running",
                                         "attempt_id": "current"}])]
    listing = run_views.list_runs("alice")
    assert "last_agent_active_at" not in listing["run-active"]
    assert len(observed) == 1


def test_running_rollout_exposes_finished_harbor_trials(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    attempt = "attempt-1"
    root = (tmp_path / "runs" / "run-live" / "harbor" /
            "folder__task" / attempt / "cosmosforge-rollout")
    (root / "task__abc").mkdir(parents=True)
    (root / "task__abc" / "result.json").write_text(json.dumps({
        "finished_at": "2026-01-01T00:00:00Z",
        "verifier_result": {"rewards": {"reward": 1.0}},
    }))
    monkeypatch.setattr(run_views.job_queue, "snapshot", lambda *args, **kwargs: {
        "state": "running", "total": 1, "running": 1, "completed": 0,
        "error": 0, "queued": 0, "cancelled": 0,
        "tasks": [{"task_id": "folder/task", "state": "running",
                    "attempt_id": attempt}], "report": None})
    run_views.store.save_run_meta("run-live", {"user": "alice", "kind": "rollout",
                                                "n": 4, "harness": "claude-code",
                                                "model": "kimi-k3.1-pro"})
    result = run_views.get_run("alice", "run-live")
    task = result["report"]["tasks"][0]
    assert task["best_at_n"] == 1.0
    assert task["mean_at_n"] == 1.0
    assert task["pass_at_n"] == 1
    assert task["trials"] == [{"index": 1, "reward": 1.0, "error": None,
                                "trace": None}]


def test_downloading_phase_does_not_change_queue_state(monkeypatch, tmp_path):
    monkeypatch.setattr(config, 'RUNS_DIR', tmp_path / 'runs')
    store.save_run_meta('run-download', {'user': 'alice', 'kind': 'rollout'})
    state = {'state': 'running', 'running': 2, 'queued': 1, 'total': 3,
             'tasks': [{'task_id': 'a', 'state': 'running', 'attempt_id': 'current'},
                       {'task_id': 'b', 'state': 'running', 'attempt_id': 'other'},
                       {'task_id': 'c', 'state': 'queued'}]}
    monkeypatch.setattr(run_views.job_queue, 'snapshot', lambda *a, **k: state)
    monkeypatch.setattr(run_views.agent_activity, 'last_active_at', lambda *a: None)
    monkeypatch.setattr(run_views, 'downloading_tasks', lambda *a: {'a'})
    run = run_views.get_run('alice', 'run-download')
    assert run['running'] == 2 and run['downloading'] == 1
    assert [t['phase'] for t in run['tasks']] == ['downloading', 'running', 'queued']
    assert 'phase' not in state['tasks'][0]
    assert 'downloading' not in run_views.list_runs('alice')['run-download']
    state['state'] = 'done'
    assert run_views.get_run('alice', 'run-download')['downloading'] == 0


def test_runs_endpoint_filters_and_limits_before_fetching_status(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    for run_id, owner, kind, day in [
        ("run-earliest", "alice", "review", 11),
        ("run-z", "alice", None, 12),
        ("run-a", "alice", "eval", 13),
        ("run-rollout", "alice", "rollout", 14),
        ("run-bob", "bob", "review", 15),
    ]:
        store.save_run_meta(run_id, {"user": owner, "kind": kind,
                                     "started_at": f"2026-11-{day}T00:00:00"})
    looked_up = []

    def snapshot(run_id, *, include_report):
        assert include_report is False
        looked_up.append(run_id)
        return {"state": "done"}

    monkeypatch.setattr(run_views.job_queue, "snapshot", snapshot)
    response = TestClient(api.app).get("/runs", params={"kind": "review", "limit": 2})
    assert response.status_code == 200, response.text
    assert list(response.json()) == looked_up == ["run-a", "run-z"]


@pytest.mark.parametrize("endpoint", ["/eval", "/rollout"])
@pytest.mark.parametrize(("flags", "expected"), [({}, True), ({"k8s": "false"}, False),
                                                   ({"local": "true"}, False)])
def test_cloud_submission_backend_default(monkeypatch, endpoint, flags, expected):
    monkeypatch.delenv("COSMOSFORGE_LOCAL_SERVICE", raising=False)
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(api, "_submit", lambda user, task, kind, k8s, local, settings, **kw: {
        "k8s": k8s,
    })
    response = TestClient(api.app).post(endpoint, data={"task_id": "example", **flags},
                                        headers={"X-Token": "token"})
    assert response.status_code == 200
    assert response.json() == {"k8s": expected}
