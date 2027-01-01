"""`lazaret verify`: check a promoted model before using it.

Reads a promoted commit folder (``<trusted_bucket>/<org>/<model>/<commit>/``) with
read-only access, downloads it, and checks:

- ``fetch``: every object could be read, under safe names, within the limits.
- ``marker``: ``promoted.json`` is there and names this commit. Without it the
  promotion never finished.
- ``objects``: the folder holds exactly the objects the marker lists, with those hashes.
- ``signature``: the model folder's signature verifies against the expected public key
  or Sigstore identity, covering every file in it.
- ``manifest``: the signed CycloneDX manifest names this model and commit, says the run
  was in normal mode with no failed, skipped or pending step, and lists exactly the files
  in the model folder with their hashes.
- ``provenance``: the signed SLSA v1 provenance names this repo and commit as its
  source, says the run was in normal mode, and lists exactly the promoted files with
  their hashes, and the manifest's hash.

A check that cannot run (no key configured, an unreadable bucket) is failed. Every check
that can run does, so all problems show at once.

With a consumer policy two more checks can run, both read only from a folder whose
signature verified:

- ``policy``: the signed manifest and any required serving evidence meet the consumer's rules.
- ``status``: with ``status_keys`` in the policy, the status records beside the folder
  (trust.status). A revocation, or a rescan that found something, signed by a trusted key
  always fails. Evidence that is missing, unreadable, unverifiable or too old fails in
  strict mode (the default) and is a warning in report-only mode.

What verify proves: these bytes are what the gate promoted for this repo and commit,
signed by the expected signer, and the signed records say how they were checked. It does
not prove the model is safe, that the gate's checks were enough, or that nothing newer was
published about it than the records it can see.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from lazaret_ml.config import Secrets
from lazaret_ml.providers import StoreProvider, read_client
from lazaret_ml.runs import STEP_IDS, Check, Status
from lazaret_ml.trust import consumer, provenance, status
from lazaret_ml.trust.bucket import BucketError, bucket_and_prefix, file_path
from lazaret_ml.trust.consumer import ConsumerPolicy

if TYPE_CHECKING:
    from model_signing.hashing import Config as HashingConfig

CHECKS = ("fetch", "marker", "objects", "signature", "manifest", "provenance")
MARKER = "promoted.json"
MODEL_DIR = "model"
SIGNATURE = "model.sig"
MANIFEST = "lazaret.cdx.json"
MAX_OBJECTS = 10_000
_COMMIT = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_LOCATION = re.compile(r"(?P<repo>[\w.-]+/[\w.-]+)/(?P<commit>[0-9a-f]{40})/?$")
_RECORD = re.compile(r"[0-9]{6}\.json")


class VerifyError(Exception):
    """The location or the verify setup is unusable."""


@dataclass(frozen=True)
class Signer:
    """Who the signature must come from: a public key, or a Sigstore identity."""

    public_key: Path | None = None
    identity: str | None = None
    oidc_issuer: str | None = None

    def describe(self) -> str:
        if self.public_key is not None:
            return f"the key {self.public_key.name}"
        return f"Sigstore identity {self.identity} ({self.oidc_issuer})"


@dataclass
class Verification:
    location: str
    repo_id: str
    commit: str
    checks: list[Check] = field(default_factory=list)
    run_id: str | None = None
    report_only: bool = False
    # SHA-256 of each object as it was downloaded and checked, by bucket key: what a
    # status record about this verification describes, without reading the bucket again.
    hashes: dict[str, str] = field(default_factory=dict)

    @property
    def verified(self) -> bool:
        """Every check ran and passed: :data:`CHECKS`, then ``policy`` and ``status`` when
        a policy asked for them. In report-only mode ``status`` may also warn."""
        names = [c.name for c in self.checks]
        expected = list(CHECKS) + [n for n in ("policy", "status") if n in names]

        def ok(check: Check) -> bool:
            if check.status is Status.PASSED:
                return True
            return self.report_only and check.name == "status" and check.status is Status.WARNING

        return names == expected and all(ok(c) for c in self.checks)


class Reader(Protocol):
    """Read-only access to one promoted commit folder."""

    def keys(self) -> list[str]:
        """Every object under the folder, relative to it."""
        ...

    def fetch(self, key: str, target: Path) -> str:
        """Copy an object to ``target``; returns its SHA-256."""
        ...


class FileReader:
    def __init__(self, root: Path) -> None:
        self.root = root

    def keys(self) -> list[str]:
        if not self.root.is_dir():
            raise BucketError(f"{self.root} is not a folder")
        found = []
        for path in self.root.rglob("*"):
            if path.is_symlink():
                raise BucketError(f"{path.relative_to(self.root).as_posix()} is a link")
            if path.is_file():
                found.append(path.relative_to(self.root).as_posix())
        return sorted(found)

    def fetch(self, key: str, target: Path) -> str:
        with (self.root / key).open("rb") as source:
            return _copy(source.read, target)


class S3Reader:
    def __init__(self, client: Any, bucket: str, prefix: str) -> None:  # noqa: ANN401
        self.client = client
        self.bucket = bucket
        self.prefix = prefix

    def keys(self) -> list[str]:
        found: list[str] = []
        token: str | None = None
        while True:
            extra = {"ContinuationToken": token} if token else {}
            try:
                page = self.client.list_objects_v2(Bucket=self.bucket, Prefix=self.prefix, **extra)
            except Exception as exc:
                raise BucketError(f"cannot list s3://{self.bucket}/{self.prefix}: {exc}") from None
            found += [o["Key"][len(self.prefix) :] for o in page.get("Contents", [])]
            if len(found) > MAX_OBJECTS or not page.get("IsTruncated"):
                return sorted(found)
            token = page.get("NextContinuationToken")
            if not token:  # a store without list pagination: never verify a partial list
                raise BucketError(f"the listing of s3://{self.bucket}/{self.prefix} was cut short")

    def fetch(self, key: str, target: Path) -> str:
        try:
            body = self.client.get_object(Bucket=self.bucket, Key=self.prefix + key)["Body"]
            return _copy(body.read, target)
        except BucketError:
            raise
        except Exception as exc:
            raise BucketError(f"cannot read {key}: {exc}") from None


def _copy(read: Callable[[int], bytes], target: Path) -> str:
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with target.open("xb") as out:
        while chunk := read(1024 * 1024):
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest()


def parse_location(location: str) -> tuple[str, str]:
    """(repo_id, commit) from a promoted folder's URL."""
    found = _LOCATION.search(location)
    if not found or not location.startswith(("s3://", "file://")):
        raise VerifyError(
            f"{location} is not a promoted folder: expected s3:// or file:// ending in "
            "<org>/<model>/<40-character commit>/"
        )
    return found["repo"], found["commit"]


