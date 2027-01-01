"""Scanner adapters, on real output from the pinned scanners run on synthetic samples."""

import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from lazaret_ml.sandbox.docker import ProgramOutput
from lazaret_ml.steps.scanners import (
    Fickling,
    GgufRadar,
    ModelAudit,
    ModelScan,
    pinned_versions,
)

DATA = Path(__file__).parent / "data" / "scanners"


def real(name: str, code: int) -> ProgramOutput:
    return ProgramOutput(code, (DATA / f"{name}.json").read_text(encoding="utf-8"), "")


def test_versions_come_from_the_lock() -> None:
    versions = pinned_versions()
    assert versions["modelscan"] == "0.8.8"
    assert versions["modelaudit"] == "0.3.1"
    assert versions["gguf-radar"] == "0.2.0"


def test_the_lock_has_what_modelaudit_needs_for_tflite() -> None:
    # Without tflite, ModelAudit reports an error for every .tflite file.
    assert {"tflite", "flatbuffers", "numpy"} <= pinned_versions().keys()


def test_modelscan_report() -> None:
    report = ModelScan().parse(real("modelscan", 1), [])
    assert report.errors == []
    assert report.version == "0.8.8"
    assert report.scanned == {"evil.pkl", "clean.pkl"}
    assert [(f.level, f.path) for f in report.findings] == [("fail", "evil.pkl")]
    assert report.findings[0].message == "Use of unsafe operator 'system' from module 'posix'"


def test_modelscan_archive_members_map_to_the_file() -> None:
    out = (
        'No settings file.\n{"summary": {"scanned": {"scanned_files":'
        ' ["sub/pytorch_model.bin:archive/data.pkl"]}}, "issues": [], "errors": []}'
    )
    assert ModelScan().parse(ProgramOutput(0, out, ""), []).scanned == {"sub/pytorch_model.bin"}


@pytest.mark.parametrize("code", [2, 4, None])
def test_modelscan_error_exit_codes(code: int | None) -> None:
    report = ModelScan().parse(ProgramOutput(code, "", "boom"), [])
    assert report.errors


def test_modelscan_reported_errors_are_errors() -> None:
    out = '{"summary": {"scanned": {"scanned_files": []}}, "issues": [], "errors": ["bad zip"]}'
    assert ModelScan().parse(ProgramOutput(1, out, ""), []).errors == ["bad zip"]


def test_modelscan_no_supported_files_is_not_an_error() -> None:
    out = '{"summary": {"scanned": {"scanned_files": []}}, "issues": [], "errors": []}'
    report = ModelScan().parse(ProgramOutput(3, out, ""), [])
    assert report.errors == []
    assert report.scanned == set()


def test_modelaudit_report() -> None:
    report = ModelAudit().parse(real("modelaudit", 1), [])
    assert report.errors == []
    assert "evil.pkl" in report.scanned
    assert "onnx/model.onnx" in report.scanned
    assert "notes.xyz" not in report.scanned  # type "unknown": not read by any scanner
    levels = {(f.level, f.path) for f in report.findings}
    assert ("fail", "evil.pkl") in levels
    assert ("fail", "bad_offsets.safetensors") in levels
    assert ("warn", "trailing.gguf") in levels
    assert ("info", "bad_offsets.safetensors") in levels


def test_modelaudit_exit_2_is_an_error() -> None:
    out = ProgramOutput(2, real("modelaudit", 1).stdout, "")
    assert ModelAudit().parse(out, []).errors


def test_gguf_radar_report() -> None:
    paths = ["clean.gguf", "trailing.gguf"]
    report = GgufRadar().parse(real("gguf-radar", 2), paths)
    assert report.errors == []
    assert report.scanned == set(paths)
    by_path = {f.path: f for f in report.findings}
    assert by_path["trailing.gguf"].level == "warn"
    assert by_path["trailing.gguf"].message.startswith("SUSPICIOUS: Trailing EOF overlay")
    assert by_path["clean.gguf"].message.startswith("INCOMPLETE: 27 padding bytes")


def test_gguf_radar_malicious_and_missing() -> None:
    out = (
        '{"results": [{"files": [{"target": "/quarantine/files/a.gguf", "verdict": "MALICIOUS",'
        ' "template_findings": ["exfiltration in chat template"]}]}]}'
    )
    report = GgufRadar().parse(ProgramOutput(2, out, ""), ["a.gguf", "b.gguf"])
    assert report.findings[0].level == "fail"
    assert report.errors == ["no verdict for b.gguf"]


