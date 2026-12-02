"""Durable authorization for one attempt-specific staged editing workspace."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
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
    SourceStageRefused,
    StagedSource,
    StagedSourceFile,
    VerificationOutcome,
    VerificationRecord,
)

_SCHEMA = 2
_LOG = logging.getLogger(__name__)
_SAFE_REASON = re.compile(r"[a-z][a-z0-9_]{0,79}\Z")


@dataclass(frozen=True)
class EditWorkspaceBinding:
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
    verification_recipe_id: str

    @property
    def authorized_paths(self) -> tuple[str, ...]:
        return tuple(item.path for item in self.files)

    def staged_source(self) -> StagedSource:
        return StagedSource(
            self.staged_root,
            self.source_root,
            self.execution_id,
            self.attempt_id,
            self.files,
            self.total_bytes,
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
    if resolved != path or _is_reparse(path, info) or not stat.S_ISDIR(info.st_mode):
        raise SourceStageRefused(reason)
    return resolved


def _validate_roots(binding: EditWorkspaceBinding) -> None:
    roots = (
        _safe_root(binding.source_root, "edit_workspace_source_unsafe"),
        _safe_root(binding.staged_root, "edit_workspace_stage_unsafe"),
        _safe_root(binding.journal_root, "edit_workspace_journal_unsafe"),
    )
    for index, left in enumerate(roots):
        for right in roots[index + 1 :]:
            if left == right or left in right.parents or right in left.parents:
                raise SourceStageRefused("edit_workspace_root_overlap")
    if binding.staged_root.name != binding.attempt_id or binding.staged_root.parent.name != binding.execution_id:
        raise SourceStageRefused("edit_workspace_stage_identity_mismatch")


def _evidence_digest(account: RuntimeAccount) -> str:
    return hashlib.sha256(account.readiness_evidence.encode("utf-8")).hexdigest()


def create_edit_workspace_binding(
    *,
    staged: StagedSource,
    journal_root: Path,
    account: RuntimeAccount,
    vault_dir: Path,
    codex_path: Path | None = None,
    verification_recipe_id: str = "none",
) -> EditWorkspaceBinding:
    if verification_recipe_id not in {"none", "auto-safe-syntax"}:
        raise SourceStageRefused("test_recipe_identity_invalid")
    if (
        account.status is not AccountStatus.READY
        or account.runtime_profile != QUALIFIED_PROFILE
        or not persisted_edit_qualification_matches(
            account, vault_dir=vault_dir, codex_path=codex_path
        )
    ):
        raise SourceStageRefused("edit_workspace_isolation_not_qualified")
    binding = EditWorkspaceBinding(
        _SCHEMA,
        staged.execution_id,
        staged.attempt_id,
        staged.source_root,
        staged.root,
        journal_root,
        staged.files,
        staged.total_bytes,
        account.backend,
        QUALIFIED_EDIT_PROFILE,
        account.generation,
        _evidence_digest(account),
        verification_recipe_id,
    )
    _validate_roots(binding)
    return binding


def serialize_edit_workspace(binding: EditWorkspaceBinding) -> str:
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
        "verification_recipe_id": binding.verification_recipe_id,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def deserialize_edit_workspace(raw: str) -> EditWorkspaceBinding:
    try:
        data: dict[str, Any] = json.loads(raw)
        version = int(data["schema_version"])
        expected = {
            "account_generation", "attempt_id", "execution_id", "files",
            "journal_root", "qualification_sha256", "runtime_backend",
            "runtime_profile", "schema_version", "source_root", "staged_root",
            "total_bytes",
        }
        if version == _SCHEMA:
            expected.add("verification_recipe_id")
        elif version != 1:
            raise ValueError
        if set(data) != expected:
            raise ValueError
        binding = EditWorkspaceBinding(
            schema_version=version,
            execution_id=str(data["execution_id"]),
            attempt_id=str(data["attempt_id"]),
            source_root=Path(str(data["source_root"])),
            staged_root=Path(str(data["staged_root"])),
            journal_root=Path(str(data["journal_root"])),
            files=tuple(StagedSourceFile(**item) for item in data["files"]),
            total_bytes=int(data["total_bytes"]),
            runtime_backend=str(data["runtime_backend"]),
            runtime_profile=str(data["runtime_profile"]),
            account_generation=int(data["account_generation"]),
            qualification_sha256=str(data["qualification_sha256"]),
            verification_recipe_id=str(data.get("verification_recipe_id") or "none"),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SourceStageRefused("edit_workspace_binding_corrupt") from exc
    if (
        binding.total_bytes < 0
        or binding.total_bytes != sum(item.size for item in binding.files)
        or len({item.path.casefold() for item in binding.files}) != len(binding.files)
    ):
        raise SourceStageRefused("edit_workspace_binding_corrupt")
    return binding


def revalidate_edit_workspace(
    *,
    binding: EditWorkspaceBinding,
    account: RuntimeAccount,
    vault_dir: Path,
    codex_path: Path | None = None,
) -> StagedSource:
    if (
        binding.runtime_profile != QUALIFIED_EDIT_PROFILE
        or account.backend != binding.runtime_backend
        or account.status is not AccountStatus.READY
        or account.runtime_profile != QUALIFIED_PROFILE
        or account.generation != binding.account_generation
        or _evidence_digest(account) != binding.qualification_sha256
        or not persisted_edit_qualification_matches(
            account, vault_dir=vault_dir, codex_path=codex_path
        )
    ):
        raise SourceStageRefused("edit_workspace_binding_stale")
    _validate_roots(binding)
    return binding.staged_source()


async def finalize_edit_workspace_proposal(
    *,
    store: Any,
    accounts: Any,
    attempt_id: str,
    vault_dir: Path,
) -> bool:
    """Freeze a proposal or durably expose why the owner must retry."""
    try:
        return await _finalize_edit_workspace_proposal(
            store=store, accounts=accounts, attempt_id=attempt_id, vault_dir=vault_dir
        )
    except Exception as exc:
        raw = str(getattr(exc, "reason_code", "") or str(exc))
        reason = raw if _SAFE_REASON.fullmatch(raw) else "patch_preparation_failed"
        try:
            await store.record_edit_workspace_failure(attempt_id, reason)
        except Exception:  # noqa: BLE001 - preserve the original preparation failure
            _LOG.exception("Could not persist patch preparation failure for %s", attempt_id)
        raise


async def _finalize_edit_workspace_proposal(
    *,
    store: Any,
    accounts: Any,
    attempt_id: str,
    vault_dir: Path,
) -> bool:
    """Freeze staged edits into one immutable proposal after runtime completion."""
    from agntspace.agent_execution.patch_workspace import create_patch_workspace_binding
    from agntspace.agent_execution.sandbox import build_patch_manifest
    from agntspace.agent_execution.sandbox_runner import (
        run_qualified_codex_test_recipe,
        verification_recipe_for_files,
    )

    binding = await store.load_edit_workspace(attempt_id)
    if binding is None:
        return False
    account = await accounts.get(binding.runtime_backend)
    if account is None:
        raise SourceStageRefused("edit_workspace_runtime_account_missing")
    staged = revalidate_edit_workspace(
        binding=binding,
        account=account,
        vault_dir=vault_dir,
    )
    preliminary = build_patch_manifest(
        staged=staged,
        authorized_paths=binding.authorized_paths,
    )
    existing_manifest = await store.load_patch_manifest(attempt_id)
    if existing_manifest is not None:
        # The verifier's output is not necessarily byte-for-byte repeatable.
        # After a crash past manifest persistence, keep its exact frozen
        # evidence and prove the staged bytes still describe that proposal.
        manifest = build_patch_manifest(
            staged=staged,
            authorized_paths=binding.authorized_paths,
            verification=existing_manifest.verification,
        )
        if manifest.manifest_sha256 != existing_manifest.manifest_sha256:
            raise SourceStageRefused("patch_manifest_replay_mismatch")
        patch_binding = create_patch_workspace_binding(
            staged=staged,
            manifest=existing_manifest,
            journal_root=binding.journal_root,
            account=account,
            vault_dir=vault_dir,
        )
        await store.bind_patch_workspace(
            attempt_id=attempt_id,
            binding=patch_binding,
        )
        await store.finalize_edit_workspace(attempt_id)
        return True
    changed_files = tuple(
        item.path for item in preliminary.files if item.operation.value != "delete"
    )
    recipe = verification_recipe_for_files(
        binding.verification_recipe_id,
        changed_files,
    )
    verification = VerificationRecord(
        VerificationOutcome.NOT_RUN,
        reason_code=(
            "verification_recipe_not_applicable"
            if binding.verification_recipe_id != "none" and recipe is None
            else ""
        ),
    )
    if preliminary.files and recipe is not None:
        discovered = shutil.which("codex")
        if not discovered:
            raise SourceStageRefused("codex_runtime_not_found")
        verification = await run_qualified_codex_test_recipe(
            staged=staged,
            recipe=recipe,
            account=account,
            vault_dir=vault_dir,
            codex_path=Path(discovered),
        )
    manifest = (
        build_patch_manifest(
            staged=staged,
            authorized_paths=binding.authorized_paths,
            verification=verification,
        )
        if preliminary.files
        else preliminary
    )
    if manifest.files:
        await store.save_patch_manifest(manifest)
        patch_binding = create_patch_workspace_binding(
            staged=staged,
            manifest=manifest,
            journal_root=binding.journal_root,
            account=account,
            vault_dir=vault_dir,
        )
        await store.bind_patch_workspace(
            attempt_id=attempt_id,
            binding=patch_binding,
        )
    await store.finalize_edit_workspace(attempt_id)
    return bool(manifest.files)


@dataclass(frozen=True)
class EditWorkspaceRecoveryFailure:
    attempt_id: str
    reason_code: str


@dataclass(frozen=True)
class EditWorkspaceRecoveryReport:
    proposed_attempt_ids: tuple[str, ...]
    no_change_attempt_ids: tuple[str, ...]
    failures: tuple[EditWorkspaceRecoveryFailure, ...]


async def reconcile_completed_edit_workspaces(
    *,
    store: Any,
    accounts: Any,
    vault_dir: Path,
) -> EditWorkspaceRecoveryReport:
    """Recover the crash window after completion but before proposal freeze."""
    proposed: list[str] = []
    no_change: list[str] = []
    failures: list[EditWorkspaceRecoveryFailure] = []
    for attempt_id in await store.pending_edit_workspace_attempt_ids():
        try:
            changed = await finalize_edit_workspace_proposal(
                store=store,
                accounts=accounts,
                attempt_id=attempt_id,
                vault_dir=vault_dir,
            )
            (proposed if changed else no_change).append(attempt_id)
        except Exception as exc:  # noqa: BLE001 - one stale workspace must not block boot
            reason = getattr(exc, "reason_code", "") or str(exc) or type(exc).__name__
            failures.append(EditWorkspaceRecoveryFailure(attempt_id, reason))
    return EditWorkspaceRecoveryReport(
        tuple(proposed),
        tuple(no_change),
        tuple(failures),
    )
