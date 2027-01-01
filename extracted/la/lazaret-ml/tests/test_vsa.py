"""Offline verification with disposable Ed25519 keys and a hand-built DSSE envelope."""

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from typer.testing import CliRunner

from lazaret_ml.cli import app
from lazaret_ml.trust.vsa import verify_summary

VERIFIER = "https://verifier.example/check"
RESOURCE = "https://models.example/model.bin"


def fixture(root: Path, change: str = "") -> tuple[Path, Path, Path, Path]:
    artifact, envelope, public, policy = [
        root / name for name in ["model.bin", "summary.json", "key.pem", "policy.json"]
    ]
    artifact.write_bytes(b"sample")
    policy.write_bytes(b"{}")
    key = Ed25519PrivateKey.generate()
    signer = Ed25519PrivateKey.generate() if change == "key" else key
    public.write_bytes(
        key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    )
    pred: dict[str, Any] = {
        "verificationResult": "PASSED",
        "verifiedLevels": ["SLSA_BUILD_LEVEL_2"],
        "resourceUri": RESOURCE,
        "verifier": {"id": VERIFIER},
        "policy": {"digest": {"sha256": hashlib.sha256(policy.read_bytes()).hexdigest()}},
    }
    statement: dict[str, Any] = {
        "_type": "https://in-toto.io/Statement/v1",
        "predicateType": "https://slsa.dev/verification_summary/v1",
        "subject": [
            {
                "name": "model.bin",
                "digest": {"sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()},
            }
        ],
        "predicate": pred,
    }
    if change in pred:
        pred[change] = None
    elif change in statement:
        statement[change] = None
    elif change == "multiple":
        statement["subject"] *= 2
    elif change == "failed":
        pred["verificationResult"] = "FAILED"
    elif change == "conflict":
        pred["verifiedLevels"].append("SLSA_BUILD_LEVEL_1")
    elif change == "artifact":
        artifact.write_bytes(b"changed")
    elif change == "policy_hash":
        policy.write_bytes(b"changed")
    elif change == "name":
        statement["subject"][0]["name"] = "other.bin"
    body = json.dumps(statement).encode()
    if change == "duplicate":
        body = b'{"predicate": {},' + body[1:]
    pae = b"DSSEv1 28 application/vnd.in-toto+json " + str(len(body)).encode() + b" " + body
    sig = signer.sign(body if change == "raw" else pae)
    outer: dict[str, object] = {
        "payloadType": "application/vnd.in-toto+json",
        "payload": base64.b64encode(body).decode(),
        "signatures": [{"sig": base64.b64encode(sig).decode()}],
    }
    if change in outer:
        outer[change] = None
    envelope.write_text(json.dumps(outer))
    return artifact, envelope, public, policy


@pytest.mark.parametrize(
    "change",
    [
        "key",
        "raw",
        "duplicate",
        "policy_hash",
        "policy",
        "artifact",
        "name",
        "multiple",
        "conflict",
        "failed",
        "signatures",
        "payloadType",
        "payload",
        "_type",
        "predicateType",
        "verifier",
        "subject",
        "predicate",
        "resourceUri",
        "verifiedLevels",
        "verificationResult",
    ],
)
def test_reject_wrong_or_incomplete(tmp_path: Path, change: str) -> None:
    with pytest.raises(ValueError):
        verify_summary(*fixture(tmp_path, change), VERIFIER, RESOURCE, 1)


def test_cli_requires_local_trust_inputs(tmp_path: Path) -> None:
    artifact, env, key, policy = fixture(tmp_path)
    args = [
        "verify-vsa",
        str(artifact),
        "--envelope",
        str(env),
        "--policy",
        str(policy),
        "--verifier-id",
        VERIFIER,
        "--resource-uri",
        RESOURCE,
        "--minimum-build-level",
        "2",
        "--json",
    ]
    runner = CliRunner()
    assert runner.invoke(app, args).exit_code != 0
    args.extend(["--public-key", str(key)])
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["verified"] is True
    for value in [VERIFIER, RESOURCE, "2"]:
        other = args.copy()
        other[other.index(value)] = "3" if value == "2" else value + "/other"
        failure = runner.invoke(app, other)
        assert failure.exit_code == 2
        assert "error" in json.loads(failure.stdout)
