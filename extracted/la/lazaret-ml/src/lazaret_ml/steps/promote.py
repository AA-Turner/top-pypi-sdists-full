"""Step 8: write the manifest, sign, and promote to the trusted bucket.

This is the only step that holds credentials for the trusted bucket, and the only place
the signing key is used. Checks:

- ``gate``: nothing blocks promotion (see :meth:`RunState.promotion_blockers`). A run in
  testing mode, with a skipped or failed check, or that stopped can never pass. A run
  still waiting on a step or on approvals leaves the step pending, to be run again.
  With a run store, the gate also takes the publication reservation
  (:meth:`RunStore.reserve_publication`): the decisions are read again under the run's
  lock, and from that moment no approval or rejection is accepted. An attempt that fails
  before writing anything gives the reservation back.
- ``files``: the promoted set is staged: the kept files from the pinned commit that are
  not weights, plus the rebuilt weights. Each is hashed again while it is copied and
  must match the hash pinned at resolve time or recorded by the rebuild.
- ``manifest``: the CycloneDX ML-BOM is written into the staged model folder.
- ``provenance``: an SLSA v1 provenance statement (in-toto v1) is written next to it,
  so the signature covers it too (see :mod:`lazaret_ml.trust.provenance`).
- ``signature``: the folder is signed with OpenSSF model-signing and the signature
  checked before anything is uploaded.
- ``upload``: the bucket is checked (versioning, object lock, write-once policy), and
  every file is written once with the SHA-256 taken when it was staged, so the bucket
  refuses bytes that changed since. The signature comes after the files, and a marker
  object, ``promoted.json``, comes last: a commit folder without the marker is an
  unfinished promotion and must not be used. A later attempt may finish it: objects
  already there are kept if their hashes match what it would write, and the attempt
  fails if any differs.

The bucket layout is ``<trusted_bucket>/<org>/<model>/<commit>/model/...`` with the
signature at ``.../<commit>/model.sig`` and the marker at ``.../<commit>/promoted.json``.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from lazaret_ml import findings as identities
from lazaret_ml.config import Config, Secrets, SigningConfig, StorageConfig
from lazaret_ml.notes import note
from lazaret_ml.runs import (
    AbandonedPublication,
    Check,
    Promotion,
    PublicationPlan,
    RunState,
    RunStateError,
    RunStore,
    Status,
)
from lazaret_ml.steps.download import _Outcome
from lazaret_ml.steps.rebuild import KINDS, REBUILT_DIR, REPLACED_KINDS
from lazaret_ml.trust import manifest, provenance
from lazaret_ml.trust.bucket import (
    Bucket,
    BucketError,
    PendingUpload,
    S3Bucket,
    copy_file,
    make_bucket,
)
from lazaret_ml.trust.multipart import Uploads
from lazaret_ml.trust.upload_cleanup import cleanup_uploads
from lazaret_ml.trust.verify import signing_hashes

CHECKS = ("gate", "files", "manifest", "provenance", "signature", "upload")
MODEL_DIR = "model"
MARKER = "promoted.json"
SIGNATURE = "model.sig"
SHOWN = 5

BucketFactory = Callable[[StorageConfig, Secrets], Bucket]


class SigningError(Exception):
    pass


def run_promote(
    run: RunState,
    config: Config,
    secrets: Secrets,
    quarantine: Path,
    stage: Path,
    bucket_factory: BucketFactory = make_bucket,
    now: datetime | None = None,
    store: RunStore | None = None,
    new_attempt: bool = False,
) -> None:
    """Promote ``run``. ``new_attempt``: the operator's choice to sign again when an
    earlier, unfinished attempt cannot be finished because signed files it had not yet
    uploaded are lost (see :func:`_restore_bundle`). Refused while it can be finished."""
    step = run.step("promote")
    if run.promoted is not None:
        # Already done: the original result stands, checks and all. Nothing is uploaded.
        return
    step.checks = []
    results: dict[str, _Outcome] = {}

    def record(name: str, outcome: _Outcome) -> None:
        results[name] = outcome
        step.checks.append(outcome.check(name))

    def not_run(reason: str) -> None:
        for name in CHECKS:
            if name not in results:
                record(name, _Outcome(Status.FAILED, f"not run: {reason}"))
        step.finish()

    # Evidence checked under another scan policy is refused, except to finish a
    # publication already signed and started: that one must complete as signed.
    stale = provenance.stale_evidence(run, identities.policy_digest(config))
    if stale and run.publication is None:
        record("gate", _Outcome(Status.FAILED, "evidence out of date: " + _listed(stale)))
        not_run("the run was checked under another scan policy")
        return
    approvals = config.approvals
    blockers = run.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)
    if not blockers and store is not None:
        try:
            _, blockers = store.reserve_publication(
                run, approvals.required, approvals.approvers, now, keys=approvals.keys
            )
        except RunStateError as exc:
            record("gate", _Outcome(Status.FAILED, f"cannot reserve publication: {exc}"))
            not_run("publication was not reserved")
            return
    if blockers:
        detail = "; ".join(blockers[:SHOWN]) + (
            f" (+{len(blockers) - SHOWN} more)" if len(blockers) > SHOWN else ""
        )
        if run.only_waiting():
            step.checks = [Check(name="gate", status=Status.PENDING, detail=f"waiting: {detail}")]
            step.status = Status.PENDING
            return
        record("gate", _Outcome(Status.FAILED, f"blocked: {detail}"))
        not_run("promotion is blocked")
        return
    record("gate", _Outcome(Status.PASSED, "every check passed or was signed off"))

    def give_back(reason: str) -> None:
        if store is not None:
            store.release_publication(run, reason)

    def open_bucket() -> Bucket:
        target = bucket_factory(config.storage, secrets)
        if (
            isinstance(target, S3Bucket)
            and config.storage.provider == "aws"
            and store
            and store.keyed
        ):
            target.uploads = Uploads(store, run.run_id, config.storage.region)
        return target

    prefix = f"{run.source.repo_id}/{run.source.commit}/"
    plan = run.publication
    # A retry finishes a plan saved by an earlier call; a fresh plan is made by this one.
    retry = plan is not None
    # The plan a new attempt replaces, and its record. Neither changes the run until the
    # new plan is signed and saved, so a new attempt that fails leaves the first on record.
    replacing: AbandonedPublication | None = None
    in_bucket: set[str] = set()
    reuse: dict[str, bytes] = {}
    restore: Callable[[str, Path], str] | None = None
    bucket: Bucket | None = None
    if plan is not None:
        # A retry: the signed files of the first attempt, never new ones, since the bucket
        # may already hold some of them and promoted objects are never replaced.
        try:
            bucket = open_bucket()
            in_bucket, lost = _restore_bundle(run, plan, quarantine, stage, bucket, prefix)
        except BucketError as exc:
            record("files", _Outcome(Status.FAILED, f"cannot check the first attempt: {exc}"))
            not_run("the first attempt could not be checked")
            return
        model_keys = {f"{MODEL_DIR}/{name}" for name, _ in promoted_files(run)}
        missing_models = [name for name in lost if name in model_keys]
        if missing_models:
            record(
                "files",
                _Outcome(
                    Status.FAILED,
                    "no complete copy of "
                    + _listed(missing_models)
                    + " in staging, quarantine or the bucket. Restore the original bytes before retrying",
                ),
            )
            not_run("model files are missing")
            return
        if lost and not new_attempt:
            record(
                "files",
                _Outcome(
                    Status.FAILED,
                    "the files signed by the first attempt cannot be restored: "
                    + _listed(lost)
                    + ". They were not uploaded, so nothing in the bucket depends on them; "
                    "what that attempt did upload stays. To sign again, keeping those "
                    "objects as they are, run promote with --new-attempt",
                ),
            )
            not_run("the first attempt's files are gone")
            return
        if new_attempt and not lost:
            record(
                "files",
                _Outcome(
                    Status.FAILED,
                    "--new-attempt refused: the first attempt can still be finished with "
                    "its signed files; run promote without it",
                ),
            )
            not_run("the first attempt can be finished")
            return
        if lost and stale:
            # Finishing the signed plan may use evidence from an older scan policy, since
            # those exact signed bytes are what the bucket may already hold. Signing a new
            # one may not: it must meet the policy in force now.
            record(
                "files",
                _Outcome(
                    Status.FAILED,
                    "--new-attempt refused: evidence out of date: "
                    + _listed(stale)
                    + ". A new attempt signs again, so the run must be checked under the "
                    "current scan policy; the first attempt stays on record",
                ),
            )
            not_run("the run was checked under another scan policy")
            return
        if lost:
            # The operator chose to sign again. Objects already in the bucket are kept as
            # they are: the signed files among them are fetched and signed over again,
            # never rebuilt. The old plan is kept in the run's history.
            for key in (f"{MODEL_DIR}/{manifest.FILE_NAME}", f"{MODEL_DIR}/{provenance.FILE_NAME}"):
                if key in in_bucket:
                    held = stage.parent / f"{stage.name}-reuse" / key
                    try:
                        bucket.get(prefix + key, held, plan.objects[key])
                    except BucketError as exc:
                        record("files", _Outcome(Status.FAILED, f"cannot fetch {key}: {exc}"))
                        not_run("the first attempt's files could not be fetched")
                        return
                    reuse[key] = held.read_bytes()
            if SIGNATURE in in_bucket:  # never happens: the signature goes up after these
                record("files", _Outcome(Status.FAILED, f"{SIGNATURE} is in the bucket"))
                not_run("the first attempt was signed and uploaded")
                return
            replacing = AbandonedPublication(
                plan=plan, at=now or datetime.now(UTC), lost=lost, kept=sorted(in_bucket)
            )
            restore = _restore_from_bucket(bucket, prefix, plan, in_bucket)
            plan = None
            in_bucket = set()
        else:
            reused = "from the first attempt, unchanged"
            record("files", _Outcome(Status.PASSED, f"{plan.files} file(s), {reused}"))
            record("manifest", _Outcome(Status.PASSED, f"{manifest.FILE_NAME}, {reused}"))
            record("provenance", _Outcome(Status.PASSED, f"{provenance.FILE_NAME}, {reused}"))
            record("signature", _Outcome(Status.PASSED, f"{SIGNATURE}, {reused}"))
    elif new_attempt:
        record("files", _Outcome(Status.FAILED, "--new-attempt refused: there is no attempt"))
        not_run("there is no earlier attempt")
        give_back("nothing was signed")
        return
    if plan is None:
        note("staging and signing")
        plan = _make_bundle(run, config, secrets, quarantine, stage, now, record, reuse, restore)
        if plan is None:
            staged = results["files"].status is not Status.FAILED
            not_run("not signed" if staged else "the files could not be staged")
            if replacing is None:
                give_back("nothing was signed")
            return
        # Saved, with the run's MAC, before anything is written: a retry finds this plan
        # and the files it names. A second publisher holding an older copy of the run is
        # refused here, before it writes.
        previous = run.publication
        run.publication = plan
        if replacing is not None:
            run.abandoned_publications.append(replacing)
        if store is not None:
            try:
                store.save(run)
            except RunStateError as exc:
                run.publication = previous
                if replacing is not None:
                    run.abandoned_publications.pop()
                record("upload", _Outcome(Status.FAILED, f"not run: {exc}"))
                step.finish()
                return
    hashes = dict(plan.objects)
    order = list(plan.order)
    written = kept = 0
    attempting: str | None = None
    try:
        bucket = bucket or open_bucket()
        described = bucket.describe()
        # The marker is checked first: one from this very plan means an earlier attempt
        # finished but its acknowledgement was lost; any other means another promotion.
        finished = bucket.has(prefix + MARKER, hashes[MARKER])
        if finished is False:
            raise BucketError(f"{bucket.url(prefix)} is already promoted; promotion is write-once")
        for number, key in enumerate(order, 1):
            note(f"uploading {number} of {len(order)}: {key}")
            if key in in_bucket:  # confirmed by hash while restoring: no local copy needed
                kept += 1
                continue
            same = bucket.matches(prefix + key, stage / key, hashes[key])
            if same:
                kept += 1
                continue
            if same is not None:
                raise BucketError(
                    f"{key} is already in the bucket from an earlier attempt and differs; "
                    "that commit folder cannot be finished"
                )
            attempting = key
            bucket.put(prefix + key, stage / key, hashes[key])
            attempting = None
            written += 1
    except BucketError as exc:
        # A write that failed may still have landed (a lost acknowledgement). Only if
        # nothing of this plan can be in the bucket is the plan dropped, so a later attempt
        # may sign again; otherwise it must finish with these exact files.
        landed = False
        if attempting is not None and bucket is not None:
            try:
                landed = (
                    bucket.matches(prefix + attempting, stage / attempting, hashes[attempting])
                    is not None
                )
            except BucketError:
                landed = True
        detail = str(exc)
        if written or landed:
            detail += (
                f"; {written + landed} object(s) were written and stay, without the {MARKER} "
                "marker that makes the promotion count; run promote again to finish with the "
                "same signed files"
            )
        record("upload", _Outcome(Status.FAILED, detail))
        step.finish()
        # The plan is dropped, so a later call may sign again, only when nothing of it can
        # be in the bucket: a plan this call made (no other call ever wrote its signed
        # files) of which no write landed. A plan from an earlier call is never dropped
        # here, however this call failed: that call may have written objects, and an
        # outage that hides them (no client, no describe) proves nothing.
        if not retry and not written and not landed and not isinstance(exc, PendingUpload):
            run.publication = None
            give_back("nothing was uploaded")
        return
    location = bucket.url(prefix)
    again = f", {kept} already there from an earlier attempt" if kept else ""
    record(
        "upload",
        _Outcome(Status.PASSED, f"{written} object(s) to {location}{again}; {described}"),
    )
    run.promoted = Promotion(
        location=location,
        at=now or datetime.now(UTC),
        manifest_sha256=hashes[f"{MODEL_DIR}/{manifest.FILE_NAME}"],
        signature_sha256=hashes[SIGNATURE],
        files=plan.files,
    )
    step.finish()
    if store is not None:
        store.mark_published(run)

    # Record publication before spending time on unrelated, older uploads.
    days = config.storage.multipart_cleanup_days
    if days is not None and isinstance(bucket, S3Bucket) and bucket.uploads:
        cleanup = cleanup_uploads(
            bucket,
            bucket.uploads.store,
            bucket.uploads.region,
            days,
            execute=True,
            exclude=run.run_id,
            now=now,
        )
        counts = Counter(item.outcome for item in cleanup)
        if counts:
            step.checks[-1].detail += "; multipart cleanup: " + ", ".join(
                f"{name} {count}" for name, count in sorted(counts.items())
            )


def _restore_bundle(
    run: RunState,
    plan: PublicationPlan,
    quarantine: Path,
    stage: Path,
    bucket: Bucket,
    prefix: str,
) -> tuple[set[str], list[str]]:
    """What a retry needs to finish the first attempt. Returns the keys already in the
    bucket with the planned hash (no local copy needed), and the keys that are lost: not
    in the bucket and not recoverable byte for byte.

    A key not yet uploaded needs its file in ``stage``. Model files are copied again from
    quarantine; the marker is written again from the plan, which fixes every byte of it.
    Lazaret's other files (manifest, provenance, signature) cannot be made again: signing
    again would make new bytes and a new timestamp, so they are never rebuilt and passed
    off as the first attempt's. If they are lost before upload, the attempt is lost
    (``--new-attempt``). An object in the bucket that differs from the plan is an error."""
    sources = dict(promoted_files(run))
    in_bucket: set[str] = set()
    lost: list[str] = []
    for key in plan.order:
        want = plan.objects[key]
        path = stage / key
        if path.is_file() and _sha256(path) == want:
            continue
        relative = key.removeprefix(f"{MODEL_DIR}/")
        if key.startswith(f"{MODEL_DIR}/") and relative in sources:
            try:
                if path.exists():
                    path.chmod(0o644)
                    path.unlink()
                if copy_file(quarantine, sources[relative], path) == want:
                    continue
            except (OSError, BucketError):
                pass
        there = bucket.has(prefix + key, want)
        if there is True:
            in_bucket.add(key)
            continue
        if there is False:
            raise BucketError(f"{key} is in the bucket and differs from the planned file")
        if key == MARKER:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(_marker_bytes(run, plan.objects))
            if _sha256(path) == want:
                continue
        lost.append(key)
    return in_bucket, lost


def _marker_bytes(run: RunState, objects: dict[str, str]) -> bytes:
    """The marker for a plan's objects: the same bytes every time for the same plan."""
    hashes = {k: v for k, v in objects.items() if k != MARKER}
    data = {"run_id": run.run_id, "commit": run.source.commit, "objects": hashes}
    return (json.dumps(data, indent=2) + "\n").encode("utf-8")


