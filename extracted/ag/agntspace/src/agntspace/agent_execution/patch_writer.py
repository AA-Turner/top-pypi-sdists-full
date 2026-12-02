"""Recoverable host-side application of an already approved patch manifest.

The worker never calls this module. A coordinator must first validate durable
principal/policy approval and move the proposal to ``applying``. This writer
then accepts only base-or-desired live states and rolls forward idempotently.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from agntspace.agent_execution.sandbox import (
    PatchManifest,
    PatchOperation,
    SourceStageLimits,
    SourceStageRefused,
    StagedSource,
    revalidate_patch_manifest,
    serialize_patch_manifest,
)
from agntspace.infra.path_security import PathEscape, confine


@dataclass(frozen=True)
class AppliedPatchFile:
    path: str
    operation: str
    content_sha256: str


@dataclass(frozen=True)
class PatchApplyReceipt:
    execution_id: str
    attempt_id: str
    approval_id: str
    manifest_sha256: str
    files: tuple[AppliedPatchFile, ...]
    applied_at: str
    receipt_sha256: str


_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$")


def _is_reparse(path: Path, info: os.stat_result) -> bool:
    attributes = int(getattr(info, "st_file_attributes", 0) or 0)
    reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    return path.is_symlink() or bool(attributes & reparse)


def _hash_file(root: Path, rel: PurePosixPath) -> str:
    candidate = confine(root.joinpath(*rel.parts), root, root_is_resolved=True)
    info = candidate.lstat()
    if _is_reparse(candidate, info) or not stat.S_ISREG(info.st_mode):
        raise SourceStageRefused("patch_apply_target_unsafe", rel.as_posix())
    if info.st_size > SourceStageLimits().max_file_bytes:
        raise SourceStageRefused("patch_apply_target_too_large", rel.as_posix())
    digest = hashlib.sha256()
    with candidate.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    after = candidate.lstat()
    if _is_reparse(candidate, after) or (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
    ) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise SourceStageRefused("patch_apply_target_changed", rel.as_posix())
    return digest.hexdigest()


def _atomic_json(path: Path, payload: dict) -> None:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.unlink(missing_ok=True)
    with temporary.open("xb") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _journal_path(journal_root: Path, manifest: PatchManifest) -> Path:
    if not _SAFE_ID.fullmatch(manifest.execution_id) or not _SAFE_ID.fullmatch(manifest.attempt_id):
        raise SourceStageRefused("patch_apply_identity_invalid")
    root_info = journal_root.lstat()
    if _is_reparse(journal_root, root_info) or not stat.S_ISDIR(root_info.st_mode):
        raise SourceStageRefused("patch_journal_root_unsafe")
    root = journal_root.resolve(strict=True)
    execution_root = root / manifest.execution_id
    execution_root.mkdir(exist_ok=True)
    info = execution_root.lstat()
    if _is_reparse(execution_root, info) or not stat.S_ISDIR(info.st_mode):
        raise SourceStageRefused("patch_journal_execution_root_unsafe")
    return execution_root / f"{manifest.attempt_id}.json"


def _load_or_create_journal(
    path: Path,
    *,
    manifest: PatchManifest,
    approval_id: str,
    source_root: Path,
) -> dict:
    identity = {
        "approval_id": approval_id,
        "attempt_id": manifest.attempt_id,
        "execution_id": manifest.execution_id,
        "manifest_sha256": manifest.manifest_sha256,
        "source_root": str(source_root),
    }
    if path.exists():
        try:
            info = path.lstat()
            if _is_reparse(path, info) or not stat.S_ISREG(info.st_mode):
                raise SourceStageRefused("patch_journal_unsafe")
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            raise SourceStageRefused("patch_journal_corrupt") from exc
        if not isinstance(data, dict) or not isinstance(data.get("applied_paths"), list):
            raise SourceStageRefused("patch_journal_corrupt")
        if any(data.get(key) != value for key, value in identity.items()):
            raise SourceStageRefused("patch_journal_identity_mismatch")
        if data.get("state") not in {"applying", "applied"}:
            raise SourceStageRefused("patch_journal_corrupt")
        return data
    data = {
        **identity,
        "applied_paths": [],
        "created_at": datetime.now(UTC).isoformat(),
        "receipt": None,
        "state": "applying",
    }
    _atomic_json(path, data)
    return data


def _ensure_safe_parent(root: Path, rel: PurePosixPath) -> Path:
    current = root
    for part in rel.parts[:-1]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            current.mkdir()
            info = current.lstat()
        if _is_reparse(current, info) or not stat.S_ISDIR(info.st_mode):
            raise SourceStageRefused("patch_apply_parent_unsafe", rel.as_posix())
        try:
            confine(current, root, root_is_resolved=True)
        except PathEscape as exc:
            raise SourceStageRefused("patch_apply_parent_escape", rel.as_posix()) from exc
    return current


def _live_state(root: Path, rel: PurePosixPath, item) -> str:  # noqa: ANN001
    candidate = root.joinpath(*rel.parts)
    try:
        candidate.lstat()
        present = True
    except FileNotFoundError:
        present = False
    if not present:
        if item.operation is PatchOperation.ADD:
            return "base"
        if item.operation is PatchOperation.DELETE:
            return "desired"
        raise SourceStageRefused("patch_source_base_missing", item.path)
    digest = _hash_file(root, rel)
    if item.operation is PatchOperation.ADD:
        if digest == item.content_sha256:
            return "desired"
        raise SourceStageRefused("patch_source_add_conflict", item.path)
    if item.operation is PatchOperation.MODIFY:
        if digest == item.base_sha256:
            return "base"
        if digest == item.content_sha256:
            return "desired"
        raise SourceStageRefused("patch_source_base_changed", item.path)
    if digest == item.base_sha256:
        return "base"
    raise SourceStageRefused("patch_source_base_changed", item.path)


def _copy_atomic(
    *,
    staged_root: Path,
    source_root: Path,
    rel: PurePosixPath,
    digest: str,
    attempt_id: str,
) -> None:
    source = confine(staged_root.joinpath(*rel.parts), staged_root, root_is_resolved=True)
    destination = source_root.joinpath(*rel.parts)
    _ensure_safe_parent(source_root, rel)
    destination_mode: int | None = None
    try:
        destination_info = destination.lstat()
        if _is_reparse(destination, destination_info) or not stat.S_ISREG(destination_info.st_mode):
            raise SourceStageRefused("patch_apply_target_unsafe", rel.as_posix())
        destination_mode = stat.S_IMODE(destination_info.st_mode)
    except FileNotFoundError:
        pass
    temporary = destination.with_name(
        f".{destination.name}.agntspace-{attempt_id}-{digest[:12]}.tmp"
    )
    created = False
    try:
        if temporary.exists() or temporary.is_symlink():
            info = temporary.lstat()
            if _is_reparse(temporary, info) or not stat.S_ISREG(info.st_mode):
                raise SourceStageRefused("patch_apply_temp_conflict", rel.as_posix())
            temporary_parent = temporary.parent.resolve(strict=True)
            actual = _hash_file(temporary_parent, PurePosixPath(temporary.name))
            if actual != digest:
                raise SourceStageRefused("patch_apply_temp_conflict", rel.as_posix())
            if destination_mode is not None:
                os.chmod(temporary, destination_mode)
            os.replace(temporary, destination)
            return
        actual = hashlib.sha256()
        with source.open("rb") as reader, temporary.open("xb") as writer:
            created = True
            while chunk := reader.read(1024 * 1024):
                actual.update(chunk)
                writer.write(chunk)
            writer.flush()
            os.fsync(writer.fileno())
        if actual.hexdigest() != digest:
            raise SourceStageRefused("patch_staged_content_changed", rel.as_posix())
        if destination_mode is not None:
            os.chmod(temporary, destination_mode)
        os.replace(temporary, destination)
        created = False
    finally:
        if created:
            temporary.unlink(missing_ok=True)


def _validate_temp_slot(
    *, source_root: Path, rel: PurePosixPath, digest: str, attempt_id: str
) -> None:
    destination = source_root.joinpath(*rel.parts)
    temporary = destination.with_name(
        f".{destination.name}.agntspace-{attempt_id}-{digest[:12]}.tmp"
    )
    if not temporary.exists() and not temporary.is_symlink():
        return
    info = temporary.lstat()
    if _is_reparse(temporary, info) or not stat.S_ISREG(info.st_mode):
        raise SourceStageRefused("patch_apply_temp_conflict", rel.as_posix())
    parent = temporary.parent.resolve(strict=True)
    if _hash_file(parent, PurePosixPath(temporary.name)) != digest:
        raise SourceStageRefused("patch_apply_temp_conflict", rel.as_posix())


def _receipt(
    *, manifest: PatchManifest, approval_id: str, applied_at: str
) -> PatchApplyReceipt:
    files = tuple(
        AppliedPatchFile(item.path, item.operation.value, item.content_sha256)
        for item in manifest.files
    )
    payload = {
        "approval_id": approval_id,
        "applied_at": applied_at,
        "attempt_id": manifest.attempt_id,
        "execution_id": manifest.execution_id,
        "files": [asdict(item) for item in files],
        "manifest_sha256": manifest.manifest_sha256,
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return PatchApplyReceipt(
        manifest.execution_id,
        manifest.attempt_id,
        approval_id,
        manifest.manifest_sha256,
        files,
        applied_at,
        digest,
    )


def validate_patch_receipt(
    *,
    receipt: PatchApplyReceipt,
    manifest: PatchManifest,
    approval_id: str,
) -> None:
    """Reject a forged or partial receipt before durable completion."""
    expected = _receipt(
        manifest=manifest,
        approval_id=approval_id,
        applied_at=receipt.applied_at,
    )
    if receipt != expected:
        raise SourceStageRefused("patch_receipt_mismatch")


def apply_patch_files(
    *,
    source_root: Path,
    staged: StagedSource,
    manifest: PatchManifest,
    approval_id: str,
    journal_root: Path,
    _after_file_applied: Callable[[str], None] | None = None,
) -> PatchApplyReceipt:
    """Apply or resume one exact manifest; never overwrite a third live state."""
    if not approval_id or len(approval_id) > 200:
        raise SourceStageRefused("patch_approval_identity_invalid")
    serialize_patch_manifest(manifest)
    revalidate_patch_manifest(staged=staged, manifest=manifest)
    source_info = source_root.lstat()
    if _is_reparse(source_root, source_info) or not stat.S_ISDIR(source_info.st_mode):
        raise SourceStageRefused("patch_source_root_unsafe")
    root = source_root.resolve(strict=True)
    staged_root = staged.root.resolve(strict=True)
    journal_root_resolved = journal_root.resolve(strict=True)
    if (
        root in (staged_root, journal_root_resolved)
        or root in staged_root.parents
        or staged_root in root.parents
        or root in journal_root_resolved.parents
        or journal_root_resolved in root.parents
    ):
        raise SourceStageRefused("patch_apply_root_overlap")
    journal = _journal_path(journal_root, manifest)
    # Validate every live target before creating a journal or mutating any
    # canonical path. Recovery permits a mix of base and already-desired states.
    for item in manifest.files:
        rel = PurePosixPath(item.path)
        _live_state(root, rel, item)
        if item.operation is not PatchOperation.DELETE:
            _validate_temp_slot(
                source_root=root,
                rel=rel,
                digest=item.content_sha256,
                attempt_id=manifest.attempt_id,
            )
    data = _load_or_create_journal(
        journal,
        manifest=manifest,
        approval_id=approval_id,
        source_root=root,
    )
    if data["state"] == "applied":
        receipt_data = data.get("receipt")
        if not isinstance(receipt_data, dict):
            raise SourceStageRefused("patch_journal_corrupt")
        try:
            stored = PatchApplyReceipt(
                execution_id=str(receipt_data["execution_id"]),
                attempt_id=str(receipt_data["attempt_id"]),
                approval_id=str(receipt_data["approval_id"]),
                manifest_sha256=str(receipt_data["manifest_sha256"]),
                files=tuple(AppliedPatchFile(**item) for item in receipt_data["files"]),
                applied_at=str(receipt_data["applied_at"]),
                receipt_sha256=str(receipt_data["receipt_sha256"]),
            )
            validate_patch_receipt(
                receipt=stored,
                manifest=manifest,
                approval_id=approval_id,
            )
        except (KeyError, TypeError, ValueError, SourceStageRefused) as exc:
            raise SourceStageRefused("patch_receipt_corrupt") from exc
        return stored

    for item in manifest.files:
        rel = PurePosixPath(item.path)
        state = _live_state(root, rel, item)
        if state == "base":
            if item.operation is PatchOperation.DELETE:
                root.joinpath(*rel.parts).unlink()
            else:
                _copy_atomic(
                    staged_root=staged_root,
                    source_root=root,
                    rel=rel,
                    digest=item.content_sha256,
                    attempt_id=manifest.attempt_id,
                )
        if _live_state(root, rel, item) != "desired":
            raise SourceStageRefused("patch_apply_postcondition_failed", item.path)
        if item.path not in data["applied_paths"]:
            data["applied_paths"].append(item.path)
            _atomic_json(journal, data)
        if _after_file_applied is not None:
            _after_file_applied(item.path)

    receipt = _receipt(
        manifest=manifest,
        approval_id=approval_id,
        applied_at=datetime.now(UTC).isoformat(),
    )
    data["state"] = "applied"
    data["receipt"] = asdict(receipt)
    _atomic_json(journal, data)
    return receipt
