import json

import pytest
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.server import api
from cosmosforge.server.queue import limits, sqlite_queue


def configure(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    data = {
        "priority_users": ["bob", "carol"],
        "pools": {"docker": {"global": 3, "default_user": 1},
                  "k8s": {"global": 4, "default_user": 1}},
        "users": {"bob": {"docker": 2, "k8s": 3}, "carol": {"docker": 1}},
    }
    path = tmp_path / "scheduler.json"
    path.write_text(json.dumps(data))
    return path, data


def test_priority_list_and_backend_user_limits(tmp_path, monkeypatch):
    configure(tmp_path, monkeypatch)
    for owner in ("alice", "bob", "carol"):
        for backend in (False, True):
            sqlite_queue.submit(f"{owner}-{backend}", owner, ["a", "b", "c", "d"],
                                "eval", {"k8s": backend})
    rows = [sqlite_queue.claim() for _ in range(7)]
    assert rows[0]["owner"] == "bob"
    assert rows[1]["owner"] == "carol"
    assert sqlite_queue.claim() is None
    assert sum(r["owner"] == "bob" and not json.loads(r["settings"])["k8s"] for r in rows) == 2
    assert sum(r["owner"] == "bob" and json.loads(r["settings"])["k8s"] for r in rows) == 3
    assert limits.worker_count() == 7


def test_api_uses_same_custom_limit(tmp_path, monkeypatch):
    configure(tmp_path, monkeypatch)
    monkeypatch.setenv("BINGXING_DEEPSEEK_API_KEY", "fake-key")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "https://provider.example")
    monkeypatch.setattr(api, "_auth", lambda token: "bob")
    monkeypatch.setattr(api.store, "find_task_payload", lambda *args: tmp_path)
    monkeypatch.setattr(api.job_queue, "submit_prepared", lambda *args: None)
    client = TestClient(api.app)
    assert client.post("/rollout/local", data={"task_id": "task", "concurrency": 3}).status_code == 422
    assert client.post("/rollout/local", data={"task_id": "task", "concurrency": 2}).status_code == 202


def test_edit_is_reloaded_without_mutating_cached_policy(tmp_path, monkeypatch):
    path, data = configure(tmp_path, monkeypatch)
    limits.policy()["users"]["bob"]["docker"] = 99
    assert limits.user_budget(limits.policy(), "bob", False) == 2
    data["users"]["bob"]["docker"] = 1
    path.write_text(json.dumps(data) + "\n")
    assert limits.user_budget(limits.policy(), "bob", False) == 1


@pytest.mark.parametrize("invalid", [0, -1, True, "2", 5])
def test_reject_invalid_user_limit(tmp_path, monkeypatch, invalid):
    path, data = configure(tmp_path, monkeypatch)
    data["users"]["bob"]["docker"] = invalid
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        limits.policy()


def test_explicit_missing_file_does_not_fall_back(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_SCHEDULER_CONFIG", str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError):
        limits.policy()


def test_rollout_override_is_owner_specific_and_reloaded(tmp_path, monkeypatch):
    path, data = configure(tmp_path, monkeypatch)
    data['users']['bob']['rollout'] = 48
    path.write_text(json.dumps(data))
    policy = limits.policy()
    assert limits.rollout_budget(policy, 'bob') == 48
    assert limits.rollout_budget(policy, 'alice') == 24
    assert policy['rollout']['global'] == 64
    data['users']['bob']['rollout'] = 32
    path.write_text(json.dumps(data) + '\n')
    assert limits.rollout_budget(limits.policy(), 'bob') == 32


@pytest.mark.parametrize('value', [0, -1, True, '48', 65])
def test_rollout_override_validated(tmp_path, monkeypatch, value):
    path, data = configure(tmp_path, monkeypatch)
    data['users']['bob']['rollout'] = value
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        limits.policy()
