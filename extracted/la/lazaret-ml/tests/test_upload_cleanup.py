"""Only idle AWS uploads backed by a verified local run can be aborted."""

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import boto3
import pytest
from botocore.stub import Stubber

from fakes import COMMIT
from lazaret_ml.config import Secrets, StorageConfig
from lazaret_ml.runs import PublicationPlan, RunStateError, RunStore
from lazaret_ml.steps.promote import run_promote
from lazaret_ml.trust import bucket
from lazaret_ml.trust.multipart import Uploads
from lazaret_ml.trust.upload_cleanup import cleanup_uploads
from test_cli import CONFIG, run
from test_multipart import KEY
from test_promote import FakeS3, config_for, error, key, passed_run, policy_for, sha

__all__ = ["key"]
OLD = datetime.now(UTC) - timedelta(days=10)
NAME = "model/weights"
OBJECT = f"models/org/model/{COMMIT}/{NAME}"
DIGEST = sha(b"model")
REGION = "us-west-2"
REQUEST = {"Bucket": "bucket", "Key": OBJECT, "UploadId": "original"}


class Storage(FakeS3):
    fault = ""
    aborted = False

    def list_parts(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("list_parts", kw))
        if self.aborted:
            if self.fault == "remain":
                return {"Parts": [{"PartNumber": 1, "LastModified": OLD}]}
            if self.fault == "uncertain":
                raise TimeoutError
            if self.fault == "empty":
                return {}
            raise error("NoSuchUpload")
        if self.fault in {"NoSuchUpload", "AccessDenied"}:
            raise error(self.fault)
        if not kw.get("PartNumberMarker"):
            assert kw == REQUEST
            return {
                "Parts": [{"PartNumber": 1, "LastModified": OLD}],
                "IsTruncated": True,
                "NextPartNumberMarker": 1,
            }
        assert kw == {**REQUEST, "PartNumberMarker": 1}
        return {
            "Parts": [
                {
                    "PartNumber": 2,
                    "LastModified": {"recent": datetime.now(UTC), "unknown": None}.get(
                        self.fault, OLD
                    ),
                }
            ]
        }

    def abort_multipart_upload(self, **kw: Any) -> None:
        assert kw == REQUEST
        super().abort_multipart_upload(**kw)
        if self.fault == "denied":
            raise error("AccessDenied")
        self.aborted = True


class Case:
    def __init__(self, tmp: Path) -> None:
        self.client = Storage(policy=policy_for("bucket"))
        self.target = bucket.S3Bucket(self.client, "bucket", "models/", False)
        self.store = RunStore(tmp / "runs", KEY)
        initial = passed_run(tmp / "old")
        initial.publication = PublicationPlan(
            objects={NAME: DIGEST}, order=[NAME], files=1, created_at=OLD
        )
        self.run_id = initial.run_id
        self.state = self.store.save(initial)
        self.uploads = Uploads(self.store, initial.run_id, REGION)
        with self.uploads.locked("bucket", OBJECT, DIGEST, bucket.PART_SIZE) as journal:
            journal.start("original")
            journal.save({"PartNumber": 1, "ETag": "e1"})
            journal.remember(5, "proof")
            self.path = journal.path
        self.age()

    def age(self) -> None:
        os.utime(self.path, (OLD.timestamp(), OLD.timestamp()))

    def clean(self, execute: bool = True, region: str = REGION) -> str:
        [result] = cleanup_uploads(self.target, self.store, region, 7, execute=execute)
        return result.outcome


@pytest.fixture
def case(tmp_path: Path) -> Case:
    return Case(tmp_path)


@pytest.mark.parametrize("tamper", [False, True])
def test_cleanup_reads_adaptive_size_without_local_file(case: Case, tamper: bool) -> None:
    size = 2 * bucket.PART_SIZE
    with case.uploads.locked("bucket", OBJECT, DIGEST, size) as journal:
        journal.start("original")
    if tamper:
        case.path.write_bytes(case.path.read_bytes().replace(str(size).encode(), b"67108864"))
    case.age()
    if tamper:
        assert case.clean() == "unverified"
        assert not case.client.calls and case.path.exists()
    else:
        assert case.clean(False) == "would abort"
        assert case.clean() == "aborted" and not case.path.exists()


@pytest.mark.parametrize("fault", ["", "empty"])
def test_preview_abort_verify_and_repeat(case: Case, fault: str) -> None:
    case.client.fault = fault
    case.client.objects[OBJECT] = b"published"
    proof = case.path.with_suffix(".proof")
    before = case.state.read_bytes(), proof.read_bytes()
    with case.path.open("ab") as f:
        f.write(b"torn")
    case.age()
    saved = case.path.read_bytes()
    assert case.clean(False) == "would abort"
    assert not case.client.aborted and case.path.read_bytes() == saved
    assert case.clean() == "aborted"
    assert case.client.calls[-2:] == [("abort_multipart_upload", REQUEST), ("list_parts", REQUEST)]
    assert not case.path.exists() and case.client.objects == {OBJECT: b"published"}
    assert before == (case.state.read_bytes(), proof.read_bytes())
    assert cleanup_uploads(case.target, case.store, REGION, 7, execute=True) == []


