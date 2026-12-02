"""Effective external-runtime policy: strict intersection, unknown-deny."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from agntspace.agent_execution.models import RuntimeCapabilities


class PolicyEffect(StrEnum):
    ALLOW = "allow"
    CONFIRM = "confirm"
    BLOCK = "block"


@dataclass(frozen=True)
class OperationDecision:
    operation: str
    contract_action: str
    effect: PolicyEffect
    reason_code: str


@dataclass(frozen=True)
class EffectivePolicy:
    revision: str
    principal_id: str
    project_id: str
    runtime_backend: str
    decisions: tuple[OperationDecision, ...]

    @property
    def allowed_operations(self) -> tuple[str, ...]:
        return tuple(
            decision.operation
            for decision in self.decisions
            if decision.effect in {PolicyEffect.ALLOW, PolicyEffect.CONFIRM}
        )


OPERATION_ACTIONS: dict[str, str] = {  # arch:deterministic — external operation to existing contract action
    "execution:launch": "delegate_task",
    "recall:read": "read_vault",
    "workspace:read": "read_vault",
    "workspace:write": "write_vault",
    "project:modify": "modify_project",
    "task:create": "create_task",
    "command:run": "run_command",
    "research:web": "research_web",
    "delegate:start": "delegate_task",
    "artifact:accept": "write_vault",
    "workspace:apply_patch": "write_vault",
}

_PROJECT_SCOPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


def compile_effective_policy(
    *,
    revision: str,
    principal_id: str,
    project_id: str,
    runtime: RuntimeCapabilities,
    requested_operations: tuple[str, ...],
    principal_grants: frozenset[str],
    project_grants: frozenset[str],
    contract: Any,
) -> EffectivePolicy:
    decisions: list[OperationDecision] = []
    runtime_ops = frozenset(runtime.supported_operations)
    for operation in requested_operations:
        action = OPERATION_ACTIONS.get(operation, "")
        if not action:
            decisions.append(OperationDecision(
                operation, "", PolicyEffect.BLOCK, "unknown_operation"
            ))
            continue
        if not principal_id.strip():
            decisions.append(OperationDecision(
                operation, action, PolicyEffect.BLOCK, "principal_scope_invalid"
            ))
            continue
        if not _PROJECT_SCOPE.fullmatch(project_id):
            decisions.append(OperationDecision(
                operation, action, PolicyEffect.BLOCK, "project_scope_invalid"
            ))
            continue
        if operation not in principal_grants:
            decisions.append(OperationDecision(
                operation, action, PolicyEffect.BLOCK, "principal_not_granted"
            ))
            continue
        if operation not in project_grants:
            decisions.append(OperationDecision(
                operation, action, PolicyEffect.BLOCK, "project_not_granted"
            ))
            continue
        if operation not in runtime_ops:
            decisions.append(OperationDecision(
                operation, action, PolicyEffect.BLOCK, "runtime_not_capable"
            ))
            continue
        try:
            result = contract.check(action, integration=f"runtime:{runtime.backend}")
        except Exception:
            decisions.append(OperationDecision(
                operation, action, PolicyEffect.BLOCK, "contract_unreadable"
            ))
            continue
        if not result.allowed:
            effect = PolicyEffect.BLOCK
            reason = "contract_blocked"
        elif result.requires_confirmation:
            effect = PolicyEffect.CONFIRM
            reason = "confirmation_required"
        else:
            effect = PolicyEffect.ALLOW
            reason = "allowed"
        decisions.append(OperationDecision(operation, action, effect, reason))
    return EffectivePolicy(
        revision=revision,
        principal_id=principal_id,
        project_id=project_id,
        runtime_backend=runtime.backend,
        decisions=tuple(decisions),
    )

