from contextlib import contextmanager

import httpx
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from cosmosforge import config
from cosmosforge.client import cli
from cosmosforge.server import api, store
from cosmosforge.server.queue import job_queue


def test_owner_cancels_queued_run(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: token)
    store.save_run_meta("run-queued", {"user": "alice", "kind": "eval",
                                       "task_id": "task"})
    job_queue.submit("run-queued", "alice", ["task"], "eval", {})
    client = TestClient(api.app)
    assert client.post("/runs/run-queued/cancel", headers={"X-Token": "bob"}).status_code == 404
    response = client.post("/runs/run-queued/cancel", headers={"X-Token": "alice"})
    assert response.status_code == 200
    assert response.json() == {"cancelled": 1, "stopping": 0}
    assert job_queue.snapshot("run-queued")["state"] == "cancelled"


def test_sqlite_refuses_running_cancel(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    store.save_run_meta("run-active", {"user": "alice", "kind": "eval",
                                       "task_id": "task"})
    job_queue.submit("run-active", "alice", ["task"], "eval", {})
    assert job_queue.claim(1, 1)
    response = TestClient(api.app).post("/runs/run-active/cancel")
    assert response.status_code == 409
    assert job_queue.snapshot("run-active")["state"] == "running"


def test_cancel_cli_reports_counts(monkeypatch):
    class Client:
        def post(self, path):
            assert path == "/runs/run-1/cancel"
            return httpx.Response(200, json={"cancelled": 3, "stopping": 2})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    result = CliRunner().invoke(cli.app, ["cancel", "run-1"])
    assert result.exit_code == 0, result.output
    assert "3 queued cancelled; 2 running stopping" in result.output