def status_location(location: str) -> str:
    """Where the status records of the promoted folder at ``location`` are."""
    _, commit = parse_location(location)
    return location.rstrip("/")[: -len(commit)] + commit + status.STATUS_SUFFIX + "/"


def make_reader(
    location: str, region: str | None, secrets: Secrets, provider: StoreProvider = "aws"
) -> Reader:
    """A reader for the folder; for s3://, a client for the provider's object store."""
    if location.startswith("file://"):
        try:
            return FileReader(file_path(location.rstrip("/")))
        except ValueError as exc:
            raise VerifyError(str(exc)) from None
    bucket, prefix = bucket_and_prefix(location)
    try:
        client = read_client(provider, region, secrets)
    except BucketError as exc:
        raise VerifyError(str(exc)) from None
    return S3Reader(client, bucket, prefix)


def _safe(key: str) -> bool:
    parts = key.split("/")
    return bool(key) and "\\" not in key and all(p not in {"", ".", ".."} for p in parts)


def verify_promoted(
    location: str,
    reader: Reader,
    signer: Signer | None,
    target: Path,
    policy: ConsumerPolicy | None = None,
    status_reader: Reader | None = None,
    report_only: bool = False,
    now: datetime | None = None,
) -> Verification:
    """Download the folder at ``location`` into ``target`` (empty) and check it. With a
    consumer ``policy``, a ``policy`` check is added for the signed evidence, and
    with its ``status_keys`` a ``status`` check, read through ``status_reader``."""
    repo_id, commit = parse_location(location)
    result = Verification(
        location=location, repo_id=repo_id, commit=commit, report_only=report_only
    )

    def record(name: str, problems: list[str], passed: str) -> None:
        detail = "; ".join(problems[:5]) + (
            f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""
        )
        status = Status.FAILED if problems else Status.PASSED
        result.checks.append(Check(name=name, status=status, detail=detail or passed))

    # fetch
    hashes: dict[str, str] = {}
    try:
        keys = reader.keys()
        if len(keys) > MAX_OBJECTS:
            raise BucketError(f"more than {MAX_OBJECTS} objects")
        unsafe = [k for k in keys if not _safe(k)]
        if unsafe:
            raise BucketError(f"unsafe object names: {', '.join(unsafe[:5])}")
        for key in keys:
            hashes[key] = reader.fetch(key, target / key)
    except (BucketError, OSError) as exc:
        record("fetch", [str(exc)], "")
        for name in CHECKS[1:]:
            result.checks.append(
                Check(name=name, status=Status.FAILED, detail="not run: not fetched")
            )
        return result
    result.hashes = dict(hashes)
    size = sum((target / k).stat().st_size for k in hashes)
    record("fetch", [], f"{len(hashes)} object(s), {size} bytes")

    # marker
    listed, problems = _read_marker(target / MARKER, commit, result)
    record("marker", problems, f"run {result.run_id}, {len(listed)} object(s) listed")

    # objects
    problems = []
    if listed:
        present = set(hashes) - {MARKER}
        missing = sorted(set(listed) - present)
        extra = sorted(present - set(listed))
        changed = sorted(k for k in set(listed) & present if listed[k] != hashes[k])
        problems += [f"missing: {k}" for k in missing]
        problems += [f"not listed in the marker: {k}" for k in extra]
        problems += [f"hash differs from the marker: {k}" for k in changed]
    else:
        problems.append("not run: no usable marker")
    record("objects", problems, f"{len(listed)} object(s) match the marker")

    # signature
    model_dir = target / MODEL_DIR
    try:
        how = check_signature(model_dir, target / SIGNATURE, signer)
        record("signature", [], how)
    except VerifyError as exc:
        record("signature", [str(exc)], "")

    # manifest
    model_files = {
        k[len(MODEL_DIR) + 1 :]: v for k, v in hashes.items() if k.startswith(f"{MODEL_DIR}/")
    }
    problems = _check_manifest(model_dir / MANIFEST, repo_id, commit, model_files, result.run_id)
    promoted = len(set(model_files) - {MANIFEST, provenance.FILE_NAME})
    record("manifest", problems, f"{promoted} promoted file(s) listed with their hashes")

    # provenance
    provenance_path = model_dir / provenance.FILE_NAME
    problems = _check_provenance(provenance_path, repo_id, commit, model_files)
    provenance_passed = not problems
    record("provenance", problems, f"SLSA v1 from {repo_id}@{commit[:12]}, {promoted} subject(s)")

    # policy: only from a manifest whose signature checked
    if policy is not None:
        signed = all(c.status is Status.PASSED for c in result.checks if c.name == "signature")
        promoted_files = {
            k: v for k, v in model_files.items() if k not in {MANIFEST, provenance.FILE_NAME}
        }
        if not signed:
            record("policy", ["not run: the signature did not verify"], "")
        else:
            problems = consumer.check(
                policy,
                model_dir / MANIFEST,
                repo_id,
                commit,
                provenance_path=provenance_path if provenance_passed else None,
                promoted_files=promoted_files,
            )
            passed = (
                "the signed serving evidence and manifest meet the consumer policy"
                if policy.serving is not None
                else "the manifest meets the consumer policy"
            )
            record("policy", problems, passed)
        if policy.checks_status:
            manifest_key = f"{MODEL_DIR}/{MANIFEST}"
            if not signed or manifest_key not in hashes:
                record("status", ["not run: the signature did not verify"], "")
            else:
                with tempfile.TemporaryDirectory(prefix="lazaret-status-") as scratch:
                    hard, soft, summary = check_status(
                        status_reader,
                        Path(scratch),
                        repo_id,
                        commit,
                        hashes[manifest_key],
                        promoted_files,
                        policy,
                        now or datetime.now(UTC),
                    )
                if hard or (soft and not report_only):
                    record("status", hard + soft, "")
                elif soft:
                    result.checks.append(
                        Check(
                            name="status",
                            status=Status.WARNING,
                            detail="report only: " + "; ".join(soft[:5]),
                        )
                    )
                else:
                    record("status", [], summary)
    return result