def test_gguf_radar_file_error() -> None:
    out = '{"results": [{"files": [{"target": "/quarantine/files/a.gguf", "verdict": "ERROR", "error": "truncated"}]}]}'
    report = GgufRadar().parse(ProgramOutput(1, out, ""), ["a.gguf"])
    assert report.errors


def test_wrapped_json_is_refused() -> None:
    out = '{"summary": {"scanned": {"scanned_files": ["a very long\npath.bin"]}}, "issues": []}'
    report = ModelScan().parse(ProgramOutput(0, out, ""), [])
    assert report.errors and "cannot read the report" in report.errors[0]


def test_commands() -> None:
    audit = ModelAudit().command(["a"], 600)
    assert audit[:3] == ["modelaudit", "scan", "/quarantine/files"]
    for flag in ("--no-cache", "--no-whitelist"):
        assert flag in audit
    assert audit[audit.index("--timeout") + 1] == "600"
    assert audit[audit.index("--max-size") + 1] == "0"
    assert GgufRadar().command(["x/a.gguf"], 1)[2] == "/quarantine/files/x/a.gguf"
    assert ModelScan().env == {"COLUMNS": "1000000"}


def audit_issue(severity: str, reference: str, untrusted: bool = True) -> dict[str, Any]:
    return {
        "severity": severity,
        "location": "/quarantine/files/pytorch_model.bin:archive/data.pkl (pos 42)",
        "message": "Found source-backed allowlisted global without inert import "
        f"initialization proof: {reference}",
        "details": {
            "import_reference": reference,
            "source_backed_import_initialization_untrusted": untrusted,
        },
    }


@pytest.mark.parametrize(
    ("issue", "level"),
    [
        (audit_issue("warning", "torch._utils._rebuild_tensor_v2"), "info"),
        (audit_issue("warning", "torch._utils._rebuild_tensor_v2", untrusted=False), "warn"),
        (audit_issue("warning", "torch._utils._rebuild_parameter"), "warn"),
        (audit_issue("warning", "posix.system"), "warn"),
        (audit_issue("critical", "torch._utils._rebuild_tensor_v2"), "fail"),
    ],
)
def test_modelaudit_torch_rebuild_warning_is_a_note(issue: dict[str, Any], level: str) -> None:
    out = json.dumps({"assets": [], "issues": [issue], "has_errors": False})
    report = ModelAudit().parse(ProgramOutput(1, out, ""), [])
    assert [f.level for f in report.findings] == [level]


def test_modelaudit_partial_scan_does_not_count() -> None:
    # ModelAudit 0.3.0 marks a partial scan in file_metadata, sometimes with only an
    # info-level issue and without has_errors.
    out = json.dumps(
        {
            "assets": [{"path": "/quarantine/files/big.pkl", "type": "pickle"}],
            "issues": [],
            "has_errors": False,
            "incomplete_coverage": True,
            "file_metadata": {
                "/quarantine/files/big.pkl": {
                    "analysis_incomplete": True,
                    "scan_outcome": "inconclusive",
                    "scan_outcome_reasons": ["byte_limit"],
                }
            },
        }
    )
    report = ModelAudit().parse(ProgramOutput(0, out, ""), ["big.pkl"])
    assert "big.pkl" not in report.scanned
    assert report.partial == {"big.pkl": "byte_limit"}
    assert report.errors == []


def test_archive_limits_explain_only_the_affected_partial_scan() -> None:
    reason = "pytorch_zip_pickle_discovery_incomplete"
    files = ["/quarantine/files/a.bin", "/quarantine/files/b.bin"]
    payload = {
        "assets": [{"path": p, "type": "pytorch_zip"} for p in files],
        "file_metadata": {
            p: {"analysis_incomplete": True, "scan_outcome_reasons": [reason]} for p in files
        },
        "checks": [
            {
                "name": "Pickle Discovery",
                "status": "failed",
                "location": files[0],
                "details": {
                    "entries": [
                        {
                            "exception": "trusted PyTorch storage literal inspection work allowance exhausted"
                        },
                        {
                            "exception": "trusted PyTorch storage prefix exceeds pickle discovery probe"
                        },
                        {"exception": "unknown"},
                        {"exception": []},
                    ]
                },
            }
        ],
    }
    report = ModelAudit().parse(ProgramOutput(0, json.dumps(payload), ""), [])
    assert report.partial == {
        "a.bin": f"{reason}, archive inspection reached prefix limit and work limit",
        "b.bin": reason,
    }
    assert not report.scanned
    assert not report.findings


