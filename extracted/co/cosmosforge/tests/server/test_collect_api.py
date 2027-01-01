import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import tomli_w
from fastapi.testclient import TestClient

from cosmosforge import config
from cosmosforge.client.ladder import _load_ladder
from cosmosforge.client.train import remote
from cosmosforge.server import api, store
from cosmosforge.server.collect import bundle, destination

TASK = "source/example"
OWNER = "alice"
UPLOAD = {"uploaded_at": "2026-11-01T00:00:00+00:00", "content_hash": "recorded"}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    client = TestClient(api.app)
    (config.USERS_DIR / OWNER).mkdir(parents=True)
    (config.USERS_DIR / OWNER / "token").write_text("test-collect-token")
    source = config.task_payload_dir(OWNER, TASK)
    for name in ("README.md", "instruction.md", "environment/Dockerfile", "solution/solve.sh",
                 "tests/Dockerfile", "tests/test.sh", "tests/test_result.py"):
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# fixture")
    (source / "task.toml").write_text('''
schema_version = "1.4"
artifacts = [{ source = "/app/out", destination = "custom/out" }]
[task]
name = "science/example"
description = "Example"
keywords = ["old"]
[metadata]
domain = "physical-sciences"
field = "physics"
subfield = "optics"
tags = ["outdated"]
expert_time_estimate_hours = 5
[verifier]
timeout_sec = 60
environment_mode = "separate"
[verifier.environment]
network_mode = "no-network"
[agent]
timeout_sec = 28800
[environment]
cpus = 1
memory_mb = 2048
storage_mb = 10240
build_timeout_sec = 600
gpus = 0
network_mode = "public"
''')
    (source.parent / "upload.json").write_text(json.dumps(UPLOAD))
    storage = tmp_path / "oss"
    storage.mkdir()
    home = tmp_path / "ssh-home"
    home.mkdir()
    key = tmp_path / "identity"
    key.touch()
    monkeypatch.setattr(remote, "HOME", home)
    monkeypatch.setattr(remote, "STORAGE", storage)
    monkeypatch.setattr(Path, "is_mount", lambda self: self == storage)
    monkeypatch.setattr(remote, "pwd", SimpleNamespace(getpwuid=lambda _: SimpleNamespace(pw_name=OWNER)))
    monkeypatch.setattr(destination.transport, "call",
                        lambda request, stream, *, connection: remote.run(request, stream))
    train_config = config.SERVER_ROOT / "train-destinations.json"
    train_config.write_text(json.dumps({
        "training-prod": {"host": "storage.example.com", "folder": "training-prod",
                          "owners": {OWNER: {"identity_file": str(key)}}}
    }))
    snapshot = {}
    monkeypatch.setattr(api.job_queue, "snapshot", lambda rid, **_: snapshot[rid])

    def register(run_id, kind, report, *, started="2026-11-02", upload=UPLOAD, state="done"):
        store.save_run_meta(run_id, {"user": OWNER, "task_id": TASK, "kind": kind,
                                     "started_at": started,
                                     "task_provenance": [{"task_id": TASK, "upload": upload}],
                                     **({"checks": ["rubrics"]} if kind == "eval" else {})})
        snapshot[run_id] = {"state": state, "report": {**report, "task_id": TASK}}

    criteria = [{"name": name, "outcome": "pass"} for name in _load_ladder()]
    register("run-review", "eval", {"passed": True, "checks": [
        {"name": "rubrics", "status": "passed", "criteria": criteria}]})
    trials = []
    for index, reward in enumerate((0, 1), start=1):
        trial = config.run_dir("run-rollout") / "harbor" / str(index)
        trace = trial / "agent/trajectory.json"
        trace.parent.mkdir(parents=True)
        trace.write_text(json.dumps({"steps": [{"step_id": 1, "source": "agent"}]}))
        (trial / "result.json").write_text(json.dumps({
            "started_at": "2026-11-02T01:00:00Z", "finished_at": "2026-11-02T01:01:00Z",
            "agent_result": {"n_input_tokens": 10},
        }))
        (trial / "verifier").mkdir()
        (trial / "verifier/reward.txt").write_text(str(reward))
        (trial / "verifier/ctrf.json").write_text(json.dumps({"results": {"summary": {"tests": 1}}}))
        output = trial / "artifacts/custom"
        output.mkdir(parents=True)
        (output / "out").write_text(f"Output {index}")
        trials.append({"index": index, "reward": reward, "trace": str(trace), "error": None})
    rollout = {"n": 2, "trials": trials, "model": "kimi", "harness": "claude-code"}
    register("run-rollout", "rollout", rollout)

    def request(metadata=None, *, check=False, **kwargs):
        if metadata is None:
            metadata = {"method": "simulation", "datasource": "synthetic", "tags": ["optics"]}
        path = "/collect/eligibility" if check else "/collect"
        payload = {"folder": "source", "task": "example", "metadata": metadata}
        if not check:
            payload.update(destination="training-prod", train=True)
        return client.post(path, headers={"X-Token": "test-collect-token"}, json={**payload, **kwargs})

    def listing(**params):
        return client.get("/collect/eligibility", params=params, headers={"X-Token": "test-collect-token"})

    return request, register, rollout, storage, source, listing


