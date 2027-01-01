import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.server import api, store


def test_owner_can_list_and_download_complete_harbor_files(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: token)

    def expensive_lookup(*args, **kwargs):
        pytest.fail("artifact requests should not query the job queue")

    monkeypatch.setattr(api.job_queue, "snapshot", expensive_lookup)
    store.save_run_meta("run-1", {"user": "alice", "kind": "eval", "task_id": "task",
                                 "state": "running"})
    job = config.run_dir("run-1") / "harbor" / "task" / "rubrics" / "job"
    job.mkdir(parents=True)
    (job / "check_report.json").write_text('{"results": []}')
    (job / "trial.log").write_text("Harbor trial log")
    client = TestClient(api.app)

    listing = client.get("/runs/run-1/artifacts", headers={"X-Token": "alice"})
    assert listing.status_code == 200
    assert [item["path"] for item in listing.json()["files"]] == [
        "task/rubrics/job/check_report.json", "task/rubrics/job/trial.log"]
    file = client.get("/runs/run-1/artifacts/task/rubrics/job/check_report.json",
                      headers={"X-Token": "alice"})
    assert file.status_code == 200 and file.json() == {"results": []}
    assert client.get("/runs/run-1/artifacts", headers={"X-Token": "bob"}).status_code == 404
    assert client.get("/runs/run-1/artifacts/task/rubrics/job/trial.log",
                      headers={"X-Token": "bob"}).status_code == 404
    with pytest.raises(HTTPException) as error:
        api.get_artifact("run-1", "../meta.json", "alice")
    assert error.value.status_code == 404


def test_artifact_limit_skips_later_subtrees_and_full_stream_is_ordered(tmp_path, monkeypatch):
    import os

    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(api, "_auth", lambda token: token)
    store.save_run_meta("batch", {"user": "alice", "kind": "rollout", "task_id": "batch"})
    root = config.run_dir("batch") / "harbor"
    (root / "a").mkdir(parents=True)
    (root / "a.log").write_bytes(b"abc")
    (root / "a/trajectory.json").write_bytes(b"{}")
    (root / "a/link").symlink_to(root / "a.log")
    (root / "outside").symlink_to(tmp_path)
    (root / "z").mkdir()
    for n in range(520):
        (root / "z" / f'文"{n}').touch()
    client = TestClient(api.app, headers={"X-Token": "alice"})
    url = "/runs/batch/artifacts"
    assert client.get(url + "?limit=0").status_code == 422
    with monkeypatch.context() as patch:
        original = os.scandir
        visited = []

        def scan(fd):
            visited.append(fd)
            return original(fd)

        patch.setattr(os, "scandir", scan)
        page = client.get(url + "?limit=1").json()
        assert len(visited) == 2
    assert page == {"files": [{"path": "a.log", "bytes": 3}], "has_more": True}
    full = client.get(url).json()["files"]
    assert len(full) == 522
    assert full[1] == {"path": "a/trajectory.json", "bytes": 2}
    assert [e["path"] for e in full] == sorted(e["path"] for e in full)
    assert client.get(url + "?limit=522").json() == {"files": full, "has_more": False}
