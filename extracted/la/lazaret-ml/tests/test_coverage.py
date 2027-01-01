"""The coverage views: every check, the model family, phase results and GGUF, derived
from what the run recorded, never asserted."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from lazaret_ml import coverage
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import (
    Check,
    ExecutedImage,
    Execution,
    PinnedFile,
    Reason,
    RunState,
    Status,
    new_run,
)
from lazaret_ml.ui.server import UiApp
from test_decisions import saved
from test_ui import config as config
from test_ui import make_app


def run_with(**checks: list[Check]) -> RunState:
    run = new_run(parse_model_ref("org/model"))
    for step_id, found in checks.items():
        step = run.step(step_id.replace("_", "-"))  # type: ignore[arg-type]
        step.checks = found
        step.status = Status.PASSED
    return run


def architecture(status: Status, detail: str, reason: Reason | None = None) -> Check:
    return Check(name="architecture", status=status, detail=detail, reason=reason)


def phase(run: RunState, name: str) -> dict[str, str]:
    return next(p for p in coverage.phases(run) if p["phase"] == name)


def test_every_check_is_listed_with_routine_reasons_and_empty_steps() -> None:
    run = run_with(
        scan=[Check(name="modelscan", status=Status.PASSED, detail="clean")],
        weight_diff=[
            Check(
                name="base",
                status=Status.WARNING,
                detail="not applicable: the model card names no base model; needs sign-off",
                routine=True,
                reason=Reason.INAPPLICABLE,
            )
        ],
    )
    rows = coverage.matrix(run)
    assert {"step": "scan", "check": "modelscan", "status": "passed"}.items() <= rows[2].items()
    base = next(r for r in rows if r["check"] == "base")
    assert base["status"] == "not-applicable" and base["routine"] is True
    assert "names no base model" in base["detail"]
    promote = next(r for r in rows if r["step"] == "promote")
    assert promote["check"] is None and promote["status"] == "pending"
    assert {r["step"] for r in rows} == {s.id for s in run.steps}


def test_family_tier_comes_from_the_architecture_check() -> None:
    checked = run_with(
        scan=[architecture(Status.PASSED, "glm4: 40 layers, 523 tensor shapes checked")]
    )
    assert coverage.family(checked) | {"detail": ""} == {
        "status": "passed",
        "model_type": "glm4",
        "name": "Glm4",
        "tier": "checked",
        "detail": "",
    }
    review = run_with(
        scan=[
            architecture(
                Status.WARNING, "kimi_k2: MoE outside dense shape coverage", Reason.FINDING
            )
        ]
    )
    assert coverage.family(review)["tier"] == "review"
    assert coverage.family(review)["model_type"] == "kimi_k2"
    assert "review tier" in phase(review, "model family")["detail"]
    unknown = run_with(
        scan=[
            architecture(
                Status.PASSED, "no supported model_type in config.json", Reason.INAPPLICABLE
            )
        ]
    )
    assert coverage.family(unknown)["tier"] == "unsupported"
    assert coverage.family(unknown)["model_type"] is None
    missing = run_with()
    assert coverage.family(missing)["status"] == "not-exercised"


def test_family_matrix_is_the_registry() -> None:
    tiers = {r["model_type"]: r["tier"] for r in coverage.family_tiers()}
    assert tiers["glm4"] == tiers["chatglm"] == tiers["qwen3"] == tiers["qwen3_moe"] == "checked"
    assert tiers["glm4_moe"] == tiers["kimi_k2"] == tiers["minimax_m1"] == "uncovered"
    assert "not_a_family" not in tiers


def test_a_run_without_the_gpu_test_shows_nothing_green() -> None:
    run = run_with()
    for name in ("chamber tier", "remote-code detonation", "agent probes", "containment"):
        assert phase(run, name) == {
            "phase": name,
            "status": "not-exercised",
            "detail": "the GPU test has not run",
        }
    assert phase(run, "GGUF serving")["status"] == "not-applicable"


def gpu_run(**tools: str) -> RunState:
    run = run_with(
        gpu_test=[
            Check(name="activity", status=Status.PASSED, detail="watched from the host"),
            Check(name="canary", status=Status.PASSED, detail="no connection"),
            Check(name="gpu-state", status=Status.WARNING, detail="clock changed"),
            Check(name="teardown", status=Status.PASSED, detail="destroyed"),
            Check(name="agent-probe", status=Status.PASSED, detail="4 turns, no findings"),
        ]
    )
    run.executions["gpu-test"] = Execution(
        step="gpu-test",
        status="executed",
        at=datetime.now(UTC),
        machine="rented",
        tools={"engine": "vllm", "gpus": "1", "detonation_tier": "full", **tools},
    )
    return run


def test_chamber_facts_come_from_the_gpu_checks() -> None:
    run = gpu_run(trust_remote_code="enabled")
    assert phase(run, "containment") == {
        "phase": "containment",
        "status": "warning",
        "detail": "activity passed; canary passed; gpu-state warning; teardown passed",
    }
    assert phase(run, "agent probes")["status"] == "passed"
    assert phase(run, "remote-code detonation")["status"] == "passed"
    assert "full detonation; 1 GPU(s), rented machine" in phase(run, "chamber tier")["detail"]
    off = gpu_run(trust_remote_code="disabled")
    assert phase(off, "remote-code detonation")["status"] == "not-exercised"


def add_gguf(run: RunState, name: str = "m.Q4_K_M.gguf") -> None:
    run.files.append(PinnedFile(path=name, size=1, blob_id="0" * 40, kind="gguf", downloaded=True))


def test_gguf_served_names_engine_and_images() -> None:
    run = gpu_run(engine="llama.cpp")
    add_gguf(run)
    execution = run.executions["gpu-test"]
    execution.inputs = {"m.Q4_K_M.gguf": "a" * 64}
    execution.images = [
        ExecutedImage(role="serving", ref="ghcr.io/ggml-org/llama.cpp@sha256:" + "1" * 64),
        ExecutedImage(role="harness", ref="python:3.12-slim@sha256:" + "2" * 64),
    ]
    group = coverage.gguf(run)
    assert group is not None
    assert group["serving"]["detail"].startswith("served by llama.cpp (serving ghcr.io")
    assert "harness python:3.12-slim" in group["serving"]["detail"]
    assert group["weight_diff"]["status"] == "not-exercised"
    assert phase(run, "dequantized weight diff")["status"] == "not-exercised"


def test_gguf_beside_safetensors_shows_why_it_was_not_served() -> None:
    run = gpu_run()
    add_gguf(run, "other.gguf")
    run.executions["gpu-test"].not_covered = {"other.gguf": "another variant, not served"}
    run.step("weight-diff").checks = [
        Check(
            name="gguf",
            status=Status.WARNING,
            detail="1 GGUF tensor(s) not compared: other.gguf: rope_freqs.weight",
            reason=Reason.COVERAGE,
        )
    ]
    group = coverage.gguf(run)
    assert group is not None
    assert group["serving"] == {
        "status": "not-applicable",
        "detail": "other.gguf: another variant, not served",
    }
    assert group["weight_diff"]["status"] == "warning"
    assert phase(run, "GGUF serving")["status"] == "not-applicable"


def test_the_ui_sends_coverage(config: Path) -> None:
    run = saved(config)
    app: UiApp = make_app(config)
    detail = app.run(run.run_id)
    assert set(detail["coverage"]) == {"matrix", "family", "families", "phases", "gguf"}
    assert len(detail["coverage"]["matrix"]) >= len(run.steps)
    report = app.export_report(run.run_id)
    assert "## Coverage" in report and "### Every check" in report


def test_a_known_family_with_an_unchecked_layout_has_its_own_tier() -> None:
    detail = "qwen3_vl: architecture check does not cover this variant; layout not checked"
    run = run_with(scan=[architecture(Status.PASSED, detail, Reason.INAPPLICABLE)])
    found = coverage.family(run)
    assert (found["tier"], found["model_type"]) == ("uncovered", "qwen3_vl")
    assert "layout not checked" in phase(run, "model family")["detail"]
