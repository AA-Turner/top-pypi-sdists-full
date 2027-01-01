import json
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.server import api, store
from cosmosforge.server.views import overview


def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "users")
    monkeypatch.setattr(api, "_auth", lambda token: token)
    monkeypatch.setattr(overview.limits, "policy", lambda: {"priority_users": ["chief"],
                        "pools": {"docker": {"global": 5}, "k8s": {"global": 10}}})
    monkeypatch.setattr(overview.overview_queue, "states", lambda:
                        {"run-one": {"state": "done", "passed": True}})
    monkeypatch.setattr(overview.run_views.job_queue, "snapshot", lambda *a, **kw:
                        {"state": "done", "passed": True, "report": {"passed": True}} if kw.get("include_report") else
                        {"state": "done", "passed": True})
    for user in ["chief", "alice", "empty"]:
        (config.USERS_DIR / user).mkdir(parents=True)
    (config.USERS_DIR / "alice/folders/batch/tasks/task").mkdir(parents=True)
    store.save_run_meta("run-one", {"user": "alice", "task_id": "batch/task",
                                  "kind": "rollout", "backend": "k8s"})
    return TestClient(api.app)


def test_priority_overview_and_results(tmp_path, monkeypatch):
    client = setup(tmp_path, monkeypatch)
    response = client.get("/overview", headers={"X-Token": "chief"})
    assert response.status_code == 200
    data = response.json()
    assert data["totals"] == {"users": 3, "tasks": 1, "runs": 1, "states": {"done": 1}}
    assert data["runs"][0]["user"] == "alice"
    assert data["runs"][0]["k8s"] is True
    assert client.get("/overview", params={"owner": "empty"}, headers={"X-Token": "chief"}).json()["matched_runs"] == 0
    assert client.get("/overview", params={"offset": 1}, headers={"X-Token": "chief"}).json()["runs"] == []
    result = client.get("/overview/runs/run-one", headers={"X-Token": "chief"})
    assert result.json()["report"]["passed"] is True


def test_nonpriority_cannot_read_overview_or_cross_owner_results(tmp_path, monkeypatch):
    client = setup(tmp_path, monkeypatch)
    for route in ["/overview", "/overview/summary", "/overview/runs/run-one"]:
        assert client.get(route, headers={"X-Token": "alice"}).status_code == 403
    assert client.get("/runs/run-one", headers={"X-Token": "chief"}).status_code == 404
    assert client.get("/overview", params={"limit": 501}, headers={"X-Token": "chief"}).status_code == 422
    assert client.get("/overview/runs/missing", headers={"X-Token": "chief"}).status_code == 404


def test_workload_counts_and_recent_errors(tmp_path, monkeypatch):
    client = setup(tmp_path, monkeypatch)
    monkeypatch.delenv("COSMOSFORGE_DATABASE_URL", raising=False)
    from cosmosforge.server.queue import sqlite_queue

    now = datetime.now(timezone.utc)
    jobs = [
        ("mixed", "a", "alice", "eval", False, "running", None),
        ("mixed", "b", "alice", "eval", False, "running", None),
        ("mixed", "c", "alice", "eval", True, "queued", None),
        ("pending", "a", "bob", "rollout", True, "queued", None),
        ("recent", "a", "bob", "rollout", False, "error", now - timedelta(minutes=2)),
        ("recent", "b", "bob", "rollout", True, "error", now - timedelta(minutes=3)),
        ("old", "a", "bob", "rollout", False, "error", now - timedelta(hours=2)),
        ("quality-fail", "a", "bob", "rollout", False, "done", now - timedelta(minutes=1)),
        ("quality-fail", "b", "bob", "rollout", True, "done", now - timedelta(minutes=10)),
        ("mixed", "d", "alice", "eval", True, "done", now - timedelta(minutes=1)),
        ("recent", "c", "bob", "rollout", True, "done", now - timedelta(minutes=1)),
        ("finished", "a", "carol", "eval", False, "done", now - timedelta(hours=2)),
        ("finished", "b", "carol", "eval", False, "done", now - timedelta(minutes=1)),
        ("old-done", "a", "carol", "eval", False, "done", now - timedelta(hours=2)),
        ("cancelled", "a", "carol", "eval", False, "done", now - timedelta(minutes=2)),
        ("cancelled", "b", "carol", "eval", False, "cancelled", now - timedelta(minutes=1)),
    ]
    with sqlite_queue._connect() as db:
        db.executemany("""INSERT INTO jobs(run_id, task_id, owner, kind, settings, state,
                       ordinal, finished_at) VALUES (?, ?, ?, ?, ?, ?, 0, ?)""",
                       [(run, task, owner, kind, json.dumps({"k8s": k8s}), state,
                         finished.timestamp() if finished else None)
                        for run, task, owner, kind, k8s, state, finished in jobs])
    headers = {"X-Token": "chief"}
    response = client.get("/overview/summary", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["backends"]["docker"] == {
        "slots": {"used": 2, "limit": 5, "free": 3},
        "runs": {"review": {"running": 1, "pending": 0}, "rollout": {"running": 0, "pending": 0}},
    }
    assert data["backends"]["k8s"]["runs"] == {
        "review": {"running": 0, "pending": 1}, "rollout": {"running": 0, "pending": 1},
    }
    assert data["users"] == [
        {"user": "alice", "running": 1, "pending": 0, "completed_last_hour": 0},
        {"user": "bob", "running": 0, "pending": 1, "completed_last_hour": 1},
        {"user": "carol", "running": 0, "pending": 0, "completed_last_hour": 1},
    ]
    assert data["recent_errors"]["total"] == 1
    assert data["recent_errors"]["runs"] == [{
        "run_id": "recent", "user": "bob", "kind": "rollout", "backends": ["docker", "k8s"],
        "failed_tasks": 2, "latest_error_at": (now - timedelta(minutes=2)).isoformat(),
    }]
    filtered = client.get("/overview/summary", headers=headers, params={"owner": "bob", "offset": 1}).json()
    assert filtered["backends"]["docker"]["slots"]["used"] == 2
    assert filtered["backends"]["docker"]["runs"]["review"]["running"] == 0
    assert filtered["recent_errors"]["total"] == 1
    assert filtered["recent_errors"]["runs"] == []
    assert filtered["users"] == [data["users"][1]]
    done = client.get("/overview/summary", headers=headers, params={"state": "done", "kind": "review"}).json()
    assert done["users"] == [data["users"][2]]
