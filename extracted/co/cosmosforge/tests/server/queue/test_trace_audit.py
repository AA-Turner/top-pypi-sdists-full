import json
import subprocess
import sys
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from cosmosforge import config
from cosmosforge.core.internal_analysis.audit import validate, summarize
from cosmosforge.core.environment.harbor_timeouts import rubric_agent_timeout
from cosmosforge.core.internal_analysis import harbor
from cosmosforge.server import api, store
from cosmosforge.server.execution import tbs
from cosmosforge.server.queue import job_queue
from cosmosforge.server.queue.writes import followup


def test_trace_audit_attempt_timeout_leaves_other_reviews_unchanged():
    assert rubric_agent_timeout(audit=True) == 10800
    assert rubric_agent_timeout(audit=False) == 7200


@pytest.mark.parametrize(("audit", "exception", "reward", "artifact", "status"), [
    (True, "AgentTimeoutError", 1, "valid", "passed"),
    (True, "AgentTimeoutError", 1, "defect", "failed"),
    (True, "AgentTimeoutError", 0, "valid", "error"),
    (True, "AgentTimeoutError", None, "valid", "error"),
    (True, "AgentTimeoutError", 1, "invalid", "error"),
    (True, "AgentTimeoutError", 1, None, "error"),
    (True, "VerifierTimeoutError", 1, "valid", "error"),
    (False, "AgentTimeoutError", 1, "valid", "error"),
    (True, None, 1, "valid", "passed"),
])
def test_audit_extract_requires_verified_valid_artifact(tmp_path, audit, exception, reward, artifact, status):
    trial = SimpleNamespace(trial_name="trial",
                            exception_info=SimpleNamespace(exception_type=exception,
                                                           exception_message="Trial timed out") if exception else None,
                            verifier_result=SimpleNamespace(rewards={"reward": reward}) if reward is not None else None)
    paths = tmp_path / "trial" / "artifacts"
    paths.mkdir(parents=True)
    if artifact:
        payload = {"verdict": artifact, "findings": [
            {"trial": 1, "primary": True, "label": "C3", "evidence": "Output missing"},
        ]}
        if artifact == "defect":
            payload["defect"] = "Output path was contradictory"
        (paths / harbor.ARTIFACT).write_text(json.dumps(payload))
    manifest = {"rollout_run_id": "run-source", "trials": [{"index": 1, "reward": 0}]}
    result = harbor.extract(SimpleNamespace(trial_results=[trial]), tmp_path, manifest,
                            "trace-audit" if audit else "tbs-analyze")
    assert result.status == status
    assert (tmp_path / "check_report.json").is_file() == (status != "error")
    if status != "error":
        assert result.harbor_report["trace_audit"]["verdict"] == artifact
        assert result.harbor_report.get("agent_timeout") == ("Trial timed out" if exception else None)


