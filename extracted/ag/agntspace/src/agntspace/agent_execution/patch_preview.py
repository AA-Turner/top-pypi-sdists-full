"""Bounded, inert text previews for an exact staged patch manifest."""

from __future__ import annotations

import difflib
import hashlib
import os
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from agntspace.agent_execution.sandbox import (
    PatchManifest,
    PatchOperation,
    SourceStageRefused,
    StagedSource,
)
from agntspace.infra.path_security import PathEscape, confine


@dataclass(frozen=True)
class PatchPreviewLimits:
    max_file_bytes: int = 512 * 1024
    max_diff_bytes: int = 1024 * 1024
    max_diff_lines: int = 12_000
    max_diff_input_bytes: int = 256 * 1024
    max_diff_input_lines: int = 4_000


def _is_reparse(path: Path, info: os.stat_result) -> bool:
    attributes = int(getattr(info, "st_file_attributes", 0) or 0)
    reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    return path.is_symlink() or bool(attributes & reparse)


def _read_exact(root: Path, path: str, expected_sha256: str, limit: int) -> bytes:
    rel = PurePosixPath(path)
    try:
        candidate = confine(root.joinpath(*rel.parts), root, root_is_resolved=True)
        before = candidate.lstat()
    except (OSError, PathEscape) as exc:
        raise SourceStageRefused("patch_preview_file_unavailable", path) from exc
    if _is_reparse(candidate, before) or not stat.S_ISREG(before.st_mode):
        raise SourceStageRefused("patch_preview_file_unsafe", path)
    if before.st_size > limit:
        raise SourceStageRefused("patch_preview_file_too_large", path)
    content = candidate.read_bytes()
    after = candidate.lstat()
    if _is_reparse(candidate, after) or (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
    ) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise SourceStageRefused("patch_preview_file_changed", path)
    if hashlib.sha256(content).hexdigest() != expected_sha256:
        raise SourceStageRefused("patch_preview_hash_mismatch", path)
    return content


def _decode_text(content: bytes) -> str | None:
    if b"\x00" in content:
        return None
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return None


def build_patch_preview(
    *,
    source_root: Path,
    staged: StagedSource,
    manifest: PatchManifest,
    limits: PatchPreviewLimits = PatchPreviewLimits(),
) -> dict:
    """Return bounded text for escaped UI rendering or a plain-text attachment."""
    source = source_root.resolve(strict=True)
    stage = staged.root.resolve(strict=True)
    remaining_bytes = limits.max_diff_bytes
    remaining_lines = limits.max_diff_lines
    files: list[dict] = []
    truncated = False
    for item in manifest.files:
        file_info = {"path": item.path, "operation": item.operation.value, "base_sha256": item.base_sha256}
        try:
            old_bytes = b""
            new_bytes = b""
            target = source.joinpath(*PurePosixPath(item.path).parts)
            if item.operation is PatchOperation.ADD:
                if target.exists() or target.is_symlink():
                    raise SourceStageRefused("patch_source_add_conflict", item.path)
            else:
                old_bytes = _read_exact(
                    source, item.path, item.base_sha256, limits.max_file_bytes
                )
            if item.operation is not PatchOperation.DELETE:
                new_bytes = _read_exact(
                    stage, item.path, item.content_sha256, limits.max_file_bytes
                )
            old_text = _decode_text(old_bytes)
            new_text = _decode_text(new_bytes)
            if old_text is None or new_text is None:
                files.append({**file_info, "kind": "binary", "diff": "", "reason_code": "binary_preview_unavailable", "truncated": False})
                continue
            old_lines = old_text.splitlines(keepends=True)
            new_lines = new_text.splitlines(keepends=True)
            if (
                len(old_bytes) + len(new_bytes) > limits.max_diff_input_bytes
                or len(old_lines) + len(new_lines) > limits.max_diff_input_lines
            ):
                files.append({
                    **file_info,
                    "kind": "unavailable",
                    "diff": "",
                    "reason_code": "patch_preview_diff_too_complex",
                    "truncated": False,
                })
                continue
            lines = list(difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=f"a/{item.path}",
                tofile=f"b/{item.path}",
                lineterm="\n",
            ))
            accepted: list[str] = []
            file_truncated = False
            for line in lines:
                encoded_size = len(line.encode("utf-8"))
                if remaining_lines <= 0 or encoded_size > remaining_bytes:
                    file_truncated = True
                    truncated = True
                    break
                accepted.append(line)
                remaining_lines -= 1
                remaining_bytes -= encoded_size
            files.append({**file_info, "kind": "text", "diff": "".join(accepted), "reason_code": "preview_truncated" if file_truncated else "", "truncated": file_truncated})
        except SourceStageRefused as exc:
            files.append({**file_info, "kind": "unavailable", "diff": "", "reason_code": exc.reason_code, "truncated": False})
    return {
        "attempt_id": manifest.attempt_id,
        "execution_id": manifest.execution_id,
        "manifest_sha256": manifest.manifest_sha256,
        "files": files,
        "truncated": truncated,
    }
