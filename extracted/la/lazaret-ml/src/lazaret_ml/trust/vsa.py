"""Offline verification of one signed SLSA summary for one local artifact."""

from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key

MEDIA = "application/vnd.in-toto+json"
PREDICATE = "https://slsa.dev/verification_summary/v1"
STATEMENT = "https://in-toto.io/Statement/v1"


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON key")
    return data


def _invalid(_: str) -> None:
    raise ValueError("invalid number")


def _json(data: bytes) -> dict[str, Any]:
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=_object, parse_constant=_invalid)
    except RecursionError:
        raise ValueError("nested JSON exceeds limit") from None
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    return obj


def _read(path: Path) -> bytes:
    with path.open("rb") as f:
        data = f.read(1048577)
    if len(data) > 1048576:
        raise ValueError("attestation or key exceeds 1 MiB")
    return data


def _digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _decode(value: object) -> bytes:
    if not isinstance(value, str):
        raise ValueError("missing base64 field")
    return base64.b64decode(value, validate=True)


def pae(body: bytes) -> bytes:
    """DSSE pre-authentication encoding for the in-toto payload type."""
    return f"DSSEv1 {len(MEDIA)} {MEDIA} {len(body)} ".encode("ascii") + body


def _signed(envelope: Path, key: Path) -> dict[str, Any]:
    outer = _json(_read(envelope))
    if outer.get("payloadType") != MEDIA:
        raise ValueError("unexpected DSSE payload type")
    signatures = outer.get("signatures")
    if (
        not isinstance(signatures, list)
        or len(signatures) != 1
        or not isinstance(signatures[0], dict)
    ):
        raise ValueError("expected one DSSE signature")
    public = load_pem_public_key(_read(key))
    if not isinstance(public, Ed25519PublicKey):
        raise ValueError("expected an Ed25519 public key")
    body = _decode(outer.get("payload"))
    try:
        public.verify(_decode(signatures[0].get("sig")), pae(body))
    except InvalidSignature:
        raise ValueError("invalid DSSE signature") from None
    return _json(body)


def verify_summary(
    artifact: Path,
    envelope: Path,
    public_key: Path,
    policy: Path,
    verifier_id: str,
    resource_uri: str,
    minimum_build_level: int,
) -> dict[str, Any]:
    """Require a single subject, a pinned verifier and policy, and an explicit build floor."""
    if not verifier_id.strip() or not resource_uri.strip() or minimum_build_level not in (1, 2, 3):
        raise ValueError("specify verifier, resource and a build level from 1 to 3")
    statement = _signed(envelope, public_key)
    if statement.get("_type") != STATEMENT or statement.get("predicateType") != PREDICATE:
        raise ValueError("unexpected statement or predicate type")
    subjects = statement.get("subject")
    if not isinstance(subjects, list) or len(subjects) != 1 or not isinstance(subjects[0], dict):
        raise ValueError("expected one subject")
    subject = subjects[0]
    if subject.get("name") != artifact.name:
        raise ValueError("subject name mismatch")
    pred = statement.get("predicate")
    if not isinstance(pred, dict) or pred.get("verificationResult") != "PASSED":
        raise ValueError("verification result is not PASSED")
    verifier = pred.get("verifier")
    if not isinstance(verifier, dict) or verifier.get("id") != verifier_id:
        raise ValueError("unexpected verifier")
    if pred.get("resourceUri") != resource_uri:
        raise ValueError("unexpected resource URI")
    policy_ref = pred.get("policy")
    if not isinstance(policy_ref, dict) or policy_ref.get("digest") != {"sha256": _digest(policy)}:
        raise ValueError("policy digest mismatch")
    levels = pred.get("verifiedLevels")
    if not isinstance(levels, list) or len(levels) != 1 or not isinstance(levels[0], str):
        raise ValueError("expected one verified build level")
    match = re.fullmatch(r"SLSA_BUILD_LEVEL_([123])", levels[0])
    if not match or int(match[1]) < minimum_build_level:
        raise ValueError("required build level not met")
    digest = _digest(artifact)
    if subject.get("digest") != {"sha256": digest}:
        raise ValueError("artifact digest mismatch")
    return {
        "artifact": artifact.name,
        "sha256": digest,
        "verifier": verifier_id,
        "resource": resource_uri,
        "level": levels[0],
        "verified": True,
    }
