"""Execution records: provenance says what each step ran, as recorded when it ran."""

import json
from pathlib import Path
from typing import Any

from fakes import COMMIT
from lazaret_ml.runs import Status
from lazaret_ml.trust import provenance
from lazaret_ml.trust.verify import _check_manifest
from test_gpu_test import FakeHost, gpu, gpu_config, ready_run
from test_promote import config_for, key, promote, target

__all__ = ["key"]  # the fixture, used by name


def dependencies(statement: dict[str, Any]) -> dict[str, dict[str, Any]]:
    deps = statement["predicate"]["buildDefinition"]["resolvedDependencies"]
    return {d["name"]: d for d in deps}


def test_provenance_names_the_image_the_gpu_test_ran(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    gpu(tmp_path, run, FakeHost(), engine="vllm")
    record = run.executions["gpu-test"]
    assert record.status == "executed" and record.tools["engine"] == "vllm"
    ran = gpu_config(tmp_path, engine="vllm").gpu_test.serving_image()
    assert record.images[0].ref == ran
    # The config names another engine by promote time; provenance keeps what ran.
    later = gpu_config(tmp_path, engine="sglang")
    statement = provenance.build(run, [], later, "0" * 64)
    image = dependencies(statement)["gpu-test serving image"]
    assert image["uri"] == f"docker://{ran}"
    assert image["digest"] == {"sha256": ran.rsplit("@sha256:", 1)[1]}
    params = statement["predicate"]["buildDefinition"]["internalParameters"]
    assert params["executions"]["gpu-test"]["tools"]["engine"] == "vllm"


def test_a_gpu_test_that_did_not_apply_claims_no_image(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run.rebuilt[0].path = "model-00002-of-00002.gguf"  # an incomplete split
    gpu(tmp_path, run, FakeHost())
    assert run.executions["gpu-test"].status == "inapplicable"
    statement = provenance.build(run, [], gpu_config(tmp_path), "0" * 64)
    assert not [n for n in dependencies(statement) if n.startswith("gpu-test")]
    params = statement["predicate"]["buildDefinition"]["internalParameters"]
    assert params["executions"]["gpu-test"]["status"] == "inapplicable"


def test_a_run_from_before_records_claims_nothing(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run.step("gpu-test").status = Status.PASSED  # passed, but nothing recorded how
    statement = provenance.build(run, [], gpu_config(tmp_path), "0" * 64)
    assert not [n for n in dependencies(statement) if n.startswith("gpu-test")]
    params = statement["predicate"]["buildDefinition"]["internalParameters"]
    assert params["executions"]["gpu-test"] == {"status": "unrecorded"}


def test_the_record_never_names_the_rented_provider(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    gpu(tmp_path, run, FakeHost())
    record = run.executions["gpu-test"]
    assert record.machine == "local"
    dumped = json.dumps(record.model_dump(mode="json")).lower()
    for name in ("lambda", "digitalocean", "aws"):
        assert name not in dumped


def test_promotion_refuses_files_the_gpu_test_did_not_load(tmp_path: Path, key: Path) -> None:
    run = ready_run(tmp_path)
    gpu(tmp_path, run, FakeHost())
    assert run.step("gpu-test").status is Status.PASSED
    run.executions["gpu-test"].inputs["model.safetensors"] = "0" * 64
    promote(tmp_path, run, config_for(tmp_path, key))
    files = next(c for c in run.step("promote").checks if c.name == "files")
    assert files.status is Status.FAILED
    assert files.detail == "the GPU test ran on other files: model.safetensors"
    assert run.promoted is None


def test_promotion_carries_the_tested_inventory(tmp_path: Path, key: Path) -> None:
    run = ready_run(tmp_path)
    gpu(tmp_path, run, FakeHost())
    promote(tmp_path, run, config_for(tmp_path, key))
    assert run.promoted is not None, run.step("promote").checks
    folder = target(tmp_path) / "model"
    statement = json.loads((folder / provenance.FILE_NAME).read_text(encoding="utf-8"))
    subjects = {s["name"]: s["digest"]["sha256"] for s in statement["subject"]}
    params = statement["predicate"]["buildDefinition"]["internalParameters"]
    assert params["executions"]["gpu-test"]["inputs"] == subjects
    # Changing the recorded inventory is caught by the provenance check in verify.
    params["executions"]["gpu-test"]["inputs"]["config.json"] = "0" * 64
    problems = provenance.check(statement, "org/model", COMMIT, subjects)
    assert "the GPU test's files differ from the subjects" in problems


def test_verify_refuses_repeated_or_dangling_refs(tmp_path: Path, key: Path) -> None:
    run = ready_run(tmp_path)
    gpu(tmp_path, run, FakeHost())
    promote(tmp_path, run, config_for(tmp_path, key))
    path = target(tmp_path) / "model" / "lazaret.cdx.json"
    bom = json.loads(path.read_text(encoding="utf-8"))
    bom["components"].append(dict(bom["components"][0]))
    bom["dependencies"].append({"ref": "file:nowhere", "dependsOn": []})
    copy = tmp_path / "bom.json"
    copy.write_text(json.dumps(bom), encoding="utf-8")
    problems = _check_manifest(copy, "org/model", COMMIT, {}, None)
    assert any(p.startswith("bom-refs used twice: ") for p in problems)
    assert "dependency names unknown components: file:nowhere" in problems


# Config changes between the steps and promotion: provenance says what ran, and a
# different scan policy at promotion means the evidence is out of date.


def params(statement: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = statement["predicate"]["buildDefinition"]["internalParameters"]
    return result


def test_provenance_reads_nothing_from_the_config_at_promotion(tmp_path: Path) -> None:
    from lazaret_ml.runs import Execution

    run = ready_run(tmp_path)
    run.executions["scan"] = Execution(
        step="scan", status="executed", at=run.created_at, sandbox="local", policy="a" * 64
    )
    run.executions["code-review"] = Execution(
        step="code-review",
        status="executed",
        at=run.created_at,
        tools={"reviewer": "anthropic/claude-opus-5-5"},
    )
    # By promotion the config names another sandbox and another review model.
    later = gpu_config(tmp_path, engine="sglang").model_copy(
        update={"review_model": "openai/gpt-x"}
    )
    later = later.model_copy(
        update={"sandbox": later.sandbox.model_copy(update={"provider": "remote"})}
    )
    statement = provenance.build(run, [], later, "0" * 64)
    found = params(statement)
    assert "reviewModel" not in found and "sandboxProvider" not in found
    assert found["sandboxProviders"] == ["local"]
    assert found["executions"]["code-review"]["tools"]["reviewer"] == "anthropic/claude-opus-5-5"
    assert found["policyDigests"] == ["a" * 64]
    assert "openai/gpt-x" not in json.dumps(statement)
    version = statement["predicate"]["runDetails"]["builder"]["version"]
    assert version["lazaret-ml (intake)"] == run.lazaret_version
    assert set(version) == {"lazaret-ml (intake)", "lazaret-ml (promotion)", "model-signing"}


def test_a_changed_scan_policy_makes_the_evidence_stale(tmp_path: Path, key: Path) -> None:
    from lazaret_ml.findings import policy_digest
    from lazaret_ml.runs import Execution
    from test_promote import checks, passed_run

    config = config_for(tmp_path, key)
    run = passed_run(tmp_path)
    run.executions["scan"] = Execution(
        step="scan", status="executed", at=run.created_at, policy=policy_digest(config)
    )
    stricter = config.model_copy(
        update={"policy": config.policy.model_copy(update={"recent_days": 365})}
    )
    assert provenance.stale_evidence(run, policy_digest(config)) == []
    promote(tmp_path, run, stricter)
    assert run.promoted is None
    status, detail = checks(run)["gate"]
    assert status is Status.FAILED
    assert detail.startswith("evidence out of date: scan: checked under another scan policy")
    # Under the policy it was checked with, it promotes.
    promote(tmp_path, run, config)
    assert run.promoted is not None


def test_where_a_step_ran_does_not_make_evidence_stale(tmp_path: Path) -> None:
    """A different sandbox, GPU engine or review model later changes no checked result."""
    from lazaret_ml.runs import Execution

    run = ready_run(tmp_path)
    run.executions["scan"] = Execution(
        step="scan", status="executed", at=run.created_at, sandbox="local", policy="p" * 64
    )
    assert provenance.stale_evidence(run, "p" * 64) == []
    run.executions["code-review"] = Execution(
        step="code-review", status="failed", at=run.created_at, policy="q" * 64
    )
    assert provenance.stale_evidence(run, "p" * 64) == []  # failed: nothing it claims


def mixed_run(tmp_path: Path) -> Any:
    from test_promote import WEIGHTS

    run = ready_run(tmp_path)
    original = run.rebuilt[0]
    run.rebuilt.append(original.model_copy(update={"path": "other.gguf", "format": "gguf"}))
    (tmp_path / "quarantine" / "rebuilt" / "other.gguf").write_bytes(WEIGHTS)
    return run


def test_a_gguf_beside_safetensors_does_not_stop_the_test(tmp_path: Path, key: Path) -> None:
    run = mixed_run(tmp_path)
    found = gpu(tmp_path, run, FakeHost())
    assert found["load"][0] is Status.PASSED
    assert found["variants"][0] is Status.WARNING
    assert found["variants"][1].startswith("not loaded: other.gguf (another variant)")
    record = run.executions["gpu-test"]
    assert "other.gguf" not in record.inputs and set(record.not_covered) == {"other.gguf"}
    run.sign_off("reviewer", "the GGUF copy is checked by its own scan")
    promote(tmp_path, run, config_for(tmp_path, key, ["reviewer"]))
    assert run.promoted is not None, run.step("promote").checks


def test_an_incomplete_gguf_is_not_applicable_without_a_gpu(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run.rebuilt[0].path = "model-00002-of-00002.gguf"  # an incomplete split
    found = gpu(tmp_path, run, FakeHost(), provider="none")
    assert found["machine"][0] is Status.WARNING and "not applicable" in found["machine"][1]
    # A model the test can load still waits for a provider.
    waiting = ready_run(tmp_path)
    assert gpu(tmp_path, waiting, FakeHost(), provider="none") == {}
    assert waiting.step("gpu-test").status is Status.PENDING