def _restore_from_bucket(
    bucket: Bucket, prefix: str, plan: PublicationPlan, available: set[str]
) -> Callable[[str, Path], str]:
    """Only an explicit new signing attempt needs model bytes back on disk."""

    def fetch(name: str, target: Path) -> str:
        key = f"{MODEL_DIR}/{name}"
        if key not in available:
            raise BucketError(f"no verified bucket copy of {key}")
        digest = plan.objects[key]
        bucket.get(prefix + key, target, digest)
        return digest

    return fetch


def _make_bundle(
    run: RunState,
    config: Config,
    secrets: Secrets,
    quarantine: Path,
    stage: Path,
    now: datetime | None,
    record: Callable[[str, _Outcome], None],
    reuse: dict[str, bytes] | None = None,
    restore: Callable[[str, Path], str] | None = None,
) -> PublicationPlan | None:
    """Stage the files, write the manifest and provenance, sign, and write the marker.
    Returns the upload plan, or None after recording why it could not. ``reuse``: the
    manifest or provenance of an abandoned attempt that is already in the bucket, kept
    byte for byte and signed over again."""
    reuse = reuse or {}
    shutil.rmtree(stage, ignore_errors=True)
    model_dir = stage / MODEL_DIR
    files, problems = stage_files(run, quarantine, model_dir, restore)
    if problems:
        record("files", _Outcome(Status.FAILED, _listed(problems)))
        return None
    tested = run.executions.get("gpu-test")
    if tested is not None and tested.status == "executed":
        # The GPU test must have loaded exactly these bytes, or its result is about
        # another model.
        staged = {f.path: f.sha256 for f in files}
        # Every staged file was loaded with these bytes, or is listed as another variant
        # the test did not load (which its warning had signed off).
        loaded = {k: v for k, v in staged.items() if k not in tested.not_covered}
        if tested.inputs != loaded or not set(tested.not_covered) <= set(staged):
            differ = sorted(set(loaded.items()) ^ set(tested.inputs.items()))
            names = sorted({path for path, _ in differ} | (set(tested.not_covered) - set(staged)))
            record(
                "files",
                _Outcome(Status.FAILED, "the GPU test ran on other files: " + _listed(names)),
            )
            return None
    size = sum(f.size for f in files)
    record("files", _Outcome(Status.PASSED, f"{len(files)} file(s), {size} bytes, hashes match"))

    # Every step's warnings get their identities when the step finishes, before anyone
    # signs them off. A run from before that may still have warnings without any: those
    # no approval covers get them now. One an approval covers keeps none, since adding
    # them would change what that approval was given for; a rescan always sends such a
    # warning back for review.
    sources = identities.intake_sources(run, quarantine)
    policy = identities.policy_digest(config)
    digest = run.warnings_digest()
    for step_ in run.steps:
        bare = [
            check
            for check in step_.checks
            if not any(a.covers_check(check.key(step_.id), digest) for a in run.approvals)
        ]
        identities.assign(run, step_.id, bare, sources, policy)
    manifest_path = model_dir / manifest.FILE_NAME
    if f"{MODEL_DIR}/{manifest.FILE_NAME}" in reuse:
        manifest_path.write_bytes(reuse[f"{MODEL_DIR}/{manifest.FILE_NAME}"])
    else:
        bom = manifest.build(run, files, now, approval_keys=config.approvals.keys)
        manifest_path.write_text(json.dumps(bom, indent=2) + "\n", encoding="utf-8")
    manifest_sha = _sha256(manifest_path)
    record("manifest", _Outcome(Status.PASSED, f"{manifest.FILE_NAME} ({manifest_sha[:12]})"))

    statement = provenance.build(run, files, config, manifest_sha, now)
    provenance_path = model_dir / provenance.FILE_NAME
    if f"{MODEL_DIR}/{provenance.FILE_NAME}" in reuse:
        provenance_path.write_bytes(reuse[f"{MODEL_DIR}/{provenance.FILE_NAME}"])
        statement = json.loads(provenance_path.read_bytes())
    else:
        provenance_path.write_text(json.dumps(statement, indent=2) + "\n", encoding="utf-8")
    provenance_sha = _sha256(provenance_path)
    record(
        "provenance",
        _Outcome(
            Status.PASSED,
            f"{provenance.FILE_NAME} ({provenance_sha[:12]}), SLSA v1, "
            f"{len(statement['subject'])} subject(s)",
        ),
    )

    signature = stage / SIGNATURE
    try:
        how = sign(model_dir, signature, config.signing, secrets)
    except SigningError as exc:
        record("signature", _Outcome(Status.FAILED, str(exc)))
        return None
    record("signature", _Outcome(Status.PASSED, how))

    # Model files carry the hash taken while staging, never a fresh one, so a file swapped
    # on disk after staging is refused by the bucket instead of uploaded with its own hash.
    hashes = {f"{MODEL_DIR}/{f.path}": f.sha256 for f in files}
    hashes[f"{MODEL_DIR}/{manifest.FILE_NAME}"] = manifest_sha
    hashes[f"{MODEL_DIR}/{provenance.FILE_NAME}"] = provenance_sha
    hashes[SIGNATURE] = _sha256(signature)
    marker = stage / MARKER
    marker.write_bytes(_marker_bytes(run, hashes))
    # Model files first, which a later attempt can match; then the manifest, provenance and
    # signature, which differ between attempts; the marker last.
    manifest_key = f"{MODEL_DIR}/{manifest.FILE_NAME}"
    provenance_key = f"{MODEL_DIR}/{provenance.FILE_NAME}"
    ours = [manifest_key, provenance_key, SIGNATURE]
    order = [*sorted(set(hashes) - set(ours)), *ours, MARKER]
    hashes[MARKER] = _sha256(marker)
    return PublicationPlan(
        objects=hashes,
        order=order,
        files=len(files),
        created_at=now or datetime.now(UTC),
    )