def check_status(
    reader: Reader | None,
    target: Path,
    repo_id: str,
    commit: str,
    manifest_sha256: str,
    promoted_files: dict[str, str],
    policy: ConsumerPolicy,
    now: datetime,
) -> tuple[list[str], list[str], str]:
    """(problems that always fail, problems report-only mode only warns about, summary).

    A revocation in any record signed by a trusted key fails, so a later record cannot
    take it back; so does a trusted rescan that found something. Evidence that is missing,
    unreadable, unverifiable or too old is the second kind."""
    if reader is None:
        return [], ["no status location to read"], ""
    try:
        keys = reader.keys()
    except (BucketError, OSError) as exc:
        if isinstance(reader, FileReader) and not reader.root.exists():
            return [], ["no status record"], ""
        return [], [f"status records unavailable: {exc}"], ""
    names = sorted((k for k in keys if _RECORD.fullmatch(k)), reverse=True)
    if len(names) > status.MAX_RECORDS:
        return [], [f"more than {status.MAX_RECORDS} status records"], ""
    if not names:
        return [], ["no status record"], ""
    soft: list[str] = []
    trusted: list[tuple[str, status.StatusRecord]] = []
    for name in names:
        try:
            reader.fetch(name, target / name)
            reader.fetch(f"{name}.sig", target / f"{name}.sig")
        except (BucketError, OSError) as exc:
            soft.append(f"{name}: unreadable: {exc}")
            continue
        data = (target / name).read_bytes()
        if (
            status.signed_by(data, (target / f"{name}.sig").read_bytes(), policy.status_keys)
            is None
        ):
            soft.append(f"{name}: not signed by a trusted status key")
            continue
        try:
            found = status.parse(data)
        except status.StatusError as exc:
            soft.append(f"{name}: {exc}")
            continue
        if status.record_name(found.sequence) != name:
            soft.append(f"{name}: names sequence {found.sequence}")
            continue
        if (found.repo, found.commit, found.manifest_sha256) != (repo_id, commit, manifest_sha256):
            soft.append(f"{name}: about another promotion")
            continue
        trusted.append((name, found))
    if not trusted:
        return [], soft, ""
    # A revocation from any authentic record counts, however it is dated: it cannot be
    # taken back, and a bad date must not hide it.
    hard = [
        f"revoked by {name} at {found.issued_at.isoformat()}: {found.reason or 'no reason given'}"
        for name, found in trusted
        if found.revoked
    ]
    dated: list[tuple[str, status.StatusRecord]] = []
    for name, found in trusted:
        wrong = status.dating_problems(found, now)
        soft += [f"{name}: {problem}" for problem in wrong]
        if not wrong:
            dated.append((name, found))
    hard += _active_findings(trusted, dated, promoted_files)
    if not dated:
        return hard, soft or ["no trusted status record with a valid date"], ""
    name, newest = dated[0]
    old = status.age(newest, now)
    if policy.max_status_age_days is not None and old > timedelta(days=policy.max_status_age_days):
        soft.append(
            f"the newest trusted status record ({name}) is {old.days} day(s) old; the policy "
            f"allows {policy.max_status_age_days}"
        )
    for scanner in policy.require_rescan:
        if not must_read(scanner, promoted_files):
            soft.append(
                f"Lazaret has {scanner} read none of these files, so no rescan by it can count"
            )
            continue
        rescan = _latest(dated, promoted_files, scanner)
        if rescan is None:
            soft.append(f"no trusted rescan by {scanner} of these files")
            continue
        if rescan.result == "finding":
            continue  # already a failure above, until a later clean rescan clears it
        if rescan.result == "error":
            soft.append(f"the rescan by {scanner} did not complete: {rescan.detail}")
        elif problem := _scan_problem(rescan, promoted_files):
            soft.append(problem)
        since = now - rescan.at.astimezone(UTC)
        if policy.max_rescan_age_days is not None and since > timedelta(
            days=policy.max_rescan_age_days
        ):
            soft.append(
                f"the rescan by {scanner} is {since.days} day(s) old; the policy allows "
                f"{policy.max_rescan_age_days}"
            )
    summary = (
        f"{len(trusted)} trusted record(s), newest {name} from {newest.issued_at.date()}, "
        "not revoked"
    )
    return hard, soft, summary


