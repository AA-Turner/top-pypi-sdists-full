"""Coverage must reconcile with headers before appearing in a report."""

import json
from pathlib import Path
from typing import Any

import pytest

from fakes import FakeSandbox
from lazaret_ml.runs import RunStore, Status
from test_cli import CONFIG, run
from test_scan import make_run, scan

FILE = "m.safetensors"
GGUF = "m.gguf"


def box(reasons: object) -> FakeSandbox:
    return FakeSandbox(
        headers_result={
            "task": "headers",
            "ok": True,
            "files": [
                {
                    "path": FILE,
                    "ok": True,
                    "tensors": 3,
                    "nonempty_floats": 1,
                    "quantized_values": 0,
                    "block_scales": 0,
                }
            ],
        },
        anomalies_result={
            "task": "tensor-anomalies",
            "ok": True,
            "coverage": {FILE: [1, 2], GGUF: [1, 0]},
            "skip_reasons": reasons,
            "problems": [],
            "warnings": [],
        },
    )


def test_mixed_coverage(tmp_path: Path) -> None:
    config = tmp_path / "lazaret.yaml"
    config.write_text(CONFIG)
    state = scan(
        tmp_path,
        make_run({FILE: "safetensors", GGUF: "gguf"}),
        box({FILE: {"empty": 1, "unsupported_dtype": 1}}),
    )
    RunStore(tmp_path / "runs").save(state)
    for command in ("checks", "status"):
        result = run(config, command, state.run_id, "--json")
        data = json.loads(result.stdout)
        rows = (
            data["checks"]
            if command == "checks"
            else next(s["checks"] for s in data["steps"] if s["id"] == "scan")
        )
        report = next(c for c in rows if c["name"] == "tensor-anomalies")["tensor_coverage"]
        assert set(report) == {"safetensors", "gguf"}
        assert report["safetensors"] == dict(
            files=1, checked=1, skipped=2, empty=1, unsupported_dtype=1, block_scale=0
        )
        assert report["gguf"]["checked"] == 1 and report["gguf"]["skipped"] == 0
        text = run(config, command, state.run_id).stdout
        assert "1 empty" in text and "1 unsupported dtype" in text and "gguf" in text


@pytest.mark.parametrize(
    "reasons",
    [
        None,
        {},
        {FILE: {"empty": 1}},
        {FILE: {"empty": True, "unsupported_dtype": 1}},
        {FILE: {"block_scale": 2}},
        {FILE: {"other": 2}},
        {GGUF: {"empty": 2}},
        {FILE: {"empty": 2}, "unknown": {}},
    ],
)
def test_invalid_skip_counts(tmp_path: Path, reasons: Any) -> None:
    state = scan(tmp_path, make_run({FILE: "safetensors", GGUF: "gguf"}), box(reasons))
    check = next(c for c in state.step("scan").checks if c.name == "tensor-anomalies")
    assert check.status is Status.FAILED and not check.tensor_coverage
    assert state.step("scan").status is Status.FAILED
