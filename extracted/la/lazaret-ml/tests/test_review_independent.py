"""Proposed regression expectations for f77289e. Uses local fixtures only.
Run against the checkout with src and tests on PYTHONPATH and dev dependencies.
The failed expectations capture behaviors to discuss, separate from upstream tests.
"""
import json
import pytest

import test_gpu_test as gpu
import test_onnx_steps as onnx
import test_promote as promotion
import test_rescan as rescan
import test_weight_diff as weights
from fakes import FakeSandbox
from lazaret_ml import decisions
from lazaret_ml.bench.harness import caught
from lazaret_ml.config import ApprovalsConfig
from lazaret_ml.runs import Check, RunStore, Status
from lazaret_ml.steps import weight_diff
from lazaret_ml.steps.rebuild import run_rebuild
from lazaret_ml.trust import provenance
from lazaret_ml.worker.weightdiff import compare
from test_promote import key


@pytest.mark.parametrize("limit", [2, 3, 4, 5, 6])
def test_interrupted_promotion_can_resume(tmp_path, key, limit):
    run = promotion.passed_run(tmp_path)
    cfg = promotion.config_for(tmp_path, key)
    failing = promotion.FailingAfter(tmp_path / "bucket", limit)
    promotion.promote(tmp_path, run, cfg, bucket_factory=lambda *_: failing)
    assert run.promoted is None
    assert "connection lost" in promotion.checks(run)["upload"][1]
    promotion.promote(tmp_path, run, cfg)
    assert run.promoted is not None, promotion.checks(run)["upload"][1]


def test_changed_warning_goes_back_to_review(tmp_path, key):
    run = promotion.passed_run(tmp_path)
    cfg = promotion.config_for(tmp_path, key, ["reviewer"])
    run.step("scan").checks.append(Check(name="modelaudit", status=Status.WARNING,
                                        detail="prior warning about a different file"))
    run.step("scan").finish()
    run.sign_off("reviewer", "Reviewed prior finding")
    promotion.promote(tmp_path, run, cfg)
    assert run.promoted is not None
    sandbox = FakeSandbox(programs={"modelaudit": rescan.audit_warning("model.safetensors")})
    result = rescan.rescan(tmp_path, key, promotion.target(tmp_path), sandbox)
    assert result.verification.verified
    assert rescan.statuses(result)["modelaudit"] == Status.WARNING
    assert result.status == Status.WARNING, result.status


@pytest.fixture
def promoted_onnx(tmp_path, key):
    run, folder = onnx.place(tmp_path, external=True)
    assert onnx.scan_check(run, folder)[0] == Status.PASSED
    run_rebuild(run, FakeSandbox(), folder)
    assert run.step("rebuild").status == Status.PASSED, run.step("rebuild")
    # Simulate unrelated steps, as in the upstream promotion fixtures.
    for step in run.steps:
        if step.status == Status.PENDING and step.id != "promote":
            step.status = Status.PASSED
    cfg = promotion.config_for(tmp_path, key)
    cfg = cfg.model_copy(update={"policy": onnx.ONNX_CONFIG.policy})
    promotion.promote(tmp_path, run, cfg)
    assert run.promoted is not None, promotion.checks(run)
    target = tmp_path / "bucket" / run.source.repo_id / run.source.commit
    return target, cfg


def test_onnx_bom_has_unique_references(promoted_onnx):
    target, _ = promoted_onnx
    bom = json.loads((target / "model" / "lazaret.cdx.json").read_text(encoding="utf-8"))
    refs = [c["bom-ref"] for c in bom["components"]]
    assert len(refs) == len(set(refs)), refs


def test_onnx_source_data_is_accounted_for(promoted_onnx):
    target, _ = promoted_onnx
    statement = json.loads((target / "model" / provenance.FILE_NAME).read_text(encoding="utf-8"))
    deps = statement["predicate"]["buildDefinition"]["resolvedDependencies"]
    assert "onnx/model.onnx_data" in [d["name"] for d in deps]


def test_onnx_rescan_includes_structural_validation(tmp_path, key, promoted_onnx):
    target, cfg = promoted_onnx
    sandbox = FakeSandbox()
    work = tmp_path / "work"
    work.mkdir()
    result = rescan.rescan_promoted(rescan.location(target), rescan.FileReader(target),
                                    rescan.public(key), work, cfg, sandbox)
    assert result.verification.verified, [(c.name, c.detail) for c in result.verification.checks]
    assert "onnx" in [job["task"] for job in sandbox.jobs], [
        (c.name, c.status.value, c.detail) for c in result.checks
    ]