def test_modelaudit_incomplete_coverage_without_a_file_is_an_error() -> None:
    out = json.dumps({"assets": [], "issues": [], "incomplete_coverage": True})
    assert ModelAudit().parse(ProgramOutput(0, out, ""), []).errors


def test_a_failing_finding_after_many_warnings_still_fails() -> None:
    """Findings were capped at 200 while parsing, so a critical one after 200 warnings was
    dropped and the check only warned. The status is now decided over all of them."""
    from lazaret_ml.steps.scan import _scanner_outcome
    from lazaret_ml.steps.scanners import MAX_FINDINGS

    issues = [
        {"severity": "warning", "location": "/quarantine/files/a.bin", "message": f"odd {n}"}
        for n in range(250)
    ]
    issues.append({"severity": "critical", "location": "/quarantine/files/a.bin", "message": "rce"})
    out = json.dumps(
        {"assets": [{"path": "/quarantine/files/a.bin", "type": "pickle"}], "issues": issues}
    )
    report = ModelAudit().parse(ProgramOutput(1, out, ""), ["a.bin"])
    assert len(report.findings) == 251
    outcome = _scanner_outcome(report)
    assert outcome.status.value == "failed" and "a.bin: rce" in outcome.items

    warned = ModelAudit().parse(ProgramOutput(1, json.dumps({"issues": issues[:250]}), ""), [])
    outcome = _scanner_outcome(warned)
    assert outcome.status.value == "warning" and "250 warning finding(s)" in outcome.detail
    assert len(outcome.items) == MAX_FINDINGS + 1
    assert outcome.items[-1].startswith("50 more finding(s), digest ")


def test_modelscan_keeps_every_issue() -> None:
    issues = [{"severity": "LOW", "source": "a.bin", "description": f"x {n}"} for n in range(300)]
    issues.append({"severity": "CRITICAL", "source": "a.bin", "description": "rce"})
    summary = {"scanned": {"scanned_files": ["a.bin"]}}
    out = json.dumps({"summary": summary, "issues": issues, "errors": []})
    report = ModelScan().parse(ProgramOutput(1, out, ""), [])
    assert [f.level for f in report.findings].count("fail") >= 1


def test_fickling_too_many_findings_is_an_error() -> None:
    from lazaret_ml.steps.scanners import Fickling

    data = {"fickling": "0.1", "files": [{"path": "a.bin", "truncated": True, "findings": []}]}
    report = Fickling().parse(ProgramOutput(0, json.dumps(data), ""), ["a.bin"])
    assert report.errors == ["a.bin: too many findings to report them all"]


