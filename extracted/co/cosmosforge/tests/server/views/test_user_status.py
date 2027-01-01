import asyncio
import json

import httpx
from anyio import fail_after, to_thread
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.core.environment.review_progress import write_progress
from cosmosforge.server import api, store
from cosmosforge.server.queue import sqlite_queue


def test_status_remains_available_when_regular_http_threads_are_busy(monkeypatch):
    monkeypatch.setattr(api, "_user_status_snapshot", lambda token: {"user": token})

    async def check():
        limiter = to_thread.current_default_thread_limiter()
        limiter.total_tokens = 1
        async with limiter, httpx.AsyncClient(
                transport=httpx.ASGITransport(app=api.app), base_url="http://test") as client:
            with fail_after(3):
                response = await client.get("/status", headers={"X-Token": "alice"})
        assert response.json() == {"user": "alice"}

    asyncio.run(check())


def test_status_shows_mixed_folder_and_only_current_users_tasks(tmp_path, monkeypatch):
    monkeypatch.delenv("COSMOSFORGE_DATABASE_URL", raising=False)
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: token)
    store.save_run_meta("run-review", {"user": "alice", "task_id": "batch"})
    sqlite_queue.submit("run-review", "alice", ["batch/a", "batch/b", "batch/c"], "eval",
                        {"checks": ["format", "rubrics"], "task_backends": {"batch/b": {"backend": "k8s"}}})
    sqlite_queue.submit("run-rollout", "alice", ["batch/a"], "rollout", {"n": 3})
    sqlite_queue.submit("run-other", "bob", ["private"], "eval", {})
    with sqlite_queue._connect() as db:
        db.execute("""UPDATE jobs SET state=CASE
            WHEN run_id='run-review' AND task_id='batch/c' THEN 'done'
            WHEN run_id='run-review' AND task_id='batch/b' THEN 'queued'
            ELSE 'running' END""")
    review = config.run_dir("run-review") / "harbor/batch__a/local"
    write_progress(review, {"format": "passed"}, ["rubrics"], 2)
    rollout = config.run_dir("run-rollout") / "harbor/batch__a/cosmosforge-rollout"
    for name, body in {"finished": {"finished_at": "2026-11-23", "exception_info": {}},
                       "in-progress": {"finished_at": None}}.items():
        trial = rollout / name
        trial.mkdir(parents=True)
        (trial / "result.json").write_text(json.dumps(body))

    response = TestClient(api.app).get("/status", headers={"X-Token": "alice"})
    assert response.status_code == 200
    data = response.json()
    assert "run-other" not in response.text and "private" not in response.text
    assert data["backends"]["docker"]["runs"]["running"] == 2
    assert data["backends"]["k8s"]["runs"]["queued"] == 1
    assert data["backends"]["docker"]["slots"]["used"] == 2
    runs = {run["run_id"]: run for run in data["active_runs"]}
    assert runs["run-review"]["target"] == "batch"
    tasks = runs["run-review"]["tasks"]
    assert [(task["task_id"], task["backend"], task["state"]) for task in tasks] == [
        ("batch/a", "docker", "running"), ("batch/b", "k8s", "queued"), ("batch/c", "docker", "done")]
    assert tasks[0]["review"] == {"completed": {"format": "passed"}, "current": ["rubrics"], "attempt": 2}
    assert runs["run-rollout"]["tasks"][0]["rollout"] == {"finished": 1, "total": 3, "errors": 0, "next": 2}
