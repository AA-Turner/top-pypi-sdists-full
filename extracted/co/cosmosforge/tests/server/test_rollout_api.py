import json

import pytest
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.server import api, store
from cosmosforge.server.queue import job_queue


@pytest.fixture(autouse=True)
def cluster_with_registered_images(monkeypatch):
    from cosmosforge.core.k8s import cluster
    monkeypatch.setenv("BINGXING_DEEPSEEK_API_KEY", "fake-key")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "https://provider.example")
    monkeypatch.setattr(cluster, "settings", lambda: {
        "images": {owner: {"task": {"agent": "test-image"}}
                   for owner in ("alice", "jiangdazhi")},
    })


@pytest.mark.parametrize("endpoint", ["/rollout", "/rollout/k8s"])
def test_rollout_api_queues_default_harness_and_model(tmp_path, monkeypatch, endpoint):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    client = TestClient(api.app)
    response = client.post(endpoint, data={"task_id": "task", "n": 2})
    assert response.status_code == 202
    assert response.json()["model"] == "DeepSeek-V4.1-Flash-1214-YC"
    assert response.json()["trial_counts"] == {"k8s": 2, "docker": 0}
    run_id = response.json()["run_id"]
    assert job_queue.snapshot(run_id)["queued"] == 1
    assert store.load_run_meta(run_id)["model"] == "DeepSeek-V4.1-Flash-1214-YC"
    with job_queue._connect() as db:
        settings = db.execute("SELECT settings FROM jobs WHERE run_id=?", (run_id,)).fetchone()[0]
    assert '"harness": "claude-code"' in settings
    assert '"model": "DeepSeek-V4.1-Flash-1214-YC"' in settings