def test_the_fickling_worker_keeps_every_distinct_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The worker used to stop at 200 findings, so one after them was never reported."""
    from types import SimpleNamespace

    from lazaret_ml.worker import ficklingscan

    def result(n: int, severity: str = "SUSPICIOUS") -> SimpleNamespace:
        return SimpleNamespace(
            analysis_name="A", severity=SimpleNamespace(name=severity), trigger="", message=f"m{n}"
        )

    results = [result(n % 300) for n in range(600)] + [result(999, "OVERTLY_MALICIOUS")]
    checker = SimpleNamespace(analyze=lambda _: SimpleNamespace(results=results))
    monkeypatch.setattr(ficklingscan, "analyzer", lambda: checker)
    monkeypatch.setattr(ficklingscan, "_pickles", lambda data: [("data.pkl", object())])
    (tmp_path / "a.bin").write_bytes(b"x")
    found = ficklingscan.scan_file(tmp_path / "a.bin")
    assert len(found["findings"]) == 301 and found["truncated"] is False
    assert found["findings"][-1]["severity"] == "OVERTLY_MALICIOUS"
    monkeypatch.setattr(ficklingscan, "MAX_FINDINGS", 100)
    assert ficklingscan.scan_file(tmp_path / "a.bin")["truncated"] is True


def license_report(has_errors: bool = False) -> str:
    where = "/quarantine/files/LICENSE"
    return json.dumps(
        {
            "assets": [{"path": where, "type": "unknown"}],
            "issues": [],
            "checks": [],
            "has_errors": has_errors,
            "incomplete_coverage": True,
            "file_metadata": {
                where: {
                    "analysis_incomplete": True,
                    "scan_outcome": "inconclusive",
                    "scan_outcome_reasons": ["flax_msgpack_routing_incomplete"],
                }
            },
        }
    )


def test_modelaudit_exit_2_for_incomplete_coverage_defers_to_the_partial_files() -> None:
    # ModelAudit 0.3.1 exits 2 on a plain-text LICENSE it routes to its Flax check.
    report = ModelAudit().parse(ProgramOutput(2, license_report(), ""), [])
    assert report.errors == []
    assert report.partial == {"LICENSE": "flax_msgpack_routing_incomplete"}
    assert report.gaps == {"LICENSE": {"text"}}
    errored = ModelAudit().parse(ProgramOutput(2, license_report(has_errors=True), ""), [])
    assert errored.errors == ["scan reported errors (exit code 2)"]


def modelscan_error(**changes: str) -> ProgramOutput:
    error = {
        "category": "DEPENDENCY",
        "description": "To use modelscan.scanners.KerasLambdaDetectScan, please install "
        "modelscan with tensorflow extras.",
        "source": "model.keras",
        **changes,
    }
    data = {"summary": {"scanned": {"total_scanned": 0}}, "issues": [], "errors": [error]}
    return ProgramOutput(3, json.dumps(data), "")


def test_modelscan_without_tensorflow_leaves_keras_layers_to_modelaudit() -> None:
    report = ModelScan().parse(modelscan_error(), ["model.keras"])
    assert report.errors == []
    assert report.scanned == set()
    assert [(f.level, f.path) for f in report.findings] == [("info", "model.keras")]


@pytest.mark.parametrize(
    "changes",
    [
        {"category": "MODEL_SCAN"},
        {"description": "To use modelscan.scanners.H5LambdaDetectScan, install h5py."},
        {"source": "pytorch_model.bin"},
        {"source": "model.keras:model.weights.h5"},
    ],
)
def test_other_modelscan_errors_still_fail(changes: dict[str, str]) -> None:
    report = ModelScan().parse(modelscan_error(**changes), ["model.keras"])
    assert len(report.errors) == 1


@pytest.mark.parametrize(
    ("form", "kind", "level"),
    [
        ("dict_bytecode", "keras_zip_check", "fail"),
        ("list", "keras_h5_check", "fail"),
        ("nested_named_function", "keras_zip_check", "warn"),
        (None, "keras_zip_check", "warn"),
        ("dict", "zip_check", "warn"),
    ],
)
def test_code_in_a_keras_lambda_layer_fails(form: str | None, kind: str, level: str) -> None:
    issue = {
        "severity": "warning",
        "type": kind,
        "message": "Lambda layer",
        "location": "/quarantine/files/model.keras (layer: layer_0)",
        "details": {"layer_class": "Lambda", "function_format": form},
    }
    output = ProgramOutput(1, json.dumps({"assets": [], "issues": [issue]}), "")
    [finding] = ModelAudit().parse(output, ["model.keras"]).findings
    assert (finding.level, finding.path) == (level, "model.keras")


def test_a_pickle_with_a_wrong_zip_checksum_is_a_finding(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from lazaret_ml.worker import ficklingscan

    monkeypatch.setitem(sys.modules, "fickling", SimpleNamespace(__version__="0"))
    path = tmp_path / "pytorch_model.bin"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("archive/data.pkl", b"\x80\x02N.")
    data = path.read_bytes()
    path.write_bytes(data.replace(b"\x80\x02N.", b"\x80\x02).", 1))
    ficklingscan.main([str(tmp_path), "pytorch_model.bin"])
    report = Fickling().parse(ProgramOutput(0, capsys.readouterr().out, ""), [path.name])
    assert report.errors == []
    [finding] = report.findings
    assert finding.level == "fail"
    assert "zip checksum does not match" in finding.message
