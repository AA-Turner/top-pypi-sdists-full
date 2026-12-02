"""Fail-closed startup recovery for interrupted, owner-approved patch applies."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from agntspace.agent_execution.accounts import RuntimeAccountService
from agntspace.agent_execution.patch_workspace import revalidate_patch_workspace_binding
from agntspace.agent_execution.patch_writer import apply_patch_files
from agntspace.agent_execution.store import AgentExecutionStore


@dataclass(frozen=True)
class PatchRecoveryFailure:
    attempt_id: str
    reason_code: str


@dataclass(frozen=True)
class PatchRecoveryReport:
    recovered_attempt_ids: tuple[str, ...]
    failures: tuple[PatchRecoveryFailure, ...]


class PatchApplyRecoveryService:
    """Resume only previously-started applies with intact durable authority."""

    def __init__(
        self,
        *,
        store: AgentExecutionStore,
        accounts: RuntimeAccountService,
        vault_dir: Path,
        owner: str,
        codex_path: Path | None = None,
        lease_seconds: int = 60,
    ) -> None:
        if not owner.strip() or lease_seconds < 1:
            raise ValueError("owner and positive lease_seconds are required")
        self._store = store
        self._accounts = accounts
        self._vault_dir = vault_dir
        self._owner = owner
        self._codex_path = codex_path
        self._lease_seconds = lease_seconds

    async def reconcile_startup(self) -> PatchRecoveryReport:
        recovered: list[str] = []
        failures: list[PatchRecoveryFailure] = []
        for attempt_id, approval_id in await self._store.expired_patch_applies():
            try:
                manifest = await self._store.load_patch_manifest(attempt_id)
                binding = await self._store.load_patch_workspace(attempt_id)
                if manifest is None:
                    raise RuntimeError("patch_manifest_not_found")
                if binding is None:
                    raise RuntimeError("patch_workspace_not_bound")
                account = await self._accounts.get(binding.runtime_backend)
                if account is None:
                    raise RuntimeError("patch_runtime_account_not_found")
                staged = revalidate_patch_workspace_binding(
                    binding=binding,
                    manifest=manifest,
                    account=account,
                    vault_dir=self._vault_dir,
                    codex_path=self._codex_path,
                )
                lease = await self._store.begin_patch_apply(
                    attempt_id=attempt_id,
                    approval_id=approval_id,
                    owner=self._owner,
                    lease_seconds=self._lease_seconds,
                )
                if lease is None:
                    continue
                receipt = apply_patch_files(
                    source_root=binding.source_root,
                    staged=staged,
                    manifest=lease.manifest,
                    approval_id=lease.approval_id,
                    journal_root=binding.journal_root,
                )
                await self._store.complete_patch_apply(lease, receipt)
                recovered.append(attempt_id)
            except Exception as exc:  # noqa: BLE001 - one corrupt proposal must not block boot
                reason = getattr(exc, "reason_code", "") or str(exc) or type(exc).__name__
                failures.append(PatchRecoveryFailure(attempt_id, reason))
        return PatchRecoveryReport(tuple(recovered), tuple(failures))
