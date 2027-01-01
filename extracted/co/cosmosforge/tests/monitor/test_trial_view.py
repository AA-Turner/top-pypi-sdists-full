import json

from fastapi.testclient import TestClient

from cosmosforge.monitor import trial_view
from cosmosforge.monitor.app import create_app


def test_monitor_login_grants_trial_access_and_confines_artifacts(tmp_path, monkeypatch):
    root = tmp_path / "runs"
    row = {"run_id": "run-fixture", "task_id": "@trial-1-2", "owner": "alice", "kind": "rollout",
           "state": "error", "attempt_id": "current", "error": "private queue error",
           "rollout_task_id": "source/task", "trial_index": "2", "trial_total": "3",
           "model": "fixture", "harness": "codex", "backend": "k8s", "k8s": "true"}
    monkeypatch.setattr(trial_view, "jobs", lambda *args, **kwargs: [row])
    trial_id = "current/cosmosforge-rollout/demo__trial"
    trial = root / row["run_id"] / "harbor" / row["task_id"] / trial_id
    (trial / "agent").mkdir(parents=True)
    (trial / "result.json").write_text(json.dumps({
        "trial_name": "demo__trial", "finished_at": "2026-12-14T02:00:00Z",
        "exception_info": {"exception_type": "RuntimeError", "exception_message": "private trial error"},
    }))
    trace = {"steps": [{"step_id": i, "source": "agent", "message": "private trace"}
                       for i in range(1, 22)]}
    (trial / "agent/trajectory.json").write_text(json.dumps(trace))
    secret = tmp_path / "outside.txt"
    secret.write_text("outside secret")
    (trial / "trial.log").symlink_to(secret)
    app = create_app(dsn="", root=root, state_dir=tmp_path, password="monitor-password")
    client = TestClient(app)
    auth = ("monitor", "monitor-password")
    params = {"run": row["run_id"], "job": row["task_id"]}
    assert client.get("/api/trials", params=params).status_code == 401
    listing = client.get("/api/trials", params=params, auth=auth).json()
    assert listing["trials"][0]["id"] == trial_id
    assert listing["job"]["task_id"] == "source/task"
    assert listing["error"] == "private queue error"
    params["trial"] = trial_id
    details = client.get("/api/trials", params=params, auth=auth)
    assert details.headers["cache-control"] == "no-store"
    data = details.json()
    assert data["error"] == "private trial error"
    assert not data["log"]
    assert data["trace"]["steps"][0]["message"] == "private trace"
    params["offset"] = data["trace"]["next"]
    second = client.get("/api/trials", params=params, auth=auth).json()
    assert [step["id"] for step in second["trace"]["steps"]] == [21]
    params["trial"] = "../../../../outside.txt"
    assert client.get("/api/trials", params=params, auth=auth).status_code == 404

    edge_params = {**params, "view": "trials", "trial": trial_id, "offset": 0}
    assert client.get("/api/snapshot", params=edge_params).status_code == 401
    bearer = {"Authorization": "Bearer owner-token"}
    assert client.get("/api/snapshot", params=edge_params, headers=bearer).status_code == 401
    response = client.get("/api/snapshot", params=edge_params, auth=auth)
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["trace"]["steps"][0]["message"] == "private trace"
