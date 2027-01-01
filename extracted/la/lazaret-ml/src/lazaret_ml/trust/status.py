"""Trust status: what became known about a promoted model after it was promoted.

A promoted commit folder is write-once, so it cannot say later that the model was
revoked, or that it was scanned again with newer scanners. A status record does. It is a
small JSON document about one promotion, signed with an Ed25519 status key, kept beside
the commit folder::

    <org>/<model>/<commit>/            the promoted model (write-once)
    <org>/<model>/<commit>.status/     its status records
        000001.json  000001.json.sig
        000002.json  000002.json.sig   ...

Each newer record takes the next sequence number and uses a new key. AWS S3 and
local storage enforce the write-once condition on each object. DigitalOcean Spaces
checks before and after the write, which cannot prevent concurrent publishers from
replacing an object. Use a single publisher for a Spaces status prefix.
Each record names the manifest digest of the promotion it is about, so it cannot
be moved to another model or another promotion of the same commit.

What a record proves, and what it does not:

- It was signed by a holder of a status key the consumer chose to trust (never a key read
  from the bucket). The consumer decides whose word counts.
- It is about exactly this promotion (repo, commit, manifest digest).
- Rescans in it were run on files with these hashes, by these scanner versions, at
  these times. That a scanner found nothing is not proof the files are safe.
- Freshness: a record older than the consumer's ``max_status_age_days`` is expired. Whoever
  controls the bucket can hide newer records, a revocation included, but only until the
  newest record they leave visible expires. Without a maximum age, a hidden revocation is
  undetectable; that is why strict mode needs one.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

from lazaret_ml import approver_keys
from lazaret_ml.trust.bucket import BucketError

if TYPE_CHECKING:
    from lazaret_ml.trust.bucket import Bucket
    from lazaret_ml.trust.verify import Reader

SCHEMA = 1
STATUS_SUFFIX = ".status"
KEY_ENV = "LAZARET_STATUS_KEY"
MAX_RECORDS = 10_000
# How far a record or a rescan may be dated ahead of the verifying clock, or a rescan
# ahead of its record, before it is treated as wrongly dated: clocks differ a little.
SKEW = timedelta(minutes=5)
_NUMBERED = re.compile(r"([0-9]{6})\.json(\.sig)?")


class StatusError(ValueError):
    pass


class Rescan(BaseModel):
    """One check of a rescan. Fields that are None were not recorded: entries signed
    before Lazaret recorded what each scanner read leave them out (see :meth:`evidence`).
    None fields are left out of the signed form, so those records still verify."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    scanner: str
    version: str = ""
    at: AwareDatetime
    result: Literal["clean", "finding", "error"]
    detail: str = ""
    run_id: str = ""  # the run that rescanned
    # "scanner": a scanner that ran. "check": one of Lazaret's own checks (file roles,
    # headers, coverage, ...), which is never evidence that a named scanner ran. A check
    # that had nothing to apply to is left out, as is a scanner with nothing to read.
    kind: Literal["scanner", "check"] | None = None
    # The verified files the scanner read, among the record's ``files``.
    scanned: list[str] | None = None
    # The scanner found something and also could not finish its scan.
    incomplete: bool | None = None

    def evidence(self) -> str | None:
        """Why this clean entry does not show, by itself, that it completed its work, or
        None when it does. A scanner's entry must also have read the right files: the
        consumer checks that against the files it verified (trust.verify)."""
        if self.result != "clean":
            return f"the rescan by {self.scanner} did not complete cleanly"
        if self.kind is None:
            return (
                f"the clean rescan by {self.scanner} predates records of what each scanner "
                "read, so it may have had nothing to scan: rescan again"
            )
        if self.incomplete:
            return f"the rescan by {self.scanner} did not finish"
        if self.kind == "check":
            return None
        if self.scanned is None:
            return f"the rescan by {self.scanner} does not say which files it read"
        if not self.scanned:
            return f"{self.scanner} had no files to scan here"
        return None


class StatusRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    schema_version: int = Field(default=SCHEMA, alias="schema")
    repo: str
    commit: str
    manifest_sha256: str
    sequence: int = Field(ge=1)
    issued_at: AwareDatetime
    revoked: bool = False
    reason: str = ""
    # The promoted files the rescans read, path -> sha256: the artifact they are bound to.
    files: dict[str, str] = Field(default_factory=dict)
    rescans: list[Rescan] = Field(default_factory=list)

    def canonical(self) -> bytes:
        # None marks a field that was not recorded; leaving it out keeps records written
        # before the field existed in the exact form they were signed in.
        body = self.model_dump(mode="json", by_alias=True, exclude_none=True)
        return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


def record_name(sequence: int) -> str:
    return f"{sequence:06d}.json"


def sign(record: StatusRecord, private: str) -> str:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    raw = approver_keys._raw(private.strip(), approver_keys.PRIVATE_PREFIX)
    return base64.b64encode(
        Ed25519PrivateKey.from_private_bytes(raw).sign(record.canonical())
    ).decode()