# On equal times the more adverse entry wins: a finding is not cleared by a clean rescan
# with the same time, and an error is not hidden by one.
_SEVERITY = {"clean": 0, "error": 1, "finding": 2}


def _entries(
    records: list[tuple[str, status.StatusRecord]], promoted_files: dict[str, str]
) -> list[status.Rescan]:
    """Each rescan of exactly these files once (later records copy earlier entries),
    oldest first, and among equal times the more adverse last."""
    seen: dict[str, status.Rescan] = {}
    for _, found in records:
        if found.files != promoted_files:
            continue  # rescans of other bytes say nothing about these
        for rescan in found.rescans:
            seen.setdefault(rescan.model_dump_json(), rescan)
    return sorted(seen.values(), key=lambda r: (r.at.astimezone(UTC), _SEVERITY[r.result]))


def must_read(scanner: str, promoted_files: dict[str, str]) -> set[str]:
    """The promoted files a rescan by ``scanner`` has to read: those whose role (as the
    rescan reads it, from the path) the scan step's coverage rule names that scanner for.
    Empty for a scanner Lazaret does not run, or one with nothing it must read here."""
    from lazaret_ml.steps.resolve import file_role
    from lazaret_ml.steps.scan import REQUIRED
    from lazaret_ml.steps.scanners import SCANNERS

    if scanner not in {s.name for s in SCANNERS}:
        return set()
    return {
        path
        for path in promoted_files
        if scanner in REQUIRED.get(file_role(path, True, ["*"])[0], ())
    }


