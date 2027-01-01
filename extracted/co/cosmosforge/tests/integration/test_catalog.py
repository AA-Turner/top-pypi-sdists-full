import asyncio
import json
from contextlib import contextmanager

import httpx
from anyio import fail_after
from fastapi.testclient import TestClient
from rich.console import Console
from typer.testing import CliRunner

from cosmosforge import config
from cosmosforge.server import api, catalog, store
from cosmosforge.client import cli
from cosmosforge.client.commands import catalog as rendering
from cosmosforge.client.commands import folders as commands


def test_folder_listing_can_run_while_folder_detail_pool_is_full(monkeypatch):
    monkeypatch.setattr(api, "_auth", lambda token: token)
    monkeypatch.setattr(catalog, "folders", lambda user, **kwargs: [{"name": user}])

    async def check():
        limiter = api._catalog_threads
        borrowers = [object() for _ in range(limiter.total_tokens)]
        for borrower in borrowers:
            limiter.acquire_on_behalf_of_nowait(borrower)
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app),
                                         base_url="http://test") as client:
                with fail_after(2):
                    response = await client.get("/folders", headers={"X-Token": "alice"})
                assert response.json() == [{"name": "alice"}]
        finally:
            for borrower in borrowers:
                limiter.release_on_behalf_of(borrower)

    asyncio.run(check())


def test_catalog_counts_and_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "users")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: token)
    for task_id in ["batch/a", "batch/b", "legacy"]:
        payload = config.task_payload_dir("alice", task_id)
        payload.mkdir(parents=True)
        (payload / "instruction.md").write_bytes(b"hello")
        (payload / "link").symlink_to(tmp_path)
        store._write_json(payload.parent / "upload.json", {"uploaded_at": "2026-11-14T12:00:00"})
    store.create_folder("alice", "empty")
    for run, owner, kind, members in [
        ("r1", "alice", "eval", ["batch/a", "batch/b", "batch/a"]),
        ("r2", "alice", "rollout", ["batch/a", "batch/b"]),
        ("r3", "alice", "review", ["batch/a"]),
        ("r4", "bob", "eval", ["batch/a"]),
    ]:
        store.save_run_meta(run, {"user": owner, "kind": kind, "task_ids": members,
                                 "n": 10, "checks": ["format", "ngrams"], "state": "cancelled"})
    store.save_run_meta("old", {"user": "alice", "task_id": "legacy"})
    client = TestClient(api.app)
    rows = client.get("/tasks", headers={"X-Token": "alice"}).json()
    by_id = {r["task_id"]: r for r in rows}
    assert by_id["batch/a"]["review_count"] == 2
    assert by_id["batch/b"]["review_count"] == 1
    assert by_id["batch/a"]["rollout_count"] == 1
    assert by_id["legacy"]["review_count"] == 1
    assert by_id["legacy"]["folder"] is None
    assert all(r["size_bytes"] == 5 for r in rows)
    assert json.loads((config.task_dir("alice", "batch/a") / "upload.json").read_text())["size_bytes"] == 5
    folders = {r["name"]: r for r in catalog.folders("alice")}
    assert folders["batch"]["task_count"] == 2
    assert folders["batch"]["size_bytes"] == 10
    assert folders["batch"]["review_count"] == 2
    assert folders["batch"]["rollout_count"] == 1
    assert folders["empty"]["latest_uploaded_at"] is None
    assert client.get("/tasks", headers={"X-Token": "bob"}).json() == []
    assert client.get("/folders/batch", headers={"X-Token": "bob"}).status_code == 404


