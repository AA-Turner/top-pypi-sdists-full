"""Offline verification of a local promotion with a disposable summary key."""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from lazaret_ml.runs import Status
from lazaret_ml.trust import provenance, status, vsa
from lazaret_ml.trust.consumer import ConsumerPolicy
from lazaret_ml.trust.verify import MODEL_DIR, FileReader, Signer, verify_promoted

VERIFIER = "https://example.invalid/lazaret/offline-test"
LEVEL = "SLSA_BUILD_LEVEL_1"


def rehearse(
    folder: Path, artifact: str, publisher_key: Path, policy: Path, output: Path
) -> dict[str, str]:
    """Issue one test summary for a provenance subject, never a caller-supplied verdict."""
    folder = folder.resolve(strict=True)
    output = output.resolve()
    policy = policy.resolve(strict=True)
    publisher_key = publisher_key.resolve(strict=True)
    if any(path.is_relative_to(folder) for path in (policy, publisher_key)):
        raise ValueError("supply trust inputs outside the promotion")
    if output.is_relative_to(folder):
        raise ValueError("keep the summary outside the promotion")
    if output.exists():
        raise ValueError("choose a new output directory")
    raw_policy = vsa._read(policy)
    rules = ConsumerPolicy.model_validate(vsa._json(raw_policy), strict=True)
    location = folder.as_uri() + "/"
    status_folder = folder.with_name(folder.name + status.STATUS_SUFFIX)
    with TemporaryDirectory(prefix="lazaret-verifier-") as scratch:
        copy = Path(scratch)
        result = verify_promoted(
            location,
            FileReader(folder),
            Signer(public_key=publisher_key),
            copy,
            policy=rules,
            status_reader=FileReader(status_folder) if rules.checks_status else None,
        )
        if not result.verified:
            failures = [c.name for c in result.checks if c.status is not Status.PASSED]
            raise ValueError("verification failed at " + ", ".join(failures))
        # Require an unambiguous provenance subject and the expected builder.
        # The manifest and the marker are not build outputs.
        model = copy / MODEL_DIR
        statement = vsa._json((model / provenance.FILE_NAME).read_bytes())
        builder = statement["predicate"]["runDetails"].get("builder")
        if not isinstance(builder, dict) or builder.get("id") != provenance.BUILDER_ID:
            raise ValueError("unexpected provenance builder")
        subjects = [s["name"] for s in statement["subject"]]
        if subjects.count(artifact) != 1 or len(set(subjects)) != len(subjects):
            raise ValueError("select one unique provenance subject relative to model/")
        digest = result.hashes[f"{MODEL_DIR}/{artifact}"]
        resource = (folder / MODEL_DIR / artifact).as_uri()

    payload = {
        "_type": vsa.STATEMENT,
        "predicateType": vsa.PREDICATE,
        "subject": [{"name": Path(artifact).name, "digest": {"sha256": digest}}],
        "predicate": {
            "verifier": {"id": VERIFIER},
            "timeVerified": datetime.now(UTC).isoformat(),
            "resourceUri": resource,
            "policy": {
                "uri": policy.as_uri(),
                "digest": {"sha256": hashlib.sha256(raw_policy).hexdigest()},
            },
            "verificationResult": "PASSED",
            "verifiedLevels": [LEVEL],
        },
    }
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    key = Ed25519PrivateKey.generate()
    envelope = {
        "payloadType": vsa.MEDIA,
        "payload": base64.b64encode(body).decode(),
        "signatures": [{"sig": base64.b64encode(key.sign(vsa.pae(body))).decode()}],
    }
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    output.mkdir(mode=0o700)
    with (output / "verifier.pub.pem").open("xb") as pub:
        pub.write(public)
    with (output / "summary.dsse.json").open("x", encoding="utf-8") as out:
        json.dump(envelope, out)
    return {"resource": resource, "verifier": VERIFIER, "level": LEVEL, "sha256": digest}
