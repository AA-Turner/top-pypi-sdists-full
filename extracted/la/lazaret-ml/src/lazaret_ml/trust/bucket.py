"""The trusted bucket: where promoted models go. Only the promote step uses this module.

Two kinds:

- ``s3://bucket/prefix/`` on the provider in ``storage.provider`` (see
  :mod:`lazaret_ml.providers`). On AWS, every object is written once. Before uploading, the bucket
  must have versioning and a write-once bucket policy (see :data:`WRITE_ONCE_POLICY`).
  When ``storage.require_object_lock`` is set, object lock with a default retention
  rule is also required. Each object is written
  with ``If-None-Match: *``, so an existing object is never replaced, and with the
  SHA-256 taken when it was staged, which S3 checks against the bytes it receives.
  Other providers do what their store allows; see their modules.
- ``file:///path/``: a folder, for local use and tests. No object lock, so it needs
  ``require_object_lock: false``. Files are created exclusively and never replaced.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import tempfile
import uuid
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Any, BinaryIO, Protocol
from urllib.parse import quote, unquote, urlsplit

from lazaret_ml.config import Secrets, StorageConfig
from lazaret_ml.paths import linked_part
from lazaret_ml.runs import RunStateError
from lazaret_ml.trust.multipart import (
    DEFAULT_PART_SIZE,
    MAX_PART_SIZE,
    MAX_PARTS,
    Journal,
    Uploads,
    remote_parts,
)

# Larger files go up in parts; S3 takes at most 5 GiB in one request.
SINGLE_PUT_MAX = 256 * 1024 * 1024
PART_SIZE = DEFAULT_PART_SIZE


class BucketError(Exception):
    """The bucket is unusable, refused a write, or already holds the target."""


class PendingUpload(BucketError):
    """Keep the signed plan even if the first object is still in parts."""


class _ChangedFile(BucketError):
    """Abort this upload when its local input no longer matches the plan."""


# The bucket policy statements that make write-once hold for every principal. A Deny is
# needed: an Allow in a bucket policy does not limit what other principals' own IAM
# policies grant. Following AWS's "enforce conditional writes" guidance, the put rule
# applies only to object-creating requests (PutObject, CompleteMultipartUpload), so
# CreateMultipartUpload and UploadPart, which cannot carry the header, still work.
# Denying deletes stops a delete marker from making a key look free again.
WRITE_ONCE_POLICY = [
    {
        "Sid": "LazaretWriteOnce",
        "Effect": "Deny",
        "Principal": "*",
        "Action": "s3:PutObject",
        "Resource": "arn:aws:s3:::BUCKET/PREFIX*",
        "Condition": {
            "Null": {"s3:if-none-match": "true"},
            "Bool": {"s3:ObjectCreationOperation": "true"},
        },
    },
    {
        "Sid": "LazaretNoDeletes",
        "Effect": "Deny",
        "Principal": "*",
        "Action": ["s3:DeleteObject", "s3:DeleteObjectVersion"],
        "Resource": "arn:aws:s3:::BUCKET/PREFIX*",
    },
]


def _listed(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def _everyone(principal: object) -> bool:
    return principal == "*" or (
        isinstance(principal, dict) and "*" in _listed(principal.get("AWS"))
    )


def _covers(statement: dict[str, object], action: str, arn: str) -> bool:
    actions = [a.lower() for a in _listed(statement.get("Action"))]
    if not any(a in {action.lower(), "s3:*", "*"} for a in actions):
        return False
    resources = _listed(statement.get("Resource"))
    return any(r.endswith("*") and arn.startswith(r[:-1]) for r in resources)


def _condition(statement: dict[str, object], operator: str, key: str) -> str | None:
    condition = statement.get("Condition")
    if not isinstance(condition, dict):
        return None
    for op, values in condition.items():
        if op.lower() == operator.lower() and isinstance(values, dict) and len(values) == 1:
            for k, v in values.items():
                if k.lower() == key.lower():
                    if isinstance(v, list):
                        if len(v) != 1:
                            return None
                        v = v[0]
                    return str(v).lower()
    return None


def write_once_problems(policy_text: str, bucket: str, prefix: str) -> list[str]:
    """What the bucket policy lacks to make the prefix write-once for everyone."""
    try:
        policy = json.loads(policy_text)
    except ValueError:
        return ["the bucket policy is not valid JSON"]
    statements = policy.get("Statement", []) if isinstance(policy, dict) else []
    statements = [statements] if isinstance(statements, dict) else statements
    if not isinstance(statements, list):
        return ["the bucket policy has invalid statements"]
    denies = [
        st
        for st in statements
        if isinstance(st, dict) and st.get("Effect") == "Deny" and _everyone(st.get("Principal"))
    ]
    arn = f"arn:aws:s3:::{bucket}/{prefix}"
    problems = []
    if not any(
        _covers(st, "s3:PutObject", arn)
        and _condition(st, "Null", "s3:if-none-match") == "true"
        and _condition(st, "Bool", "s3:ObjectCreationOperation") == "true"
        and len(st.get("Condition", {})) == 2
        for st in denies
    ):
        problems.append("no Deny on writes without If-None-Match for everyone")
    if not any(
        _covers(st, "s3:DeleteObject", arn)
        and _covers(st, "s3:DeleteObjectVersion", arn)
        and not st.get("Condition")
        for st in denies
    ):
        problems.append("no Deny on deletes for everyone")
    return problems


class Bucket(Protocol):
    def describe(self) -> str:
        """Check the bucket is fit to hold promoted models; say what it is."""
        ...

    def put(self, key: str, path: Path, sha256: str) -> None: ...

    def matches(self, key: str, path: Path, sha256: str) -> bool | None:
        """Whether an object already at ``key`` holds the same bytes as ``path`` (whose
        SHA-256 is ``sha256``): None if there is no object. Raises BucketError if one is
        there but cannot be compared."""
        ...

    def has(self, key: str, sha256: str) -> bool | None:
        """Whether the object at ``key`` has the SHA-256 ``sha256``, with no local copy to
        compare: None if there is no object. Raises BucketError if it cannot tell."""
        ...

    def get(self, key: str, dest: Path, sha256: str) -> None:
        """Download ``key`` to ``dest``; BucketError unless it is there with ``sha256``."""
        ...

    def url(self, key: str) -> str: ...


def _sha256_b64(hex_digest: str) -> str:
    return base64.b64encode(bytes.fromhex(hex_digest)).decode()


class FileBucket:
    def __init__(self, root: Path) -> None:
        self.root = root

    def describe(self) -> str:
        self.root.mkdir(parents=True, exist_ok=True)
        return f"folder {self.root} (no object lock)"

    def put(self, key: str, path: Path, sha256: str) -> None:
        target = self.root / key
        if self.root.resolve() not in target.resolve().parents:
            raise BucketError(f"{key} leaves the bucket folder")
        # A crash must not leave a partial object at its write-once name.
        # Keep scratch files outside all commit folders: consumers reject extras.
        scratch = self.root / f".lazaret-{uuid.uuid4().hex}.part"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            out = scratch.open("xb")
            try:
                with out, path.open("rb") as src:
                    while chunk := src.read(1024 * 1024):
                        if out.write(chunk) != len(chunk):
                            raise BucketError(f"short write copying {key}")
                        digest.update(chunk)
                    out.flush()
                    os.fsync(out.fileno())
                if digest.hexdigest() != sha256:
                    raise BucketError(f"{key} changed while it was being copied")
                # Both operations fail if another writer got there first.
                try:
                    if os.name == "nt":
                        scratch.rename(target)
                        os.chmod(target, 0o444)
                    else:
                        os.chmod(scratch, 0o444)
                        os.link(scratch, target)
                except FileExistsError:
                    raise BucketError(
                        f"{key} already exists; promoted files are never replaced"
                    ) from None
            finally:
                scratch.unlink(missing_ok=True)
        except OSError as exc:
            raise BucketError(f"cannot copy {key}: {exc}") from exc

    def matches(self, key: str, path: Path, sha256: str) -> bool | None:
        target = self.root / key
        if not target.exists():
            return None
        if not target.is_file():
            raise BucketError(f"{key} is in the bucket and is not a file")
        digest = hashlib.sha256()
        with target.open("rb") as handle:
            while chunk := handle.read(1024 * 1024):
                digest.update(chunk)
        return digest.hexdigest() == sha256

    def has(self, key: str, sha256: str) -> bool | None:
        return self.matches(key, Path(), sha256)

    def get(self, key: str, dest: Path, sha256: str) -> None:
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
                tmp = Path(folder) / "object"
                if copy_file(self.root, key, tmp) != sha256:
                    raise BucketError(f"{key} is not in the bucket with the expected hash")
                tmp.replace(dest)
        except OSError as exc:
            raise BucketError(f"cannot restore {key}: {exc}") from exc

    def url(self, key: str) -> str:
        return self.root.resolve().as_uri().rstrip("/") + "/" + quote(key)


class S3Bucket:
    @staticmethod
    def _part_size(size: int) -> int:
        # Round up in 64 MiB steps. The same size must give the same boundaries
        # on retry and when verifying an object without the original local file.
        if size > MAX_PART_SIZE * MAX_PARTS:
            raise BucketError("file exceeds the S3 limit of 10,000 parts of 5 GiB each")
        step = PART_SIZE * MAX_PARTS
        return max(1, (size + step - 1) // step) * PART_SIZE

    def __init__(
        self,
        client: Any,  # noqa: ANN401 - a boto3 client, untyped
        bucket: str,
        prefix: str,
        require_object_lock: bool,
    ) -> None:
        self.client = client
        self.bucket = bucket
        self.prefix = prefix
        self.require_object_lock = require_object_lock
        self.uploads: Uploads | None = None

    def describe(self) -> str:
        try:
            versioning = self.client.get_bucket_versioning(Bucket=self.bucket)
        except Exception as exc:  # botocore raises many types; any of them means unusable
            raise BucketError(f"cannot read bucket {self.bucket}: {reason(exc)}") from None
        if versioning.get("Status") != "Enabled":
            raise BucketError(f"bucket {self.bucket} does not have versioning on")
        retention_detail = (
            self._object_lock_detail() if self.require_object_lock else "object lock not required"
        )
        self._check_write_once_policy()
        return f"s3://{self.bucket}, versioned, {retention_detail}, write-once policy"

    def _object_lock_detail(self) -> str:
        try:
            lock = self.client.get_object_lock_configuration(Bucket=self.bucket)
        except Exception as exc:  # no configuration is an error response too
            raise BucketError(f"bucket {self.bucket} has no object lock: {reason(exc)}") from None
        config = lock.get("ObjectLockConfiguration", {})
        retention = config.get("Rule", {}).get("DefaultRetention", {})
        if config.get("ObjectLockEnabled") != "Enabled" or not retention.get("Mode"):
            raise BucketError(
                f"bucket {self.bucket} needs object lock with a default retention rule"
            )
        period = retention.get("Days") or retention.get("Years")
        unit = "days" if retention.get("Days") else "years"
        return f"object lock {retention['Mode']} {period} {unit}"

    def _check_write_once_policy(self) -> None:
        try:
            policy = self.client.get_bucket_policy(Bucket=self.bucket)["Policy"]
        except Exception as exc:  # NoSuchBucketPolicy is an error response
            raise BucketError(
                f"bucket {self.bucket} has no write-once bucket policy: {reason(exc)}"
            ) from None
        problems = write_once_problems(policy, self.bucket, self.prefix)
        if problems:
            raise BucketError(
                f"bucket {self.bucket} policy does not make {self.prefix or '/'} write-once: "
                + "; ".join(problems)
            )

    def put(self, key: str, path: Path, sha256: str) -> None:
        try:
            self._upload(self.prefix + key, path, sha256)
        except BucketError:
            raise
        except Exception as exc:
            if "PreconditionFailed" in reason(exc):
                raise BucketError(
                    f"{key} already exists; promoted files are never replaced"
                ) from None
            raise BucketError(f"upload of {key} failed: {reason(exc)}") from None

    def matches(self, key: str, path: Path, sha256: str) -> bool | None:
        try:
            head = self.client.head_object(
                Bucket=self.bucket, Key=self.prefix + key, ChecksumMode="ENABLED"
            )
        except Exception as exc:
            if reason(exc).split(":")[0] in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise BucketError(f"cannot check {key}: {reason(exc)}") from None
        checksum = head.get("ChecksumSHA256")
        if not isinstance(checksum, str):
            raise BucketError(f"{key} is in the bucket without a SHA-256 checksum")
        size = path.stat().st_size
        if head.get("ContentLength") != size:
            return False
        if "-" in checksum:  # a multipart object: a checksum of its parts' checksums
            part_size = self._part_size(size)
            matches = checksum == _parts_checksum(path, size, part_size)
            if matches and self.uploads:
                # Completion may have succeeded before its reply was lost.
                try:
                    with self.uploads.locked(
                        self.bucket, self.prefix + key, sha256, part_size
                    ) as journal:
                        journal.load()
                        journal.clear()
                except (RunStateError, OSError) as exc:
                    raise PendingUpload(f"cannot reconcile S3 checkpoint: {exc}") from exc
            return matches
        return checksum == _sha256_b64(sha256)

    def has(self, key: str, sha256: str) -> bool | None:
        try:
            head = self.client.head_object(
                Bucket=self.bucket, Key=self.prefix + key, ChecksumMode="ENABLED"
            )
        except Exception as exc:
            if reason(exc).split(":")[0] in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise BucketError(f"cannot check {key}: {reason(exc)}") from None
        checksum = head.get("ChecksumSHA256")
        if not isinstance(checksum, str):
            raise BucketError(f"{key} is in the bucket without a SHA-256 checksum")
        if "-" not in checksum:
            return checksum == _sha256_b64(sha256)
        size = head.get("ContentLength")
        if type(size) is not int or size < 0:
            raise BucketError(f"missing or invalid size for {key}")
        if self.uploads:
            try:
                with self.uploads.locked(
                    self.bucket, self.prefix + key, sha256, self._part_size(size)
                ) as journal:
                    match = journal.confirms(size, checksum)
                    if match is not None:
                        if match:
                            journal.load()
                            journal.clear()
                        return match
            except (RunStateError, OSError) as exc:
                raise BucketError(f"cannot verify S3 object proof: {exc}") from exc
        # Older plans predate the proof. Bind the read to the object we inspected.
        etag = head.get("ETag")
        if not isinstance(etag, str) or not etag:
            raise BucketError(f"missing ETag for {key}")
        digest, length = self._stream(key, etag=etag)
        return length == size and digest == sha256

    def _stream(
        self, key: str, *, etag: str | None = None, dest: BinaryIO | None = None
    ) -> tuple[str, int]:
        digest = hashlib.sha256()
        length = 0
        extra = {"IfMatch": etag} if etag else {}
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=self.prefix + key, **extra)
            with closing(response["Body"]) as body:
                while chunk := body.read(1024 * 1024):
                    digest.update(chunk)
                    length += len(chunk)
                    if dest is not None:
                        dest.write(chunk)
        except Exception as exc:
            raise BucketError(f"cannot read {key}: {reason(exc)}") from None
        return digest.hexdigest(), length

    def get(self, key: str, dest: Path, sha256: str) -> None:
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
                tmp = Path(folder) / "object"
                with tmp.open("xb") as out:
                    digest, _ = self._stream(key, dest=out)
                    if digest != sha256:
                        raise BucketError(f"{key} in the bucket is not the planned file")
                tmp.replace(dest)
        except OSError as exc:
            raise BucketError(f"cannot restore {key}: {exc}") from exc

    def _if_absent(self) -> dict[str, str]:
        """Write only if no object has the key."""
        return {"IfNoneMatch": "*"}

    def _upload(self, key: str, path: Path, sha256: str) -> str:
        """Upload with SHA-256 checksums; return the ETag the store gave the object."""
        size = path.stat().st_size
        if size <= SINGLE_PUT_MAX:
            with path.open("rb") as body:
                done = self.client.put_object(
                    Bucket=self.bucket,
                    Key=key,
                    Body=body,
                    ChecksumSHA256=_sha256_b64(sha256),
                    **self._if_absent(),
                )
            return str(done.get("ETag", ""))
        return self._put_parts(key, path, sha256, size)

    def _put_parts(self, key: str, path: Path, sha256: str, size: int) -> str:
        part_size = self._part_size(size)
        if not self.uploads:
            return self._transfer(key, path, sha256, None, size, part_size)
        try:
            with self.uploads.locked(self.bucket, key, sha256, part_size) as journal:
                journal.load()
                return self._transfer(key, path, sha256, journal, size, part_size)
        except BucketError:
            raise
        except Exception as exc:
            problem = str(exc) if isinstance(exc, RunStateError) else reason(exc)
            raise PendingUpload(
                f"multipart upload of {key} interrupted: {problem}; retry promote with the same run"
            ) from exc

    def _transfer(
        self, key: str, path: Path, sha256: str, journal: Journal | None, size: int, part_size: int
    ) -> str:
        remote = {}
        upload_id = journal.upload_id if journal else ""
        if upload_id:
            try:
                remote = remote_parts(self.client, self.bucket, key, upload_id)
            except Exception as exc:
                if reason(exc).split(":")[0] != "NoSuchUpload":
                    raise
                # Promotion already checked the destination. A concurrent completion
                # still cannot be replaced thanks to IfNoneMatch on the final write.
                upload_id = ""
        if not upload_id:
            try:
                upload = self.client.create_multipart_upload(
                    Bucket=self.bucket, Key=key, ChecksumAlgorithm="SHA256"
                )
            except Exception as exc:
                # There are no parts yet. A failed first write can release its reservation.
                raise BucketError(
                    f"cannot start multipart upload of {key}: {reason(exc)}"
                ) from None
            upload_id = upload["UploadId"]
            if journal:
                try:
                    journal.start(upload_id)
                except Exception as exc:
                    self.client.abort_multipart_upload(
                        Bucket=self.bucket, Key=key, UploadId=upload_id
                    )
                    raise BucketError(f"cannot save S3 upload ID: {reason(exc)}") from None
        parts = []
        whole = hashlib.sha256()
        try:
            with path.open("rb") as handle:
                for number, offset in enumerate(range(0, size, part_size), 1):
                    length = min(part_size, size - offset)
                    part_hash, chunk = _hash_part(handle, length, whole.update)
                    digest = base64.b64encode(part_hash).decode()
                    receipt = journal.parts.get(number) if journal else None
                    listed = remote.get(number)
                    if (
                        receipt
                        and listed
                        and listed.get("Size") == length
                        and listed.get("ChecksumSHA256") == digest == receipt["ChecksumSHA256"]
                        and listed.get("ETag") == receipt["ETag"]
                    ):
                        parts.append(receipt)
                        continue
                    # Reuse the buffer for ordinary parts. Stream large ones through
                    # boto3's seekable file slice so SDK retries stay within this part.
                    if chunk is None:
                        from s3transfer.utils import ReadFileChunk  # type: ignore[import-untyped]

                        handle.seek(offset)
                        body = ReadFileChunk(handle, length, size)
                    else:
                        body = chunk
                    done = self.client.upload_part(
                        Bucket=self.bucket,
                        Key=key,
                        UploadId=upload_id,
                        PartNumber=number,
                        Body=body,
                        ChecksumSHA256=digest,
                    )
                    if chunk is None:
                        handle.seek(offset + length)
                    parts.append(
                        {"PartNumber": number, "ETag": done["ETag"], "ChecksumSHA256": digest}
                    )
                    if journal:
                        journal.save(parts[-1])
                grew = bool(handle.read(1))
            if grew or whole.hexdigest() != sha256:
                raise _ChangedFile(f"{key} changed after it was staged")
            if journal:
                # Persist before completion so a lost acknowledgement is recoverable.
                digests = b"".join(base64.b64decode(part["ChecksumSHA256"]) for part in parts)
                journal.remember(size, _composite(digests, len(parts)))
            done = self.client.complete_multipart_upload(
                Bucket=self.bucket,
                Key=key,
                UploadId=upload_id,
                MultipartUpload={"Parts": parts},
                **self._if_absent(),
            )
        except Exception as exc:
            if not journal or isinstance(exc, _ChangedFile):
                self.client.abort_multipart_upload(Bucket=self.bucket, Key=key, UploadId=upload_id)
                if journal:
                    journal.clear()
            raise
        if journal:
            journal.clear()
        return str(done.get("ETag", ""))

    def url(self, key: str) -> str:
        return f"s3://{self.bucket}/{self.prefix}{key}"


def _hash_part(
    handle: BinaryIO, length: int, update: Callable[[bytes], None] | None = None
) -> tuple[bytes, bytes | None]:
    """Hash one logical part, keeping its bytes only if it fits in one read."""
    digest = hashlib.sha256()
    remaining = length
    chunk = b""
    while remaining:
        chunk = handle.read(min(remaining, PART_SIZE))
        if not chunk:
            raise _ChangedFile("file was truncated after staging")
        if update:
            update(chunk)
        digest.update(chunk)
        remaining -= len(chunk)
    return digest.digest(), chunk if len(chunk) == length else None


def _parts_checksum(path: Path, size: int, part_size: int) -> str:
    """The checksum S3 reports for a multipart file with SHA-256."""
    digests = bytearray()
    offsets = range(0, size, part_size)
    with path.open("rb") as handle:
        for offset in offsets:
            digest, _ = _hash_part(handle, min(part_size, size - offset))
            digests.extend(digest)
        if handle.read(1):
            raise BucketError("file grew after staging")
    return _composite(bytes(digests), len(offsets))


def _composite(digests: bytes, count: int) -> str:
    return f"{base64.b64encode(hashlib.sha256(digests).digest()).decode()}-{count}"


def reason(exc: Exception) -> str:
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        error = response.get("Error", {})
        return f"{error.get('Code', type(exc).__name__)}: {error.get('Message', '')}".strip(": ")
    return type(exc).__name__


def file_path(url: str) -> Path:
    """The folder a ``file://`` URL names, percent-decoded, so it reads back what
    :meth:`FileBucket.url` (``Path.as_uri``) wrote: ``%20`` is a space, ``%23`` a ``#``.
    ``file:///C:/x`` and the shorter ``file://C:/x`` are Windows drives. A ``#`` or ``?``
    in the path must be written ``%23`` or ``%3F``; a URL with a fragment or query is
    refused rather than cut short."""
    parts = urlsplit(url)
    if parts.scheme != "file":
        raise ValueError(f"not a file:// URL: {url}")
    if parts.query or parts.fragment or url.endswith(("#", "?")):
        raise ValueError(f"{url}: write # as %23 and ? as %3F in a file:// URL")
    path = unquote(parts.path)
    host = parts.netloc
    if re.fullmatch(r"[A-Za-z]:", host):
        path = host + path
    elif host not in ("", "localhost"):
        path = f"//{host}{path}"  # a UNC share
    if re.match(r"/[A-Za-z]:", path):
        path = path[1:]
    return Path(path)


def bucket_and_prefix(url: str) -> tuple[str, str]:
    """``s3://bucket/a/b`` -> ``("bucket", "a/b/")``."""
    bucket, _, prefix = url[len("s3://") :].partition("/")
    return bucket, prefix if not prefix or prefix.endswith("/") else prefix + "/"


def make_bucket(storage: StorageConfig, secrets: Secrets) -> Bucket:
    """The trusted bucket, with credentials. Raises BucketError on setup problems."""
    url = storage.trusted_bucket
    if url.startswith("file://"):
        try:
            return FileBucket(file_path(url))
        except ValueError as exc:
            raise BucketError(f"setup: storage.trusted_bucket: {exc}") from None
    from lazaret_ml.providers import object_store

    return object_store(storage, secrets)


def copy_file(base: Path, relative: str, target: Path) -> str:
    """Copy ``base/relative``, returning its sha256. Refuses links anywhere below ``base``."""
    source = base / relative
    linked = linked_part(base, relative)
    if linked is not None:
        raise BucketError(f"{linked} is a link")
    if not source.is_file():
        raise BucketError(f"{source.name} is not a regular file")
    digest = hashlib.sha256()
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, target.open("xb") as out:
        while chunk := src.read(1024 * 1024):
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest()