def test_cli_catalog(monkeypatch):
    rows = [{"task_id": "default/old", "uploaded_at": "2026-11-13T01:00:00",
             "size_bytes": 2048, "review_count": 3, "rollout_count": 2},
            {"task_id": "default/new", "uploaded_at": "2026-11-14T01:00:00",
             "size_bytes": 0, "review_count": 0, "rollout_count": 0}]
    seen = []
    class Client:
        def get(self, path, *, params=None):
            seen.append(path)
            return httpx.Response(200, json=rows if path != "/folders" else [
                {"name": "default", "task_count": 2, "size_bytes": 2048,
                 "latest_uploaded_at": "2026-11-14T01:00:00", "review_count": 3, "rollout_count": 2}])
    @contextmanager
    def connect(_):
        yield Client()
    monkeypatch.setattr(cli, "_client", connect)
    monkeypatch.setattr(cli, "load_config", lambda: None)
    monkeypatch.setattr(commands, "load_config", lambda: None)
    runner = CliRunner()
    for width in [80, 160]:
        monkeypatch.setattr(rendering, "Console", lambda: Console(width=width))
        result = runner.invoke(cli.app, ["tasks"])
        assert result.exit_code == 0, result.output
        assert result.output.index("default/new") < result.output.index("default/old")
        assert "Review" in result.output and "2.0 KiB" in result.output
        result = runner.invoke(cli.app, ["folders"])
        assert result.exit_code == 0 and "default" in result.output
    result = runner.invoke(cli.app, ["tasks", "--output", "json"])
    assert json.loads(result.output)[0]["task_id"] == "default/new"
    result = runner.invoke(cli.app, ["folder", "default", "--names-only"])
    assert json.loads(result.output) == ["default/new", "default/old"]
    runner.invoke(cli.app, ["tasks", "--folder", "default"])
    assert seen[-1] == "/folders/default"
    assert runner.invoke(cli.app, ["tasks", "--sort", "bad"]).exit_code == 2
    assert runner.invoke(cli.app, ["folders", "--output", "csv"]).exit_code == 2


def test_folder_checks_use_current_upload_latest_review_and_complete_rollouts(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "users")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: token)
    task_id = "batch/a"
    path = config.task_dir("alice", task_id)
    path.mkdir(parents=True)
    store._write_json(path / "upload.json", {"uploaded_at": "current", "size_bytes": 0})

    def run(run_id, kind, order, report=None, *, version="current", state="done"):
        store.save_run_meta(run_id, {"user": "alice", "kind": kind, "state": state,
                                    "task_id": task_id, "started_at": order, "task_provenance": [
                                        {"task_id": task_id, "upload": {"uploaded_at": version}}]})
        if report:
            store.save_report(run_id, json.dumps({"task_id": task_id, **report}))

    def rollout(*rewards, partial=False):
        return {"n": len(rewards), "trials": [
            {"index": index, "reward": reward, "agent_usage": {"partial": partial}}
            for index, reward in enumerate(rewards, 1)]}

    run("old-review", "eval", "1", {"checks": [{"name": "rubrics", "ladder_check": {"passed": True}}]})
    run("new-review", "eval", "2", state="running")
    run("replaced-review", "eval", "3", version="previous")
    run("rollout-zero", "rollout", "4", rollout(0, 0))
    run("rollout-one", "rollout", "5", rollout(1))
    run("rollout-partial", "rollout", "6", rollout(1, partial=True))
    run("rollout-replaced", "rollout", "7", rollout(1), version="previous")
    run("rollout-active", "rollout", "8", rollout(1), state="running")
    calls = []

    def snapshots(selected):
        calls.append(selected)
        return {}

    monkeypatch.setattr(catalog.job_queue, "catalog_snapshots", snapshots)
    client = TestClient(api.app, headers={"X-Token": "alice"})
    row, = client.get("/folders/batch").json()
    assert row["ladder_check"] is None and row["ladder_run_id"] == "new-review"
    assert row["rollout_check"] is True
    assert row["rollout_run_ids"] == ["rollout-one", "rollout-zero"]
    assert len(calls) == 1 and "old-review" not in calls[0] and "rollout-replaced" not in calls[0]
    row, = client.get("/folders/batch", params={"include_checks": "false"}).json()
    assert "ladder_check" not in row and len(calls) == 1
