"""A small clean model through every step for real: request, approve, promote, verify.

Real Hub, real Docker + gVisor sandbox, real signing, and a ``file://`` trusted bucket.
Only the CLI is driven, as a user would. Skipped unless LAZARET_SANDBOX_TESTS=1; run with
``tox -e sandbox``.

The model is a tiny public GGUF (2.8 MB), pinned. The GPU test does not apply to GGUF
and the card names no base, so three warnings need sign-off: two routine "not
applicable" ones and the GGUF vocabulary with no trusted base to compare with.
"""

import json
import os
import secrets
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from typer.testing import CliRunner, Result

from lazaret_ml.cli import app
from lazaret_ml.config import SECRET_NAMES, SandboxConfig
from lazaret_ml.sandbox.docker import DockerSandbox

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.skipif(
        os.environ.get("LAZARET_SANDBOX_TESTS") != "1",
        reason="set LAZARET_SANDBOX_TESTS=1 to run real containers",
    ),
]

REPO = "aladar/tiny-random-LlamaForCausalLM-GGUF"
COMMIT = "6a57244a5aa2fcff3bd09899c8266a6a2df714a9"
WEIGHTS = "tiny-random-LlamaForCausalLM.gguf"
APPROVER = "tester@example.com"
WARNINGS = {
    "template/gguf-tokenizer",
    "gpu-test/machine",
}


class Lazaret:
    """The CLI with one config, one .env and one working folder."""

    def __init__(self, root: Path) -> None:
        self.root = root
        key = ec.generate_private_key(ec.SECP256R1())
        (root / "signing.pem").write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        self.public_key = root / "signing.pub.pem"
        self.public_key.write_bytes(
            key.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            )
        )
        # A state key made for this test only.
        (root / ".env").write_text(f"LAZARET_STATE_KEY={secrets.token_hex(32)}\n")
        self.trusted = root / "trusted"
        (root / "lazaret.yaml").write_text(
            f"""
storage:
  trusted_bucket: {self.trusted.as_uri()}/
  quarantine_bucket: {(root / "quarantine-bucket").as_uri()}/
  region: local
  require_object_lock: false
policy:
  allowed_formats: [safetensors, gguf]
  allowed_licenses: [mit, apache-2.0]
  recent_days: 30
approvals:
  approvers: [{APPROVER}]
gpu_test:
  provider: local
  serve_gguf: false  # no GPU in CI
signing:
  key_file: {root / "signing.pem"}
sandbox:
  memory_gb: 2
  cpus: 1
  timeout_minutes: 15
runs_dir: {root / "runs"}
""",
            encoding="utf-8",
        )

    def __call__(self, *args: str) -> Result:
        base = ["--config", str(self.root / "lazaret.yaml"), "--env-file", str(self.root / ".env")]
        return CliRunner().invoke(app, [*base, *args])

    def json(self, *args: str) -> Any:
        result = self(*args, "--json")
        try:
            return json.loads(result.stdout)
        except ValueError:
            pytest.fail(f"{args[0]} printed no JSON (exit {result.exit_code}):\n{result.output}")

    @property
    def folder(self) -> Path:
        return self.trusted / REPO / COMMIT


@pytest.fixture(scope="module")
def requested(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Lazaret, str]]:
    """The model requested once for the whole module: the slow part."""
    DockerSandbox(SandboxConfig()).build_image()
    with pytest.MonkeyPatch.context() as patch:
        for name in SECRET_NAMES:
            patch.delenv(name, raising=False)
        lazaret = Lazaret(tmp_path_factory.mktemp("e2e"))
        report = lazaret.json("request", REPO, "--revision", COMMIT)
        yield lazaret, report["run_id"]


def test_every_step_runs_and_only_expected_warnings_remain(requested: tuple[Lazaret, str]) -> None:
    lazaret, run_id = requested
    report = lazaret.json("status", run_id)
    steps = {s["id"]: s for s in report["steps"]}
    assert report["source"]["commit"] == COMMIT
    for step_id in ("resolve", "download", "scan", "weight-diff", "rebuild"):
        assert steps[step_id]["status"] == "passed", steps[step_id]
    for step_id in ("template", "gpu-test"):
        assert steps[step_id]["status"] == "warning", steps[step_id]
    rows = lazaret.json("checks", run_id)["checks"]
    failed = [r for r in rows if r["status"] == "failed"]
    assert failed == []
    warned = {f"{r['step']}/{r['name']}" for r in rows if r["status"] == "warning"}
    assert warned == WARNINGS
    # Every sandboxed step proved its sandbox, and the monitor saw nothing unexpected.
    for row in rows:
        if row["name"] in ("sandbox", "activity"):
            assert row["status"] == "passed", row


def test_promote_refuses_until_every_warning_is_signed_off(
    requested: tuple[Lazaret, str],
) -> None:
    lazaret, run_id = requested
    assert lazaret("promote", run_id).exit_code != 0
    approved = lazaret("approve", run_id, "--routine", "--reason", "test model", "--by", APPROVER)
    assert approved.exit_code == 0, approved.output
    still = lazaret("promote", run_id)
    assert still.exit_code != 0
    assert "template/gguf-tokenizer" in still.output
    assert not lazaret.folder.exists()


def test_promote_then_verify(requested: tuple[Lazaret, str]) -> None:
    lazaret, run_id = requested
    approved = lazaret(
        "approve",
        run_id,
        "--check",
        "template/gguf-tokenizer",
        "--reason",
        "random test vocabulary",
        "--by",
        APPROVER,
    )
    assert approved.exit_code == 0, approved.output
    promoted = lazaret("promote", run_id)
    assert promoted.exit_code == 0, promoted.output
    assert sorted(p.name for p in lazaret.folder.iterdir()) == [
        "model",
        "model.sig",
        "promoted.json",
    ]
    assert (lazaret.folder / "model" / WEIGHTS).is_file()

    copy = lazaret.root / "verified"
    report = lazaret.json(
        "verify",
        lazaret.folder.as_uri() + "/",
        "--public-key",
        str(lazaret.public_key),
        "--to",
        str(copy),
    )
    statuses = {c["name"]: c["status"] for c in report["checks"]}
    assert set(statuses.values()) == {"passed"}, report
    assert {"signature", "manifest", "provenance"} <= set(statuses)
    assert (copy / "model" / WEIGHTS).is_file()

    # Today's scanners, run again on the promoted files in the real sandbox.
    rescanned = lazaret.json(
        "rescan", lazaret.folder.as_uri() + "/", "--public-key", str(lazaret.public_key)
    )
    assert rescanned["status"] == "passed", rescanned
    scan = {c["name"]: c["status"] for c in rescanned["checks"]}
    assert scan["gguf-radar"] == scan["modelaudit"] == scan["coverage"] == "passed", rescanned

    # One flipped byte in the promoted weights and verify fails.
    weights = lazaret.folder / "model" / WEIGHTS
    weights.chmod(0o644)
    data = bytearray(weights.read_bytes())
    data[-1] ^= 0xFF
    weights.write_bytes(bytes(data))
    tampered = lazaret(
        "verify", lazaret.folder.as_uri() + "/", "--public-key", str(lazaret.public_key)
    )
    assert tampered.exit_code == 1
