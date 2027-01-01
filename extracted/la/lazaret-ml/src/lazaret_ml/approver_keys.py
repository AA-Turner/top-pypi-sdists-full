"""Approver keys: each reviewer signs their decisions with their own Ed25519 key.

Without keys (single-operator mode) an approval's ``by`` is whatever the person running
the command typed: anyone who can run ``lazaret approve`` can approve as anyone listed.
That is fine for one operator, so it is the only mode where ``approvals.required`` is 1.

With ``approvals.keys`` (team mode), every listed approver has a public key in the
config, and an approval counts only if it carries a valid signature by that person's
key over what it approves (:func:`statement`). The private key stays with the reviewer:
it is read from ``LAZARET_APPROVER_KEY`` when they approve or reject, never from the config, never
written to run state. The gate holds public keys only, so holding the run state key is
not enough to forge another reviewer's approval.

Keys are written ``ed25519:<base64 of the 32 raw bytes>`` (public) and
``ed25519-private:<base64 of the 32 raw bytes>`` (private).
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from lazaret_ml.runs import Approval, Rejection, RunState

PUBLIC_PREFIX = "ed25519:"
PRIVATE_PREFIX = "ed25519-private:"
KEY_ENV = "LAZARET_APPROVER_KEY"
STATEMENT_SCHEMA = 1


class ApproverKeyError(ValueError):
    pass


def _raw(text: str, prefix: str) -> bytes:
    if not text.startswith(prefix):
        raise ApproverKeyError(f"an approver key must start with {prefix}")
    try:
        raw = base64.b64decode(text[len(prefix) :], validate=True)
    except (binascii.Error, ValueError):
        raise ApproverKeyError("an approver key is not valid base64") from None
    if len(raw) != 32:
        raise ApproverKeyError("an Ed25519 key is 32 bytes")
    return raw


def check_public(text: str) -> str:
    """The public key as written, once it parses."""
    _raw(text.strip(), PUBLIC_PREFIX)
    return text.strip()


def generate() -> tuple[str, str]:
    """A new key pair: (private, public)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )
    public = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return (
        PRIVATE_PREFIX + base64.b64encode(private).decode(),
        PUBLIC_PREFIX + base64.b64encode(public).decode(),
    )


def public_of(private: str) -> str:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.from_private_bytes(_raw(private.strip(), PRIVATE_PREFIX))
    public = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return PUBLIC_PREFIX + base64.b64encode(public).decode()


def findings_digest(run: RunState) -> str:
    """Cover every check, including failures, using the same identities as approvals."""
    keys = sorted(check.key(step.id) for step in run.steps for check in step.checks)
    return hashlib.sha256(json.dumps(keys, separators=(",", ":")).encode()).hexdigest()


def statement(run: RunState, approval: Approval | Rejection) -> bytes:
    """A rejection binds the saved revision and all checks. An approval covers
    the run, its pinned commit, who, when, why, and
    exactly which warnings (their keys, labels, finding identities and the digest of all
    warnings when it was given). Canonical JSON."""
    from lazaret_ml.runs import Rejection

    body: dict[str, Any] = {
        "schema": STATEMENT_SCHEMA,
        "run_id": run.run_id,
        "repo": run.source.repo_id,
        "commit": run.source.commit,
        "by": approval.by.strip().lower(),
        "at": approval.at.isoformat(),
        "reason": approval.reason,
    }
    if isinstance(approval, Rejection):
        body.update(
            decision="reject",
            requested_revision=run.source.requested_revision,
            revision=approval.revision,
            findings_digest=approval.findings_digest,
        )
    else:
        # Preserve the original approval statement byte for byte.
        body.update(
            covers=approval.covers,
            checks=approval.checks,
            warnings_digest=approval.warnings_digest,
            findings=approval.findings,
        )
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


def sign(run: RunState, approval: Approval | Rejection, private: str) -> str:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.from_private_bytes(_raw(private.strip(), PRIVATE_PREFIX))
    return base64.b64encode(key.sign(statement(run, approval))).decode()


def verify(run: RunState, approval: Approval | Rejection, public: str) -> bool:
    """Whether the decision carries a valid signature by ``public``. Never raises."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if not approval.signature:
        return False
    try:
        key = Ed25519PublicKey.from_public_bytes(_raw(public, PUBLIC_PREFIX))
        key.verify(base64.b64decode(approval.signature, validate=True), statement(run, approval))
    except (ApproverKeyError, InvalidSignature, binascii.Error, ValueError):
        return False
    return True