def _role(rescan: status.Rescan) -> str:
    """ "scanner" or "check". An entry from before kinds were recorded is a scanner's if
    it names one of Lazaret's scanners: those were the only scanner entries written."""
    if rescan.kind is not None:
        return rescan.kind
    from lazaret_ml.steps.scanners import SCANNERS

    return "scanner" if rescan.scanner in {s.name for s in SCANNERS} else "check"


def _scan_problem(
    rescan: status.Rescan, promoted_files: dict[str, str], also: Iterable[str] = ()
) -> str | None:
    """Why a clean scanner entry is not evidence that the scanner read these files, or
    None. It must list only verified files, each once, and every file the scanner has to
    read (:func:`must_read`), plus ``also``: the files an earlier finding came from."""
    problem = rescan.evidence()
    if problem:
        return problem
    if rescan.kind != "scanner" or rescan.scanned is None:
        return f"{rescan.scanner} is not a scanner"
    listed = rescan.scanned
    name = rescan.scanner
    if len(set(listed)) != len(listed):
        return f"the rescan by {name} lists a file more than once"
    unknown = sorted(set(listed) - set(promoted_files))
    if unknown:
        return f"the rescan by {name} lists files not in this promotion: {', '.join(unknown[:5])}"
    needed = must_read(name, promoted_files)
    if not needed:
        return f"Lazaret has {name} read none of these files, so no rescan by it can count"
    missing = sorted((needed | set(also)) - set(listed))
    if missing:
        return f"the rescan by {name} did not read {', '.join(missing[:5])}"
    return None


def _clears(clean: status.Rescan, finding: status.Rescan, promoted_files: dict[str, str]) -> bool:
    """Whether ``clean`` (same role and name, from a correctly dated record) resolves
    ``finding``: strictly later, and complete. A scanner's must read every file it has
    to and every file the finding's scan read; an entry that does not say what the
    finding's scan read needs a complete scan, which :func:`_scan_problem` asks for
    anyway. A check's must be an explicit check entry that ran to the end."""
    if clean.at.astimezone(UTC) <= finding.at.astimezone(UTC):
        return False
    if _role(finding) == "check":
        return clean.kind == "check" and clean.evidence() is None
    affected = set(finding.scanned or []) & set(promoted_files)
    return _scan_problem(clean, promoted_files, affected) is None


