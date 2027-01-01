import json
import subprocess
import sys

import pytest

from cosmosforge.core.internal_analysis import harbor
from cosmosforge.core.internal_analysis.tbs import validate
from cosmosforge.server.execution import tbs


def test_pinned_same_upload_and_all_trials(tmp_path, monkeypatch):
    task = "batch/example"
    monkeypatch.setattr(tbs.config, "task_dir", lambda *_: tmp_path)
    monkeypatch.setattr(tbs.config, "run_dir", lambda *_: tmp_path)
    (tmp_path / "upload.json").write_text('{"uploaded_at":"v2"}')
    runs = {"run-a": ("a", "v2"), "run-b": ("a", "v2"),
            "run-c": ("a", "v1"), "run-d": ("b", "v2")}
    monkeypatch.setattr(tbs.store, "owner_run_records", lambda _: [(k, "rollout", {task}) for k in runs])
    monkeypatch.setattr(tbs.store, "load_run_meta", lambda k: {
        "user": runs[k][0], "started_at": k,
        "task_provenance": [{"task_id": task, "upload": {"uploaded_at": runs[k][1]}}]})
    source = tbs.sources("a", [task], "auto")[task]
    assert source["rollout"][1] == "run-b"
    assert "rollout" not in tbs.sources("a", [task], "off")[task]
    entries = []
    for i in [2, 1]:
        folder = tmp_path / str(i) / "agent"
        (folder / "images").mkdir(parents=True)
        (folder / "images" / "plot.png").write_bytes(b"test")
        path = folder / "trajectory.json"
        path.write_text(json.dumps({"steps": [{"step_id": i, "source": "agent", "message": "x" * 90000}]}))
        entries.append({"trace": str(path), "index": i, "reward": i - 1})
    monkeypatch.setattr(tbs, "report_reader", lambda _: lambda run: {
        "state": "done", "report": {"task_id": task, "n": 2, "trials": entries}})
    dest = tmp_path / "evidence"
    result = tbs.prepare("a", task, source, dest)
    assert [x["reward"] for x in result["trials"]] == [0, 1]
    assert (dest / "trial-1/trajectory.json").read_bytes() == path.read_bytes()
    assert (dest / "trial-2/images/plot.png").read_bytes() == b"test"
    path.unlink()
    gap = tmp_path / "gap"
    assert tbs.prepare("a", task, source, gap)["trace_status"] == "unavailable"
    assert not list(gap.glob("trial-*"))
    with pytest.raises(ValueError, match="complete latest"):
        tbs.prepare("a", task, dict(source, mode="required"), tmp_path / "strict")


def test_harbor_wrapper_rejects_unobserved_steps(tmp_path):
    task = tmp_path / "original"
    task.mkdir()
    (task / "instruction.md").write_text("Compute.")
    wrapper = tmp_path / "check"
    manifest = harbor.stage(task, wrapper, "tbs-analyze")
    result = json.loads((wrapper / "environment/skill/references/example.json").read_text())
    output = tmp_path / "result.json"
    command = [sys.executable, wrapper / "tests/validate.py", output]
    output.write_text(json.dumps(result))
    assert subprocess.run(command, capture_output=True).returncode != 0
    result.update(events=[], verdict="pass")
    output.write_text(json.dumps(result))
    subprocess.run(command, check=True)
    assert validate(result, manifest)["verdict"] == "pending"
    result["abilities"]["J"]["value"] = 6
    with pytest.raises(ValueError, match="Invalid value"):
        validate(result, manifest)


def test_partial_evidence_isolated_between_skills(tmp_path):
    task = tmp_path / "source"
    task.mkdir()
    evidence = tmp_path / "input"
    evidence.mkdir()
    (evidence / "manifest.json").write_text(json.dumps({
        "trace_status": "partial", "trials": [{"index": 1, "reward": 0}]}))
    (evidence / "partial.log").write_text("interrupted")
    with harbor.inputs(evidence):
        for name in ("tbs-analyze", "trace-audit"):
            wrapper = tmp_path / name
            manifest = harbor.stage(task, wrapper, name)
            audit = name == "trace-audit"
            assert bool(manifest["trials"]) == audit
            assert (wrapper / "environment/evidence/partial.log").exists() == audit
            assert json.loads((wrapper / "tests/manifest.json").read_text()) == manifest
            skill = wrapper / "environment/skill"
            assert not (skill / "scripts/contract.py").samefile(wrapper / "tests/contract.py")
            assert (wrapper / "instruction.md").read_text() == (harbor.SKILLS / "instruction.md").read_text()