def test_collect_publishes_full_package_from_retained_evidence(setup):
    request, register, _, storage, source, _ = setup
    register("run-older-version", "eval", {}, started="2026-11-04",
             upload={"uploaded_at": "2026-10-01"})
    result = request()
    assert result.status_code == 200, result.text
    assert result.json()["path"] == "/mnt/oss-datasets/alice/training-prod/example"
    assert result.json()["mean_at_n"] == 0.5
    package = storage / "alice/training-prod/example"
    assert "simulation" in (package / "task.toml").read_text()
    assert "simulation" not in (source / "task.toml").read_text()
    review = json.loads((package / "review/review-poll.json").read_text())
    assert review["report"]["checks"][0]["ladder_check"]["passed"] is True
    for index in (1, 2):
        run = package / f"rollouts/run{index}"
        assert json.loads((run / "trajectory.jsonl").read_text())["step_id"] == 1
        assert json.loads((run / "score.json").read_text())["reward"] == index - 1
        assert (run / "artifact/app/out").read_text() == f"Output {index}"
    assert request().json()["path"] == result.json()["path"]


@pytest.mark.parametrize(("case", "code"), [
    ("metadata", "invalid_task_config"), ("ladder", "ladder_not_passed"),
    ("rollout", "rollout_mean_out_of_range"), ("in_progress", "rollout_incomplete"),
])
def test_collect_failures_leave_storage_untouched(setup, case, code):
    request, register, rollout, storage, _, _ = setup
    metadata = None
    if case == "metadata":
        _, _, _, _, source, _ = setup
        (source / "task.toml").write_text("[task\n")
        metadata = {}
    elif case == "ladder":
        register("run-latest", "eval", {"checks": [
            {"name": "rubrics", "ladder_check": {"passed": False}}]}, started="2026-11-03")
    elif case == "rollout":
        for trial in rollout["trials"]:
            trial["reward"] = 1
        register("run-latest", "rollout", rollout, started="2026-11-03")
    elif case == "in_progress":
        register("run-latest", "rollout", {}, started="2026-11-03", state="running")
    else:
        path = Path(rollout["trials"][0]["trace"]).parent.parent / "artifacts/custom/out"
        path.unlink()
    result = request(metadata)
    assert result.status_code in (409, 422), result.text
    assert result.json()["detail"]["code"] == code
    assert not list(storage.iterdir())

