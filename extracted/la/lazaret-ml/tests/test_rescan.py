"""`lazaret rescan`: promote to a file:// bucket, then scan the promoted files again."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fakes import CONFIG, FakeSandbox
from lazaret_ml.cli import app
from lazaret_ml.findings import assign_all
from lazaret_ml.runs import Check, Status
from lazaret_ml.sandbox.docker import ProgramOutput
from lazaret_ml.steps.scan import CHECKS as SCAN_CHECKS
from lazaret_ml.steps.scanners import pinned_versions
from lazaret_ml.trust.rescan import (
    Rescan,
    SignedFile,
    _role,
    rescan_promoted,
    signed_off_findings,
)
from lazaret_ml.trust.verify import CHECKS, FileReader, Signer, Verification
from test_promote import config_for, key, passed_run, promote, target
from test_scan import fixture

__all__ = ["key"]  # the fixture, used by name


@pytest.fixture
def promoted(tmp_path: Path, key: Path) -> Path:
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    assert run.promoted is not None
    return target(tmp_path)


def location(folder: Path) -> str:
    return folder.resolve().as_uri() + "/"


def public(key: Path) -> Signer:
    return Signer(public_key=key.parent / "public.pem")


def rescan(tmp_path: Path, key: Path, folder: Path, sandbox: FakeSandbox) -> Rescan:
    work = tmp_path / "work"
    work.mkdir()
    return rescan_promoted(
        location(folder), FileReader(folder), public(key), work, config_for(tmp_path, key), sandbox
    )


def statuses(result: Rescan) -> dict[str, Status]:
    return {c.name: c.status for c in result.checks}


def audit_warning(path: str) -> ProgramOutput:
    report = {
        "assets": [{"path": f"/quarantine/files/{path}", "type": "safetensors"}],
        "issues": [
            {"severity": "warning", "location": f"/quarantine/files/{path}", "message": "odd"}
        ],
    }
    return ProgramOutput(1, json.dumps(report), "")


def test_a_clean_promoted_model_rescans_clean(tmp_path: Path, key: Path, promoted: Path) -> None:
    sandbox = FakeSandbox()
    result = rescan(tmp_path, key, promoted, sandbox)
    assert result.verification.verified
    assert [c.name for c in result.checks] == ["roles", *SCAN_CHECKS]
    assert result.status is Status.PASSED, statuses(result)
    # Every promoted file is scanned; Lazaret's own manifest and provenance are not.
    audit = next(c for c in sandbox.commands if c[0] == "modelaudit")
    assert audit[2] == "/quarantine/files"
    scanned = {j["task"]: j.get("files") for j in sandbox.jobs}
    assert scanned["headers"] == ["model.safetensors"]
    assert "modelaudit" in result.scanners


def test_a_new_threat_fails_the_rescan(tmp_path: Path, key: Path, promoted: Path) -> None:
    sandbox = FakeSandbox(programs={"modelaudit": fixture("modelaudit", 1)})
    result = rescan(tmp_path, key, promoted, sandbox)
    assert statuses(result)["modelaudit"] is Status.FAILED
    assert result.status is Status.FAILED


def test_a_new_warning_needs_a_look(tmp_path: Path, key: Path, promoted: Path) -> None:
    sandbox = FakeSandbox(programs={"modelaudit": audit_warning("model.safetensors")})
    result = rescan(tmp_path, key, promoted, sandbox)
    assert statuses(result)["modelaudit"] is Status.WARNING
    assert [c.name for c in result.new_warnings()] == ["modelaudit"]
    assert result.status is Status.WARNING


def test_an_unverified_folder_is_not_scanned(tmp_path: Path, key: Path, promoted: Path) -> None:
    (promoted / "model" / "config.json").chmod(0o644)
    (promoted / "model" / "config.json").write_text("{}", encoding="utf-8")
    sandbox = FakeSandbox()
    result = rescan(tmp_path, key, promoted, sandbox)
    assert not result.verification.verified
    assert result.status is Status.FAILED
    assert [(c.name, c.status) for c in result.checks] == [("scan", Status.FAILED)]
    assert sandbox.commands == [] and sandbox.jobs == []


def verified() -> Verification:
    result = Verification(location="file:///b/org/model/c/", repo_id="org/model", commit="c")
    result.checks = [Check(name=n, status=Status.PASSED) for n in CHECKS]
    return result


def test_a_warning_is_signed_off_only_by_its_findings() -> None:
    checks = [Check(name="modelaudit", status=Status.WARNING, detail="odd", findings=["a"])]
    assert Rescan(verified(), checks).status is Status.WARNING
    assert Rescan(verified(), checks, signed_off={"a"}).status is Status.PASSED
    assert Rescan(verified(), checks, signed_off={"b"}).status is Status.WARNING
    failed = [*checks, Check(name="activity", status=Status.FAILED)]
    assert Rescan(verified(), failed, signed_off={"a"}).status is Status.FAILED
    assert Rescan(verified(), []).status is Status.FAILED
    # A warning with no identities cannot be compared, so it always needs a look.
    bare = [Check(name="modelaudit", status=Status.WARNING, detail="odd")]
    assert Rescan(verified(), bare, signed_off={"a"}).status is Status.WARNING


def test_signed_off_findings_reads_the_approvals(tmp_path: Path) -> None:
    manifest = tmp_path / "lazaret.cdx.json"
    properties = [
        {"name": "lazaret:warning:scan/modelaudit", "value": "finding: odd"},
        {"name": "lazaret:finding:aa", "value": "scan/modelaudit: x: odd"},
        {"name": "lazaret:finding:cc", "value": "scan/modelaudit: y: odd"},
        {"name": "lazaret:approval:1", "value": "alice ..."},
        {"name": "lazaret:approval:1:findings", "value": "aa bb"},
    ]
    manifest.write_text(json.dumps({"properties": properties}), encoding="utf-8")
    # Listed but not approved (cc) does not count; only what an approval covered.
    assert signed_off_findings(manifest) == {"aa", "bb"}


def promote_with_warning(tmp_path: Path, key: Path, line: str, version: str = "") -> Path:
    """Promote a run whose modelaudit check warned with ``line``, signed off."""
    run = passed_run(tmp_path)
    run.scanners["modelaudit"] = version or pinned_versions()["modelaudit"]
    run.step("scan").checks.append(
        Check(name="modelaudit", status=Status.WARNING, detail=line, items=[line])
    )
    run.step("scan").finish()
    config = config_for(tmp_path, key, ["reviewer"])
    # As the pipeline does when the scan step finishes: identities before any sign-off.
    assign_all(run, tmp_path / "quarantine", config)
    run.sign_off("reviewer", "looked at it")
    run = promote(tmp_path, run, config)
    assert run.promoted is not None, run.step("promote").checks
    return target(tmp_path)


def audit_issues(*issues: tuple[str, str]) -> ProgramOutput:
    report = {
        "assets": [{"path": "/quarantine/files/model.safetensors", "type": "safetensors"}],
        "issues": [
            {"severity": "warning", "location": f"/quarantine/files/{path}", "message": message}
            for path, message in issues
        ],
    }
    return ProgramOutput(1, json.dumps(report), "")


def rescan_as_reviewer(tmp_path: Path, key: Path, folder: Path, sandbox: FakeSandbox) -> Rescan:
    work = tmp_path / "work"
    work.mkdir()
    config = config_for(tmp_path, key, ["reviewer"])
    return rescan_promoted(location(folder), FileReader(folder), public(key), work, config, sandbox)


@pytest.mark.parametrize(
    ("issues", "expected"),
    [
        ([("model.safetensors", "odd")], Status.PASSED),  # unchanged
        ([("model.safetensors", "stranger")], Status.WARNING),  # changed evidence
        ([("config.json", "odd")], Status.WARNING),  # same text, another file
        ([("model.safetensors", "odd"), ("config.json", "new")], Status.WARNING),  # added
        ([], Status.PASSED),  # removed
    ],
)
def test_rescan_compares_findings_by_identity(
    tmp_path: Path, key: Path, issues: list[tuple[str, str]], expected: Status
) -> None:
    folder = promote_with_warning(tmp_path, key, "model.safetensors: odd")
    sandbox = FakeSandbox(programs={"modelaudit": audit_issues(*issues)})
    result = rescan_as_reviewer(tmp_path, key, folder, sandbox)
    assert result.verification.verified
    assert result.status is expected, [(c.name, c.status, c.detail) for c in result.checks]


def test_a_new_scanner_version_sends_a_finding_back(tmp_path: Path, key: Path) -> None:
    folder = promote_with_warning(tmp_path, key, "model.safetensors: odd", version="0.0.1")
    sandbox = FakeSandbox(programs={"modelaudit": audit_issues(("model.safetensors", "odd"))})
    assert rescan_as_reviewer(tmp_path, key, folder, sandbox).status is Status.WARNING


def test_a_manifest_without_identities_sends_every_warning_back(
    tmp_path: Path, key: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from lazaret_ml import findings

    # A promotion from before identities: no finding or approval-finding properties.
    monkeypatch.setattr(findings, "assign", lambda *args, **kwargs: None)
    folder = promote_with_warning(tmp_path, key, "model.safetensors: odd")
    monkeypatch.undo()
    bom = json.loads((folder / "model" / "lazaret.cdx.json").read_text(encoding="utf-8"))
    assert not [p for p in bom["properties"] if p["name"].endswith(":findings")]
    sandbox = FakeSandbox(programs={"modelaudit": audit_issues(("model.safetensors", "odd"))})
    assert rescan_as_reviewer(tmp_path, key, folder, sandbox).status is Status.WARNING


def test_the_manifest_records_roles_and_identities(tmp_path: Path, key: Path) -> None:
    folder = promote_with_warning(tmp_path, key, "model.safetensors: odd")
    bom = json.loads((folder / "model" / "lazaret.cdx.json").read_text(encoding="utf-8"))
    kinds = {
        c["name"]: p["value"]
        for c in bom["components"]
        for p in c["properties"]
        if p["name"] == "lazaret:kind"
    }
    assert kinds == {"config.json": "data", "README.md": "docs", "model.safetensors": "safetensors"}
    findings = [p for p in bom["properties"] if p["name"].startswith("lazaret:finding:")]
    assert len(findings) == 1 and findings[0]["value"] == "scan/modelaudit: model.safetensors: odd"
    approval = next(p for p in bom["properties"] if p["name"] == "lazaret:approval:1:findings")
    assert approval["value"] == findings[0]["name"].removeprefix("lazaret:finding:")


def test_a_role_that_disagrees_with_the_file_fails(tmp_path: Path) -> None:
    signed = SignedFile("model.safetensors", "a", "model.safetensors", "a", "gguf")
    assert _role("model.safetensors", signed, CONFIG)[1] == (
        "model.safetensors: signed as gguf, reads as safetensors"
    )
    assert _role("extra.json", None, CONFIG)[1] == "extra.json: not in the signed manifest"
    assert (
        _role("model.tflite", signed, CONFIG)[1]
        == "model.tflite: a left-out format, never promoted"
    )
    onnx = SignedFile("onnx/model.onnx_data", "a", "onnx/model.onnx_data", "a", "onnx-data")
    assert _role("onnx/model.onnx_data", onnx, CONFIG) == ("onnx-data", None)


def test_cli_rescan(tmp_path: Path, key: Path, promoted: Path, fake_sandbox: FakeSandbox) -> None:
    config = tmp_path / "lazaret.yaml"
    bucket = (tmp_path / "bucket").as_uri()
    text = (
        f"storage:\n  trusted_bucket: {bucket}\n  quarantine_bucket: s3://b/q/\n"
        "  region: us-west-2\n  require_object_lock: false\n"
        "policy:\n  allowed_formats: [safetensors]\n  allowed_licenses: [mit]\n"
    )
    config.write_text(text, encoding="utf-8")
    base = ["--config", str(config), "--env-file", str(tmp_path / ".env"), "rescan"]
    args = [location(promoted), "--public-key", str(key.parent / "public.pem")]
    result = CliRunner().invoke(app, [*base, *args, "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["verified"] is True
    assert data["status"] == "passed"
    assert data["new_warnings"] == []

    fake_sandbox.programs["modelaudit"] = audit_warning("model.safetensors")
    result = CliRunner().invoke(app, [*base, *args])
    assert result.exit_code == 1
    assert "New warnings since promotion" in result.stdout


def test_in_team_mode_only_signed_approvals_sign_off_findings(tmp_path: Path) -> None:
    manifest = tmp_path / "lazaret.cdx.json"
    properties = [
        {"name": "lazaret:approvals_mode", "value": "team"},
        {"name": "lazaret:approval:1:findings", "value": "aa"},
        {"name": "lazaret:approval:1:signed", "value": "true"},
        {"name": "lazaret:approval:2:findings", "value": "bb"},
        {"name": "lazaret:approval:2:signed", "value": "false"},
    ]
    manifest.write_text(json.dumps({"properties": properties}), encoding="utf-8")
    # An approval whose signature did not check at promotion signs nothing off.
    assert signed_off_findings(manifest) == {"aa"}


# Signed rescan records describe the exact bytes that were verified and scanned.

STATUS_PRIVATE, STATUS_PUBLIC = __import__("lazaret_ml.approver_keys").approver_keys.generate()


def recorded_rescan(
    tmp_path: Path,
    key: Path,
    promoted: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    before_record: object = None,
) -> tuple[object, dict[str, int]]:
    """Run ``lazaret rescan --record`` and count how often each object is downloaded.
    ``before_record`` runs once the folder has been read in full (verified and scanned),
    before the status record is written."""
    from lazaret_ml import cli

    fetched: dict[str, int] = {}
    real = cli._reader

    class Counting:
        def __init__(self, inner: FileReader) -> None:
            self.inner = inner

        def keys(self) -> list[str]:
            return self.inner.keys()

        def fetch(self, name: str, to: Path) -> str:
            fetched[name] = fetched.get(name, 0) + 1
            return self.inner.fetch(name, to)

    def reader(where: str, *args: object) -> object:
        made = real(where, *args)  # type: ignore[arg-type]
        return made if ".status" in where else Counting(made)  # type: ignore[arg-type]

    monkeypatch.setattr(cli, "_reader", reader)
    if callable(before_record):
        publish = cli._publish_status

        def hooked(*args: object, **kwargs: object) -> str:
            before_record()
            return publish(*args, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(cli, "_publish_status", hooked)
    config = tmp_path / "lazaret.yaml"
    bucket = (tmp_path / "bucket").as_uri()
    config.write_text(
        f"storage:\n  trusted_bucket: {bucket}\n  quarantine_bucket: s3://b/q/\n"
        "  region: us-west-2\n  require_object_lock: false\n"
        "policy:\n  allowed_formats: [safetensors]\n  allowed_licenses: [mit]\n",
        encoding="utf-8",
    )
    args = [
        "--config",
        str(config),
        "--env-file",
        str(tmp_path / ".env"),
        "rescan",
        location(promoted),
        "--public-key",
        str(key.parent / "public.pem"),
        "--record",
        "--json",
    ]
    result = CliRunner().invoke(app, args, env={"LAZARET_STATUS_KEY": STATUS_PRIVATE})
    return result, fetched


def newest_record(promoted: Path) -> dict[str, object]:
    folder = promoted.parent / f"{promoted.name}.status"
    names = sorted(p.name for p in folder.glob("[0-9]*.json"))
    data: dict[str, object] = json.loads((folder / names[-1]).read_text(encoding="utf-8"))
    return data


def test_a_recorded_rescan_downloads_each_object_once(
    tmp_path: Path, key: Path, promoted: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result, fetched = recorded_rescan(tmp_path, key, promoted, monkeypatch)
    assert result.exit_code == 0, result.output  # type: ignore[attr-defined]
    assert fetched and set(fetched.values()) == {1}, fetched


def test_a_recorded_rescan_binds_the_bytes_it_verified(
    tmp_path: Path, key: Path, promoted: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    marker = json.loads((promoted / "promoted.json").read_text(encoding="utf-8"))
    verified = marker["objects"]
    model = promoted / "model" / "model.safetensors"

    def swap() -> None:  # the bucket changes after the scan, before the record
        model.chmod(0o644)
        model.write_bytes(b"other bytes")

    result, _ = recorded_rescan(tmp_path, key, promoted, monkeypatch, before_record=swap)
    assert result.exit_code == 0, result.output  # type: ignore[attr-defined]
    record = newest_record(promoted)
    assert record["manifest_sha256"] == verified["model/lazaret.cdx.json"]
    files = record["files"]
    assert isinstance(files, dict)
    assert files["model.safetensors"] == verified["model/model.safetensors"]


def test_a_rescan_that_did_not_verify_records_nothing(
    tmp_path: Path, key: Path, promoted: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = promoted / "model" / "model.safetensors"
    model.chmod(0o644)
    model.write_bytes(b"tampered")
    result, _ = recorded_rescan(tmp_path, key, promoted, monkeypatch)
    assert result.exit_code != 0  # type: ignore[attr-defined]
    assert not (promoted.parent / f"{promoted.name}.status").exists()


@pytest.mark.parametrize(
    ("reason", "status", "expected"),
    [
        ("finding", Status.FAILED, "finding"),
        ("finding", Status.WARNING, "finding"),
        ("policy", Status.FAILED, "finding"),
        ("scanner-error", Status.FAILED, "error"),
        ("error", Status.FAILED, "error"),
        ("setup", Status.FAILED, "error"),
        ("coverage", Status.FAILED, "error"),
        ("not-run", Status.FAILED, "error"),
        (None, Status.PASSED, "clean"),
    ],
)
def test_rescan_records_use_the_reason_codes(
    reason: str | None, status: Status, expected: str
) -> None:
    from lazaret_ml.cli import _rescans
    from lazaret_ml.runs import Reason

    verified = Verification(location="x", repo_id="org/model", commit="c" * 40)
    verified.checks = [Check(name=n, status=Status.PASSED, detail="") for n in CHECKS]
    check = Check(
        name="modelaudit",
        status=status,
        detail="did not finish" if expected == "finding" else "trailing bytes",  # words lie
        reason=Reason(reason) if reason else None,
    )
    ran = Rescan(verified, checks=[check], scanners={"modelaudit": "0.3.0"})
    ran.scanned_by = {"modelaudit": ["model.safetensors"]}
    [entry] = _rescans(ran)
    assert entry.kind == "scanner" and entry.scanned == ["model.safetensors"]
    assert entry.result == expected


def test_a_revocation_holds_after_later_rescans(
    tmp_path: Path, key: Path, promoted: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import UTC, datetime

    from lazaret_ml.trust.consumer import ConsumerPolicy
    from lazaret_ml.trust.verify import verify_promoted
    from test_status import publish

    publish(tmp_path, promoted, STATUS_PRIVATE, revoke="leaks data")
    for _ in range(2):
        result, _ = recorded_rescan(tmp_path, key, promoted, monkeypatch)
        assert result.exit_code == 0, result.output  # type: ignore[attr-defined]
    assert newest_record(promoted)["revoked"] is True
    checked = verify_promoted(
        location(promoted),
        FileReader(promoted),
        public(key),
        tmp_path / "out",
        ConsumerPolicy(status_keys=[STATUS_PUBLIC]),
        FileReader(promoted.parent / f"{promoted.name}.status"),
        False,
        datetime.now(UTC),
    )
    [found] = [c for c in checked.checks if c.name == "status"]
    assert found.status is Status.FAILED and "leaks data" in found.detail


def test_inherited_findings_count_as_covered(tmp_path: Path) -> None:
    # The weight diff showed the base already had these: notes at promotion. A rescan has
    # no base, so it raises them again; they must not go back for review.
    manifest = tmp_path / "lazaret.cdx.json"
    properties = [{"name": "lazaret:inherited:findings", "value": "dd ee"}]
    manifest.write_text(json.dumps({"properties": properties}), encoding="utf-8")
    assert signed_off_findings(manifest) == {"dd", "ee"}