def promoted_files(run: RunState) -> list[tuple[str, str]]:
    """(path in the model folder, where it is under quarantine) for the promoted set."""
    chosen: dict[str, str] = {}
    for file in run.files:
        if not file.downloaded or file.left_out or file.path in run.dropped:
            continue
        if file.kind in KINDS or file.kind in REPLACED_KINDS:
            continue
        chosen[file.path] = f"files/{file.path}"
    for rebuilt in run.rebuilt:
        chosen[rebuilt.path] = f"{REBUILT_DIR}/{rebuilt.path}"
    return sorted(chosen.items())


def stage_files(
    run: RunState,
    quarantine: Path,
    model_dir: Path,
    restore: Callable[[str, Path], str] | None = None,
) -> tuple[list[manifest.PromotedFile], list[str]]:
    pinned = {f.path: f for f in run.files}
    rebuilt = {r.path: r for r in run.rebuilt}
    staged: list[manifest.PromotedFile] = []
    problems: list[str] = []
    if not run.rebuilt:
        problems.append("no rebuilt weights to promote")
    for path, source in promoted_files(run):
        if path in (manifest.FILE_NAME, provenance.FILE_NAME) or path.startswith(SIGNATURE):
            problems.append(f"{path} would clash with Lazaret's own files")
            continue
        target = model_dir / path
        try:
            if restore and not (quarantine / source).exists():
                sha256 = restore(path, target)
            else:
                sha256 = copy_file(quarantine, source, target)
        except (OSError, BucketError) as exc:
            problems.append(f"{path}: cannot be copied: {exc}")
            continue
        size = target.stat().st_size
        if path in rebuilt and source.startswith(REBUILT_DIR):
            record = rebuilt[path]
            if sha256 != record.sha256 or size != record.size:
                problems.append(f"{path}: differs from the rebuilt file")
                continue
            original = pinned.get(record.source)
            source_sha256 = original.sha256 if original else None
            if original is not None and source_sha256 is None:
                local = quarantine / "files" / original.path
                source_sha256 = _sha256(local) if local.is_file() else None
            staged.append(
                manifest.PromotedFile(
                    path=path,
                    sha256=sha256,
                    size=size,
                    source=record.source or "written by lazaret",
                    source_sha256=source_sha256,
                    rebuilt=True,
                    kind=record.format,
                    inputs=tuple(record.inputs or ([record.source] if record.source else [])),
                    tensor_digest=record.tensor_digest,
                )
            )
            continue
        file = pinned[path]
        blob = _git_blob(target)
        if (
            size != file.size
            or (file.sha256 and sha256 != file.sha256)
            or (not file.sha256 and blob != file.blob_id)
        ):
            problems.append(f"{path}: differs from the pinned commit")
            continue
        staged.append(
            manifest.PromotedFile(path=path, sha256=sha256, size=size, source=path, kind=file.kind)
        )
    return staged, problems