def test_check_reports_independent_blockers_without_writing(setup):
    request, register, rollout, storage, _, _ = setup
    register("run-latest", "eval", {"checks": [
        {"name": "rubrics", "ladder_check": {"passed": False}}]}, started="2026-11-03")
    for trial in rollout["trials"]:
        Path(trial["trace"]).unlink()
    _, _, _, _, source, _ = setup
    (source / "task.toml").write_text("[task\n")
    response = request({}, check=True, destination="unconfigured")
    assert response.status_code == 200, response.text
    details = response.json()
    assert details["status"] == "BLOCKED"
    assert details["mean_at_n"] == 0.5
    assert {issue["code"] for issue in details["blockers"]} == {
        "invalid_task_config", "ladder_not_passed", "unknown_destination",
    }
    assert details["checks"]["artifacts"]["status"] == "not_checked"
    assert not (config.SERVER_ROOT / "collect-staging").exists()
    assert not list(storage.iterdir())


def test_list_filters_tasks_and_check_accepts_overrides(setup, monkeypatch):
    request, _, _, storage, source, listing = setup
    scanned = []
    inspect_trial = bundle.trial_evidence

    def track_scan(root, report, trial, declarations):
        scanned.append(trial["index"])
        return inspect_trial(root, report, trial, declarations)

    monkeypatch.setattr(bundle, "trial_evidence", track_scan)
    path = source / "task.toml"
    path.write_text(path.read_text().replace('field = "physics"', 'field = ""'))
    assert [item["task_id"] for item in listing().json()["items"]] == [TASK]
    assert listing(folder="source", show="blocked").json() == {"items": []}
    assert not scanned
    checked = request({"field": "physics"}, check=True, destination="training-prod").json()
    assert checked["status"] == "READY"
    assert scanned == []
    assert checked["path"] == "/mnt/oss-datasets/alice/training-prod/example"

    # Optional metadata remains optional in the source task.
    import tomllib
    path = source / "task.toml"
    task_config = tomllib.loads(path.read_text())
    task_config["metadata"].update(field="physics", tags=["optics"])
    task_config["task"]["keywords"] = ["optics"]
    path.write_text(tomli_w.dumps(task_config))
    (config.folder_dir(OWNER, "other") / "tasks").mkdir(parents=True)
    assert listing(folder="other").json() == {"items": []}
    assert listing(folder="missing").status_code == 404
    assert [item["task_id"] for item in listing().json()["items"]] == [TASK]
    assert listing(folder="source", show="blocked").json() == {"items": []}
    assert scanned == []
    assert not list(storage.iterdir())


@pytest.mark.parametrize("classification", ["missing", "nonstandard", "empty"])
def test_collect_relaxes_delivery_only_restrictions(setup, classification):
    import tomllib
    request, _, _, storage, source, listing = setup
    path = source / "task.toml"
    data = tomllib.loads(path.read_text())
    data["metadata"].update(method="simulation", datasource="synthetic")
    if classification == "missing":
        data["metadata"].pop("domain")
        data["metadata"].pop("tags")
        data["task"].pop("keywords")
    elif classification == "nonstandard":
        data["metadata"]["domain"] = "polymer physics"
        # Keep the existing different tags and keywords.
    else:
        data["metadata"].update(domain="", tags=[])
        data["task"]["keywords"] = []
    data["environment"]["network_mode"] = "no-network"
    data["agent"]["network_mode"] = "no-network"
    (source / "tests/test_result.py").rename(source / "tests/verify.py")
    path.write_text(tomli_w.dumps(data))
    checked = request({}, check=True)
    assert checked.status_code == 200, checked.text
    assert checked.json()["status"] == "READY"
    assert [row["task_id"] for row in listing().json()["items"]] == [TASK]
    uploaded = request({})
    assert uploaded.status_code == 200, uploaded.text
    delivered = storage / "alice/training-prod/example"
    assert tomllib.loads((delivered / "task.toml").read_text()) == data
    assert (delivered / "tests/verify.py").is_file()

