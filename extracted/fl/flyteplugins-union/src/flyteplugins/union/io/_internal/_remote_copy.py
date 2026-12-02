"""Server-side copies of many objects, within one bucket or between two.

Used by :meth:`Volume.clone`. Every copy is remote -- the object store copies
the bytes itself (S3 ``CopyObject``, GCS ``rewrite``, Azure ``Copy Blob``) and
nothing streams through the pod.

* Source and destination in the **same bucket**: obstore's ``copy``, on a
  store rooted at the bucket. All three clouds.
* **Different S3 buckets**: obstore can only copy within one bucket, so this
  goes through boto3's ``copy_object`` (``CopySource`` names the other bucket),
  imported lazily -- install ``boto3`` to clone across buckets.
* Different GCS buckets or Azure containers: not supported.
"""

from __future__ import annotations

import asyncio
import os
import time
from typing import Awaitable, Callable, Iterable, Optional, Set, Tuple
from urllib.parse import urlsplit

from flyte import logger as _logger
from flyte._utils.asyncify import run_sync_in_thread


class RemoteCopyUnsupported(Exception):
    """The two locations can't be copied between server-side."""


def split_uri(uri: str) -> Tuple[str, str]:
    """``"s3://b/a/b/"`` -> ``("s3://b", "a/b")``: the bucket root and the key prefix."""
    parts = urlsplit(uri)
    if not parts.scheme or not parts.netloc:
        raise ValueError(f"not an object-store URI: {uri!r}")
    return f"{parts.scheme}://{parts.netloc}", parts.path.strip("/")


CopyOne = Callable[[str, str], Awaitable[None]]


def _obstore_copier(root: str, region: Optional[str], endpoint: Optional[str]) -> CopyOne:
    import obstore

    from flyteplugins.union.io._internal._domains import store_for_bucket

    store = store_for_bucket(root, region, endpoint)

    async def copy(src_key: str, dst_key: str) -> None:
        await obstore.copy_async(store, src_key, dst_key)

    return copy


def _boto3_copier(src_bucket: str, dst_bucket: str, region: Optional[str], endpoint: Optional[str]) -> CopyOne:
    try:
        import boto3  # ty: ignore[unresolved-import]
        from botocore.config import Config  # ty: ignore[unresolved-import]
    except ImportError:
        raise RemoteCopyUnsupported(
            f"copying between two S3 buckets ({src_bucket} -> {dst_bucket}) needs boto3; install it "
            "(`pip install boto3`), or clone to a prefix in the source bucket"
        ) from None
    endpoint = endpoint or os.environ.get("AWS_ENDPOINT_URL") or os.environ.get("FLYTE_AWS_ENDPOINT")
    kwargs: dict = {"config": Config(max_pool_connections=128, retries={"mode": "adaptive", "max_attempts": 10})}
    if region:
        kwargs["region_name"] = region
    if endpoint:
        kwargs["endpoint_url"] = endpoint.rstrip("/")
    # The keys propeller injects for access-key storage, when no AWS_* pair is
    # set (the same fallback as _domains.store_for_bucket).
    if not os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("FLYTE_AWS_ACCESS_KEY_ID"):
        kwargs["aws_access_key_id"] = os.environ["FLYTE_AWS_ACCESS_KEY_ID"]
        kwargs["aws_secret_access_key"] = os.environ.get("FLYTE_AWS_SECRET_ACCESS_KEY")
    client = boto3.client("s3", **kwargs)

    async def copy(src_key: str, dst_key: str) -> None:
        await run_sync_in_thread(
            client.copy_object, Bucket=dst_bucket, Key=dst_key, CopySource={"Bucket": src_bucket, "Key": src_key}
        )

    return copy


async def existing_keys(uri: str, prefix: str, *, region: Optional[str], endpoint: Optional[str]) -> Set[str]:
    """Every key under ``prefix`` (relative to the root of ``uri``'s bucket)."""
    import obstore

    from flyteplugins.union.io._internal._domains import store_for_bucket

    root, _ = split_uri(uri)
    store = store_for_bucket(root, region, endpoint)
    keys: Set[str] = set()
    async for batch in obstore.list(store, prefix=prefix):
        keys.update(meta["path"] for meta in batch)
    return keys


def copier_for(src: str, dst: str, *, region: Optional[str], endpoint: Optional[str]) -> CopyOne:
    """A server-side copy function from the bucket of ``src`` to the bucket of
    ``dst`` (keys relative to each bucket's root). Raises
    :class:`RemoteCopyUnsupported` when there is none."""
    src_root, _ = split_uri(src)
    dst_root, _ = split_uri(dst)
    if src_root == dst_root:
        return _obstore_copier(src_root, region, endpoint)
    if src_root.startswith("s3://") and dst_root.startswith("s3://"):
        return _boto3_copier(src_root[len("s3://") :], dst_root[len("s3://") :], region, endpoint)
    raise RemoteCopyUnsupported(
        f"no server-side copy from {src_root} to {dst_root}: only within one bucket, or between two S3 buckets"
    )


async def copy_keys(
    copy: CopyOne,
    pairs: Iterable[Tuple[str, str]],
    *,
    concurrency: int = 64,
    label: str = "copy",
) -> int:
    """Copy each ``(source_key, destination_key)`` with at most ``concurrency``
    requests in flight. Returns the number copied; the first failure cancels
    the rest and is raised."""
    it = iter(pairs)
    done = 0
    t0 = last_log = time.monotonic()

    async def worker() -> None:
        nonlocal done, last_log
        for src_key, dst_key in it:  # one shared iterator: each pair goes to exactly one worker
            await copy(src_key, dst_key)
            done += 1
            now = time.monotonic()
            if now - last_log >= 10:
                last_log = now
                _logger.info("[%s] %d objects copied (%.0f/s)", label, done, done / (now - t0))

    tasks = [asyncio.ensure_future(worker()) for _ in range(max(1, concurrency))]
    try:
        await asyncio.gather(*tasks)
    except BaseException:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    return done
