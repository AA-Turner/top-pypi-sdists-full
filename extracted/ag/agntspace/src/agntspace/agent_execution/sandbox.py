"""Fail-closed source staging for the future external-agent edit profile.

The staged copy is an input boundary, not an isolation claim.  Runtime write
access remains unavailable until a Windows profile separately proves that it
cannot reach the source checkout, vault, home, credentials, loopback or other
projects.  Only caller-authorized regular files are copied here.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath

from agntspace.infra.path_security import PathEscape, confine


class SourceStageRefused(ValueError):
    def __init__(self, reason_code: str, detail: str = "") -> None:
        self.reason_code = reason_code
        self.detail = detail
        super().__init__(f"{reason_code}: {detail}" if detail else reason_code)


@dataclass(frozen=True)
class SourceStageLimits:
    max_files: int = 2_000
    max_file_bytes: int = 10 * 1024 * 1024
    max_total_bytes: int = 100 * 1024 * 1024


@dataclass(frozen=True)
class StagedSourceFile:
    path: str
    size: int
    sha256: str


@dataclass(frozen=True)
class StagedSource:
    root: Path
    source_root: Path
    execution_id: str
    attempt_id: str
    files: tuple[StagedSourceFile, ...]
    total_bytes: int


class PatchOperation(StrEnum):
    ADD = "add"
    MODIFY = "modify"
    DELETE = "delete"


class VerificationOutcome(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_RUN = "not_run"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class PatchFile:
    path: str
    operation: PatchOperation
    base_sha256: str
    content_sha256: str
    size: int


@dataclass(frozen=True)
class VerificationRecord:
    outcome: VerificationOutcome
    recipe_id: str = ""
    command_display: str = ""
    environment: str = ""
    exit_code: int | None = None
    output_sha256: str = ""
    reason_code: str = ""


@dataclass(frozen=True)
class PatchManifest:
    execution_id: str
    attempt_id: str
    files: tuple[PatchFile, ...]
    verification: VerificationRecord
    manifest_sha256: str
    total_bytes: int


_PATCH_MANIFEST_VERSION = 1


_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_SECRET_NAMES = frozenset({  # arch:deterministic — closed credential-container filename vocabulary
    ".env", ".npmrc", ".pypirc", ".netrc", "credentials.json",
    "credentials.toml", "secrets.json", "id_rsa", "id_ed25519",
})
_SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx")  # arch:deterministic — closed private-key container suffix vocabulary


def _is_reparse(path: Path, st: os.stat_result | None = None) -> bool:
    info = st or path.lstat()
    attributes = int(getattr(info, "st_file_attributes", 0) or 0)
    reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    return path.is_symlink() or bool(attributes & reparse)


def _relative_file(root: Path, raw: str) -> tuple[PurePosixPath, Path]:
    normalized = str(raw or "").replace("\\", "/").strip()
    rel = PurePosixPath(normalized)
    if (
        not normalized
        or rel.is_absolute()
        or any(part in {"", ".", ".."} for part in rel.parts)
        or any(":" in part for part in rel.parts)
    ):
        raise SourceStageRefused("source_path_invalid", normalized)
    if any(part.casefold() == ".git" for part in rel.parts):
        raise SourceStageRefused("source_git_metadata_forbidden", normalized)
    name = rel.name.casefold()
    if name in _SECRET_NAMES or name.startswith(".env.") or name.endswith(_SECRET_SUFFIXES):
        raise SourceStageRefused("source_secret_like_file", normalized)
    candidate = root.joinpath(*rel.parts)
    try:
        candidate = confine(candidate, root, root_is_resolved=True)
        if not candidate.exists():
            raise OSError("source does not exist")
    except (OSError, PathEscape) as exc:
        raise SourceStageRefused("source_path_escape", normalized) from exc
    return rel, candidate


def stage_source_files(
    *,
    source_root: Path,
    staging_parent: Path,
    execution_id: str,
    attempt_id: str,
    relative_paths: tuple[str, ...],
    limits: SourceStageLimits = SourceStageLimits(),
) -> StagedSource:
    """Copy an explicit regular-file allow-list into one fresh attempt root."""
    if not _SAFE_ID.fullmatch(execution_id) or not _SAFE_ID.fullmatch(attempt_id):
        raise SourceStageRefused("source_stage_identity_invalid")
    if not relative_paths:
        raise SourceStageRefused("source_file_allowlist_empty")
    if len(relative_paths) > limits.max_files:
        raise SourceStageRefused("source_file_limit_exceeded")
    try:
        if _is_reparse(source_root) or _is_reparse(staging_parent):
            raise SourceStageRefused("source_root_or_stage_link_forbidden")
    except OSError as exc:
        raise SourceStageRefused("source_root_unavailable") from exc
    source = source_root.resolve(strict=True)
    parent = staging_parent.resolve(strict=True)
    if not source.is_dir() or _is_reparse(source):
        raise SourceStageRefused("source_root_unsafe")
    if not parent.is_dir() or _is_reparse(parent):
        raise SourceStageRefused("source_stage_parent_unsafe")
    if source == parent or source in parent.parents or parent in source.parents:
        raise SourceStageRefused("source_stage_overlap")

    entries: list[tuple[PurePosixPath, Path, os.stat_result]] = []
    seen: set[str] = set()
    total = 0
    for raw in relative_paths:
        # Detect a case-folded duplicate before touching the filesystem. On a
        # case-sensitive host the differently-cased spelling may not exist,
        # but it is still the same unsafe destination on Windows.
        requested = str(raw or "").replace("\\", "/").strip().casefold()
        if requested in seen:
            raise SourceStageRefused("source_path_duplicate", requested)
        rel, candidate = _relative_file(source, raw)
        folded = rel.as_posix().casefold()
        seen.add(folded)
        current = source
        for part in rel.parts:
            current = current / part
            info = current.lstat()
            if _is_reparse(current, info):
                raise SourceStageRefused("source_link_forbidden", rel.as_posix())
        info = candidate.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise SourceStageRefused("source_not_regular_file", rel.as_posix())
        if info.st_size > limits.max_file_bytes:
            raise SourceStageRefused("source_file_too_large", rel.as_posix())
        total += info.st_size
        if total > limits.max_total_bytes:
            raise SourceStageRefused("source_total_too_large")
        entries.append((rel, candidate, info))

    target = parent / execution_id / attempt_id
    if target.exists():
        raise SourceStageRefused("source_stage_exists", str(target))
    target.mkdir(parents=True, exist_ok=False)
    copied: list[StagedSourceFile] = []
    try:
        for rel, candidate, before in entries:
            destination = target.joinpath(*rel.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            size = 0
            with candidate.open("rb") as reader, destination.open("xb") as writer:
                while chunk := reader.read(1024 * 1024):
                    size += len(chunk)
                    digest.update(chunk)
                    writer.write(chunk)
            after = candidate.lstat()
            if _is_reparse(candidate, after) or (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns
            ):
                raise SourceStageRefused("source_changed_during_copy", rel.as_posix())
            if size != before.st_size:
                raise SourceStageRefused("source_copy_size_mismatch", rel.as_posix())
            copied.append(StagedSourceFile(rel.as_posix(), size, digest.hexdigest()))
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return StagedSource(
        root=target,
        source_root=source,
        execution_id=execution_id,
        attempt_id=attempt_id,
        files=tuple(copied),
        total_bytes=total,
    )


def _hash_regular_file(root: Path, rel: PurePosixPath, *, max_bytes: int) -> tuple[int, str]:
    candidate = root.joinpath(*rel.parts)
    try:
        candidate = confine(candidate, root, root_is_resolved=True)
        before = candidate.lstat()
    except (OSError, PathEscape) as exc:
        raise SourceStageRefused("patch_path_unavailable", rel.as_posix()) from exc
    if _is_reparse(candidate, before) or not stat.S_ISREG(before.st_mode):
        raise SourceStageRefused("patch_file_unsafe", rel.as_posix())
    if before.st_size > max_bytes:
        raise SourceStageRefused("patch_file_too_large", rel.as_posix())
    digest = hashlib.sha256()
    size = 0
    with candidate.open("rb") as reader:
        while chunk := reader.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                raise SourceStageRefused("patch_file_too_large", rel.as_posix())
            digest.update(chunk)
    after = candidate.lstat()
    if _is_reparse(candidate, after) or (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
    ) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise SourceStageRefused("patch_changed_during_hash", rel.as_posix())
    return size, digest.hexdigest()


def build_patch_manifest(
    *,
    staged: StagedSource,
    authorized_paths: tuple[str, ...],
    verification: VerificationRecord = VerificationRecord(VerificationOutcome.NOT_RUN),
    limits: SourceStageLimits = SourceStageLimits(),
) -> PatchManifest:
    """Describe staged changes without reading any path outside its allow-list."""
    if len(authorized_paths) > limits.max_files:
        raise SourceStageRefused("patch_file_limit_exceeded")
    try:
        root_info = staged.root.lstat()
        if _is_reparse(staged.root, root_info) or not stat.S_ISDIR(root_info.st_mode):
            raise SourceStageRefused("patch_stage_root_unsafe")
        stage_root = staged.root.resolve(strict=True)
    except OSError as exc:
        raise SourceStageRefused("patch_stage_root_unavailable") from exc
    base = {item.path.casefold(): item for item in staged.files}
    paths: list[PurePosixPath] = []
    seen: set[str] = set()
    for raw in authorized_paths:
        normalized = str(raw or "").replace("\\", "/").strip()
        rel = PurePosixPath(normalized)
        if (
            not normalized
            or rel.is_absolute()
            or any(part in {"", ".", ".."} or ":" in part for part in rel.parts)
            or any(part.casefold() == ".git" for part in rel.parts)
        ):
            raise SourceStageRefused("patch_path_invalid", normalized)
        name = rel.name.casefold()
        if name in _SECRET_NAMES or name.startswith(".env.") or name.endswith(_SECRET_SUFFIXES):
            raise SourceStageRefused("patch_secret_like_file", normalized)
        folded = rel.as_posix().casefold()
        if folded in seen:
            raise SourceStageRefused("patch_path_duplicate", rel.as_posix())
        seen.add(folded)
        paths.append(rel)

    changes: list[PatchFile] = []
    total = 0
    scanned_total = 0
    for rel in sorted(paths, key=lambda item: item.as_posix().casefold()):
        path = rel.as_posix()
        prior = base.get(path.casefold())
        candidate = stage_root.joinpath(*rel.parts)
        try:
            candidate_info = candidate.lstat()
            candidate_present = True
        except FileNotFoundError:
            candidate_present = False
        if not candidate_present:
            if prior is not None:
                changes.append(PatchFile(path, PatchOperation.DELETE, prior.sha256, "", 0))
            continue
        # Classify both live and broken links consistently before confinement
        # resolves their targets and turns the refusal into a generic escape.
        if _is_reparse(candidate, candidate_info):
            raise SourceStageRefused("patch_file_unsafe", rel.as_posix())
        size, digest = _hash_regular_file(stage_root, rel, max_bytes=limits.max_file_bytes)
        scanned_total += size
        if scanned_total > limits.max_total_bytes:
            raise SourceStageRefused("patch_total_too_large")
        if prior is None:
            changes.append(PatchFile(path, PatchOperation.ADD, "", digest, size))
            total += size
        elif prior.sha256 != digest:
            changes.append(PatchFile(path, PatchOperation.MODIFY, prior.sha256, digest, size))
            total += size

    payload = _patch_manifest_payload(
        execution_id=staged.execution_id,
        attempt_id=staged.attempt_id,
        files=tuple(changes),
        verification=verification,
    )
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return PatchManifest(
        execution_id=staged.execution_id,
        attempt_id=staged.attempt_id,
        files=tuple(changes),
        verification=verification,
        manifest_sha256=hashlib.sha256(encoded).hexdigest(),
        total_bytes=total,
    )


def _patch_manifest_payload(
    *,
    execution_id: str,
    attempt_id: str,
    files: tuple[PatchFile, ...],
    verification: VerificationRecord,
) -> dict:
    return {
        "manifest_version": _PATCH_MANIFEST_VERSION,
        "attempt_id": attempt_id,
        "execution_id": execution_id,
        "files": [
            {
                "base_sha256": item.base_sha256,
                "content_sha256": item.content_sha256,
                "operation": item.operation.value,
                "path": item.path,
                "size": item.size,
            }
            for item in files
        ],
        "verification": {
            "command_display": verification.command_display,
            "environment": verification.environment,
            "exit_code": verification.exit_code,
            "outcome": verification.outcome.value,
            "output_sha256": verification.output_sha256,
            "recipe_id": verification.recipe_id,
            "reason_code": verification.reason_code,
        },
    }


def serialize_patch_manifest(manifest: PatchManifest) -> str:
    """Return canonical restart-safe JSON, refusing a forged dataclass digest."""
    payload = _patch_manifest_payload(
        execution_id=manifest.execution_id,
        attempt_id=manifest.attempt_id,
        files=manifest.files,
        verification=manifest.verification,
    )
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if hashlib.sha256(encoded).hexdigest() != manifest.manifest_sha256:
        raise SourceStageRefused("patch_manifest_digest_mismatch")
    payload["manifest_sha256"] = manifest.manifest_sha256
    payload["total_bytes"] = manifest.total_bytes
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    deserialize_patch_manifest(serialized)
    return serialized


def deserialize_patch_manifest(raw: str) -> PatchManifest:
    """Load canonical proposal JSON and verify its complete immutable identity."""
    try:
        data = json.loads(raw)
        if int(data["manifest_version"]) != _PATCH_MANIFEST_VERSION:
            raise ValueError("unsupported version")
        files = tuple(
            PatchFile(
                path=str(item["path"]),
                operation=PatchOperation(str(item["operation"])),
                base_sha256=str(item["base_sha256"]),
                content_sha256=str(item["content_sha256"]),
                size=int(item["size"]),
            )
            for item in data["files"]
        )
        verification_data = data["verification"]
        verification = VerificationRecord(
            outcome=VerificationOutcome(str(verification_data["outcome"])),
            recipe_id=str(verification_data["recipe_id"]),
            command_display=str(verification_data["command_display"]),
            environment=str(verification_data["environment"]),
            exit_code=(
                int(verification_data["exit_code"])
                if verification_data["exit_code"] is not None
                else None
            ),
            output_sha256=str(verification_data["output_sha256"]),
            reason_code=str(verification_data["reason_code"]),
        )
        manifest = PatchManifest(
            execution_id=str(data["execution_id"]),
            attempt_id=str(data["attempt_id"]),
            files=files,
            verification=verification,
            manifest_sha256=str(data["manifest_sha256"]),
            total_bytes=int(data["total_bytes"]),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SourceStageRefused("patch_manifest_malformed") from exc
    if len(files) > SourceStageLimits().max_files or manifest.total_bytes < 0:
        raise SourceStageRefused("patch_manifest_malformed")
    if not _SAFE_ID.fullmatch(manifest.execution_id) or not _SAFE_ID.fullmatch(manifest.attempt_id):
        raise SourceStageRefused("patch_manifest_malformed")
    seen: set[str] = set()
    for item in files:
        rel = PurePosixPath(item.path)
        folded = item.path.casefold()
        invalid_path = (
            not item.path
            or rel.is_absolute()
            or rel.as_posix() != item.path
            or any(part in {"", ".", ".."} or ":" in part for part in rel.parts)
            or any(part.casefold() == ".git" for part in rel.parts)
            or folded in seen
        )
        name = rel.name.casefold()
        secret_like = name in _SECRET_NAMES or name.startswith(".env.") or name.endswith(_SECRET_SUFFIXES)
        valid_hashes = (
            item.operation is PatchOperation.ADD
            and not item.base_sha256
            and bool(_SHA256.fullmatch(item.content_sha256))
            or item.operation is PatchOperation.MODIFY
            and bool(_SHA256.fullmatch(item.base_sha256))
            and bool(_SHA256.fullmatch(item.content_sha256))
            or item.operation is PatchOperation.DELETE
            and bool(_SHA256.fullmatch(item.base_sha256))
            and not item.content_sha256
            and item.size == 0
        )
        if invalid_path or secret_like or item.size < 0 or not valid_hashes:
            raise SourceStageRefused("patch_manifest_malformed")
        seen.add(folded)
    if manifest.total_bytes != sum(item.size for item in files):
        raise SourceStageRefused("patch_manifest_total_mismatch")
    canonical = _patch_manifest_payload(
        execution_id=manifest.execution_id,
        attempt_id=manifest.attempt_id,
        files=manifest.files,
        verification=manifest.verification,
    )
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if hashlib.sha256(encoded).hexdigest() != manifest.manifest_sha256:
        raise SourceStageRefused("patch_manifest_digest_mismatch")
    return manifest


def revalidate_patch_manifest(
    *,
    staged: StagedSource,
    manifest: PatchManifest,
    limits: SourceStageLimits = SourceStageLimits(),
) -> None:
    """Reject a proposal if its identity, evidence or staged content changed."""
    if manifest.execution_id != staged.execution_id or manifest.attempt_id != staged.attempt_id:
        raise SourceStageRefused("patch_manifest_identity_mismatch")
    rebuilt = build_patch_manifest(
        staged=staged,
        authorized_paths=tuple(item.path for item in manifest.files),
        verification=manifest.verification,
        limits=limits,
    )
    if rebuilt != manifest:
        raise SourceStageRefused("patch_manifest_changed")


def revalidate_live_source_base(*, source_root: Path, manifest: PatchManifest) -> None:
    """Prove the canonical source still matches every approved base identity."""
    serialize_patch_manifest(manifest)
    try:
        root_info = source_root.lstat()
        if _is_reparse(source_root, root_info) or not stat.S_ISDIR(root_info.st_mode):
            raise SourceStageRefused("patch_source_root_unsafe")
        root = source_root.resolve(strict=True)
    except OSError as exc:
        raise SourceStageRefused("patch_source_root_unavailable") from exc
    for item in manifest.files:
        rel = PurePosixPath(item.path)
        candidate = root.joinpath(*rel.parts)
        try:
            candidate.lstat()
            present = True
        except FileNotFoundError:
            present = False
        if item.operation is PatchOperation.ADD:
            if present:
                raise SourceStageRefused("patch_source_add_conflict", item.path)
            continue
        if not present:
            raise SourceStageRefused("patch_source_base_missing", item.path)
        _, digest = _hash_regular_file(
            root,
            rel,
            max_bytes=SourceStageLimits().max_file_bytes,
        )
        if digest != item.base_sha256:
            raise SourceStageRefused("patch_source_base_changed", item.path)


def patch_approval_payload(manifest: PatchManifest) -> dict:
    """Return the secret-free exact payload an owner reviews before apply."""
    return {
        "attempt_id": manifest.attempt_id,
        "execution_id": manifest.execution_id,
        "files": [
            {
                "operation": item.operation.value,
                "path": item.path,
                "size": item.size,
            }
            for item in manifest.files
        ],
        "manifest_sha256": manifest.manifest_sha256,
        "verification": {
            "outcome": manifest.verification.outcome.value,
            "reason_code": manifest.verification.reason_code,
            "recipe_id": manifest.verification.recipe_id,
        },
    }


def _remove_tree_no_follow(path: Path) -> None:
    info = path.lstat()
    if _is_reparse(path, info) or not stat.S_ISDIR(info.st_mode):
        if stat.S_ISDIR(info.st_mode):
            path.rmdir()
        else:
            path.unlink()
        return
    with os.scandir(path) as entries:
        for entry in entries:
            _remove_tree_no_follow(Path(entry.path))
    path.rmdir()


def cleanup_staged_source(*, staging_parent: Path, execution_id: str, attempt_id: str) -> bool:
    """Remove exactly one staged attempt tree without following links."""
    if not _SAFE_ID.fullmatch(execution_id) or not _SAFE_ID.fullmatch(attempt_id):
        raise SourceStageRefused("source_stage_identity_invalid")
    parent = staging_parent.resolve(strict=True)
    if not parent.is_dir() or _is_reparse(parent):
        raise SourceStageRefused("source_stage_parent_unsafe")
    execution_root = parent / execution_id
    try:
        execution_info = execution_root.lstat()
    except FileNotFoundError:
        return False
    if _is_reparse(execution_root, execution_info) or not stat.S_ISDIR(execution_info.st_mode):
        raise SourceStageRefused("source_stage_execution_root_unsafe")
    target = execution_root / attempt_id
    if not target.exists() and not target.is_symlink():
        return False
    _remove_tree_no_follow(target)
    try:
        execution_root.rmdir()
    except OSError:
        pass
    return True
