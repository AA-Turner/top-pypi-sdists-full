"""Evidence for tensor checks must survive a round trip and bind to review."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from fakes import FakeSandbox
from lazaret_ml.runs import RunStore, Status
from lazaret_ml.worker import anomalies
from test_cli import CONFIG, run
from test_scan import scan
from weightfiles import safetensors

FILE = "model.safetensors"
TASK = "tensor-anomalies"


def spike(tmp_path: Path) -> dict[str, Any]:
    safetensors(
        tmp_path / FILE, {"projection": ("F32", [64, 64], np.eye(1, 4096, dtype="<f4").tobytes())}
    )
    return {"task": TASK, **anomalies.scan(tmp_path, [FILE])}


def test_report_roundtrip_and_approval(tmp_path: Path) -> None:
    config = tmp_path / "lazaret.yaml"
    config.write_text(CONFIG)
    state = scan(tmp_path, sandbox=FakeSandbox(anomalies_result=spike(tmp_path)))
    check = next(c for c in state.step("scan").checks if c.name == TASK)
    assert check.status is Status.WARNING
    RunStore(tmp_path / "runs").save(state)
    for command in ("checks", "status"):
        result = run(config, command, state.run_id, "--json")
        data = json.loads(result.stdout)
        rows = (
            data["checks"]
            if command == "checks"
            else next(s["checks"] for s in data["steps"] if s["id"] == "scan")
        )
        (finding,) = next(c for c in rows if c["name"] == TASK)["tensor_findings"]
        assert (finding["path"], finding["tensor"]) == (FILE, "projection")
        assert (finding["code"], finding["severity"]) == ("peak_rms", "warning")
        assert finding["observed"] == finding["threshold"] == 64
        text = run(config, command, state.run_id).stdout
        assert "[peak_rms]" in text and "threshold >= 64" in text
    who = "reviewer@example.com"
    state.sign_off(who, "expected sparse projection")
    assert state.approvers_of("scan", check, [who]) == [who]
    # Both ratios display as 64.0. The exact evidence still has to match.
    original = check.tensor_findings[0]
    check.tensor_findings = [original.model_copy(update={"observed": 64.01})]
    assert original.message() == check.tensor_findings[0].message()
    assert not state.approvers_of("scan", check, [who])


@pytest.mark.parametrize(
    "change",
    [
        {"path": "not-scanned.safetensors"},
        {"tensor": "different"},
        {"threshold": 16},
        {"code": "made_up"},
        {"severity": "failed"},
        {"observed": float("inf")},
        {"observed": 63.99},
        {"extra": "unknown"},
        {"peer": {"path": FILE, "tensor": "x"}},
    ],
)
def test_bad_evidence(tmp_path: Path, change: dict[str, Any]) -> None:
    result = spike(tmp_path)
    result["tensor_findings"][0].update(change)
    state = scan(tmp_path, sandbox=FakeSandbox(anomalies_result=result))
    check = next(c for c in state.step("scan").checks if c.name == TASK)
    assert check.status is Status.FAILED and not check.tensor_findings
    assert "evidence" in check.detail


def test_clean_sparse_and_small_matrices(tmp_path: Path) -> None:
    # Two nonzero values put this sparse matrix below the peak threshold.
    data = np.zeros(4096, dtype="<f4")
    data[:2] = [1, -1]
    safetensors(
        tmp_path / FILE,
        {"sparse": ("F32", [64, 64], data.tobytes()), "small": ("F32", [1, 1023], bytes(4092))},
    )
    assert anomalies.scan(tmp_path, [FILE])["tensor_findings"] == []


def test_mixed_severity_and_tied_weights(tmp_path: Path) -> None:
    data = np.arange(1024, dtype="<f4").tobytes()
    safetensors(
        tmp_path / FILE,
        {
            "layers.0.w": ("F32", [32, 32], data),
            "layers.1.w": ("F32", [32, 32], data),
            "zero": ("F32", [32, 32], bytes(4096)),
            "offset": ("F32", [32, 32], np.full(1024, -3, dtype="<f4").tobytes()),
            "bias": ("F32", [1], np.array([np.inf], dtype="<f4").tobytes()),
        },
    )
    result = anomalies.scan(tmp_path, [FILE])
    rows = result["tensor_findings"]
    assert rows[0]["severity"] == "failed" and rows[0]["observed"] == "+infinity"
    assert all(f["severity"] == "warning" for f in rows[1:])
    by_code = {f["code"]: f for f in rows}
    assert by_code["constant"]["observed"] == -3
    assert by_code["all_zero"]["observed"] == 0
    assert by_code["duplicate"]["tensor"] == "layers.1.w"
    assert by_code["duplicate"]["peer"] == {"path": FILE, "tensor": "layers.0.w"}


def test_layer_evidence(tmp_path: Path) -> None:
    weights = {}
    for i, power in enumerate([0, 1, -1, 8, -9]):
        dtype = "F16" if i == 3 else "F32"
        data = np.tile([1.0, -1.0], 512) * 2.0**power
        weights[f"h.{i}.proj"] = (
            dtype,
            [32, 32],
            data.astype("<f2" if dtype == "F16" else "<f4").tobytes(),
        )
    safetensors(tmp_path / FILE, weights)
    rows = anomalies.scan(tmp_path, [FILE])["tensor_findings"]
    ratios = [r["observed"] for r in rows if r["code"] == "layer_rms"]
    assert sorted(ratios) == pytest.approx([-9, 8])
    (dtype,) = [r for r in rows if r["code"] == "minority_dtype"]
    assert (dtype["observed"], dtype["threshold"]) == ("F16", "F32")