def test_audit_wrapper_and_partial_evidence(tmp_path, monkeypatch):
    task = tmp_path / "original"
    task.mkdir()
    (task / "instruction.md").write_text("Compute.")
    root = config.run_dir("run-old")
    agent = root / "trial" / "agent"
    agent.mkdir(parents=True)
    trace = agent / "trajectory.json"
    trace.write_text('{"steps":[{"step_id":4,"source":"agent"}]}')
    from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG
    partial = agent / PARTIAL_CLAUDE_LOG
    partial.write_text("{}")
    rows = [{"index": 1, "reward": 0, "trace": str(trace)},
            {"index": 2, "reward": 1}, {"index": 3, "reward": 0, "trace": str(partial)}]
    monkeypatch.setattr(tbs, "report_reader", lambda _: lambda run: {
        "state": "done", "report": {"task_id": "f/t", "n": 3, "trials": rows}})
    dest = tmp_path / "evidence"
    source = {"uploaded_at": None, "rollout": ["", "run-old"], "mode": "auto"}
    manifest = tbs.prepare("u", "f/t", source, dest, audit=True)
    assert [r["state"] for r in manifest["trials"]] == ["included", "missing", "partial"]
    wrapper = tmp_path / "check"
    with harbor.inputs(dest):
        assert harbor.skipped() is None
        assert harbor.stage(task, wrapper, "trace-audit") == manifest
    finding = dict(trial=1, label="C3", primary=True, evidence="wrong location", step=4)
    raw = dict(verdict="valid", findings=[finding, dict(trial=3, label="G1", primary=True, evidence="truncated")])
    out = tmp_path / "output.json"
    out.write_text(json.dumps(raw))
    for folder in ("environment/skill/scripts", "tests"):
        subprocess.run([sys.executable, wrapper / folder / "validate.py", out], check=True)
    result = validate(raw, manifest)
    assert result["effective"]["success_rate"] == 0.5
    stats = summarize([{"checks": [{"harbor_report": {"trace_audit": result}}]}])
    assert stats["primary"] == {"C3": 1, "G1": 1}
    for invalid in [dict(finding, step=8), dict(finding, label="A8"), dict(finding, trial=2),
                    dict(finding, primary=False)]:
        with pytest.raises(ValueError):
            validate(dict(raw, findings=[invalid, raw["findings"][1]]), manifest)
    with pytest.raises(ValueError):
        validate(dict(raw, verdict="insufficient_evidence"), manifest)
    with pytest.raises(ValueError):
        validate(dict(raw, findings=raw["findings"] + [finding]), manifest)
    for row in rows:
        row["reward"] = 1
    tbs.prepare("u", "f/t", source, tmp_path / "passed", audit=True)
    with harbor.inputs(tmp_path / "passed"):
        assert harbor.skipped().harbor_report["trace_audit"]["verdict"] == "skipped"


def test_detached_queued_review_obeys_limits_and_pins(monkeypatch):
    tasks = ["batch/a", "batch/b"]
    for key in tasks:
        folder = config.task_dir("alice", key)
        folder.mkdir(parents=True)
        (folder / "upload.json").write_text('{"uploaded_at":"v1"}')
    monkeypatch.setattr(api, "_submission_tasks", lambda *_: tasks)
    monkeypatch.setattr(api, "backend_plan", lambda *a, **kw: {})
    monkeypatch.setattr(api.admission, "provenance", lambda user, ids: [
        {"task_id": key, "upload": {"uploaded_at": "v1"}} for key in ids])
    response = api._submit("alice", "batch", "rollout", False, True,
                           dict(harness="codex", model="m", n=1, concurrency=1, trace_audit=True))
    parent = json.loads(response.body)["run_id"]
    child = json.loads(response.body)["trace_audit_run_id"]
    with pytest.raises(HTTPException) as exc:
        api._submit("bob", parent, "eval", False, True, dict(checks=["trace-audit"]))
    assert exc.value.status_code == 404
    for key in tasks:
        assert job_queue.claim(4, 4)["task_id"] == key
        followup.reconcile()
        assert not job_queue.snapshot(child)
        job_queue.finish(parent, key, report={"task_id": key, "passed": False})
    followup.reconcile()
    followup.reconcile()
    assert job_queue.snapshot(child)["queued"] == 2
    meta = store.load_run_meta(child)
    assert all(v["rollout"][1] == parent for v in meta["tbs_sources"].values())
    first = job_queue.claim(4, 4)
    assert first["kind"] == "eval" and json.loads(first["settings"])["checks"] == ["trace-audit"]
    assert job_queue.claim(4, 4) is None
    job_queue.submit("run-other", "alice", ["f/c"], "eval", {"checks": ["tbs-analyze"]})
    assert job_queue.claim(4, 1) is None
    assert job_queue.claim(4, 4)["run_id"] == "run-other"
    job_queue.finish(child, first["task_id"], report={"passed": True})
    assert job_queue.cancel_run(child, "alice")["cancelled"] == 1
