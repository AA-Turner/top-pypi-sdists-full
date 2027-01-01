"""Tensor findings retain their exact evidence across promotion and rescan."""

from pathlib import Path

import pytest

from fakes import FakeSandbox
from lazaret_ml.findings import Source, assign_all, finding_ids
from lazaret_ml.runs import Check, Status
from lazaret_ml.tensor_findings import Location, TensorFinding
from test_promote import config_for, key, passed_run, promote, target
from test_rescan import rescan_as_reviewer

__all__ = ["key"]

FILE = "model.safetensors"
TASK = "tensor-anomalies"


def peak(value: float) -> TensorFinding:
    return TensorFinding(
        path=FILE,
        tensor="h.0.w",
        code="peak_rms",
        severity="warning",
        observed=value,
        threshold=64.0,
    )


def warning(*rows: TensorFinding) -> Check:
    lines = [row.message() for row in rows]
    return Check(
        name=TASK,
        status=Status.WARNING,
        detail="; ".join(lines),
        items=lines,
        tensor_findings=list(rows),
    )


@pytest.mark.parametrize("value,expected", [(64.0, Status.PASSED), (64.01, Status.WARNING)])
def test_rescan_compares_exact_peak(
    tmp_path: Path, key: Path, value: float, expected: Status
) -> None:
    original = peak(64.0)
    measured = peak(value)
    assert original.message() == measured.message()
    state = passed_run(tmp_path)
    state.step("scan").checks.append(warning(original))
    state.step("scan").finish()
    config = config_for(tmp_path, key, ["reviewer"])
    assign_all(state, tmp_path / "quarantine", config)
    state.sign_off("reviewer", "expected sparse projection")
    published = promote(tmp_path, state, config)
    assert published.promoted is not None
    sandbox = FakeSandbox(
        anomalies_result={
            "task": TASK,
            "ok": True,
            "coverage": {FILE: [1, 0]},
            "warnings": [measured.message()],
            "problems": [],
            "tensor_findings": [measured.model_dump()],
        }
    )
    result = rescan_as_reviewer(tmp_path, key, target(tmp_path), sandbox)
    assert result.verification.verified and result.signed_off
    assert result.status is expected
    assert [c.name for c in result.new_warnings()] == ([TASK] if value != 64.0 else [])


def test_identities_are_per_tensor_and_keep_tool_and_policy() -> None:
    first = peak(64.0)
    second = peak(65.0).model_copy(update={"tensor": "h.1.w"})
    sources = {FILE: Source(FILE, "a" * 64)}

    def ids(check: Check, tool: str = "scanner", policy: str = "policy") -> list[str]:
        return finding_ids("scan", check, sources, tool, policy)

    before = ids(warning(first, second))
    changed = ids(warning(peak(64.01), second))
    assert before[0] != changed[0] and before[1] == changed[1]
    assert ids(warning(second, first)) == before[::-1]
    assert ids(warning(first), tool="other") != before[:1]
    assert ids(warning(first), policy="other") != before[:1]
    legacy = warning(first)
    legacy.tensor_findings = []
    assert ids(legacy) != before[:1]
    sources[FILE] = Source(FILE, "c" * 64)
    assert ids(warning(first)) != before[:1]


def test_duplicate_binds_both_original_files() -> None:
    original = TensorFinding(
        path=FILE,
        tensor="h.1.w",
        code="duplicate",
        severity="warning",
        observed="identical",
        threshold="exact match",
        peer=Location(path="a.safetensors", tensor="h.0.w"),
    )
    sources = {FILE: Source(FILE, "a" * 64), "a.safetensors": Source("a.safetensors", "b" * 64)}

    def ids(row: TensorFinding) -> list[str]:
        return finding_ids("scan", warning(row), sources, "same tool", "same policy")

    before = ids(original)
    sources["primary.safetensors"] = sources[FILE]
    sources["reference.safetensors"] = sources["a.safetensors"]
    renamed = original.model_copy(
        update={
            "path": "primary.safetensors",
            "peer": Location(path="reference.safetensors", tensor="h.0.w"),
        }
    )
    assert ids(renamed) == before
    sources["a.safetensors"] = Source("a.safetensors", "c" * 64)
    assert ids(original) != before


def test_partial_tensor_evidence_cannot_carry_a_signoff() -> None:
    check = warning(peak(64.0), peak(65.0))
    check.tensor_findings.pop()
    assert finding_ids("scan", check, {}, "scanner", "policy") == []


def test_text_scanner_id_matches_v0671() -> None:
    # A signed scanner finding from before the tensor identity change.
    check = Check(name="modelaudit", status=Status.WARNING, detail="a.bin:data.pkl: odd")
    sources = {"a.bin": Source("source.bin", "a" * 64)}
    assert finding_ids("scan", check, sources, "modelaudit 1.0", "policy") == [
        "12e4fa507696bc5c498fb9598b02946f23d13095c897e963a40dc22d2f6a8e42"
    ]