def test_rejection_survives_a_worker_finishing(tmp_path):
    store = RunStore(tmp_path / "runs", "local-fixture-key".ljust(32, "."))
    run = gpu.ready_run(tmp_path)
    store.save(run)
    worker = store.load(run.run_id, require_mac=True)
    decisions.reject(store, ApprovalsConfig(approvers=["reviewer"]), run.run_id,
                     "reviewer", "Cancel this run")
    assert store.load(run.run_id, require_mac=True).rejected
    gpu.gpu(tmp_path, worker, gpu.FakeHost())
    store.save(worker)
    assert store.load(run.run_id, require_mac=True).rejected is not None


def test_provenance_uses_execution_image(tmp_path):
    run = gpu.ready_run(tmp_path)
    actual = gpu.gpu_config(tmp_path, engine="vllm")
    gpu.gpu(tmp_path, run, gpu.FakeHost(), engine="vllm")
    assert run.step("gpu-test").status == Status.PASSED
    changed = gpu.gpu_config(tmp_path, engine="sglang")
    statement = provenance.build(run, [], changed, "0" * 64)
    deps = statement["predicate"]["buildDefinition"]["resolvedDependencies"]
    image = next(d["uri"] for d in deps if d["name"] == "gpu-test serving image")
    assert image == "docker://" + actual.gpu_test.serving_image()


def test_inapplicable_gpu_does_not_claim_image(tmp_path):
    run = gpu.ready_run(tmp_path)
    run.rebuilt[0].path = "model-00002-of-00002.gguf"  # an incomplete split
    gpu.gpu(tmp_path, run, gpu.FakeHost())
    assert "not applicable" in gpu.checks(run)["machine"][1]
    statement = provenance.build(run, [], gpu.gpu_config(tmp_path), "0" * 64)
    deps = statement["predicate"]["buildDefinition"]["resolvedDependencies"]
    assert not any(d["name"] == "gpu-test serving image" for d in deps)


def test_partial_match_is_not_identity(tmp_path):
    base = weights.layers()
    files = ["m.safetensors"]
    weights.write(tmp_path / "base" / files[0], base)
    weights.write(tmp_path / "candidate" / files[0], dict(list(base.items())[:2]))
    result = compare(tmp_path / "candidate", files, tmp_path / "base", files)
    assert len(result["only_base"]) == 11
    assert weight_diff.changes(result).detail != "identical to the base", (
        weight_diff.lineage(result, "org/base").detail, weight_diff.changes(result).detail
    )


def test_marker_retained_is_not_neutralisation():
    assert not caught("neutralise", "flagged", True)


def test_setup_failure_does_not_count_as_detection():
    from lazaret_ml.bench.harness import CORPUS_STEPS, outcome
    from lazaret_ml.hub.source import parse_model_ref
    from lazaret_ml.runs import new_run
    run = new_run(parse_model_ref("org/model"))
    run.step("scan").checks = [Check(name="sandbox", status=Status.FAILED,
                                      detail="setup: no sandbox")]
    result, _, _ = outcome(run, CORPUS_STEPS)
    assert not caught("block", result, None)


def test_local_bucket_round_trip(tmp_path):
    from lazaret_ml.trust.bucket import file_path
    original = tmp_path / "model staging #1"
    assert file_path(original.as_uri()) == original


def test_mixed_format_still_tests_the_supported_variant(tmp_path):
    run = gpu.ready_run(tmp_path)
    original = run.rebuilt[0]
    run.rebuilt.append(original.model_copy(update={"path": "other.gguf", "format": "gguf"}))
    (tmp_path / "quarantine" / "rebuilt" / "other.gguf").write_bytes(promotion.WEIGHTS)
    checks = gpu.gpu(tmp_path, run, gpu.FakeHost())
    assert "load" in checks, checks


def test_per_warning_completion_matches_ui(tmp_path):
    run = promotion.passed_run(tmp_path)
    reviewers = ["alice", "bob"]
    for step_id, who in zip(["scan", "template"], reviewers):
        step = run.step(step_id)
        check = Check(name="review", status=Status.WARNING, detail="reviewed")
        step.checks.append(check)
        step.finish()
        run.sign_off(who, "reviewed", warnings=[(step_id, check)])
    assert not run.promotion_blockers(1, reviewers)
    # Mirrors ui/static/app.js's signedOff expression for two warnings.
    assert len(run.counted_approvers(reviewers)) >= 1


def test_already_promoted_retry_remains_consistent(tmp_path, key):
    run = promotion.passed_run(tmp_path)
    cfg = promotion.config_for(tmp_path, key)
    promotion.promote(tmp_path, run, cfg)
    assert run.promoted is not None
    promotion.promote(tmp_path, run, cfg)
    assert run.step("promote").status == Status.PASSED, promotion.checks(run)