def test_missing_deliverable_is_recorded_without_blocking_upload(setup):
    request, _, rollout, storage, _, _ = setup
    path = Path(rollout["trials"][0]["trace"]).parent.parent / "artifacts/custom/out"
    path.unlink()
    checked = request(check=True)
    assert checked.json()["status"] == "READY"
    assert checked.json()["checks"]["artifacts"]["status"] == "not_checked"
    result = request()
    assert result.status_code == 200, result.text
    score = json.loads((storage / "alice/training-prod/example/rollouts/run1/score.json").read_text())
    assert score["missing_artifacts"] == [{"source": "/app/out", "status": "missing"}]

@pytest.mark.parametrize("values", [{}, {"method": "", "datasource": ""}])
def test_optional_method_datasource_do_not_block_collection(setup, values):
    import tomllib
    request, _, _, storage, source, listing = setup
    path = source / "task.toml"
    data = tomllib.loads(path.read_text())
    data["metadata"].update(values)
    path.write_text(tomli_w.dumps(data))
    assert request({}, check=True).json()["status"] == "READY"
    assert [row["task_id"] for row in listing().json()["items"]] == [TASK]
    result = request({})
    assert result.status_code == 200, result.text
    delivered = storage / "alice/training-prod/example/task.toml"
    assert tomllib.loads(delivered.read_text()) == data


def test_listing_reads_deletion_fences_once_and_upload_rechecks(setup, monkeypatch):
    from cosmosforge.server.storage import state
    request, _, _, storage, _, listing = setup
    calls = []

    def pending(owner):
        calls.append(owner)
        return iter([])

    monkeypatch.setattr(state, "pending", pending)
    assert listing(show="all").status_code == 200
    assert calls == [OWNER]
    assert request({}, check=True).json()["status"] == "READY"
    monkeypatch.setattr(state, "pending", lambda owner: iter([{
        "targets": [{"kind": "folder", "id": "source", "task_ids": [TASK]}]
    }]))
    result = request({})
    assert result.status_code == 409
    assert result.json()["detail"]["code"] == "resource_deleting"
    assert not list(storage.iterdir())


@pytest.mark.parametrize("missing", ["field", "subfield", "expert_time_estimate_hours"])
def test_classification_and_expert_time_are_optional_for_collect(setup, missing):
    import tomllib
    request, _, _, storage, source, listing = setup
    path = source / "task.toml"
    data = tomllib.loads(path.read_text())
    data["metadata"].pop(missing, None)
    path.write_text(tomli_w.dumps(data))
    checked = request({}, check=True)
    assert checked.status_code == 200, checked.text
    assert checked.json()["status"] == "READY"
    assert listing().json()["items"][0]["status"] == "READY"
    uploaded = request({})
    assert uploaded.status_code == 200, uploaded.text
    copied = storage / "alice/training-prod/example/task.toml"
    assert missing not in tomllib.loads(copied.read_text())["metadata"]


@pytest.mark.parametrize(("schema", "harbor_name"), [
    ("1.0", "science/legacy-folder-name"),
    ("1.3", "science/another-name"),
])
def test_collect_accepts_other_harbor_schema_and_task_name(setup, schema, harbor_name):
    import tomllib
    request, _, _, storage, source, listing = setup
    path = source / "task.toml"
    data = tomllib.loads(path.read_text())
    data["schema_version"] = schema
    data["task"]["name"] = harbor_name
    path.write_text(tomli_w.dumps(data))
    checked = request(check=True)
    assert checked.status_code == 200, checked.text
    assert checked.json()["status"] == "READY"
    assert listing().json()["items"][0]["status"] == "READY"
    uploaded = request({})
    assert uploaded.status_code == 200, uploaded.text
    delivered = tomllib.loads((storage / "alice/training-prod/example/task.toml").read_text())
    assert delivered["schema_version"] == schema
    assert delivered["task"]["name"] == harbor_name