def test_rollout_api_validates_per_run_concurrency(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    policy_path = tmp_path / "scheduler.json"
    policy_path.write_text(json.dumps({
        "priority_users": [],
        "pools": {"docker": {"global": 30, "default_user": 10},
                  "k8s": {"global": 60, "default_user": 15}},
        "users": {},
    }))
    monkeypatch.setenv("COSMOSFORGE_SCHEDULER_CONFIG", str(policy_path))
    client = TestClient(api.app)
    response = client.post("/rollout", data={"task_id": "task", "n": 3,
                                             "concurrency": 1})
    assert response.status_code == 202
    run_id = response.json()["run_id"]
    assert store.load_run_meta(run_id)["concurrency"] == 1
    assert client.post("/rollout", data={"task_id": "task",
                                         "concurrency": 16}).status_code == 422


@pytest.mark.parametrize("endpoint", ["/rollout", "/rollout/k8s", "/rollout/local"])
def test_rollout_max_concurrency_accepts_caps_above_pool_limits(tmp_path, monkeypatch, endpoint):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    client = TestClient(api.app)
    for extra, expected in (({"max_concurrency": 120}, 120), ({"max_concurrency": -1}, None),
                            ({"max_concurrency": 1, "concurrency": 2}, 1)):
        response = client.post(endpoint, data={"task_id": "task", "n": 2, **extra})
        assert response.status_code == 202, response.text
        assert store.load_run_meta(response.json()["run_id"])["concurrency"] == expected
    assert client.post(endpoint, data={"task_id": "task", "max_concurrency": 0}).status_code == 422


@pytest.mark.parametrize("endpoint", ["/eval/local", "/rollout/local"])
def test_local_api_queues_docker_only(tmp_path, monkeypatch, endpoint):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    response = TestClient(api.app).post(endpoint, data={"task_id": "task"})
    assert response.status_code == 202
    result = response.json()
    assert result["local"] is True and result["backend"] == "docker"
    with job_queue._connect() as db:
        settings = json.loads(db.execute("SELECT settings FROM jobs WHERE run_id=?",
                                         (result["run_id"],)).fetchone()[0])
    assert settings["local"] is True and not settings.get("k8s")


def test_rollout_api_queues_kimi_model(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    response = TestClient(api.app).post("/rollout", data={"task_id": "task",
                                                       "model": "kimi-k3.1-pro"})
    assert response.status_code == 202
    assert store.load_run_meta(response.json()["run_id"])["model"] == "kimi-k3.1-pro"


def test_priority_user_can_request_global_concurrency(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "jiangdazhi")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    client = TestClient(api.app)
    response = client.post("/rollout", data={"task_id": "task", "n": 1,
                                             "concurrency": 30})
    assert response.status_code == 202


def test_rollout_api_rejects_unknown_harness_or_incompatible_model(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    client = TestClient(api.app)
    assert client.post("/rollout", data={"task_id": "task", "harness": "module:Agent",
                                         "model": "x"}).status_code == 422
    assert client.post("/rollout", data={"task_id": "task",
                                         "model": "DeepSeek-V4.1-Flash-1017"}).status_code == 422


@pytest.mark.parametrize("legacy_usage", [None, {"input_tokens": 0, "cost_usd": 0.134315}])
@pytest.mark.parametrize("active", [False, True])
def test_structured_rollout_report_keeps_trace_download(tmp_path, monkeypatch, legacy_usage, active):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    run_id = "run-trace"
    task_id = "default/task"
    store.save_run_meta(run_id, {"user": "alice", "task_id": task_id,
                                 "kind": "rollout", "state": "queued"})
    trace = config.run_dir(run_id) / "harbor" / "trial" / "agent" / "trajectory.json"
    trace.parent.mkdir(parents=True)
    trace.write_text('{"steps": []}')
    (trace.parent.parent / "result.json").write_text('{"agent_result":{"n_input_tokens":123}}')
    trial = {"index": 1, "trace": str(trace), "reward": 1.0}
    expected = {"input_tokens": 123, "steps": 0}
    if legacy_usage is not None:
        trial["agent_usage"] = legacy_usage
        (trace.parent / "claude-code.txt").write_text(
            '{"type":"result","total_cost_usd":0.134315,"usage":{'
            '"input_tokens":26000,"output_tokens":0,'
            '"cache_read_input_tokens":800,"cache_creation_input_tokens":63}}\n')
        expected = {"input_tokens": 26863, "output_tokens": 0,
                    "cached_input_tokens": 800, "cost_usd": 0.134315, "steps": 0}
    job_queue.submit(run_id, "alice", [task_id, "default/pending"] if active else [task_id],
                     "rollout", {"n": 1})
    assert job_queue.claim(1, 1)
    job_queue.finish(run_id, task_id, report={"task_id": task_id, "kind": "rollout",
        "passed": True, "trials": [trial]})
    client = TestClient(api.app)
    run = client.get(f"/runs/{run_id}").json()
    assert run["meta"]["state"] == ("running" if active else "done")
    assert run["passed"] is (None if active else True)
    status_only = client.get(f"/runs/{run_id}", params={"include_report": "false"}).json()
    assert status_only["report"] is None
    assert status_only["completed"] == 1
    report = run["report"]
    if active:
        assert report["passed"] is None
        report, = report["tasks"]
    assert report["trials"][0]["reward"] == 1.0
    assert report["trials"][0]["agent_usage"] == expected
    downloaded = client.get(f"/runs/{run_id}/trace", params={"task_id": task_id,
                                                       "trial": 1})
    assert downloaded.status_code == 200
    assert downloaded.json() == {"steps": []}


def test_k8s_concurrency_uses_its_own_owner_limits(tmp_path, monkeypatch):
    import json
    policy = {"priority_users": ["jiangdazhi"], "pools": {
        "docker": {"global": 30, "default_user": 10},
        "k8s": {"global": 60, "default_user": 10}},
        "users": {"jiangdazhi": {"docker": 30, "k8s": 30}}}
    (tmp_path / 'scheduler.json').write_text(json.dumps(policy))

    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    client = TestClient(api.app)
    for owner, maximum in (("jiangdazhi", 30), ("alice", 10)):
        monkeypatch.setattr(api, "_auth", lambda token: owner)
        assert client.post("/rollout", data={"task_id": "task", "k8s": True,
                           "concurrency": maximum + 1}).status_code == 422
        assert client.post("/rollout", data={"task_id": "task", "k8s": True,
                           "concurrency": maximum}).status_code == 202


@pytest.mark.parametrize("endpoint", ["/rollout", "/rollout/k8s", "/rollout/local"])
@pytest.mark.parametrize("harness", ["pi", "codex"])
@pytest.mark.parametrize("model", ["", "deepseek-flash", "kimi-k3.1-pro"])
def test_rollout_selectable_agents(tmp_path, monkeypatch, endpoint, harness, model):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    response = TestClient(api.app).post(endpoint, data={
        "task_id": "task", "harness": harness, "model": model})
    assert response.status_code == 202, response.text
    meta = store.load_run_meta(response.json()["run_id"])
    assert meta["harness"] == harness
    assert meta["model"] == (model or "deepseek-flash")


def test_mixed_rollout_counts_split_trials(monkeypatch, tmp_path):
    from cosmosforge.server.queue import postgres_queue

    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    monkeypatch.setattr(api, "_submission_tasks", lambda *_: ["a", "b", "c"])
    monkeypatch.setattr(store, "find_task_payload", lambda user, task: tmp_path)
    monkeypatch.setattr(api, "_require_k8s", lambda **kwargs: None)
    monkeypatch.setattr(job_queue, "prepare_submission", postgres_queue.prepare_submission)
    monkeypatch.setattr(api, "backend_plan", lambda *args, **kwargs: {
        "backend": "mixed", "requested_backend": "k8s",
        "task_backends": {"a": {"backend": "k8s"}, "b": {"backend": "docker"},
                          "c": {"backend": "docker"}},
    })
    response = TestClient(api.app).post("/rollout/k8s", data={
        "task_id": "folder", "n": 4, "max_concurrency": 2,
    })
    assert response.status_code == 202
    assert response.json()["trial_counts"] == {"k8s": 4, "docker": 8}
