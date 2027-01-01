"""Verify a promotion without its state or signing key, then consume the test summary."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from typer.testing import CliRunner

from lazaret_ml.cli import app
from lazaret_ml.trust.rehearsal import VERIFIER
from test_promote import key
from test_verify import promoted, writable

__all__ = ["key", "promoted"]

WEIGHTS = "model.safetensors"


def issue(folder: Path, root: Path) -> list[str]:
    return [
        "rehearse-vsa",
        str(folder),
        "--artifact",
        WEIGHTS,
        "--publisher-key",
        str(root / "keys/public.pem"),
        "--policy",
        str(root / "policy.json"),
        "--out",
        str(root / "result"),
        "--json",
    ]


def test_offline_round_trip(tmp_path: Path, promoted: Path, key: Path) -> None:
    key.unlink()
    policy = tmp_path / "policy.json"
    policy.write_bytes(b'{"warnings":"none"}')
    artifact = promoted / "model" / WEIGHTS
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LAZARET_", "AWS_", "HF_"))}
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    process = subprocess.run(  # noqa: S603 - fixed interpreter and test fixtures
        [sys.executable, "-m", "lazaret_ml", *issue(promoted, tmp_path)],
        cwd=tmp_path,
        env=env,
        text=True,
        capture_output=True,
        timeout=90,
    )
    assert process.returncode == 0, process.stdout + process.stderr
    out = tmp_path / "result"
    public = out / "verifier.pub.pem"
    envelope = out / "summary.dsse.json"
    assert set(out.iterdir()) == {public, envelope}
    args = [
        "verify-vsa",
        str(artifact),
        "--envelope",
        str(envelope),
        "--public-key",
        str(public),
        "--policy",
        str(policy),
        "--resource-uri",
        artifact.resolve().as_uri(),
        "--verifier-id",
        VERIFIER,
        "--minimum-build-level",
        "1",
        "--json",
    ]
    runner = CliRunner()
    passed = runner.invoke(app, args)
    assert passed.exit_code == 0, passed.output
    assert json.loads(passed.stdout)["sha256"] == json.loads(process.stdout)["sha256"]
    assert runner.invoke(app, issue(promoted, tmp_path)).exit_code == 2
    assert runner.invoke(app, [*args[:-2], "2", "--json"]).exit_code == 2
    original = public.read_bytes()
    public.write_bytes(
        Ed25519PrivateKey.generate()
        .public_key()
        .public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    )
    assert "invalid DSSE signature" in runner.invoke(app, args).output
    public.write_bytes(original)
    policy.write_bytes(b'{"warnings":"none"}\n')
    assert "policy digest mismatch" in runner.invoke(app, args).output
    policy.write_bytes(b'{"warnings":"none"}')
    writable(artifact).write_bytes(b"changed")
    assert "artifact digest mismatch" in runner.invoke(app, args).output


@pytest.mark.parametrize(
    "fault",
    ["publisher", "tampered", "policy", "duplicate", "subject", "status", "output", "embedded"],
)
def test_no_summary_on_failure(tmp_path: Path, promoted: Path, fault: str) -> None:
    policy = tmp_path / "policy.json"
    policy.write_bytes(b"{}")
    args = issue(promoted, tmp_path)
    if fault == "publisher":
        (tmp_path / "keys/public.pem").write_bytes(b"wrong")
    elif fault == "tampered":
        writable(promoted / "model/config.json").write_bytes(b"changed")
    elif fault == "policy":
        policy.write_bytes(b'{"allowed_kinds":[]}')
    elif fault == "duplicate":
        policy.write_bytes(b'{"warnings":"none","warnings":"any"}')
    elif fault == "embedded":
        args[args.index(str(policy))] = str(promoted / "model/config.json")
    elif fault == "subject":
        args[args.index(WEIGHTS)] = "lazaret.cdx.json"
    elif fault == "status":
        from lazaret_ml.approver_keys import generate

        policy.write_text(json.dumps({"status_keys": [generate()[1]]}), encoding="utf8")
    else:
        args[args.index(str(tmp_path / "result"))] = str(promoted / "result")
    failed = CliRunner().invoke(app, args)
    assert failed.exit_code == 2, failed.output
    assert "error" in json.loads(failed.stdout)
    if fault == "embedded":
        assert "outside the promotion" in failed.stdout
    assert not (tmp_path / "result").exists()
    assert not (promoted / "result").exists()


def test_unexpected_builder_is_refused_even_if_signed(
    tmp_path: Path, key: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from lazaret_ml.trust import provenance
    from test_promote import config_for, passed_run, promote, target

    with monkeypatch.context() as patch:
        patch.setattr(provenance, "BUILDER_ID", "https://example.invalid/other-builder")
        run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    assert run.promoted
    (tmp_path / "policy.json").write_bytes(b"{}")
    result = CliRunner().invoke(app, issue(target(tmp_path), tmp_path))
    assert result.exit_code == 2 and "unexpected provenance builder" in result.output
    assert not (tmp_path / "result").exists()
