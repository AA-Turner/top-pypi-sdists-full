"""Explicit live AWS test. Run by filename only against a private test bucket."""

from __future__ import annotations

import json
import multiprocessing
import os
import re
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import boto3
import pytest
from botocore.config import Config
from botocore.exceptions import ClientError

from lazaret_ml.config import StorageConfig
from lazaret_ml.runs import RunStore
from test_promote import key, policy_for
from test_s3_acceptance import Transfer, exercise, promote

__all__ = ["key"]


def client(region: str) -> Any:
    return boto3.client(
        "s3",
        region_name=region,
        config=Config(
            ignore_configured_endpoint_urls=True,
            connect_timeout=10,
            read_timeout=90,
            retries={"total_max_attempts": 3, "mode": "standard"},
        ),
    )


def crash(root: Path, state_key: str, run_id: str, storage: StorageConfig) -> None:
    # The parent process keeps the signing fixture and can clean up after a hard exit.
    promote(
        root,
        RunStore(root / "runs", state_key),
        run_id,
        Transfer(client(storage.region), "exit"),
        storage,
    )


def preflight(s3: Any, name: str) -> None:
    if s3.get_bucket_versioning(Bucket=name).get("Status") != "Enabled":
        raise RuntimeError("a versioned test bucket is required")
    block = s3.get_public_access_block(Bucket=name)["PublicAccessBlockConfiguration"]
    if not all(
        block.get(k) is True
        for k in (
            "BlockPublicAcls",
            "IgnorePublicAcls",
            "BlockPublicPolicy",
            "RestrictPublicBuckets",
        )
    ):
        raise RuntimeError("enable all four public access blocks on the test bucket")
    try:
        s3.get_object_lock_configuration(Bucket=name)
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ObjectLockConfigurationNotFoundError":
            raise
    else:
        raise RuntimeError("use a disposable test bucket without object lock")


def inventory(s3: Any, name: str, prefix: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Inspect a single small test prefix. Never clean a partial or unexpected listing."""
    if not re.fullmatch(r"lazaret-acceptance/[0-9a-f]{32}/", prefix):
        raise RuntimeError("invalid test prefix")
    versions = s3.list_object_versions(Bucket=name, Prefix=prefix)
    uploads = s3.list_multipart_uploads(Bucket=name, Prefix=prefix)
    if versions.get("IsTruncated") or uploads.get("IsTruncated") or versions.get("DeleteMarkers"):
        raise RuntimeError("unexpected test inventory")
    objects = versions.get("Versions", [])
    pending = uploads.get("Uploads", [])
    if any(not item["Key"].startswith(prefix) for item in [*objects, *pending]):
        raise RuntimeError("unexpected key outside test prefix")
    if any(item.get("VersionId") in (None, "", "null") for item in objects):
        raise RuntimeError("expected versioned test objects")
    return objects, pending


def teardown(s3: Any, name: str, prefix: str) -> None:
    versions, uploads = inventory(s3, name, prefix)
    for upload in uploads:
        s3.abort_multipart_upload(Bucket=name, Key=upload["Key"], UploadId=upload["UploadId"])
    for obj in versions:
        s3.delete_object(Bucket=name, Key=obj["Key"], VersionId=obj["VersionId"])
    if inventory(s3, name, prefix) != ([], []):
        raise RuntimeError("test resources remain in the test prefix")


def read_policy(s3: Any, name: str) -> dict[str, Any] | None:
    try:
        policy = json.loads(s3.get_bucket_policy(Bucket=name)["Policy"])
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "NoSuchBucketPolicy":
            raise
        return None
    if not isinstance(policy, dict):
        raise RuntimeError("unexpected bucket policy")
    return policy


@contextmanager
def temporary_policy(s3: Any, name: str, prefix: str) -> Iterator[None]:
    if not re.fullmatch(r"lazaret-acceptance/[0-9a-f]{32}/", prefix):
        raise RuntimeError("invalid test prefix")
    if read_policy(s3, name) is not None:
        raise RuntimeError("use a dedicated test bucket without a bucket policy")
    policy = policy_for(name, prefix)
    try:
        s3.put_bucket_policy(Bucket=name, Policy=policy)
        yield
    finally:
        current = read_policy(s3, name)
        if current == json.loads(policy):
            s3.delete_bucket_policy(Bucket=name)
        elif current is not None:
            raise RuntimeError("test bucket policy changed during the run")
        teardown(s3, name, prefix)


def test_live_s3(tmp_path: Path, key: Path) -> None:
    name = os.getenv("LAZARET_S3_TEST_BUCKET")
    region = os.getenv("AWS_DEFAULT_REGION")
    if os.getenv("LAZARET_S3_LIVE") != "1" or not name or not region:
        pytest.fail("set LAZARET_S3_LIVE=1, LAZARET_S3_TEST_BUCKET and AWS_DEFAULT_REGION")
    prefix = f"lazaret-acceptance/{uuid.uuid4().hex}/"
    storage = StorageConfig(
        trusted_bucket=f"s3://{name}/{prefix}",
        region=region,
        require_object_lock=False,
        multipart_cleanup_days=1,
    )
    s3 = client(region)
    preflight(s3, name)
    if inventory(s3, name, prefix) != ([], []):
        pytest.fail("test prefix already in use")
    print(f"Test prefix {prefix}", flush=True)

    def restart(state_key: str, run_id: str) -> None:
        child = multiprocessing.get_context("spawn").Process(
            target=crash, args=(tmp_path, state_key, run_id, storage)
        )
        child.start()
        try:
            child.join(timeout=300)
            assert child.exitcode == 29, "publisher did not stop just before part two"
        finally:
            if child.is_alive():
                child.kill()
                child.join()

    with temporary_policy(s3, name, prefix):
        expected = exercise(tmp_path, storage, s3, restart)
        versions, pending = inventory(s3, name, prefix)
        assert not pending
        assert versions and len({v["Key"] for v in versions}) == len(versions)
        assert {v["Key"] for v in versions} == expected
    print("Verified empty test prefix", flush=True)
