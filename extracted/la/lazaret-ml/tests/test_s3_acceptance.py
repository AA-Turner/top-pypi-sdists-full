"""Exercise the S3 promotion path with synthetic data and an ephemeral signing key."""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
import shutil
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from lazaret_ml.config import Secrets, StorageConfig
from lazaret_ml.runs import PublicationPlan, RunState, RunStore
from lazaret_ml.steps.promote import MARKER, run_promote
from lazaret_ml.trust import bucket
from lazaret_ml.trust.bucket import BucketError, PendingUpload, S3Bucket
from lazaret_ml.trust.multipart import Uploads, remote_parts
from lazaret_ml.trust.upload_cleanup import cleanup_uploads
from lazaret_ml.trust.verify import S3Reader, Signer, verify_promoted
from test_promote import config_for, key, passed_run, policy_for, sha
from test_s3_recovery import Remote

__all__ = ["key"]

MIB = 1024**2
WEIGHTS = "model/model.safetensors"


class Transfer:
    """Interrupt only at known request boundaries. All other calls go to the client."""

    def __init__(self, client: Any, stop: str) -> None:
        self.client = client
        self.stop = stop
        self.parts: list[int] = []
        self.downloads: list[str] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self.client, name)

    def upload_part(self, **kwargs: Any) -> Any:
        number = kwargs["PartNumber"]
        if number == 2:
            if self.stop == "exit":
                os._exit(29)
            if self.stop == "timeout":
                raise TimeoutError
        done = self.client.upload_part(**kwargs)
        self.parts.append(number)
        return done

    def get_object(self, **kwargs: Any) -> Any:
        self.downloads.append(kwargs["Key"])
        return self.client.get_object(**kwargs)

    def put_object(self, **kwargs: Any) -> Any:
        if self.stop == "marker" and kwargs["Key"].endswith("/" + MARKER):
            raise TimeoutError
        return self.client.put_object(**kwargs)


def promote(
    root: Path,
    store: RunStore,
    run_id: str,
    client: Transfer,
    storage: StorageConfig,
    now: datetime | None = None,
) -> RunState:
    config = config_for(root, root / "keys/signing.pem").model_copy(update={"storage": storage})
    run = store.load(run_id, require_mac=True)
    name, prefix = bucket.bucket_and_prefix(storage.trusted_bucket)
    # Real AWS part sizes, with fewer parts to reach the adaptive threshold.
    with patch.multiple(bucket, SINGLE_PUT_MAX=5 * MIB, PART_SIZE=5 * MIB, MAX_PARTS=3):
        run_promote(
            run,
            config,
            Secrets(),
            root / "quarantine",
            root / "stage",
            bucket_factory=lambda *_: S3Bucket(client, name, prefix, False),
            store=store,
            now=now,
        )
    store.save(run)
    return run


def abandoned(
    root: Path, store: RunStore, target: S3Bucket, region: str, path: Path, digest: str
) -> tuple[str, str]:
    run = passed_run(root / "idle")
    run.source.commit = "f" * 40
    run.publication = PublicationPlan(
        objects={WEIGHTS: digest}, order=[WEIGHTS], files=1, created_at=datetime.now(UTC)
    )
    store.save(run)
    interrupted = S3Bucket(Transfer(target.client, "timeout"), target.bucket, target.prefix, False)
    interrupted.uploads = Uploads(store, run.run_id, region)
    relative = f"{run.source.repo_id}/{run.source.commit}/{WEIGHTS}"
    with (
        patch.multiple(bucket, SINGLE_PUT_MAX=5 * MIB, PART_SIZE=5 * MIB, MAX_PARTS=3),
        pytest.raises(PendingUpload),
    ):
        interrupted.put(relative, path, digest)
    remote_key = target.prefix + relative
    with interrupted.uploads.locked(target.bucket, remote_key, digest, None) as journal:
        journal.load(repair=False)
        upload_id = journal.upload_id
        assert upload_id and set(journal.parts) == {1}
    before = remote_parts(target.client, target.bucket, remote_key, upload_id)
    assert set(before) == {1}
    [fresh] = cleanup_uploads(target, store, region, 1, execute=True)
    assert fresh.outcome == "skipped"
    assert remote_parts(target.client, target.bucket, remote_key, upload_id) == before
    [preview] = cleanup_uploads(target, store, region, 1, now=datetime.now(UTC) + timedelta(days=2))
    assert preview.outcome == "would abort"
    assert remote_parts(target.client, target.bucket, remote_key, upload_id) == before
    return remote_key, upload_id