def sign(model_dir: Path, signature: Path, signing: SigningConfig, secrets: Secrets) -> str:
    """Sign the folder and check the signature. Returns what was done."""
    try:
        import model_signing
    except ImportError:
        raise SigningError(
            "setup: model-signing is not installed; install lazaret-ml[promote]"
        ) from None
    hashing = signing_hashes()
    try:
        if signing.method == "key":
            if signing.key_file is None or not signing.key_file.is_file():
                raise SigningError("setup: signing.key_file is not set or does not exist")
            password = secrets.get("LAZARET_SIGNING_KEY_PASSWORD")
            (
                model_signing.signing.Config()
                .set_hashing_config(hashing)
                .use_elliptic_key_signer(private_key=signing.key_file, password=password)
                .sign(model_dir, signature)
            )
            with tempfile.TemporaryDirectory(prefix="lazaret-key-") as scratch:
                public = signing.public_key_file or _public_key(
                    signing.key_file, password, Path(scratch)
                )
                (
                    model_signing.verifying.Config()
                    .set_hashing_config(signing_hashes())
                    .use_elliptic_key_verifier(public_key=public)
                    .verify(model_dir, signature)
                )
            return "signed with the elliptic-curve key and verified"
        if not (signing.identity and signing.oidc_issuer):
            raise SigningError(
                "setup: signing.identity and signing.oidc_issuer are required with sigstore, "
                "so the signature can be checked against the expected signer"
            )
        (
            model_signing.signing.Config()
            .set_hashing_config(hashing)
            .use_sigstore_signer(use_ambient_credentials=True)
            .sign(model_dir, signature)
        )
        (
            model_signing.verifying.Config()
            .set_hashing_config(signing_hashes())
            .use_sigstore_verifier(identity=signing.identity, oidc_issuer=signing.oidc_issuer)
            .verify(model_dir, signature)
        )
        return f"signed with Sigstore as {signing.identity} and verified"
    except SigningError:
        raise
    except Exception as exc:  # the signing libraries raise many types; all mean not signed
        raise SigningError(f"signing failed: {type(exc).__name__}: {str(exc)[:300]}") from None


def _public_key(private_key: Path, password: str | None, scratch: Path) -> Path:
    from cryptography.hazmat.primitives import serialization

    key = serialization.load_pem_private_key(
        private_key.read_bytes(), password.encode() if password else None
    )
    public = scratch / "public.pem"
    public.write_bytes(
        key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )
    return public


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _git_blob(path: Path) -> str:
    size = path.stat().st_size
    blob = hashlib.sha1(f"blob {size}\0".encode(), usedforsecurity=False)
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            blob.update(chunk)
    return blob.hexdigest()


def _listed(lines: list[str]) -> str:
    more = f" (+{len(lines) - SHOWN} more)" if len(lines) > SHOWN else ""
    return "; ".join(lines[:SHOWN]) + more