def _active_findings(
    trusted: list[tuple[str, status.StatusRecord]],
    dated: list[tuple[str, status.StatusRecord]],
    promoted_files: dict[str, str],
) -> list[str]:
    """Findings from trusted rescans of these files that nothing has cleared, whatever
    the policy requires. Each finding stands on its own until a later clean entry by the
    same scanner (or the same one of Lazaret's checks), from a correctly dated record,
    shows complete work on every file it concerns (:func:`_clears`). An error, a skip, a
    tie, a partial scan or a scan of other files clears nothing, a later finding never
    replaces an earlier one, and a finding from a wrongly dated record still counts."""
    valid = {r.model_dump_json() for r in _entries(dated, promoted_files)}
    active: dict[tuple[str, str], list[status.Rescan]] = {}
    for rescan in _entries(trusted, promoted_files):
        key = (_role(rescan), rescan.scanner)
        if rescan.result == "finding":
            active.setdefault(key, []).append(rescan)
        elif rescan.result == "clean" and rescan.model_dump_json() in valid and active.get(key):
            active[key] = [f for f in active[key] if not _clears(rescan, f, promoted_files)]
    return [
        f"the rescan by {r.scanner} found: {r.detail or 'a finding'} ({r.at.isoformat()})"
        for found in active.values()
        for r in found
    ]


def _latest(
    dated: list[tuple[str, status.StatusRecord]], promoted_files: dict[str, str], scanner: str
) -> status.Rescan | None:
    """The newest correctly dated rescan of these files by ``scanner`` itself (not one of
    Lazaret's own checks of that name)."""
    found = [
        r for r in _entries(dated, promoted_files) if r.scanner == scanner and _role(r) == "scanner"
    ]
    return found[-1] if found else None


def _check_provenance(path: Path, repo_id: str, commit: str, files: dict[str, str]) -> list[str]:
    try:
        statement = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"no {MODEL_DIR}/{provenance.FILE_NAME} (promoted before Lazaret 0.26.0?)"]
    except ValueError:
        return [f"{provenance.FILE_NAME} is not JSON"]
    return provenance.check(statement, repo_id, commit, files)


