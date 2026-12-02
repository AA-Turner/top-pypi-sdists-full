"""Durable, host-qualified ownership of a staged patch workspace.

Bindings are internal recovery metadata.  They contain no credentials, but are
accepted only while the exact persisted Windows isolation evidence still
matches this host, runtime executable, vault, and profile.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from agntspace.agent_execution.accounts import AccountStatus, RuntimeAccount
from agntspace.agent_execution.isolation_qualification import (
    QUALIFIED_EDIT_PROFILE,
    QUALIFIED_PROFILE,
    persisted_edit_qualification_matches,
)
from agntspace.agent_execution.sandbox import (
    PatchManifest,
    SourceStageRefused,
    StagedSource,
    StagedSourceFile,
    revalidate_patch_manifest,
)

_BINDING_SCHEMA = 2


@dataclass(frozen=True)
class PatchWorkspaceBinding:
    schema_version: int
    execution_id: str
    attempt_id: str
    source_root: Path
    staged_root: Path
    journal_root: Path
    files: tuple[StagedSourceFile, ...]
    total_bytes: int
    runtime_backend: str
    runtime_profile: str
    account_generation: int
    qualification_sha256: str

    def staged_source(self) -> StagedSource:
        return StagedSource(
            root=self.staged_root,
            source_root=self.source_root,
            execution_id=self.execution_id,
            attempt_id=self.attempt_id,
            files=self.files,
            total_bytes=self.total_bytes,
        )


def _is_reparse(path: Path, info: os.stat_result) -> bool:
    attributes = int(getattr(info, "st_file_attributes", 0) or 0)
    reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    return path.is_symlink() or bool(attributes & reparse)


def _safe_root(path: Path, reason: str) -> Path:
    if not path.is_absolute():
        raise SourceStageRefused(reason)
    try:
        info = path.lstat()
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise SourceStageRefused(reason) from exc
    if _is_reparse(path, info) or not stat.S_ISDIR(info.st_mode) or resolved != path:
        raise SourceStageRefused(reason)
    return resolved


def _qualification_digest(account: RuntimeAccount) -> str:
    return hashlib.sha256(account.readiness_evidence.encode("utf-8")).hexdigest()


def _validate_roots(binding: PatchWorkspaceBinding) -> None:
    source = _safe_root(binding.source_root, "patch_workspace_source_unsafe")
    staged = _safe_root(binding.staged_root, "patch_workspace_stage_unsafe")
    journal = _safe_root(binding.journal_root, "patch_workspace_journal_unsafe")
    roots = (source, staged, journal)
    for index, left in enumerate(roots):
        for right in roots[index + 1 :]:
            if left == right or left in right.parents or right in left.parents:
                raise SourceStageRefused("patch_workspace_root_overlap")
    if staged.name != binding.attempt_id or staged.parent.name != binding.execution_id:
        raise SourceStageRefused("patch_workspace_stage_identity_mismatch")


def create_patch_workspace_binding(
    *,
    staged: StagedSource,
    manifest: PatchManifest,
    journal_root: Path,
    account: RuntimeAccount,
    vault_dir: Path,
    codex_path: Path | None = None,
) -> PatchWorkspaceBinding:
    """Bind exact recovery roots to current hostile-canary evidence."""
    if (
        account.status is not AccountStatus.READY
        or account.runtime_profile != QUALIFIED_PROFILE
        or not persisted_edit_qualification_matches(
            account, vault_dir=vault_dir, codex_path=codex_path
        )
    ):
        raise SourceStageRefused("patch_workspace_isolation_not_qualified")
    binding = PatchWorkspaceBinding(
        schema_version=_BINDING_SCHEMA,
        execution_id=staged.execution_id,
        attempt_id=staged.attempt_id,
        source_root=staged.source_root,
        staged_root=staged.root,
        journal_root=journal_root,
        files=staged.files,
        total_bytes=staged.total_bytes,
        runtime_backend=account.backend,
        runtime_profile=QUALIFIED_EDIT_PROFILE,
        account_generation=account.generation,
        qualification_sha256=_qualification_digest(account),
    )
    _validate_roots(binding)
    revalidate_patch_manifest(staged=binding.staged_source(), manifest=manifest)
    return binding


def serialize_patch_workspace_binding(binding: PatchWorkspaceBinding) -> str:
    payload = {
        "account_generation": binding.account_generation,
        "attempt_id": binding.attempt_id,
        "execution_id": binding.execution_id,
        "files": [asdict(item) for item in binding.files],
        "journal_root": str(binding.journal_root),
        "qualification_sha256": binding.qualification_sha256,
        "runtime_backend": binding.runtime_backend,
        "runtime_profile": binding.runtime_profile,
        "schema_version": binding.schema_version,
        "source_root": str(binding.source_root),
        "staged_root": str(binding.staged_root),
        "total_bytes": binding.total_bytes,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def deserialize_patch_workspace_binding(raw: str) -> PatchWorkspaceBinding:
    try:
        payload: dict[str, Any] = json.loads(raw)
        required = {
            "account_generation", "attempt_id", "execution_id", "files",
            "journal_root", "qualification_sha256", "runtime_backend", "runtime_profile",
            "schema_version", "source_root", "staged_root", "total_bytes",
        }
        if set(payload) != required or payload["schema_version"] != _BINDING_SCHEMA:
            raise ValueError
        files = tuple(StagedSourceFile(**item) for item in payload["files"])
        binding = PatchWorkspaceBinding(
            schema_version=int(payload["schema_version"]),
            execution_id=str(payload["execution_id"]),
            attempt_id=str(payload["attempt_id"]),
            source_root=Path(str(payload["source_root"])),
            staged_root=Path(str(payload["staged_root"])),
            journal_root=Path(str(payload["journal_root"])),
            files=files,
            total_bytes=int(payload["total_bytes"]),
            runtime_backend=str(payload["runtime_backend"]),
            runtime_profile=str(payload["runtime_profile"]),
            account_generation=int(payload["account_generation"]),
            qualification_sha256=str(payload["qualification_sha256"]),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SourceStageRefused("patch_workspace_binding_corrupt") from exc
    return binding


def revalidate_patch_workspace_binding(
    *,
    binding: PatchWorkspaceBinding,
    manifest: PatchManifest,
    account: RuntimeAccount,
    vault_dir: Path,
    codex_path: Path | None = None,
) -> StagedSource:
    """Reconstruct recovery state only while every durable binding still holds."""
    if (
        binding.execution_id != manifest.execution_id
        or binding.attempt_id != manifest.attempt_id
        or binding.runtime_profile != QUALIFIED_EDIT_PROFILE
        or account.backend != binding.runtime_backend
        or account.status is not AccountStatus.READY
        or account.runtime_profile != QUALIFIED_PROFILE
        or account.generation != binding.account_generation
        or _qualification_digest(account) != binding.qualification_sha256
        or not persisted_edit_qualification_matches(
            account, vault_dir=vault_dir, codex_path=codex_path
        )
    ):
        raise SourceStageRefused("patch_workspace_binding_stale")
    _validate_roots(binding)
    staged = binding.staged_source()
    revalidate_patch_manifest(staged=staged, manifest=manifest)
    return staged
