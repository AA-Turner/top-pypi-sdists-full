"""Fail-closed admission for user-started external runtime attempts."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass

from agntspace.agent_execution.accounts import AccountStatus, RuntimeAccount
from agntspace.agent_execution.context import (
    ContextCandidate,
    ContextSnapshot,
    build_context_snapshot,
)
from agntspace.agent_execution.models import ExecutionRequest, RuntimeCapabilities
from agntspace.agent_execution.policy import PolicyEffect, compile_effective_policy


class ExecutionAdmissionDenied(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


@dataclass(frozen=True)
class PreparedAdmission:
    request: ExecutionRequest
    context_snapshot: ContextSnapshot


def require_cloud_vault_read(contract, *, backend: str) -> None:  # noqa: ANN001
    """Require an unconditional vault-read grant before exporting vault context.

    Subscription runtimes execute locally but send their prompt to the vendor's
    cloud. Pre-shared context has no later tool callback at which to pause for
    confirmation, so a confirmation-required rule must fail closed here.
    """
    try:
        result = contract.check("read_vault", integration=f"runtime:{backend}")
    except Exception as exc:
        raise ExecutionAdmissionDenied("contract_unreadable") from exc
    if not result.allowed:
        raise ExecutionAdmissionDenied("project_memory_contract_blocked")
    if result.requires_confirmation:
        raise ExecutionAdmissionDenied("project_memory_confirmation_required")


def parse_runtime_target(target_id: str) -> tuple[str, str, str]:
    parts = target_id.strip().split(":", 3)
    if len(parts) != 4 or parts[0] != "runtime" or not all(parts[1:]):
        raise ExecutionAdmissionDenied("invalid_runtime_target")
    return parts[1].lower(), parts[2], parts[3]


def policy_revision_for(contract, *, backend: str, target_id: str) -> str:  # noqa: ANN001
    """Return the contract-bound revision used by admission and live tools."""
    try:
        rules = asdict(contract.rules)
    except Exception as exc:
        raise ExecutionAdmissionDenied("contract_unreadable") from exc
    canonical = json.dumps(
        {"rules": rules, "backend": backend, "target_id": target_id},
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return f"policy-{hashlib.sha256(canonical.encode('utf-8')).hexdigest()}"


def prepare_instruction_only_request(
    *,
    target_id: str,
    account: RuntimeAccount | None,
    contract,  # noqa: ANN001
    principal_id: str,
    project_id: str,
    instruction: str,
    request_id: str,
    conversation_id: str = "",
    ui_label: str = "",
    execution_id: str = "",
    parent_attempt_id: str = "",
    runtime_capabilities: RuntimeCapabilities | None = None,
    requested_operations: tuple[str, ...] = (),
    principal_grants: frozenset[str] = frozenset(),
    project_grants: frozenset[str] = frozenset(),
) -> ExecutionRequest:
    return prepare_instruction_only_admission(
        target_id=target_id, account=account, contract=contract,
        principal_id=principal_id, project_id=project_id, instruction=instruction,
        request_id=request_id, conversation_id=conversation_id, ui_label=ui_label,
        execution_id=execution_id, parent_attempt_id=parent_attempt_id,
        runtime_capabilities=runtime_capabilities,
        requested_operations=requested_operations,
        principal_grants=principal_grants,
        project_grants=project_grants,
    ).request


def prepare_instruction_only_admission(
    *, target_id: str, account: RuntimeAccount | None, contract,
    principal_id: str, project_id: str, instruction: str, request_id: str,
    conversation_id: str = "", ui_label: str = "", execution_id: str = "",
    parent_attempt_id: str = "",
    context_candidates: list[ContextCandidate] | None = None,
    allowed_context_categories: frozenset[str] = frozenset(),
    runtime_capabilities: RuntimeCapabilities | None = None,
    requested_operations: tuple[str, ...] = (),
    principal_grants: frozenset[str] = frozenset(),
    project_grants: frozenset[str] = frozenset(),
) -> PreparedAdmission:
    """Compile a fresh no-memory/no-tool request from server-owned evidence."""
    backend, runtime_id, model = parse_runtime_target(target_id)
    instruction = instruction.strip()
    project_id = project_id.strip()
    request_id = request_id.strip()
    if not instruction:
        raise ExecutionAdmissionDenied("instruction_required")
    if not project_id:
        raise ExecutionAdmissionDenied("project_required")
    if not request_id or len(request_id) > 160:
        raise ExecutionAdmissionDenied("invalid_request_id")
    if account is None or account.backend != backend:
        raise ExecutionAdmissionDenied("runtime_account_not_connected")
    if account.status != AccountStatus.READY:
        raise ExecutionAdmissionDenied(account.reason_code or "runtime_account_not_ready")
    if account.runtime_id != runtime_id:
        raise ExecutionAdmissionDenied("runtime_identity_changed")
    if account.model != model:
        raise ExecutionAdmissionDenied("runtime_model_changed")
    if getattr(contract.rules, "privacy_mode", "cloud") == "local":
        raise ExecutionAdmissionDenied("privacy_local_only")
    try:
        contract_result = contract.check("delegate_task", integration=f"runtime:{backend}")
    except Exception as exc:
        raise ExecutionAdmissionDenied("contract_unreadable") from exc
    if not contract_result.allowed:
        raise ExecutionAdmissionDenied("contract_blocked")
    if "memory" in allowed_context_categories and context_candidates:
        require_cloud_vault_read(contract, backend=backend)

    policy_revision = policy_revision_for(contract, backend=backend, target_id=target_id)
    allowed_operations: tuple[str, ...] = ()
    if requested_operations:
        if runtime_capabilities is None or runtime_capabilities.backend != backend:
            raise ExecutionAdmissionDenied("runtime_capabilities_unavailable")
        effective_policy = compile_effective_policy(
            revision=policy_revision,
            principal_id=principal_id,
            project_id=project_id,
            runtime=runtime_capabilities,
            requested_operations=requested_operations,
            principal_grants=principal_grants,
            project_grants=project_grants,
            contract=contract,
        )
        refused = next(
            (
                decision for decision in effective_policy.decisions
                if decision.effect == PolicyEffect.BLOCK
            ),
            None,
        )
        if refused is not None:
            raise ExecutionAdmissionDenied(f"operation_{refused.reason_code}")
        allowed_operations = effective_policy.allowed_operations
        confirmation_operations = tuple(
            decision.operation
            for decision in effective_policy.decisions
            if decision.effect == PolicyEffect.CONFIRM
        )
    else:
        confirmation_operations = ()
    snapshot = build_context_snapshot(
        recipient=backend,
        project_id=project_id,
        policy_revision=policy_revision,
        candidates=context_candidates or [],
        contract=contract,
        recipient_is_cloud=True,
        allowed_categories=allowed_context_categories,
    )
    namespace = uuid.UUID("fbe76289-7423-4dde-943e-97eb140bb156")
    attempt_id = f"attempt-{uuid.uuid5(namespace, f'{principal_id}:{request_id}')}"
    resolved_execution_id = execution_id or (
        f"execution-{uuid.uuid5(namespace, f'{principal_id}:execution:{request_id}')}"
    )
    metadata = {
        "target_id": target_id,
        "requested_model": model,
        "billing": account.billing.value,
        # The isolated vendor process is on this machine, but inference is
        # remote. Location reports where user context is processed.
        "execution_location": "cloud",
        "call_kind": "subscription_agent",
        "ui_label": ui_label.strip()[:120] or f"{backend} agent",
        "conversation_id": conversation_id.strip()[:160],
        "context_mode": "shared_memory" if snapshot.excerpts else "instruction_only",
        "context_excerpt_count": len(snapshot.excerpts),
        "scoped_tools_enabled": bool(allowed_operations),
        "confirmation_operations": confirmation_operations,
        "runtime_account_generation": account.generation,
    }
    request = ExecutionRequest(
        execution_id=resolved_execution_id,
        attempt_id=attempt_id,
        idempotency_key=f"agent-execution:{principal_id}:{request_id}",
        principal_id=principal_id,
        project_id=project_id,
        instruction=instruction,
        context_snapshot_ref=snapshot.snapshot_id,
        policy_revision=policy_revision,
        allowed_operations=allowed_operations,
        parent_call_id=parent_attempt_id,
        metadata=metadata,
        context_payload=tuple(
            (excerpt.source, excerpt.content, excerpt.content_sha256)
            for excerpt in snapshot.excerpts
        ),
    )
    return PreparedAdmission(request=request, context_snapshot=snapshot)