def signed_by(data: bytes, signature: bytes, keys: list[str]) -> str | None:
    """The trusted key that signed ``data``, or None."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    try:
        sig = base64.b64decode(signature.strip(), validate=True)
    except (binascii.Error, ValueError):
        return None
    for key in keys:
        try:
            public = Ed25519PublicKey.from_public_bytes(
                approver_keys._raw(key, approver_keys.PUBLIC_PREFIX)
            )
            public.verify(sig, data)
        except (approver_keys.ApproverKeyError, InvalidSignature, ValueError):
            continue
        return key
    return None


def parse(data: bytes) -> StatusRecord:
    try:
        record = StatusRecord.model_validate_json(data)
    except ValidationError as exc:
        raise StatusError(f"not a status record: {exc.error_count()} problem(s)") from None
    if record.canonical() != data.strip():
        raise StatusError("not in canonical form")
    return record


def age(record: StatusRecord, now: datetime) -> timedelta:
    return _utc(now) - record.issued_at.astimezone(UTC)


def _utc(now: datetime) -> datetime:
    if now.tzinfo is None or now.utcoffset() is None:
        raise StatusError("the verifying clock must carry a time zone")
    return now.astimezone(UTC)


def dating_problems(record: StatusRecord, now: datetime) -> list[str]:
    """Why ``record`` is wrongly dated against ``now``: the record, or any rescan in it,
    dated more than :data:`SKEW` ahead of ``now`` (exactly SKEW ahead is allowed), or a
    rescan dated more than SKEW after the record that holds it. Each time is compared
    with ``now`` itself, so the two allowances never add up. A wrongly dated record
    cannot show freshness or clear a finding; its revocation and findings still count."""
    clock = _utc(now)
    issued = record.issued_at.astimezone(UTC)
    problems = []
    if issued > clock + SKEW:
        problems.append(f"dated {record.issued_at.isoformat()}, ahead of the verifying clock")
    for rescan in record.rescans:
        at = rescan.at.astimezone(UTC)
        if at > clock + SKEW:
            problems.append(
                f"the rescan by {rescan.scanner} is dated {rescan.at.isoformat()}, ahead of "
                "the verifying clock"
            )
        elif at > issued + SKEW:
            problems.append(f"the rescan by {rescan.scanner} is dated after the record")
    return problems


def existing(reader: Reader) -> list[str]:
    """The names in a status folder. A folder that does not exist yet holds no records;
    a store that cannot be read is an error, as verify treats it, never an empty folder,
    since a record written then could not carry forward what came before it."""
    from lazaret_ml.trust.verify import FileReader

    try:
        return reader.keys()
    except (BucketError, OSError) as exc:
        if isinstance(reader, FileReader) and not reader.root.exists():
            return []
        raise StatusError(f"status records unavailable: {exc}") from None


def publish(
    bucket: Bucket,
    prefix: str,
    reader: Reader,
    private: str,
    work: Path,
    *,
    repo: str,
    commit: str,
    manifest_sha256: str,
    files: dict[str, str],
    now: datetime,
    revoke: str | None = None,
    rescans: list[Rescan] | None = None,
) -> StatusRecord:
    """Write the next status record under ``prefix`` (``<repo>/<commit>.status/``).

    It carries forward the newest record this key signed for the same promotion: a
    revocation stays (there is no un-revoke), and earlier rescans of the same files stay.
    The signature goes up first and the record last, each only where no object is, so a
    record is never visible without its signature and never replaces another. A number
    taken by anything, even a signature left by a crashed attempt, is skipped. Raises
    StatusError or BucketError; a clash with another publisher is an error to retry, not
    something to overwrite."""
    try:
        own = approver_keys.public_of(private)
    except approver_keys.ApproverKeyError as exc:
        raise StatusError(f"the status key: {exc}") from None
    clock = _utc(now)
    for rescan in rescans or []:
        if rescan.at.astimezone(UTC) > clock + SKEW:
            raise StatusError(f"the rescan by {rescan.scanner} is dated after this record")
    names = existing(reader)
    taken = sorted({int(m[1]) for n in names if (m := _NUMBERED.fullmatch(n))}, reverse=True)
    previous: StatusRecord | None = None
    for number in taken:
        name = record_name(number)
        if name not in names or f"{name}.sig" not in names:
            continue
        try:
            reader.fetch(name, work / name)
            reader.fetch(f"{name}.sig", work / f"{name}.sig")
        except (BucketError, OSError) as exc:
            # A record that is there but cannot be read may be the one to carry forward.
            raise StatusError(f"cannot read status record {name}: {exc}") from None
        data = (work / name).read_bytes()
        if signed_by(data, (work / f"{name}.sig").read_bytes(), [own]) is None:
            continue
        try:
            found = parse(data)
        except StatusError as exc:
            raise StatusError(f"cannot read own status record {name}: {exc}") from exc
        if (found.repo, found.commit, found.manifest_sha256) == (repo, commit, manifest_sha256):
            previous = found
            break
    kept = [r for r in previous.rescans] if previous and previous.files == files else []
    record = StatusRecord(
        repo=repo,
        commit=commit,
        manifest_sha256=manifest_sha256,
        sequence=(taken[0] + 1) if taken else 1,
        issued_at=now,
        revoked=bool(revoke) or bool(previous and previous.revoked),
        reason=revoke or (previous.reason if previous else ""),
        files=files,
        rescans=[*kept, *(rescans or [])],
    )
    name = record_name(record.sequence)
    body = record.canonical()
    signature = sign(record, private).encode()
    out = work / "publish"
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_bytes(body)
    (out / f"{name}.sig").write_bytes(signature)
    bucket.put(prefix + f"{name}.sig", out / f"{name}.sig", hashlib.sha256(signature).hexdigest())
    bucket.put(prefix + name, out / name, hashlib.sha256(body).hexdigest())
    return record