def _read_marker(path: Path, commit: str, result: Verification) -> tuple[dict[str, str], list[str]]:
    if not path.is_file():
        return {}, [f"no {MARKER}: the promotion never finished, do not use this folder"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        objects = data["objects"]
        run_id = data["run_id"]
        marked = data["commit"]
    except (ValueError, KeyError, TypeError):
        return {}, [f"{MARKER} is not a valid marker"]
    if not (
        isinstance(objects, dict)
        and all(
            isinstance(k, str) and isinstance(v, str) and _SHA256.fullmatch(v)
            for k, v in objects.items()
        )
        and isinstance(run_id, str)
    ):
        return {}, [f"{MARKER} is not a valid marker"]
    result.run_id = run_id
    problems = []
    if marked != commit:
        problems.append(f"{MARKER} is for commit {marked}, not {commit}")
    for needed in (SIGNATURE, f"{MODEL_DIR}/{MANIFEST}"):
        if needed not in objects:
            problems.append(f"{MARKER} does not list {needed}")
    return dict(objects), problems


def check_signature(model_dir: Path, signature: Path, signer: Signer | None) -> str:
    """Verify the model folder's signature, covering every file in it, git files included."""
    if signer is None:
        raise VerifyError(
            "setup: no public key or Sigstore identity to check the signature against; "
            "pass --public-key, or --identity and --oidc-issuer"
        )
    if not model_dir.is_dir() or not signature.is_file():
        raise VerifyError(f"no {MODEL_DIR}/ folder or no {SIGNATURE}")
    try:
        import model_signing
    except ImportError:
        raise VerifyError(
            "setup: model-signing is not installed; install lazaret-ml[promote]"
        ) from None
    config = model_signing.verifying.Config().set_hashing_config(signing_hashes())
    try:
        if signer.public_key is not None:
            config = config.use_elliptic_key_verifier(public_key=signer.public_key)
        else:
            config = config.use_sigstore_verifier(
                identity=signer.identity or "", oidc_issuer=signer.oidc_issuer or ""
            )
        config.verify(model_dir, signature)
    except Exception as exc:  # the signing libraries raise many types; all mean not verified
        raise VerifyError(
            f"does not verify against {signer.describe()}: {type(exc).__name__}: {str(exc)[:300]}"
        ) from None
    return f"verifies against {signer.describe()}"


def signing_hashes() -> HashingConfig:
    """How promoted folders are hashed for signing: SHA-256 per file, every file covered."""
    import model_signing

    return (
        model_signing.hashing.Config()
        .use_file_serialization(hashing_algorithm="sha256")
        .set_ignored_paths(paths=[], ignore_git_paths=False)
    )


def _check_manifest(
    path: Path, repo_id: str, commit: str, files: dict[str, str], run_id: str | None
) -> list[str]:
    try:
        bom = json.loads(path.read_text(encoding="utf-8"))
        component = bom["metadata"]["component"]
        components = bom.get("components", [])
        dependencies = bom.get("dependencies", [])
        if (
            not isinstance(component, dict)
            or not isinstance(components, list)
            or not all(isinstance(item, dict) for item in components)
            or not isinstance(dependencies, list)
            or not all(
                isinstance(item, dict) and isinstance(item.get("dependsOn", []), list)
                for item in dependencies
            )
        ):
            return [f"{MANIFEST} is not a Lazaret manifest"]
        properties = {p["name"]: p["value"] for p in bom.get("properties", [])}
        listed = {
            c["name"]: c["hashes"][0]["content"]
            for c in components
            if {"name": "lazaret:promoted", "value": "true"} in c.get("properties", [])
        }
    except FileNotFoundError:
        return [f"no {MODEL_DIR}/{MANIFEST}"]
    except (AttributeError, ValueError, KeyError, TypeError, IndexError):
        return [f"{MANIFEST} is not a Lazaret manifest"]
    problems = []
    refs = [c.get("bom-ref") for c in components]
    if any(ref is not None and not isinstance(ref, str) for ref in refs):
        return [f"{MANIFEST} is not a Lazaret manifest"]
    repeated = sorted({str(r) for r in refs if refs.count(r) > 1})
    if repeated:
        problems.append(f"bom-refs used twice: {', '.join(repeated[:5])}")
    for dependency in dependencies:
        missing = [
            d for d in [dependency.get("ref"), *dependency.get("dependsOn", [])] if d not in refs
        ]
        if missing:
            problems.append(
                f"dependency names unknown components: {', '.join(map(str, missing[:5]))}"
            )
    if component.get("purl") != f"pkg:huggingface/{repo_id}@{commit}":
        problems.append(f"manifest is for {component.get('purl')}, not {repo_id}@{commit}")
    if properties.get("lazaret:mode") != "normal":
        problems.append(f"run mode is {properties.get('lazaret:mode')}, not normal")
    if run_id is not None and properties.get("lazaret:run_id") != run_id:
        problems.append(
            f"manifest is from run {properties.get('lazaret:run_id')}, the marker from {run_id}"
        )
    # Every step but promote (which writes the manifest) must be there and have passed,
    # or have warned; a manifest that leaves a step out is not taken as a pass.
    for step_id in STEP_IDS:
        if step_id == "promote":
            continue
        value = properties.get(f"lazaret:step:{step_id}")
        if value is None:
            problems.append(f"step:{step_id} is not in the manifest")
        elif value not in ("passed", "warning"):
            problems.append(f"step:{step_id} is {value}")
    on_disk = {k: v for k, v in files.items() if k not in (MANIFEST, provenance.FILE_NAME)}
    problems += [f"listed but missing: {k}" for k in sorted(set(listed) - set(on_disk))]
    problems += [f"not in the manifest: {k}" for k in sorted(set(on_disk) - set(listed))]
    problems += [
        f"hash differs from the manifest: {k}"
        for k in sorted(set(listed) & set(on_disk))
        if listed[k] != on_disk[k]
    ]
    return problems
