import base64
import io
import os
import subprocess
import tarfile
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from cosmosforge import config
from cosmosforge.client import cli
from cosmosforge.client.commands import folders as folder_commands
from cosmosforge.server import api, store
from cosmosforge.server.queue import job_queue


def _archive(task_dir):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as archive:
        archive.add(task_dir, arcname=task_dir.name)
    return stream.getvalue()


def _make_task(task, instruction=""):
    for name in ("task.toml", "environment/Dockerfile", "solution/solve.sh", "tests/test.sh"):
        path = task / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
    (task / "instruction.md").write_text(instruction)
    return task


def _local_client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path / "server")
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "server/users")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "server/runs")
    monkeypatch.setattr(api, "_auth", lambda token: "alice")
    client = TestClient(api.app)

    @contextmanager
    def local_client(_config):
        yield client

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(folder_commands, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", local_client)
    return client


@pytest.mark.parametrize("batch", [False, True])
def test_auto_refine_uploads_only_the_refined_copy(tmp_path, monkeypatch, batch):
    task = _make_task(tmp_path / "inputs" / "example")
    _local_client(tmp_path, monkeypatch)
    dockerfile = task / "environment/Dockerfile"
    original = (
        "FROM python:3.12\n"
        "RUN pip install --no-cache-dir numpy>=2.0,<3 \\\n"
        "    'scipy>=1' pandas<=3\n"
        "RUN pip install numpy >build.log\n"
        "RUN mkdir -p /tmp/example \\\\\n"
        " && echo ready\n"
        'RUN ["pip", "install", "numpy>=2"]\n'
    )
    dockerfile.write_text(original)
    verifier = task / "tests/Dockerfile"
    verifier_source = (
        "# RUN printf '%s' '<COMMENT_BASE64>' | base64 -d\n"
        "RUN printf '%s' 'aGVsbG8=' | base64 --decode\n"
    )
    verifier.write_text(verifier_source)
    expected = original.replace("numpy>=2.0,<3", "'numpy>=2.0,<3'").replace("pandas<=3", "'pandas<=3'")
    expected = expected.replace(" \\\\\n &&", " \\\n &&")
    runner = CliRunner()
    if batch:
        command = ["submit-folder", str(task.parent), "--name", "batch"]
        folder = "batch"
    else:
        command = ["submit", str(task)]
        folder = "default"
    result = runner.invoke(cli.app, command + ["--auto-refine"])
    assert result.exit_code == 0, result.output
    assert "environment/Dockerfile:2" in result.output
    assert "environment/Dockerfile:5: repaired RUN continuation" in result.output
    assert "unfilled Base64 placeholder" not in result.output
    payload = store.find_task_payload("alice", f"{folder}/example")
    assert (payload / "environment/Dockerfile").read_text() == expected
    assert (payload / "tests/Dockerfile").read_text() == verifier_source
    assert dockerfile.read_text() == original
    if batch:
        result = runner.invoke(cli.app, command + ["--auto-refine"])
        assert result.exit_code == 0, result.output
        assert "skipped: identical content" in result.output
    else:
        result = runner.invoke(cli.app, command + ["--name", "unrefined"])
        assert result.exit_code == 0, result.output
        payload = store.find_task_payload("alice", "default/unrefined")
        assert (payload / "environment/Dockerfile").read_text() == original


@pytest.mark.parametrize("batch", [False, True])
@pytest.mark.parametrize("problem", ["placeholder", "line_length"])
def test_auto_refine_rejects_before_storing_task(tmp_path, monkeypatch, batch, problem):
    task = _make_task(tmp_path / "inputs" / "bad")
    client = _local_client(tmp_path, monkeypatch)
    if problem == "placeholder":
        source = "RUN printf '%s' \\\n    '<README_BASE64>' | base64 -d > README.txt\n"
        message = "tests/Dockerfile:2: unfilled Base64 placeholder <README_BASE64>"
    else:
        source = "#" + "a" * 65535 + "\n"
        message = "tests/Dockerfile:1: line is 65,536 bytes"
    (task / "tests/Dockerfile").write_text(source)
    if batch:
        _make_task(task.parent / "good")
        command = ["submit-folder", str(task.parent), "--name", "batch"]
        folder = "batch"
    else:
        command = ["submit", str(task)]
        folder = "default"
    result = CliRunner().invoke(cli.app, command + ["--auto-refine"])
    assert result.exit_code == 1, result.output
    assert message in result.output
    assert "This task submission was not stored. Fix the listed issues and resubmit." in result.output
    assert [row["name"] for row in client.get(f"/folders/{folder}").json()] == (["good"] if batch else [])


def test_auto_refine_uploads_split_base64_with_identical_decoded_bytes(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "example")
    _local_client(tmp_path, monkeypatch)
    data = bytes(range(256)) * 200
    encoded = base64.b64encode(data).decode()
    source = f"RUN printf '%s' '{encoded}' | base64 -d > decoded.bin\n"
    dockerfile = task / "tests/Dockerfile"
    dockerfile.write_text(source)

    result = CliRunner().invoke(cli.app, ["submit", str(task), "--auto-refine"])
    assert result.exit_code == 0, result.output
    assert "tests/Dockerfile:1: split oversized inline Base64" in result.output
    payload = store.find_task_payload("alice", "default/example")
    rewritten = (payload / "tests/Dockerfile").read_text()
    assert all(len(line.encode()) <= 65535 for line in rewritten.splitlines())
    subprocess.run(["/bin/sh", "-c", rewritten.removeprefix("RUN ")], cwd=tmp_path, check=True)
    assert (tmp_path / "decoded.bin").read_bytes() == data
    assert dockerfile.read_text() == source


def test_named_task_and_folder_eval(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "inputs" / "example")
    client = _local_client(tmp_path, monkeypatch)

    single = client.post("/tasks", files={"file": ("example.tar.gz", _archive(task))})
    assert single.status_code == 200, single.text
    assert single.json() == {"task_id": "default/example"}
    assert store.find_task_payload("alice", "default/example").is_dir()
    duplicate = client.post("/tasks", files={"file": ("example.tar.gz", _archive(task))})
    assert duplicate.status_code == 409
    assert client.post("/folders", data={"name": "batch"}).status_code == 200
    assert client.post("/folders", data={"name": "batch"}).status_code == 409

    result = CliRunner().invoke(cli.app, ["submit-folder", str(task.parent), "--name", "batch-2"])
    assert result.exit_code == 0, result.output
    assert "batch-2/example" in result.output
    assert [t["task_id"] for t in client.get("/folders/batch-2").json()] == ["batch-2/example"]

    eval_result = CliRunner().invoke(cli.app, ["eval", "batch-2", "--check",
                                                 "format,ngrams", "--docker", "--detach"])
    assert eval_result.exit_code == 0, eval_result.output
    run_id = eval_result.output.split("RUN_ID=")[1].splitlines()[0]
    snapshot = job_queue.snapshot(run_id)
    assert snapshot["queued"] == 1
    assert snapshot["tasks"][0]["task_id"] == "batch-2/example"
    assert store.load_run_meta(run_id)["checks"] == ["format", "ngrams"]


def test_resubmit_folder_merges_and_resolves_conflicts(tmp_path, monkeypatch):
    root = tmp_path / "inputs"
    tasks = {name: _make_task(root / name, "original")
             for name in ("identical", "new", "skip", "write")}
    client = _local_client(tmp_path, monkeypatch)
    args = ["submit-folder", str(root), "--name", "batch"]
    runner = CliRunner()
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output

    old_meta = config.task_dir("alice", "batch/identical") / "upload.json"
    old_record = old_meta.read_bytes()
    os.utime(tasks["identical"] / "instruction.md", (100, 100))
    for name in ("new", "skip", "write"):
        (tasks[name] / "instruction.md").write_text("changed")
    _make_task(root / "added", "added")
    _make_task(root / "new-v0", "reserved")
    reserved = client.post("/tasks", data={"folder": "batch"},
                           files={"file": ("new-v0.tar.gz", _archive(root / "new-v0"))})
    assert reserved.status_code == 200, reserved.text

    result = runner.invoke(cli.app, args, input="n\ns\nw\n")
    assert result.exit_code == 0, result.output
    assert result.output.count("Choose write (w)") == 3
    assert "batch/identical (skipped: identical content)" in result.output
    assert "batch/new-v1" in result.output
    assert "batch/skip (skipped)" in result.output
    assert "batch/write (overwritten)" in result.output
    assert "Uploading identical" not in result.output
    assert "Uploading skip" not in result.output
    assert result.output.index("new conflicts with") < result.output.index("Uploading new [")
    assert result.output.index("write conflicts with") < result.output.index("Uploading write [")
    assert result.output.count("Uploading new [") == 1
    assert result.output.count("Uploading write [") == 1
    assert old_meta.read_bytes() == old_record
    expected = {"added": "added", "identical": "original", "new": "original",
                "new-v0": "reserved", "new-v1": "changed", "skip": "original", "write": "changed"}
    assert {t["name"] for t in client.get("/folders/batch").json()} == set(expected)
    for name, instruction in expected.items():
        assert (store.find_task_payload("alice", f"batch/{name}") / "instruction.md").read_text() == instruction


def test_invalid_and_stale_overwrites_leave_current_task_intact(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "inputs" / "example", "original")
    client = _local_client(tmp_path, monkeypatch)
    instruction = task / "instruction.md"

    def upload(**data):
        return client.post("/tasks", data=data, files={"file": ("example.tar.gz", _archive(task))})

    assert upload(conflict="compare").status_code == 200
    instruction.write_text("first edit")
    result = upload(conflict="compare")
    assert result.status_code == 409
    original_hash = result.json()["detail"]["content_hash"]
    assert upload(conflict="write", expected_hash=original_hash).status_code == 200

    instruction.write_text("second edit")
    stale = upload(conflict="write", expected_hash=original_hash)
    assert stale.status_code == 409

    instruction.unlink()
    current_hash = stale.json()["detail"]["content_hash"]
    assert upload(conflict="write", expected_hash=current_hash).status_code == 400
    payload = store.find_task_payload("alice", "default/example")
    assert (payload / "instruction.md").read_text() == "first edit"
    assert not list((config.SERVER_ROOT / "incoming").iterdir())


def test_submit_one_task_add_and_replace_named_target(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "local-name", "original")
    client = _local_client(tmp_path, monkeypatch)
    assert client.post("/folders", data={"name": "batch"}).status_code == 200
    runner = CliRunner()
    args = ["submit", str(task), "--folder", "batch", "--name", "remote-name"]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert "TASK_ID=batch/remote-name" in result.output
    payload = store.find_task_payload("alice", "batch/remote-name")
    (task / "instruction.md").write_text("replacement")
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 1
    assert "--replace" in result.output
    assert (payload / "instruction.md").read_text() == "original"
    result = runner.invoke(cli.app, args + ["--replace"])
    assert result.exit_code == 0, result.output
    assert "TASK_ID=batch/remote-name" in result.output
    assert (payload / "instruction.md").read_text() == "replacement"
    assert [t["name"] for t in client.get("/folders/batch").json()] == ["remote-name"]
    result = runner.invoke(cli.app, args + ["--replace"])
    assert result.exit_code == 0, result.output


def test_submit_missing_target_and_invalid_name(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "example")
    client = _local_client(tmp_path, monkeypatch)
    runner = CliRunner()
    result = runner.invoke(cli.app, ["submit", str(task), "--replace"])
    assert result.exit_code == 1
    assert "omit --replace" in result.output
    assert client.get("/folders/default").json() == []
    for name in ("../escape", "", "a/b"):
        result = runner.invoke(cli.app, ["submit", str(task), "--name", name])
        assert result.exit_code == 2, result.output
    result = runner.invoke(cli.app, ["submit", str(task), "--folder", "missing"])
    assert result.exit_code == 1
    assert "existing --folder" in result.output
    result = runner.invoke(cli.app, ["submit", str(task)])
    assert result.exit_code == 0, result.output
    assert "TASK_ID=default/example" in result.output


def test_submit_replace_rejects_concurrent_change(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "example", "original")
    client = _local_client(tmp_path, monkeypatch)
    runner = CliRunner()
    args = ["submit", str(task)]
    assert runner.invoke(cli.app, args).exit_code == 0
    real_upload = cli.upload_archive

    def concurrent_upload(c, archive, label, folder, **kwargs):
        (task / "instruction.md").write_text("concurrent edit")
        response = client.post("/tasks", data={"conflict": "write", "expected_hash": kwargs["expected_hash"]},
                               files={"file": ("example.tar.gz", _archive(task))})
        assert response.status_code == 200
        return real_upload(c, archive, label, folder, **kwargs)

    monkeypatch.setattr(cli, "upload_archive", concurrent_upload)
    (task / "instruction.md").write_text("my edit")
    result = runner.invoke(cli.app, args + ["--replace"])
    assert result.exit_code == 1, result.output
    assert "inspect it before retrying" in result.output
    assert (store.find_task_payload("alice", "default/example") / "instruction.md").read_text() == "concurrent edit"


def test_submit_replace_preserves_task_used_by_queued_run(tmp_path, monkeypatch):
    task = _make_task(tmp_path / "example", "original")
    _local_client(tmp_path, monkeypatch)
    runner = CliRunner()
    args = ["submit", str(task)]
    assert runner.invoke(cli.app, args).exit_code == 0
    job_queue.submit("run-active", "alice", ["default/example"], "eval", {"checks": ["format"]})
    (task / "instruction.md").write_text("replacement")
    result = runner.invoke(cli.app, args + ["--replace"])
    assert result.exit_code == 1, result.output
    assert (store.find_task_payload("alice", "default/example") / "instruction.md").read_text() == "original"
    assert job_queue.snapshot("run-active")["queued"] == 1


@pytest.mark.parametrize("batch", [False, True])
def test_server_auto_refines_only_the_enabled_account(tmp_path, monkeypatch, batch):
    from cosmosforge.server.storage import state

    task = _make_task(tmp_path / "inputs" / "example")
    _local_client(tmp_path, monkeypatch)
    state.write(config.USERS_DIR / "linxinjie" / "submission.json", {"auto_refine": True})
    dockerfile = task / "environment/Dockerfile"
    original = "FROM python:3.12\nRUN pip install numpy>=2\n"
    dockerfile.write_text(original)
    command = (["submit-folder", str(task.parent), "--name", "batch"]
               if batch else ["submit", str(task)])
    folder = "batch" if batch else "default"

    for owner, expected in [("linxinjie", original.replace("numpy>=2", "'numpy>=2'")),
                            ("alice", original)]:
        monkeypatch.setattr(api, "_auth", lambda _, owner=owner: owner)
        result = CliRunner().invoke(cli.app, command)
        assert result.exit_code == 0, result.output
        payload = store.find_task_payload(owner, f"{folder}/example")
        assert (payload / "environment/Dockerfile").read_text() == expected
    assert dockerfile.read_text() == original


def test_server_auto_refine_rejects_before_install(tmp_path, monkeypatch):
    from cosmosforge.server.storage import state

    task = _make_task(tmp_path / "example")
    (task / "environment/Dockerfile").write_text(
        "FROM python:3.12\nRUN printf '%s' '<FIXTURE_BASE64>' | base64 -d > /tmp/fixture\n"
    )
    client = _local_client(tmp_path, monkeypatch)
    state.write(config.USERS_DIR / "alice" / "submission.json", {"auto_refine": True})
    response = client.post("/tasks", files={"file": ("example.tar.gz", _archive(task))})
    assert response.status_code == 422, response.text
    assert "unfilled Base64 placeholder" in response.json()["detail"]
    assert not (config.folder_dir("alice", "default") / "tasks/example").exists()