def exercise(
    root: Path,
    storage: StorageConfig,
    client: Any,
    crash: Callable[[str, str], None] | None = None,
) -> set[str]:
    store_key = secrets.token_hex(32)
    store = RunStore(root / "runs", store_key)
    run = passed_run(root)
    run.source.commit = "a" * 40
    path = root / "quarantine/rebuilt/model.safetensors"
    data = bytes(range(256)) * (16 * MIB // 256)
    path.write_bytes(data)
    digest = sha(data)
    run.rebuilt[0].size = len(data)
    run.rebuilt[0].sha256 = digest
    store.save(run)
    name, prefix = bucket.bucket_and_prefix(storage.trusted_bucket)
    target = S3Bucket(client, name, prefix, False)
    folder = f"{run.source.repo_id}/{run.source.commit}/"
    if crash:
        crash(store_key, run.run_id)
    else:
        first = promote(root, store, run.run_id, Transfer(client, "timeout"), storage)
        assert first.promoted is None
    original = store.load(run.run_id, require_mac=True).publication
    assert original
    uploads = Uploads(store, run.run_id, storage.region)
    with uploads.locked(name, prefix + folder + WEIGHTS, digest, None) as journal:
        journal.load(repair=False)
        assert journal.part_size == 10 * MIB and list(journal.parts) == [1]
        remote = remote_parts(client, name, prefix + folder + WEIGHTS, journal.upload_id)
        assert list(remote) == [1]
        assert remote[1]["Size"] == 10 * MIB
        assert remote[1]["ChecksumSHA256"] == journal.parts[1]["ChecksumSHA256"]
        assert remote[1]["ETag"] == journal.parts[1]["ETag"]
    retry = Transfer(client, "marker")
    second = promote(root, store, run.run_id, retry, storage)
    assert retry.parts == [2] and not second.promoted
    assert (
        target.matches(folder + MARKER, root / "stage" / MARKER, original.objects[MARKER]) is None
    )
    part_hashes = [hashlib.sha256(part).digest() for part in (data[: 10 * MIB], data[10 * MIB :])]
    checksum = base64.b64encode(hashlib.sha256(b"".join(part_hashes)).digest()).decode() + "-2"
    head = client.head_object(Bucket=name, Key=prefix + folder + WEIGHTS, ChecksumMode="ENABLED")
    assert head["ContentLength"] == len(data)
    assert head["ChecksumSHA256"] == checksum
    assert journal.confirms(len(data), checksum)
    assert journal.path.with_suffix(".proof").is_file()
    assert not journal.path.exists()
    # Even a different object with its own valid checksum cannot replace the published one.
    replacement = root / "replacement.json"
    replacement.write_bytes(b'{"changed": true}\n')
    with pytest.raises(BucketError, match="never replaced"):
        target.put(folder + "model/config.json", replacement, sha(replacement.read_bytes()))
    assert (
        target.matches(
            folder + "model/config.json",
            root / "stage/model/config.json",
            original.objects["model/config.json"],
        )
        is True
    )
    old_upload = abandoned(root, store, target, storage.region, path, digest)
    for directory in ("stage", "quarantine"):
        shutil.rmtree(root / directory)
    # Recovery uses the authenticated objects and plan, without another signing operation.
    (root / "keys/signing.pem").unlink()
    # Only the test clock advances. S3 timestamps and bucket policy are unchanged.
    finish = Transfer(client, "")
    final = promote(root, store, run.run_id, finish, storage, datetime.now(UTC) + timedelta(days=2))
    assert final.promoted and final.publication == original and not finish.parts
    assert not finish.downloads
    assert "aborted 1" in final.step("promote").checks[-1].detail
    assert not cleanup_uploads(target, store, storage.region, 1)
    try:
        remaining = remote_parts(client, name, *old_upload)
    except Exception as exc:
        assert bucket.reason(exc).split(":")[0] == "NoSuchUpload"
    else:
        assert not remaining
    result = verify_promoted(
        final.promoted.location,
        S3Reader(client, name, prefix + folder),
        Signer(public_key=root / "keys/public.pem"),
        root / "verified",
    )
    assert result.verified and result.run_id == run.run_id
    assert (root / "verified" / WEIGHTS).read_bytes() == data
    return {prefix + folder + relative for relative in original.order}


class LocalS3(Remote):
    def upload_part(self, **kw: Any) -> dict[str, str]:
        body = kw["Body"]
        if not isinstance(body, bytes):
            kw["Body"] = body.read()
        return super().upload_part(**kw)

    def list_parts(self, **kw: Any) -> dict[str, Any]:
        result = super().list_parts(**kw)
        for part in result.get("Parts", []):
            part["LastModified"] = self.modified
        return result

    def create_multipart_upload(self, **kw: Any) -> dict[str, str]:
        self.modified = datetime.now(UTC)
        return super().create_multipart_upload(**kw)

    def abort_multipart_upload(self, **kw: Any) -> None:
        super().abort_multipart_upload(**kw)
        self.remote.clear()

    def list_objects_v2(self, **kw: Any) -> dict[str, Any]:
        return {
            "Contents": [{"Key": name} for name in self.objects if name.startswith(kw["Prefix"])]
        }


def test_offline_s3_rehearsal(tmp_path: Path, key: Path) -> None:
    storage = StorageConfig(
        trusted_bucket="s3://test/rehearsal/",
        region="us-west-2",
        require_object_lock=False,
        multipart_cleanup_days=1,
    )
    s3 = LocalS3()
    s3.policy = policy_for("test", "rehearsal/")
    exercise(tmp_path, storage, s3)
