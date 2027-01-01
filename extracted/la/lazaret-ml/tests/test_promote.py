"""Step 8: manifest, signing and promotion, with a file:// bucket and a fake S3 client."""

import base64
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import model_signing
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cyclonedx.schema import SchemaVersion
from cyclonedx.validation.json import JsonStrictValidator

from fakes import COMMIT, CONFIG, git_blob
from lazaret_ml.config import Config, ConfigError, Secrets, load_config
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import (
    Check,
    Mode,
    PinnedFile,
    RebuiltFile,
    RunState,
    Status,
    new_run,
)
from lazaret_ml.steps.promote import CHECKS, MARKER, SigningError, promoted_files, run_promote, sign
from lazaret_ml.trust import bucket as bucket_module
from lazaret_ml.trust import provenance
from lazaret_ml.trust.bucket import (
    WRITE_ONCE_POLICY,
    Bucket,
    BucketError,
    FileBucket,
    S3Bucket,
    write_once_problems,
)

WEIGHTS = b"rebuilt weights"
CONFIG_JSON = b'{"model_type": "llama"}'
ORIGINAL = b"original weights"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def key(tmp_path: Path) -> Path:
    private = ec.generate_private_key(ec.SECP256R1())
    path = tmp_path / "keys" / "signing.pem"
    path.parent.mkdir()
    path.write_bytes(
        private.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    (tmp_path / "keys" / "public.pem").write_bytes(
        private.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )
    return path


def config_for(tmp_path: Path, key: Path | None, approvers: list[str] | None = None) -> Config:
    data = CONFIG.model_dump(mode="json")
    data["approvals"]["approvers"] = approvers or []
    data["storage"]["trusted_bucket"] = (tmp_path / "bucket").as_uri()
    data["storage"]["require_object_lock"] = False
    data["signing"] = {"method": "key", "key_file": str(key) if key else None}
    return Config.model_validate(data)


def passed_run(tmp_path: Path, mode: Mode = Mode.NORMAL) -> RunState:
    run = new_run(parse_model_ref("org/model"), mode, skip=None)
    run.source.commit = COMMIT
    for step in run.steps:
        if step.id != "promote":
            step.status = Status.PASSED
            step.checks = [Check(name="ok", status=Status.PASSED, detail="fine")]
    quarantine = tmp_path / "quarantine"
    files = {
        "config.json": (CONFIG_JSON, "data", False, False),
        "README.md": (b"# model", "docs", False, False),
        "model.safetensors": (ORIGINAL, "safetensors", True, False),
        "onnx/model.onnx": (b"onnx", "onnx", True, True),
        "training_args.bin": (b"pickle", "pytorch-pickle", True, False),
    }
    for path, (data, kind, lfs, left_out) in files.items():
        (quarantine / "files" / path).parent.mkdir(parents=True, exist_ok=True)
        (quarantine / "files" / path).write_bytes(data)
        run.files.append(
            PinnedFile(
                path=path,
                size=len(data),
                blob_id=git_blob(b"pointer") if lfs else git_blob(data),
                sha256=sha(data) if lfs else None,
                kind=kind,
                left_out=left_out,
                downloaded=True,
                scanned_by=["modelaudit"] if left_out else [],
            )
        )
    run.excluded_files = ["onnx/model.onnx"]
    run.dropped = {"training_args.bin": "pickle file next to safetensors weights"}
    (quarantine / "rebuilt").mkdir(parents=True, exist_ok=True)
    (quarantine / "rebuilt" / "model.safetensors").write_bytes(WEIGHTS)
    run.rebuilt = [
        RebuiltFile(
            path="model.safetensors",
            source="model.safetensors",
            format="safetensors",
            size=len(WEIGHTS),
            sha256=sha(WEIGHTS),
            tensors=3,
            tensor_digest="d" * 64,
        )
    ]
    run.scanners = {"modelaudit": "0.3.0"}
    return run


def promote(
    tmp_path: Path,
    run: RunState,
    config: Config,
    secrets: Secrets | None = None,
    bucket_factory: Any = None,
    new_attempt: bool = False,
) -> RunState:
    extra = {"bucket_factory": bucket_factory} if bucket_factory else {}
    run_promote(
        run,
        config,
        secrets or Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        now=datetime(2026, 12, 13, tzinfo=UTC),
        new_attempt=new_attempt,
        **extra,
    )
    return run


def checks(run: RunState) -> dict[str, tuple[Status, str]]:
    return {c.name: (c.status, c.detail) for c in run.step("promote").checks}


def target(tmp_path: Path) -> Path:
    return tmp_path / "bucket" / "org" / "model" / COMMIT


def test_promotes_a_clean_run(tmp_path: Path, key: Path) -> None:
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    assert run.step("promote").status is Status.PASSED, checks(run)
    assert [c.name for c in run.step("promote").checks] == list(CHECKS)
    out = target(tmp_path)
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == [
        "model.sig",
        "model/README.md",
        "model/config.json",
        "model/lazaret.cdx.json",
        "model/lazaret.intoto.json",
        "model/model.safetensors",
        MARKER,
    ]
    marker = json.loads((out / MARKER).read_text())
    assert marker["run_id"] == run.run_id
    assert marker["objects"]["model/model.safetensors"] == sha(WEIGHTS)
    assert set(marker["objects"]) == {
        "model.sig",
        "model/README.md",
        "model/config.json",
        "model/lazaret.cdx.json",
        "model/lazaret.intoto.json",
        "model/model.safetensors",
    }
    assert (out / "model" / "model.safetensors").read_bytes() == WEIGHTS
    assert run.promoted is not None
    assert run.promoted.location == target(tmp_path).resolve().as_uri() + "/"


def test_provenance_is_slsa_v1_for_the_promoted_files(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    run.step("scan").checks.append(Check(name="author", status=Status.WARNING, detail="new org"))
    run.sign_off("ana@example.com", "known lab", datetime(2026, 12, 13, tzinfo=UTC))
    promote(tmp_path, run, config_for(tmp_path, key, approvers=["ana@example.com"]))
    model = target(tmp_path) / "model"
    statement = json.loads((model / "lazaret.intoto.json").read_text())
    assert statement["_type"] == "https://in-toto.io/Statement/v1"
    assert statement["predicateType"] == "https://slsa.dev/provenance/v1"
    subjects = {s["name"]: s["digest"]["sha256"] for s in statement["subject"]}
    assert subjects == {
        "README.md": sha((model / "README.md").read_bytes()),
        "config.json": sha((model / "config.json").read_bytes()),
        "model.safetensors": sha(WEIGHTS),
    }
    build = statement["predicate"]["buildDefinition"]
    assert build["externalParameters"]["repo"] == "org/model"
    assert build["externalParameters"]["mode"] == "normal"
    source = build["resolvedDependencies"][0]
    assert source == {
        "name": "source",
        "uri": f"git+https://huggingface.co/org/model@{COMMIT}",
        "digest": {"gitCommit": COMMIT},
    }
    names = [d["name"] for d in build["resolvedDependencies"]]
    assert "config.json" in names
    assert build["internalParameters"]["approvals"][0]["by"] == "ana@example.com"
    assert build["internalParameters"]["checks"]["scan/author"] == "warning: new org"
    details = statement["predicate"]["runDetails"]
    assert details["metadata"]["invocationId"] == run.run_id
    manifest_sha = sha((model / "lazaret.cdx.json").read_bytes())
    assert details["byproducts"] == [
        {"name": "lazaret.cdx.json", "digest": {"sha256": manifest_sha}}
    ]
    assert checks(run)["provenance"][0] is Status.PASSED


def test_provenance_passes_the_verify_check(tmp_path: Path, key: Path) -> None:
    promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    model = target(tmp_path) / "model"
    files = {p.name: sha(p.read_bytes()) for p in model.iterdir()}
    statement = json.loads((model / "lazaret.intoto.json").read_text())
    assert provenance.check(statement, "org/model", COMMIT, files) == []


def test_signature_verifies_against_the_bucket_copy(tmp_path: Path, key: Path) -> None:
    promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    out = target(tmp_path)
    (
        model_signing.verifying.Config()
        .use_elliptic_key_verifier(public_key=key.parent / "public.pem")
        .verify(out / "model", out / "model.sig")
    )


def test_signature_catches_a_changed_file(tmp_path: Path, key: Path) -> None:
    promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    out = target(tmp_path)
    changed = out / "model" / "config.json"
    changed.chmod(0o644)
    changed.write_bytes(b'{"model_type": "evil"}')
    verifier = model_signing.verifying.Config().use_elliptic_key_verifier(
        public_key=key.parent / "public.pem"
    )
    with pytest.raises(ValueError, match="Signature mismatch"):
        verifier.verify(out / "model", out / "model.sig")


def test_manifest_is_valid_cyclonedx_with_the_run_in_it(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    run.step("scan").checks.append(Check(name="author", status=Status.WARNING, detail="new org"))
    run.sign_off("ana@example.com", "known lab", datetime(2026, 12, 13, tzinfo=UTC))
    promote(tmp_path, run, config_for(tmp_path, key, approvers=["ana@example.com"]))
    text = (target(tmp_path) / "model" / "lazaret.cdx.json").read_text()
    assert JsonStrictValidator(SchemaVersion.V1_6).validate_str(text) is None
    bom = json.loads(text)
    assert bom["metadata"]["component"]["purl"] == f"pkg:huggingface/org/model@{COMMIT}"
    tools = {t["name"]: t["version"] for t in bom["metadata"]["tools"]["components"]}
    assert tools["modelaudit"] == "0.3.0"
    refs = [c["bom-ref"] for c in bom["components"]]
    assert len(refs) == len(set(refs))
    files = {c["bom-ref"]: c for c in bom["components"]}
    props = {p["name"]: p["value"] for p in files["file:model.safetensors"]["properties"]}
    assert files["file:model.safetensors"]["hashes"][0]["content"] == sha(WEIGHTS)
    assert props["lazaret:source_sha256"] == sha(ORIGINAL)
    assert props["lazaret:tensor_digest"] == "d" * 64
    # The original is listed once, as the input of the rebuilt file.
    original = files["source:model.safetensors"]
    assert original["hashes"][0]["content"] == sha(ORIGINAL)
    assert {"name": "lazaret:input_of", "value": "model.safetensors"} in original["properties"]
    assert bom["dependencies"] == [
        {"ref": "file:model.safetensors", "dependsOn": ["source:model.safetensors"]}
    ]
    left = {p["name"]: p["value"] for p in files["source:onnx/model.onnx"]["properties"]}
    assert left == {
        "lazaret:promoted": "false",
        "lazaret:reason": "left out",
        "lazaret:scanned_by": "modelaudit",
    }
    assert "source:training_args.bin" in files
    top = {p["name"]: p["value"] for p in bom["properties"]}
    assert top["lazaret:warning:scan/author"] == "finding: new org"
    assert top["lazaret:approval:1"].split(" for ")[1].startswith("scan/author: ")
    assert top["lazaret:approval:1"].startswith("ana@example.com at 2026-12-13")


def test_no_secret_reaches_the_manifest(tmp_path: Path, key: Path) -> None:
    secrets = Secrets({"AWS_SECRET_ACCESS_KEY": "s3cr3t-value", "HF_TOKEN": "hf_" + "x" * 30})
    promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key), secrets)
    for path in target(tmp_path).rglob("*"):
        if path.is_file():
            data = path.read_bytes()
            assert b"s3cr3t-value" not in data
            assert b"hf_xxxx" not in data


def test_promoted_set_skips_left_out_dropped_and_original_weights(tmp_path: Path) -> None:
    assert promoted_files(passed_run(tmp_path)) == [
        ("README.md", "files/README.md"),
        ("config.json", "files/config.json"),
        ("model.safetensors", "rebuilt/model.safetensors"),
    ]


def test_testing_mode_is_refused(tmp_path: Path, key: Path) -> None:
    run = promote(tmp_path, passed_run(tmp_path, Mode.TESTING), config_for(tmp_path, key))
    assert checks(run)["gate"][0] is Status.FAILED
    assert "run is in testing mode" in checks(run)["gate"][1]
    assert run.step("promote").status is Status.FAILED
    assert run.promoted is None
    assert not (tmp_path / "bucket").exists()


def test_skipped_check_is_refused(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    run.step("scan").checks.append(Check(name="gguf-radar", status=Status.SKIPPED))
    promote(tmp_path, run, config_for(tmp_path, key))
    assert checks(run)["gate"][0] is Status.FAILED
    assert "check scan/gguf-radar is skipped" in checks(run)["gate"][1]
    assert not (tmp_path / "bucket").exists()


def test_failed_check_is_refused(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    run.step("template").checks.append(Check(name="lint", status=Status.FAILED, detail="x"))
    run.step("template").status = Status.FAILED
    promote(tmp_path, run, config_for(tmp_path, key))
    assert run.step("promote").status is Status.FAILED
    assert not (tmp_path / "bucket").exists()


def test_review_setup_failure_is_refused(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    detail = "setup: the code review could not run: REVIEW_MODEL_API_KEY is not set"
    run.step("resolve").checks.append(
        Check(name="code-review", status=Status.FAILED, detail=detail)
    )
    run.step("resolve").status = Status.FAILED
    promote(tmp_path, run, config_for(tmp_path, key))
    assert run.step("promote").status is Status.FAILED
    assert run.promoted is None
    assert not (tmp_path / "bucket").exists()


def test_waiting_run_stays_pending(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    run.step("gpu-test").status = Status.PENDING
    run.step("gpu-test").checks = []
    run.step("scan").checks.append(Check(name="author", status=Status.WARNING, detail="new"))
    promote(tmp_path, run, config_for(tmp_path, key))
    assert run.step("promote").status is Status.PENDING
    assert checks(run)["gate"][0] is Status.PENDING
    assert "step gpu-test is pending" in checks(run)["gate"][1]
    assert "need sign-off" in checks(run)["gate"][1]
    assert not (tmp_path / "bucket").exists()


def test_a_stopped_run_whose_reason_reads_pending_fails(tmp_path: Path, key: Path) -> None:
    # The gate goes by statuses, not by matching the blocker text.
    run = passed_run(tmp_path)
    run.stopped = "step resolve is pending a fix; 2 warning(s) need sign-off"
    promote(tmp_path, run, config_for(tmp_path, key))
    assert run.step("promote").status is Status.FAILED
    assert checks(run)["gate"][0] is Status.FAILED


def test_a_pending_step_with_a_failed_check_fails(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    run.step("gpu-test").status = Status.PENDING
    run.step("gpu-test").checks = [Check(name="machine", status=Status.FAILED, detail="x")]
    promote(tmp_path, run, config_for(tmp_path, key))
    assert checks(run)["gate"][0] is Status.FAILED


def test_changed_quarantine_file_is_not_promoted(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    (tmp_path / "quarantine" / "rebuilt" / "model.safetensors").write_bytes(b"swapped weights")
    (tmp_path / "quarantine" / "files" / "config.json").write_bytes(b'{"x": 1}')
    promote(tmp_path, run, config_for(tmp_path, key))
    status, detail = checks(run)["files"]
    assert status is Status.FAILED
    assert "model.safetensors: differs from the rebuilt file" in detail
    assert "config.json: differs from the pinned commit" in detail
    assert not (tmp_path / "bucket").exists()


def test_missing_key_is_a_setup_failure(tmp_path: Path) -> None:
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, None))
    status, detail = checks(run)["signature"]
    assert status is Status.FAILED
    assert detail.startswith("setup: signing.key_file")
    assert not (tmp_path / "bucket").exists()


def test_promotion_is_write_once(tmp_path: Path, key: Path) -> None:
    promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    again = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    status, detail = checks(again)["upload"]
    assert status is Status.FAILED
    assert "is already promoted" in detail
    assert again.promoted is None


def test_already_promoted_run_is_not_uploaded_again(tmp_path: Path, key: Path) -> None:
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    assert run.promoted is not None
    before = run.step("promote").model_copy(deep=True)
    promote(tmp_path, run, config_for(tmp_path, key))
    # The original success stands as it was; nothing turns into "not run".
    assert run.step("promote") == before
    assert run.step("promote").status is Status.PASSED


def test_file_bucket_never_replaces(tmp_path: Path) -> None:
    source = tmp_path / "f"
    source.write_bytes(b"x")
    bucket = FileBucket(tmp_path / "bucket")
    bucket.put("a/f", source, sha(b"x"))
    with pytest.raises(BucketError, match="never replaced"):
        bucket.put("a/f", source, sha(b"x"))
    with pytest.raises(BucketError, match="leaves the bucket"):
        bucket.put("../outside", source, sha(b"x"))


def md5(data: bytes) -> str:
    return hashlib.md5(data, usedforsecurity=False).hexdigest()


def error(code: str) -> RuntimeError:
    exc = RuntimeError()
    exc.response = {"Error": {"Code": code, "Message": code}}  # type: ignore[attr-defined]
    return exc


def policy_for(bucket: str = "b", prefix: str = "models/") -> str:
    text = json.dumps(WRITE_ONCE_POLICY).replace("BUCKET", bucket).replace("PREFIX", prefix)
    return json.dumps({"Version": "2012-10-17", "Statement": json.loads(text)})


def b64sha(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode()


class FakeS3:
    def __init__(
        self,
        versioning: str = "Enabled",
        lock: dict[str, Any] | None = None,
        policy: str | None = None,
    ) -> None:
        self.versioning = versioning
        self.lock = lock
        self.policy = policy if policy is not None else policy_for()
        self.objects: dict[str, bytes] = {}
        self.checksums: dict[str, str] = {}
        self.etags: dict[str, str] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get_bucket_policy(self, **kw: Any) -> dict[str, Any]:
        if not self.policy:
            raise error("NoSuchBucketPolicy")
        return {"Policy": self.policy}

    def head_object(self, **kw: Any) -> dict[str, Any]:
        if kw["Key"] not in self.objects:
            raise error("404")
        return {
            "ContentLength": len(self.objects[kw["Key"]]),
            "ChecksumSHA256": self.checksums[kw["Key"]],
            "ETag": self.etags[kw["Key"]],
        }

    def get_bucket_versioning(self, **kw: Any) -> dict[str, Any]:
        return {"Status": self.versioning}

    def get_object_lock_configuration(self, **kw: Any) -> dict[str, Any]:
        if self.lock is None:
            raise RuntimeError("ObjectLockConfigurationNotFoundError")
        return {"ObjectLockConfiguration": self.lock}

    def list_objects_v2(self, **kw: Any) -> dict[str, Any]:
        return {"KeyCount": sum(1 for k in self.objects if k.startswith(kw["Prefix"]))}

    def _store(
        self, key: str, data: bytes, kw: dict[str, Any], checksum: str, etag: str
    ) -> dict[str, str]:
        if kw.get("IfNoneMatch") == "*" and key in self.objects:
            raise error("PreconditionFailed")
        self.objects[key] = data
        self.checksums[key] = checksum
        self.etags[key] = f'"{etag}"'
        return {"ETag": self.etags[key]}

    def put_object(self, **kw: Any) -> dict[str, str]:
        self.calls.append(("put_object", kw))
        data = kw["Body"].read()
        if kw["ChecksumSHA256"] != b64sha(data):  # S3 checks the bytes it received
            raise error("BadDigest")
        return self._store(kw["Key"], data, kw, kw["ChecksumSHA256"], md5(data))

    def create_multipart_upload(self, **kw: Any) -> dict[str, str]:
        self.calls.append(("create_multipart_upload", kw))
        self.parts: list[bytes] = []
        return {"UploadId": "u1"}

    def upload_part(self, **kw: Any) -> dict[str, str]:
        if kw["ChecksumSHA256"] != b64sha(kw["Body"]):
            raise error("BadDigest")
        self.parts.append(kw["Body"])
        return {"ETag": f"e{kw['PartNumber']}"}

    def complete_multipart_upload(self, **kw: Any) -> dict[str, str]:
        self.calls.append(("complete_multipart_upload", kw))
        digests = b"".join(hashlib.sha256(p).digest() for p in self.parts)
        composite = (
            f"{base64.b64encode(hashlib.sha256(digests).digest()).decode()}-{len(self.parts)}"
        )
        md5s = b"".join(hashlib.md5(p, usedforsecurity=False).digest() for p in self.parts)
        etag = f"{hashlib.md5(md5s, usedforsecurity=False).hexdigest()}-{len(self.parts)}"
        return self._store(kw["Key"], b"".join(self.parts), kw, composite, etag)

    def abort_multipart_upload(self, **kw: Any) -> None:
        self.calls.append(("abort_multipart_upload", kw))


LOCK = {
    "ObjectLockEnabled": "Enabled",
    "Rule": {"DefaultRetention": {"Mode": "COMPLIANCE", "Days": 3650}},
}


def test_s3_bucket_needs_versioning_and_object_lock() -> None:
    assert "COMPLIANCE 3650 days" in S3Bucket(FakeS3(lock=LOCK), "b", "models/", True).describe()
    with pytest.raises(BucketError, match="versioning"):
        S3Bucket(FakeS3(versioning="Suspended", lock=LOCK), "b", "", True).describe()
    with pytest.raises(BucketError, match="no object lock"):
        S3Bucket(FakeS3(), "b", "", True).describe()
    no_rule = {"ObjectLockEnabled": "Enabled"}
    with pytest.raises(BucketError, match="default retention"):
        S3Bucket(FakeS3(lock=no_rule), "b", "", True).describe()
    assert "not required" in S3Bucket(FakeS3(), "b", "models/", False).describe()


@pytest.mark.parametrize("require_lock", [True, False])
def test_s3_bucket_needs_a_write_once_policy(require_lock: bool) -> None:
    assert (
        "write-once policy" in S3Bucket(FakeS3(lock=LOCK), "b", "models/", require_lock).describe()
    )
    with pytest.raises(BucketError, match="no write-once bucket policy: NoSuchBucketPolicy"):
        S3Bucket(FakeS3(lock=LOCK, policy=""), "b", "models/", require_lock).describe()
    with pytest.raises(BucketError, match="does not make other/ write-once"):
        S3Bucket(FakeS3(lock=LOCK), "b", "other/", require_lock).describe()


def test_write_once_policy_rules() -> None:
    good = json.loads(policy_for("b", ""))
    assert write_once_problems(json.dumps(good), "b", "") == []
    assert write_once_problems(json.dumps(good), "b", "any/prefix/") == []
    assert write_once_problems(json.dumps(good), "other", "") != []
    assert write_once_problems("not json", "b", "") == ["the bucket policy is not valid JSON"]
    assert write_once_problems('{"Statement":null}', "b", "") == [
        "the bucket policy has invalid statements"
    ]
    scoped = json.loads(policy_for("b", "models/"))
    scoped["Statement"][0]["Resource"] = "arn:aws:s3:::b/models/"
    assert write_once_problems(json.dumps(scoped), "b", "models/") == [
        "no Deny on writes without If-None-Match for everyone"
    ]

    def without(sid: str) -> str:
        kept = [st for st in good["Statement"] if st["Sid"] != sid]
        return json.dumps({"Statement": kept})

    assert write_once_problems(without("LazaretNoDeletes"), "b", "") == [
        "no Deny on deletes for everyone"
    ]
    assert write_once_problems(without("LazaretWriteOnce"), "b", "") == [
        "no Deny on writes without If-None-Match for everyone"
    ]
    for change in (
        {"Effect": "Allow"},
        {"Principal": {"AWS": "arn:aws:iam::1:user/alice"}},
        {"Condition": {"Null": {"s3:if-none-match": "true"}}},
        {"Action": "s3:GetObject"},
    ):
        bad = json.loads(json.dumps(good))
        bad["Statement"][0].update(change)
        assert write_once_problems(json.dumps(bad), "b", "") != [], change
    extra = json.loads(json.dumps(good))
    extra["Statement"][1]["Condition"] = {"StringEquals": {"aws:username": "x"}}
    assert write_once_problems(json.dumps(extra), "b", "") == ["no Deny on deletes for everyone"]
    star = json.loads(json.dumps(good))
    star["Statement"][0]["Principal"] = {"AWS": ["*"]}
    star["Statement"][1]["Action"] = "s3:*"
    assert write_once_problems(json.dumps(star), "b", "") == []


def test_s3_put_is_write_once_with_a_checksum(tmp_path: Path) -> None:
    client = FakeS3(lock=LOCK)
    bucket = S3Bucket(client, "b", "models/", True)
    source = tmp_path / "f"
    source.write_bytes(b"data")
    bucket.put("org/m/c/model/f", source, sha(b"data"))
    _, kw = client.calls[0]
    assert kw["Key"] == "models/org/m/c/model/f"
    assert kw["IfNoneMatch"] == "*"
    assert kw["ChecksumSHA256"]
    assert bucket.matches("org/m/c/model/f", source, sha(b"data")) is True
    assert bucket.matches("org/m/c/model/g", source, sha(b"data")) is None
    with pytest.raises(BucketError, match="never replaced"):
        bucket.put("org/m/c/model/f", source, sha(b"data"))


def test_s3_large_files_go_up_in_parts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bucket_module, "SINGLE_PUT_MAX", 4)
    monkeypatch.setattr(bucket_module, "PART_SIZE", 3)
    client = FakeS3(lock=LOCK)
    source = tmp_path / "f"
    source.write_bytes(b"abcdefgh")
    S3Bucket(client, "b", "", True).put("k", source, sha(b"abcdefgh"))
    assert client.objects["k"] == b"abcdefgh"
    assert [name for name, _ in client.calls] == [
        "create_multipart_upload",
        "complete_multipart_upload",
    ]
    assert client.calls[1][1]["IfNoneMatch"] == "*"
    bucket = S3Bucket(client, "b", "", True)
    assert bucket.matches("k", source, sha(b"abcdefgh")) is True
    other = tmp_path / "g"
    other.write_bytes(b"abcdefgX")
    assert bucket.matches("k", other, sha(b"abcdefgX")) is False


def test_s3_refuses_bytes_that_differ_from_the_staged_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FakeS3(lock=LOCK)
    source = tmp_path / "f"
    source.write_bytes(b"swapped")
    with pytest.raises(BucketError, match="BadDigest"):
        S3Bucket(client, "b", "", True).put("k", source, sha(b"staged"))
    monkeypatch.setattr(bucket_module, "SINGLE_PUT_MAX", 4)
    monkeypatch.setattr(bucket_module, "PART_SIZE", 3)
    with pytest.raises(BucketError, match="changed after it was staged"):
        S3Bucket(client, "b", "", True).put("k", source, sha(b"staged"))
    assert client.objects == {}
    assert client.calls[-1][0] == "abort_multipart_upload"


class FailingAfter(FileBucket):
    """A file bucket that refuses writes after ``limit`` of them."""

    def __init__(self, root: Path, limit: int) -> None:
        super().__init__(root)
        self.limit = limit

    def put(self, key: str, path: Path, sha256: str) -> None:
        if self.limit == 0:
            raise BucketError("connection lost")
        self.limit -= 1
        super().put(key, path, sha256)


def test_an_unfinished_promotion_has_no_marker_and_can_be_finished(
    tmp_path: Path, key: Path
) -> None:
    config = config_for(tmp_path, key)
    root = tmp_path / "bucket"
    first = promote(tmp_path, passed_run(tmp_path), config, None, lambda *_: FailingAfter(root, 2))
    status, detail = checks(first)["upload"]
    assert status is Status.FAILED
    assert "2 object(s) were written and stay, without the promoted.json marker" in detail
    assert not (target(tmp_path) / MARKER).exists()
    assert first.promoted is None
    again = promote(tmp_path, passed_run(tmp_path), config)
    status, detail = checks(again)["upload"]
    assert status is Status.PASSED, detail
    assert "2 already there from an earlier attempt" in detail
    assert (target(tmp_path) / MARKER).is_file()


def test_an_unfinished_promotion_with_different_files_is_refused(tmp_path: Path, key: Path) -> None:
    folder = target(tmp_path) / "model"
    folder.mkdir(parents=True)
    (folder / "README.md").write_bytes(b"planted")
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    status, detail = checks(run)["upload"]
    assert status is Status.FAILED
    assert "model/README.md is already in the bucket from an earlier attempt and differs" in detail
    assert not (target(tmp_path) / MARKER).exists()


def test_sigstore_without_an_identity_is_a_setup_failure(tmp_path: Path) -> None:
    config = config_for(tmp_path, None)
    data = config.model_dump(mode="json")
    data["signing"] = {"method": "sigstore"}
    signing = Config.model_validate(data).signing
    folder = tmp_path / "m"
    folder.mkdir()
    with pytest.raises(SigningError, match=r"setup: signing\.identity and signing\.oidc_issuer"):
        sign(folder, tmp_path / "m.sig", signing, Secrets())


def test_file_bucket_requires_object_lock_off(tmp_path: Path) -> None:
    text = (Path(__file__).parents[1] / "lazaret.example.yaml").read_text()
    text = text.replace("s3://your-bucket/models/", (tmp_path / "trusted").as_uri() + "/")
    path = tmp_path / "lazaret.yaml"
    path.write_text(text)
    with pytest.raises(ConfigError, match="require_object_lock"):
        load_config(path)
    path.write_text(text.replace("require_object_lock: true", "require_object_lock: false"))
    assert load_config(path).storage.trusted_bucket.startswith("file:")


def test_the_manifest_pins_an_adapter_base(tmp_path: Path) -> None:
    from lazaret_ml.runs import AdapterBase
    from lazaret_ml.trust import manifest

    run = passed_run(tmp_path)
    run.source.adapter_bases = [
        AdapterBase(
            config="adapter_config.json", repo_id="org/base", revision="main", commit="b" * 40
        )
    ]
    bom = manifest.build(run, [])
    props = {(p["name"], p["value"]) for p in bom["metadata"]["component"]["properties"]}
    assert (
        "lazaret:adapter_base",
        f"org/base@{'b' * 40} (adapter_config.json; not trusted)",
    ) in props


def test_the_manifest_lists_pinned_bases_and_trust(tmp_path: Path) -> None:
    from lazaret_ml.runs import BaseRef
    from lazaret_ml.trust import manifest

    run = passed_run(tmp_path)
    run.source.base_models = ["org/base", "evil/base"]
    run.source.bases = [
        BaseRef(named="org/base", repo_id="org/base", commit="b" * 40, trusted=True, reason="ok"),
        BaseRef(named="evil/base", reason="not on the Hub"),
    ]
    bom = manifest.build(run, [])
    props = {(p["name"], p["value"]) for p in bom["metadata"]["component"]["properties"]}
    assert ("lazaret:base_model_pinned", f"org/base@{'b' * 40} (trusted: ok)") in props
    assert ("lazaret:base_model_pinned", "evil/base@- (not trusted: not on the Hub)") in props


def test_an_approval_from_before_identities_still_covers_its_warning(
    tmp_path: Path, key: Path
) -> None:
    # A run from before finding identities: its warning was signed off without any.
    # Promotion must not add identities to it, which would change what was approved.
    run = passed_run(tmp_path)
    run.step("resolve").checks.append(Check(name="author", status=Status.WARNING, detail="new"))
    run.step("resolve").finish()
    run.sign_off("reviewer", "looked")
    run = promote(tmp_path, run, config_for(tmp_path, key, ["reviewer"]))
    assert run.promoted is not None, run.step("promote").checks
    assert run.step("resolve").checks[-1].findings == []
    bom = json.loads((target(tmp_path) / "model" / "lazaret.cdx.json").read_text("utf-8"))
    props = {p["name"]: p["value"] for p in bom["properties"]}
    assert props["lazaret:approval:1"].startswith("reviewer")
    assert "lazaret:approval:1:findings" not in props


def test_each_step_gives_its_warnings_identities_before_sign_off(tmp_path: Path, key: Path) -> None:
    from lazaret_ml.findings import assign_all

    run = passed_run(tmp_path)
    run.step("resolve").checks.append(Check(name="author", status=Status.WARNING, detail="new"))
    assign_all(run, tmp_path / "quarantine", config_for(tmp_path, key, ["reviewer"]))
    check = run.step("resolve").checks[-1]
    assert len(check.findings) == 1
    run.sign_off("reviewer", "looked")
    assert run.approvals[0].findings == check.findings
    assert run.promotion_blockers(1, ["reviewer"]) == []


UPLOADS = 6  # model files (config.json, README.md, model.safetensors), manifest,
# provenance, signature; then the marker.


@pytest.mark.parametrize("limit", range(UPLOADS + 1))
def test_an_interrupted_promotion_finishes_with_the_same_signed_files(
    tmp_path: Path, key: Path, limit: int
) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", limit))
    assert run.promoted is None
    plan = run.publication
    if limit == 0:
        assert plan is None  # nothing landed, so a retry may sign again
    else:
        assert plan is not None
    done = promote(tmp_path, run, config)
    assert done.promoted is not None, checks(done)
    if plan is not None:
        assert done.publication == plan
        assert done.promoted.manifest_sha256 == plan.objects["model/lazaret.cdx.json"]
    marker = json.loads((target(tmp_path) / MARKER).read_text(encoding="utf-8"))
    for key_, sha256 in marker["objects"].items():
        assert sha((target(tmp_path) / key_).read_bytes()) == sha256


class LostAck(FileBucket):
    """Writes the object, then reports the write as failed, once at write ``at``."""

    def __init__(self, root: Path, at: int) -> None:
        super().__init__(root)
        self.at = at

    def put(self, key: str, path: Path, sha256: str) -> None:
        super().put(key, path, sha256)
        self.at -= 1
        if self.at == 0:
            raise BucketError("timed out")


@pytest.mark.parametrize("at", [1, UPLOADS + 1])
def test_a_lost_acknowledgement_is_reconciled(tmp_path: Path, key: Path, at: int) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: LostAck(tmp_path / "bucket", at))
    assert run.promoted is None and run.publication is not None
    assert "1 object(s) were written and stay" in checks(run)["upload"][1] or at > 1
    promote(tmp_path, run, config)
    assert run.promoted is not None, checks(run)


def test_a_missing_signed_file_is_never_signed_again(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", 4))
    (tmp_path / "stage" / "model.sig").unlink()
    promote(tmp_path, run, config)
    status, detail = checks(run)["files"]
    assert status is Status.FAILED
    assert detail.startswith("the files signed by the first attempt cannot be restored: model.sig.")
    assert detail.endswith("run promote with --new-attempt")
    assert run.promoted is None and not (target(tmp_path) / MARKER).exists()


def test_a_missing_model_file_is_staged_again(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", 4))
    (tmp_path / "stage" / "model" / "README.md").unlink()
    promote(tmp_path, run, config)
    assert run.promoted is not None, checks(run)


def test_a_conflicting_object_stops_the_retry(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", 3))
    planted = target(tmp_path) / "model" / "lazaret.cdx.json"
    planted.write_text("{}", encoding="utf-8")
    promote(tmp_path, run, config)
    status, detail = checks(run)["upload"]
    assert status is Status.FAILED and "differs" in detail
    assert run.promoted is None and not (target(tmp_path) / MARKER).exists()


def test_a_second_publisher_is_refused_before_writing(tmp_path: Path, key: Path) -> None:
    from lazaret_ml.runs import RunStore

    store_key = "s" * 40
    runs = tmp_path / "runs"
    run = passed_run(tmp_path)
    RunStore(runs, store_key).save(run)
    first = RunStore(runs, store_key).load(run.run_id, require_mac=True)
    second = RunStore(runs, store_key).load(run.run_id, require_mac=True)
    config = config_for(tmp_path, key)
    run_promote(
        first,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        bucket_factory=lambda *_: FailingAfter(tmp_path / "bucket", 2),
        store=RunStore(runs, store_key),
    )
    assert first.publication is not None
    run_promote(
        second,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "other",
        store=RunStore(runs, store_key),
    )
    # Its copy is older than the saved plan, so it cannot even take the reservation.
    status, detail = checks(second)["gate"]
    assert status is Status.FAILED and "saved by another process" in detail
    assert checks(second)["upload"] == (Status.FAILED, "not run: publication was not reserved")
    assert second.promoted is None and not (tmp_path / "other").exists()
    # The first publisher finishes with its own plan.
    run_promote(
        first,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        store=RunStore(runs, store_key),
    )
    assert first.promoted is not None, checks(first)


# Recovery when the staging folder is gone (a crash on a disk that was wiped, a restart on
# another machine): the authenticated plan in run state, the bucket and quarantine are
# what is left.

ORDER = [
    "model/README.md",
    "model/config.json",
    "model/model.safetensors",
    "model/lazaret.cdx.json",
    "model/lazaret.intoto.json",
    "model.sig",
    "promoted.json",
]
SIGNED = {"model/lazaret.cdx.json", "model/lazaret.intoto.json", "model.sig"}


def bucket_bytes(tmp_path: Path) -> dict[str, bytes]:
    root = target(tmp_path)
    return {
        str(p.relative_to(root)).replace("\\", "/"): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file()
    }


@pytest.mark.parametrize("limit", range(1, UPLOADS + 1))
def test_a_lost_staging_folder_is_recovered_or_needs_a_new_attempt(
    tmp_path: Path, key: Path, limit: int
) -> None:
    import shutil

    from lazaret_ml.trust.verify import FileReader, Signer, verify_promoted

    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", limit))
    plan = run.publication
    assert plan is not None and plan.order == ORDER
    uploaded = set(ORDER[:limit])
    before = bucket_bytes(tmp_path)
    assert set(before) == uploaded
    shutil.rmtree(tmp_path / "stage")
    lost = sorted(SIGNED - uploaded)
    promote(tmp_path, run, config)
    if not lost:
        # Everything signed is in the bucket; the marker is rebuilt from the plan.
        assert run.promoted is not None, checks(run)
        assert run.publication == plan and run.abandoned_publications == []
    else:
        assert run.promoted is None
        status, detail = checks(run)["files"]
        assert status is Status.FAILED and "--new-attempt" in detail
        for name in lost:
            assert name in detail
        assert bucket_bytes(tmp_path) == before  # nothing written or replaced
        again = promote(tmp_path, run, config, new_attempt=True)
        assert again.promoted is not None, checks(again)
        [abandoned] = again.abandoned_publications
        assert abandoned.plan == plan and sorted(abandoned.lost) == lost
        assert again.publication is not None and again.publication != plan
    after = bucket_bytes(tmp_path)
    for name, data in before.items():
        assert after[name] == data, name  # what the first attempt uploaded stays as it was
    result = verify_promoted(
        target(tmp_path).resolve().as_uri() + "/",
        FileReader(target(tmp_path)),
        Signer(public_key=key.parent / "public.pem"),
        tmp_path / "verified",
    )
    assert result.verified, [(c.name, c.detail) for c in result.checks]


def test_the_marker_is_rebuilt_from_the_plan_even_without_quarantine(
    tmp_path: Path, key: Path
) -> None:
    import shutil

    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", UPLOADS))
    assert run.promoted is None
    shutil.rmtree(tmp_path / "stage")
    shutil.rmtree(tmp_path / "quarantine")
    promote(tmp_path, run, config)
    assert run.promoted is not None, checks(run)


def test_a_new_attempt_is_refused_while_the_first_can_finish(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, new_attempt=True)
    assert checks(run)["files"][1] == "--new-attempt refused: there is no attempt"
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", 2))
    plan = run.publication
    promote(tmp_path, run, config, new_attempt=True)
    status, detail = checks(run)["files"]
    assert status is Status.FAILED and detail.startswith("--new-attempt refused: the first")
    assert run.publication == plan
    promote(tmp_path, run, config)
    assert run.promoted is not None


def test_a_bucket_object_that_differs_from_the_plan_stops_recovery(
    tmp_path: Path, key: Path
) -> None:
    import shutil

    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: FailingAfter(tmp_path / "bucket", 4))
    shutil.rmtree(tmp_path / "stage")
    planted = target(tmp_path) / "model" / "lazaret.cdx.json"
    planted.chmod(0o644)
    planted.write_text("{}", encoding="utf-8")
    for new_attempt in (False, True):
        promote(tmp_path, run, config, new_attempt=new_attempt)
        status, detail = checks(run)["files"]
        assert status is Status.FAILED and "differs from the planned file" in detail
        assert run.promoted is None and not (target(tmp_path) / MARKER).exists()


def test_a_crash_after_the_plan_was_saved_is_recovered(tmp_path: Path, key: Path) -> None:
    """The process died after saving the plan and before any upload: run state holds the
    plan, the stage is gone with the machine, nothing is in the bucket."""
    import shutil

    from lazaret_ml.runs import RunStore

    store = RunStore(tmp_path / "runs", "s" * 40)
    run = passed_run(tmp_path)
    store.save(run)
    config = config_for(tmp_path, key)

    class Dies(FileBucket):
        def put(self, key: str, path: Path, sha256: str) -> None:
            raise SystemExit("killed")

    with pytest.raises(SystemExit):
        run_promote(
            run,
            config,
            Secrets(),
            tmp_path / "quarantine",
            tmp_path / "stage",
            bucket_factory=lambda *_: Dies(tmp_path / "bucket"),
            store=store,
        )
    shutil.rmtree(tmp_path / "stage")
    restarted = store.load(run.run_id, require_mac=True)
    assert restarted.publication is not None and restarted.reservation is not None
    run_promote(
        restarted, config, Secrets(), tmp_path / "quarantine", tmp_path / "stage", store=store
    )
    assert "--new-attempt" in checks(restarted)["files"][1]
    run_promote(
        restarted,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        store=store,
        new_attempt=True,
    )
    assert restarted.promoted is not None, checks(restarted)


def unpublished(run: RunState) -> bool:
    return run.publication is None


def unpromoted(run: RunState) -> bool:
    """Not promoted (a function, so the type checker does not narrow the field)."""
    return run.promoted is None


class Outage(FileBucket):
    """A file bucket whose storage can be down: ``describe`` and ``put`` fail while
    ``down`` is set, and ``put`` fails after ``limit`` writes."""

    def __init__(self, root: Path, *, down: bool = False, limit: int = -1) -> None:
        super().__init__(root)
        self.down, self.limit = down, limit

    def describe(self) -> str:
        if self.down:
            raise BucketError("storage unavailable")
        return super().describe()

    def put(self, key: str, path: Path, sha256: str) -> None:
        if self.down or self.limit == 0:
            raise BucketError("connection lost")
        self.limit -= 1
        super().put(key, path, sha256)


def no_bucket(*_: Any) -> Bucket:
    raise BucketError("cannot reach the storage endpoint")


def outage(tmp_path: Path, **kwargs: Any) -> Any:
    return lambda *_: Outage(tmp_path / "bucket", **kwargs)


def finished_with(run: RunState, plan: Any, tmp_path: Path) -> None:
    assert run.promoted is not None, checks(run)
    assert run.publication == plan and run.abandoned_publications == []
    assert run.promoted.manifest_sha256 == plan.objects["model/lazaret.cdx.json"]
    marker = json.loads((target(tmp_path) / MARKER).read_text(encoding="utf-8"))
    for key_, sha256 in marker["objects"].items():
        assert sha((target(tmp_path) / key_).read_bytes()) == sha256


@pytest.mark.parametrize(
    "failures",
    [
        ["describe"],  # partial upload, then the bucket cannot be described
        ["factory"],  # partial upload, then the bucket client cannot be made
        ["describe", "factory", "put", "describe"],  # repeated outages
    ],
)
def test_a_partial_publication_survives_any_number_of_outages(
    tmp_path: Path, key: Path, failures: list[str]
) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, outage(tmp_path, limit=4))
    plan = run.publication
    assert plan is not None and run.promoted is None
    for failure in failures:
        factory = {
            "describe": outage(tmp_path, down=True),
            "factory": no_bucket,
            "put": outage(tmp_path, limit=0),
        }[failure]
        promote(tmp_path, run, config, None, factory)
        assert unpromoted(run)
        assert run.publication == plan, failure  # never dropped while objects may be there
    promote(tmp_path, run, config)
    finished_with(run, plan, tmp_path)


def test_a_restart_then_an_outage_keeps_the_publication(tmp_path: Path, key: Path) -> None:
    from lazaret_ml.runs import RunStore

    store = RunStore(tmp_path / "runs", "s" * 40)
    run = passed_run(tmp_path)
    store.save(run)
    config = config_for(tmp_path, key)
    stage = tmp_path / "stage"

    def attempt(state: RunState, factory: Any) -> None:
        run_promote(state, config, Secrets(), tmp_path / "quarantine", stage, factory, store=store)
        store.save(state)

    attempt(run, outage(tmp_path, limit=4))
    plan = run.publication
    restarted = store.load(run.run_id, require_mac=True)
    attempt(restarted, outage(tmp_path, down=True))
    again = store.load(run.run_id, require_mac=True)
    assert again.publication == plan and again.reservation is not None
    attempt(again, lambda *_: FileBucket(tmp_path / "bucket"))
    finished_with(again, plan, tmp_path)


def test_a_lost_acknowledgement_then_an_outage(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: LostAck(tmp_path / "bucket", 1))
    plan = run.publication
    assert plan is not None
    promote(tmp_path, run, config, None, outage(tmp_path, down=True))
    assert run.publication == plan
    promote(tmp_path, run, config)
    finished_with(run, plan, tmp_path)


def test_a_lost_staging_folder_and_an_outage(tmp_path: Path, key: Path) -> None:
    import shutil

    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, outage(tmp_path, limit=UPLOADS))
    plan = run.publication
    shutil.rmtree(tmp_path / "stage")
    promote(tmp_path, run, config, None, no_bucket)
    promote(tmp_path, run, config, None, outage(tmp_path, down=True))
    assert run.publication == plan
    promote(tmp_path, run, config)
    finished_with(run, plan, tmp_path)


def test_a_conflicting_object_is_left_alone_and_the_plan_kept(tmp_path: Path, key: Path) -> None:
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, outage(tmp_path, limit=2))
    plan = run.publication
    planted = target(tmp_path) / ORDER[0]
    planted.chmod(0o644)  # the file bucket keeps objects read-only
    planted.write_bytes(b"someone else's bytes")
    planted.chmod(0o444)
    before = bucket_bytes(tmp_path)
    promote(tmp_path, run, config)
    assert unpromoted(run) and run.publication == plan
    assert bucket_bytes(tmp_path) == before


def test_a_fresh_attempt_that_wrote_nothing(tmp_path: Path, key: Path) -> None:
    # A plan made by this attempt, none of whose writes landed: nothing of it can be in the
    # bucket, whether the write failed or the bucket could not even be reached. The plan
    # is dropped and the reservation given back, so the next attempt signs afresh.
    for factory in (outage(tmp_path, limit=0), outage(tmp_path, down=True), no_bucket):
        run = passed_run(tmp_path)
        promote(tmp_path, run, config_for(tmp_path, key), None, factory)
        assert unpublished(run) and bucket_bytes(tmp_path) == {}
    # Once an earlier attempt made the plan, the same failures keep it.
    run = passed_run(tmp_path)
    config = config_for(tmp_path, key)
    promote(tmp_path, run, config, None, lambda *_: LostAck(tmp_path / "bucket", 1))
    plan = run.publication
    assert plan is not None
    promote(tmp_path, run, config, None, no_bucket)
    assert run.publication == plan
    promote(tmp_path, run, config)
    finished_with(run, plan, tmp_path)


def stricter(config: Config) -> Config:
    return config.model_copy(
        update={"policy": config.policy.model_copy(update={"recent_days": 365})}
    )


def scanned_run(tmp_path: Path, config: Config) -> RunState:
    from lazaret_ml.findings import policy_digest
    from lazaret_ml.runs import Execution

    run = passed_run(tmp_path)
    run.executions["scan"] = Execution(
        step="scan", status="executed", at=run.created_at, policy=policy_digest(config)
    )
    return run


def test_finishing_the_signed_plan_is_allowed_after_a_policy_change(
    tmp_path: Path, key: Path
) -> None:
    config = config_for(tmp_path, key)
    run = scanned_run(tmp_path, config)
    promote(tmp_path, run, config, None, outage(tmp_path, limit=2))
    plan = run.publication
    promote(tmp_path, run, stricter(config))
    finished_with(run, plan, tmp_path)


@pytest.mark.parametrize("limit", [2, 4, 5])  # model files only; with manifest; and provenance
def test_a_new_attempt_needs_current_evidence(tmp_path: Path, key: Path, limit: int) -> None:
    import shutil

    config = config_for(tmp_path, key)
    run = scanned_run(tmp_path, config)
    promote(tmp_path, run, config, None, outage(tmp_path, limit=limit))
    plan = run.publication
    shutil.rmtree(tmp_path / "stage")
    before = bucket_bytes(tmp_path)
    promote(tmp_path, run, stricter(config), new_attempt=True)
    assert unpromoted(run)
    status, detail = checks(run)["files"]
    assert status is Status.FAILED and "evidence out of date" in detail, detail
    # Nothing changed: the first attempt is still the one on record, the bucket as it was.
    assert run.publication == plan and run.abandoned_publications == []
    assert bucket_bytes(tmp_path) == before
    # Under the policy it was checked with, the new attempt goes ahead.
    promote(tmp_path, run, config, new_attempt=True)
    assert run.promoted is not None, checks(run)
    [abandoned] = run.abandoned_publications
    assert abandoned.plan == plan


def test_a_new_attempt_needs_current_approvals(tmp_path: Path, key: Path) -> None:
    import shutil

    config = config_for(tmp_path, key, ["reviewer", "second"])
    run = scanned_run(tmp_path, config)
    run.step("resolve").checks.append(Check(name="author", status=Status.WARNING, detail="new"))
    run.step("resolve").finish()
    run.sign_off("reviewer", "looked")
    promote(tmp_path, run, config, None, outage(tmp_path, limit=2))
    plan = run.publication
    assert plan is not None
    shutil.rmtree(tmp_path / "stage")
    two = config.model_copy(
        update={"approvals": config.approvals.model_copy(update={"required": 2})}
    )
    promote(tmp_path, run, two, new_attempt=True)
    assert unpromoted(run)
    assert checks(run)["gate"][0] in (Status.PENDING, Status.FAILED)  # waiting or blocked
    assert "(1/2)" in checks(run)["gate"][1]
    assert run.publication == plan and run.abandoned_publications == []


def test_a_failed_new_attempt_keeps_the_first_on_record(tmp_path: Path, key: Path) -> None:
    import shutil

    from lazaret_ml.runs import RunStore

    store = RunStore(tmp_path / "runs", "s" * 40)
    config = config_for(tmp_path, key)
    run = scanned_run(tmp_path, config)
    store.save(run)

    def attempt(state: RunState, cfg: Config, **kwargs: Any) -> None:
        run_promote(
            state,
            cfg,
            Secrets(),
            tmp_path / "quarantine",
            tmp_path / "stage",
            store=store,
            now=datetime(2026, 12, 13, tzinfo=UTC),
            **kwargs,
        )
        store.save(state)

    attempt(run, config, bucket_factory=outage(tmp_path, limit=2))
    plan = run.publication
    shutil.rmtree(tmp_path / "stage")
    # Rejected for stale evidence, then reloaded after a restart.
    attempt(run, stricter(config), new_attempt=True)
    restarted = store.load(run.run_id, require_mac=True)
    assert restarted.publication == plan and restarted.reservation is not None
    # A new attempt whose signing fails (the quarantine is gone) leaves the first on record.
    moved = tmp_path / "quarantine-away"
    (tmp_path / "quarantine").rename(moved)
    attempt(restarted, config, new_attempt=True)
    restarted = store.load(run.run_id, require_mac=True)
    assert unpromoted(restarted)
    assert restarted.publication == plan and restarted.abandoned_publications == []
    assert restarted.reservation is not None
    moved.rename(tmp_path / "quarantine")
    attempt(restarted, config, new_attempt=True)
    assert restarted.promoted is not None, checks(restarted)
    assert [a.plan for a in restarted.abandoned_publications] == [plan]


def test_the_manifest_lists_inherited_findings(tmp_path: Path) -> None:
    from lazaret_ml.trust import manifest

    run = passed_run(tmp_path)
    run.step("scan").checks.append(
        Check(name="tensor-anomalies", status=Status.PASSED, detail="ok", inherited=["b", "a"])
    )
    bom = manifest.build(run, [])
    props = {p["name"]: p["value"] for p in bom["properties"]}
    assert props["lazaret:inherited:findings"] == "a b"
    assert "lazaret:inherited:findings" not in {
        p["name"] for p in manifest.build(passed_run(tmp_path / "other"), [])["properties"]
    }
