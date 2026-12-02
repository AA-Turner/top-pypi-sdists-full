"""Fail-closed activation of previously qualified external runtimes."""

from __future__ import annotations

import logging
import platform
from pathlib import Path

from agntspace.agent_execution.accounts import (
    AccountObservation,
    AccountStatus,
    RuntimeAccountService,
)
from agntspace.agent_execution.backends.claude_code import ClaudeCodeAdapterUnavailable
from agntspace.agent_execution.backends.claude_code_transport import (
    build_qualified_claude_code_backend,
)
from agntspace.agent_execution.backends.codex import CodexAdapterUnavailable
from agntspace.agent_execution.backends.codex_transport import (
    build_qualified_codex_backend,
)
from agntspace.agent_execution.claude_code_isolation import (
    persisted_claude_code_qualification_matches,
)
from agntspace.agent_execution.isolation_qualification import (
    persisted_edit_qualification_matches,
    persisted_qualification_matches,
)
from agntspace.agent_execution.service import AgentExecutionService

log = logging.getLogger(__name__)


async def activate_qualified_runtimes(
    service: AgentExecutionService,
    accounts: RuntimeAccountService,
    credential_store,  # noqa: ANN001
    *,
    profiles_root: Path,
    machine: str | None = None,
    tool_session_factory=None,  # noqa: ANN001
    supported_operations: tuple[str, ...] = (),
    enabled_backends: tuple[str, ...] = ("codex",),
    claude_probe_script: Path | None = None,
) -> tuple[str, ...]:
    """Register only runtimes whose persisted account still passes all gates.

    Activation constructs a transport but performs no provider request.  The
    first capability inspection initializes the vendor process.  A rejected or
    absent account leaves native/API/local behavior untouched.
    """
    activated: list[str] = []
    resolved_machine = machine or platform.node() or "owner-node"

    enabled = set(enabled_backends)
    codex_account = await accounts.get("codex") if "codex" in enabled else None
    if codex_account is not None:
        if (
            codex_account.status == AccountStatus.READY
            and not persisted_qualification_matches(
                codex_account, vault_dir=profiles_root.parent
            )
        ):
            log.info("Codex runtime remains unavailable: persisted isolation evidence is stale")
            await accounts.record_observation(AccountObservation(
                backend=codex_account.backend, account_ref=codex_account.account_ref,
                runtime_id="", runtime_version="", runtime_profile="",
                identity_verified=True,
                inference_verified=bool(codex_account.verified_at and codex_account.model),
                billing=codex_account.billing,
                entitlement_status=codex_account.entitlement_status,
                quota=codex_account.quota,
                evidence="persisted-isolation-evidence-stale",
                reason_code="isolation_evidence_stale", model=codex_account.model,
            ))
        else:
            operations = supported_operations
            if any(op.startswith("workspace:") for op in operations) and not persisted_edit_qualification_matches(
                codex_account, vault_dir=profiles_root.parent
            ):
                operations = tuple(op for op in operations if not op.startswith("workspace:"))
            try:
                backend = build_qualified_codex_backend(
                    codex_account,
                    credential_store,
                    profile_home=profiles_root.resolve() / "codex",
                    machine=resolved_machine,
                    tool_session_factory=tool_session_factory,
                    supported_operations=operations,
                )
            except CodexAdapterUnavailable as exc:
                log.info("Codex runtime remains unavailable: %s", str(exc))
            else:
                if service.register(backend):
                    activated.append(backend.backend_id)
                else:
                    close = getattr(backend, "close", None)
                    if close is not None:
                        await close()

    claude_account = (
        await accounts.get("claude_code") if "claude_code" in enabled else None
    )
    if claude_account is not None:
        if (
            claude_account.status == AccountStatus.READY
            and (
                claude_probe_script is None
                or not persisted_claude_code_qualification_matches(
                    claude_account,
                    vault_dir=profiles_root.parent,
                    probe_script=claude_probe_script,
                )
            )
        ):
            log.info("Claude Code runtime remains unavailable: persisted isolation evidence is stale")
            await accounts.record_observation(AccountObservation(
                backend=claude_account.backend,
                account_ref=claude_account.account_ref,
                runtime_id=claude_account.runtime_id,
                runtime_version=claude_account.runtime_version,
                runtime_profile="",
                identity_verified=True,
                inference_verified=bool(claude_account.verified_at and claude_account.model),
                billing=claude_account.billing,
                entitlement_status=claude_account.entitlement_status,
                quota=claude_account.quota,
                evidence="persisted-isolation-evidence-stale",
                reason_code="isolation_evidence_stale",
                model=claude_account.model,
            ))
        else:
            try:
                claude_backend = build_qualified_claude_code_backend(
                    claude_account,
                    profile_home=profiles_root.resolve() / "claude-code",
                    machine=resolved_machine,
                )
            except ClaudeCodeAdapterUnavailable as exc:
                log.info("Claude Code runtime remains unavailable: %s", str(exc))
            else:
                if service.register(claude_backend):
                    activated.append(claude_backend.backend_id)
                else:
                    close = getattr(claude_backend, "close", None)
                    if close is not None:
                        await close()
    return tuple(activated)