@pytest.mark.parametrize(
    "change", ["state", "receipt", "region", "key", "bucket", "prefix", "fresh", "busy"]
)
def test_unrelated_or_busy_uploads_never_contact_s3(case: Case, change: str) -> None:
    if change == "state":
        case.state.write_bytes(b"{}")
    elif change == "receipt":
        case.path.write_bytes(case.path.read_bytes().replace(b"e1", b"xx"))
        case.age()
    elif change == "key":
        case.store = RunStore(case.store.root, "z" * 40)
    elif change == "bucket":
        case.target.bucket = "other"
    elif change == "prefix":
        case.target.prefix = "elsewhere/"
    elif change == "fresh":
        case.path.touch()
    if change == "busy":
        with case.uploads.locked("bucket", OBJECT, DIGEST, bucket.PART_SIZE):
            assert case.clean() == "unverified"
    else:
        assert case.clean(region="other" if change == "region" else REGION) in {
            "unverified",
            "skipped",
        }
    assert not case.client.calls and case.path.exists()


@pytest.mark.parametrize(
    "fault", ["recent", "unknown", "AccessDenied", "denied", "remain", "uncertain"]
)
def test_keep_checkpoint_on_activity_or_failure(case: Case, fault: str) -> None:
    case.client.fault = fault
    before = case.path.read_bytes()
    assert case.clean() in {
        "skipped",
        "unverified",
        "error RuntimeError",
        "error TimeoutError",
        "parts remain",
    }
    assert case.path.read_bytes() == before
    if fault in {"recent", "unknown", "AccessDenied"}:
        assert not case.client.aborted
    else:
        case.client.fault = ""
        assert case.clean() in {"gone", "aborted"}


def test_already_expired(case: Case) -> None:
    case.client.fault = "NoSuchUpload"
    assert case.clean(False) == "would clear" and case.path.exists()
    assert case.clean() == "gone" and not case.path.exists()
    assert not case.client.aborted


@pytest.mark.parametrize("days,fault", [(None, ""), (7, ""), (7, "AccessDenied")])
def test_automatic_cleanup_after_promotion(
    case: Case, tmp_path: Path, key: Path, days: int | None, fault: str
) -> None:
    config = config_for(tmp_path, key)
    storage = StorageConfig(
        trusted_bucket="s3://bucket/models/",
        region=REGION,
        require_object_lock=False,
        multipart_cleanup_days=days,
    )
    config = config.model_copy(update={"storage": storage})
    current = passed_run(tmp_path)
    case.store.save(current)
    case.client.fault = fault
    run_promote(
        current,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        store=case.store,
        bucket_factory=lambda *_: case.target,
    )
    assert current.promoted
    assert case.client.aborted == (days is not None and not fault)
    assert case.path.exists() != case.client.aborted
    assert ("multipart cleanup" in current.step("promote").checks[-1].detail) == (days is not None)
    if not days:
        assert all(name != "list_parts" for name, _ in case.client.calls)


def test_cli_preview_and_execute(
    case: Case, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    monkeypatch.setattr(bucket, "make_bucket", lambda *_: case.target)
    args = ["cleanup-uploads", "--days", "7", "--json"]
    env = {"LAZARET_STATE_KEY": KEY}
    preview = run(path, *args, env=env)
    assert preview.exit_code == 0, preview.output
    assert json.loads(preview.output)["uploads"][0]["outcome"] == "would abort"
    assert "original" not in preview.output and case.path.exists()
    done = run(path, *args, "--execute", env=env)
    assert done.exit_code == 0 and case.client.aborted and not case.path.exists()


def test_explicit_retention(case: Case) -> None:
    assert not cleanup_uploads(
        case.target, case.store, REGION, 7, execute=True, exclude=case.run_id
    )
    with pytest.raises(RunStateError):
        cleanup_uploads(case.target, RunStore(case.store.root), REGION, 7, execute=True)
    for days in (0, -1, True, 1.25):
        with pytest.raises(ValueError):
            StorageConfig.model_validate(
                {"trusted_bucket": "s3://bucket", "region": REGION, "multipart_cleanup_days": days}
            )
    with pytest.raises(ValueError, match="AWS"):
        StorageConfig(
            provider="digitalocean",
            trusted_bucket="s3://bucket",
            region="nyc3",
            require_object_lock=False,
            multipart_cleanup_days=7,
        )
    assert not case.client.calls


def test_s3_request_sequence(case: Case) -> None:
    client = boto3.client(
        "s3", region_name=REGION, aws_access_key_id="testing", aws_secret_access_key="testing"
    )
    case.target.client = client
    with Stubber(client) as stub:
        stub.add_response(
            "list_parts", {"Parts": [{"PartNumber": 1, "LastModified": OLD}]}, REQUEST
        )
        stub.add_response("abort_multipart_upload", {}, REQUEST)
        stub.add_client_error(
            "list_parts",
            service_error_code="NoSuchUpload",
            http_status_code=404,
            expected_params=REQUEST,
        )
        assert case.clean() == "aborted"
        stub.assert_no_pending_responses()
