"""Expire idle multipart uploads identified by authenticated local receipts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from lazaret_ml.runs import RunStateError, RunStore
from lazaret_ml.trust import bucket
from lazaret_ml.trust.multipart import Uploads, remote_parts


@dataclass(frozen=True)
class Result:
    run_id: str
    outcome: str
    key: str = ""

    @property
    def failed(self) -> bool:
        return self.outcome in {
            "unverified",
            "parts remain",
            "cannot read runs",
        } or self.outcome.startswith("error ")


def _expire(
    target: bucket.S3Bucket,
    uploads: Uploads,
    key: str,
    digest: str,
    cutoff: datetime,
    execute: bool,
) -> str:
    with uploads.locked(target.bucket, key, digest, part_size=None) as journal:
        if not journal.path.is_file() or journal.path.stat().st_mtime > cutoff.timestamp():
            return "skipped"
        journal.load(repair=False)
        if not journal.upload_id:
            return "skipped"
        args = {"Bucket": target.bucket, "Key": key, "UploadId": journal.upload_id}
        outcome = "gone"
        try:
            # S3 may have received parts whose receipts never reached disk.
            parts = remote_parts(target.client, target.bucket, key, journal.upload_id)
            for part in parts.values():
                modified = part.get("LastModified")
                if not isinstance(modified, datetime) or modified.tzinfo is None:
                    return "unverified"
                if modified > cutoff:
                    return "skipped"
            if not execute:
                return "would abort"
            target.client.abort_multipart_upload(**args)
            outcome = "aborted"
            if remote_parts(target.client, target.bucket, key, journal.upload_id):
                return "parts remain"
        except Exception as exc:
            if bucket.reason(exc).split(":")[0] != "NoSuchUpload":
                raise
            if not execute:
                return "would clear"
        journal.clear()
        return outcome


def cleanup_uploads(
    target: bucket.S3Bucket,
    store: RunStore,
    region: str,
    days: int,
    *,
    execute: bool = False,
    exclude: str | None = None,
    now: datetime | None = None,
) -> list[Result]:
    """Inspect only this store's checkpoints. Never enumerate uploads in the bucket."""
    if not store.keyed or not 1 <= days <= 36500:
        raise RunStateError("cleanup requires a state key and a positive retention period")
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    results: list[Result] = []
    try:
        run_ids = store.list_ids()
    except OSError:
        return [Result("", "cannot read runs")]
    for run_id in run_ids:
        if run_id == exclude:
            continue
        try:
            folder = store.path(run_id).parent
            if folder.is_symlink() or store.path(run_id).is_symlink():
                continue
            paths = set(folder.glob("s3-*.jsonl"))
            if not paths:
                continue
            run = store.load(run_id, require_mac=True)
            uploads = Uploads(store, run_id, region)
            prefix = f"{target.prefix}{run.source.repo_id}/{run.source.commit}/"
            plans = [p.plan for p in run.abandoned_publications]
            if run.publication:
                plans.append(run.publication)
            for plan in reversed(plans):
                for relative, digest in plan.objects.items():
                    key = prefix + relative
                    path = uploads.checkpoint(key)
                    if path not in paths:
                        continue
                    try:
                        outcome = (
                            "skipped"
                            if plan.created_at > cutoff
                            else _expire(target, uploads, key, digest, cutoff, execute)
                        )
                    except RunStateError:
                        # An older plan may bind this path to different bytes.
                        continue
                    except Exception as exc:
                        # Do not expose provider messages or upload IDs in reports.
                        outcome = "error " + type(exc).__name__
                    paths.remove(path)
                    results.append(Result(run_id, outcome, key))
            results.extend(Result(run_id, "unverified") for _ in paths)
        except (OSError, RunStateError, ValueError, TypeError):
            results.append(Result(run_id, "unverified"))
    return results
