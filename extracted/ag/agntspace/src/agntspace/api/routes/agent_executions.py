"""Subscription/local runtime execution projection for Agent Runs UI and CLI."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from agntspace.agent_execution.accounts import RuntimeAccountService
from agntspace.agent_execution.admission import (
    ExecutionAdmissionDenied,
    parse_runtime_target,
    policy_revision_for,
    prepare_instruction_only_admission,
    require_cloud_vault_read,
)
from agntspace.agent_execution.approvals import (
    ApprovalConflict,
    ApprovalRequest,
    operation_digest,
)
from agntspace.agent_execution.context import ContextCandidate, ContextSnapshotConflict
from agntspace.agent_execution.continuation import (
    ContinuationMaterial,
    build_continuation_material,
)
from agntspace.agent_execution.edit_workspace import create_edit_workspace_binding
from agntspace.agent_execution.feature import (
    subscription_agents_enabled,
    subscription_backend_enabled,
)
from agntspace.agent_execution.models import ExecutionStatus, RuntimeCapabilities
from agntspace.agent_execution.patch_preview import build_patch_preview
from agntspace.agent_execution.patch_workspace import revalidate_patch_workspace_binding
from agntspace.agent_execution.patch_writer import apply_patch_files
from agntspace.agent_execution.sandbox import (
    SourceStageRefused,
    cleanup_staged_source,
    patch_approval_payload,
    stage_source_files,
)
from agntspace.agent_execution.service import ExecutionUnavailable
from agntspace.agent_execution.store import ExecutionStoreConflict
from agntspace.infra.path_security import contract_action_for_vault_path
from agntspace.security.prompt_guard import neutralize_injection_patterns
from agntspace.vault.paths import VaultPaths

router = APIRouter(prefix="/agent-executions", tags=["agent-executions"])


def _logical_vault_path(
    candidate: Path,
    *,
    vault_dir: Path,
    vault_paths: VaultPaths | None,
) -> str | None:
    """Map a physical vault file to its canonical logical path.

    ``settings.vault_dir`` contains only agent internals. User-facing project,
    journal and knowledge trees are sibling roots, so security checks must use
    the shared ``VaultPaths`` map rather than ``relative_to(vault_dir)`` alone.
    """
    resolved = candidate.resolve(strict=False)
    if vault_paths is not None:
        try:
            resolved.relative_to(vault_paths.root_dir.resolve())
        except ValueError:
            return None
        return vault_paths.to_logical(resolved).replace("\\", "/")
    try:
        return resolved.relative_to(vault_dir.resolve()).as_posix()
    except ValueError:
        return None


def _patch_contract_actions(
    *,
    source_root: Path,
    manifest,
    vault_dir: Path,
    vault_paths: VaultPaths | None = None,
) -> tuple[str, ...]:  # noqa: ANN001
    """Classify every staged target that resolves inside the live vault."""
    root = source_root.resolve()
    actions: set[str] = set()
    for item in manifest.files:
        target = root.joinpath(*PurePosixPath(item.path).parts).resolve(strict=False)
        relative = _logical_vault_path(
            target,
            vault_dir=vault_dir,
            vault_paths=vault_paths,
        )
        if relative is None:
            continue
        actions.add(contract_action_for_vault_path(relative))
    return tuple(sorted(actions))


class ApprovalDecision(BaseModel):
    attempt_id: str
    operation: str
    payload: dict
    policy_revision: str
    approved: bool


class StartExecution(BaseModel):
    target_id: str
    project_id: str
    instruction: str = Field(min_length=1, max_length=50_000)
    request_id: str = Field(min_length=1, max_length=160)
    conversation_id: str = Field(default="", max_length=160)
    label: str = Field(default="", max_length=120)
    share_project_memory: bool = False
    share_chat_memory: bool = False
    allow_project_recall: bool = False
    selection_mode: Literal["manual", "jev"] = "manual"
    edit_source_root: str = Field(default="", max_length=1_000)
    edit_files: list[str] = Field(default_factory=list, max_length=2_000)
    verification_recipe_id: Literal["none", "auto-safe-syntax"] = "none"


class ContinueExecution(BaseModel):
    target_id: str
    instruction: str = Field(min_length=1, max_length=50_000)
    request_id: str = Field(min_length=1, max_length=160)
    conversation_id: str = Field(default="", max_length=160)
    label: str = Field(default="", max_length=120)
    mode: Literal["resume", "switch"]
    share_project_memory: bool = False
    share_chat_memory: bool = False
    allow_project_recall: bool = False


class EffectReconciliation(BaseModel):
    call_id: str = Field(min_length=1, max_length=200)
    resolution: Literal["confirmed_applied", "confirmed_not_applied"]


_PROJECT_SCOPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


def _services(request: Request):  # noqa: ANN202
    store = getattr(request.app.state, "agent_execution_store", None)
    service = getattr(request.app.state, "agent_execution_service", None)
    if store is None or service is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "Agent execution service is unavailable"},
        )
    return store, service


def _require_new_runtime_work(request: Request, backend: str = "") -> None:
    settings = getattr(request.app.state, "settings", None)
    if not subscription_backend_enabled(settings, backend or "codex"):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "subscription_agents_disabled",
                "message": "Subscription agents are off. Existing history and native models remain available.",
            },
        )


def _principal_id(request: Request) -> str:
    """AgntSpace is owner-node scoped; remote sessions act for that same owner."""
    return "local-owner"


async def _record_manual_action(
    request: Request,
    *,
    action: str,
    attempt_id: str,
    result_status: str = "ok",
    contract_result: str = "allowed",
    details: dict | None = None,
    triggered_by: str = "user_action",
) -> None:
    """Project owner actions into the existing activity and decision ledgers."""
    safe_details = {"attempt_id": attempt_id, **(details or {})}
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                "dispatch",
                action,
                f"Subscription agent action: {action.replace('_', ' ')}",
                details=safe_details,
                importance="low",
            )
        except Exception:
            pass
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is not None:
        try:
            await decisions.record(
                "local-owner",
                "external_agent",
                attempt_id,
                contract_action=action,
                contract_result=contract_result,
                triggered_by=triggered_by,
                rationale=f"Owner requested subscription agent action: {action}",
                details=safe_details,
                result_status=result_status,
            )
        except Exception:
            pass


def _owned(record: dict | None, principal_id: str) -> dict:
    if record is None or record.get("principal_id") != principal_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "execution_not_found", "message": "Agent execution was not found"},
        )
    return record


async def _prepared_request(
    request: Request,
    body: StartExecution | ContinueExecution,
    *,
    execution_id: str = "",
    parent_attempt_id: str = "",
    project_id: str = "",
    selection_receipt=None,  # noqa: ANN001
    continuation: ContinuationMaterial | None = None,
):
    accounts: RuntimeAccountService | None = getattr(
        request.app.state, "agent_execution_accounts", None
    )
    contract = getattr(request.app.state, "contract", None)
    if accounts is None or contract is None:
        raise HTTPException(status_code=503, detail={"code": "admission_unavailable"})
    try:
        backend, _runtime_id, _model = parse_runtime_target(body.target_id)
        account = await accounts.get(backend)
        resolved_project_id = project_id or getattr(body, "project_id", "")
        requested_operations: tuple[str, ...] = ()
        runtime_capabilities = None
        wants_edit = isinstance(body, StartExecution) and bool(body.edit_source_root or body.edit_files)
        if wants_edit and (not body.edit_source_root.strip() or not body.edit_files):
            raise ExecutionAdmissionDenied("edit_workspace_fields_incomplete")
        if backend == "codex" and wants_edit and body.allow_project_recall:
            raise ExecutionAdmissionDenied("mixed_recall_operations_unqualified")
        if body.allow_project_recall or wants_edit:
            if not _PROJECT_SCOPE.fullmatch(resolved_project_id):
                raise ExecutionAdmissionDenied("project_recall_scope_invalid")
            runtime_service = getattr(request.app.state, "agent_execution_service", None)
            if runtime_service is None:
                raise ExecutionAdmissionDenied("runtime_capabilities_unavailable")
            try:
                runtime_capabilities = await runtime_service.capabilities(backend)
            except ExecutionUnavailable as exc:
                raise ExecutionAdmissionDenied(exc.reason_code) from exc
            requested_operations = tuple(
                operation
                for operation, enabled in (
                    ("recall:read", body.allow_project_recall),
                    ("workspace:read", wants_edit),
                    ("workspace:write", wants_edit),
                )
                if enabled
            )
        candidates: list[ContextCandidate] = list(
            continuation.candidates if continuation is not None else ()
        )
        categories: frozenset[str] = (
            continuation.categories if continuation is not None else frozenset()
        )
        if continuation and "handoff_tool_output" in categories and (
            continuation.source_policy != policy_revision_for(contract, backend=backend, target_id=body.target_id)
            or not continuation.source_operations.issubset(requested_operations)
        ):
            categories = categories - {"handoff_tool_output"}
        if body.share_project_memory:
            if not _PROJECT_SCOPE.fullmatch(resolved_project_id):
                raise ExecutionAdmissionDenied("project_memory_scope_invalid")
            # Authorize before even reading snippets, then admission rechecks
            # immediately before constructing the cloud-bound snapshot.
            require_cloud_vault_read(contract, backend=backend)
            search = getattr(request.app.state, "vault_search", None)
            if search is None:
                raise ExecutionAdmissionDenied("project_memory_search_unavailable")
            prefix = f"projects/{resolved_project_id}/"
            rows = await search.search(body.instruction, limit=12)
            added = 0
            for row in rows:
                path = str(row.get("path") or "").replace("\\", "/")
                snippet = str(row.get("snippet") or "").strip()
                if path.startswith(prefix) and snippet:
                    candidates.append(ContextCandidate(
                        source=path, content=neutralize_injection_patterns(snippet),
                        provenance="vault-search",
                        trust="untrusted", category="memory",
                    ))
                    added += 1
                if added >= 5:
                    break
            categories = categories | {"memory"}
        if body.share_chat_memory:
            conversation_id = body.conversation_id.strip()
            if not conversation_id:
                raise ExecutionAdmissionDenied("chat_memory_conversation_required")
            memory = getattr(request.app.state, "memory", None)
            if memory is None:
                raise ExecutionAdmissionDenied("chat_memory_unavailable")
            messages = await memory.get_messages_detailed(conversation_id, limit=20)
            eligible_messages = [
                message for message in messages
                # Assistant replies may contain facts derived from gated vault
                # sources whose provenance is not represented by the legacy
                # conversation row. Fail closed until that provenance is
                # recorded; explicitly user-authored messages remain eligible.
                if str(message.get("role") or "") == "user"
                and str(message.get("content") or "").strip()
                and str(message.get("id") or "")
            ]
            for message in eligible_messages[-8:]:
                role = str(message.get("role") or "")
                content = str(message.get("content") or "").strip()
                message_id = str(message.get("id") or "")
                if role not in {"user", "assistant"} or not content or not message_id:
                    continue
                candidates.append(ContextCandidate(
                    source=f"conversations/{conversation_id}/messages/{message_id}",
                    content=neutralize_injection_patterns(content),
                    provenance="conversation-message", trust="user_or_agent",
                    category="chat",
                ))
            categories = categories | frozenset({"chat"})
        prepared = prepare_instruction_only_admission(
            target_id=body.target_id,
            account=account,
            contract=contract,
            principal_id=_principal_id(request),
            project_id=resolved_project_id,
            instruction=body.instruction,
            request_id=body.request_id,
            conversation_id=body.conversation_id,
            ui_label=body.label,
            execution_id=execution_id,
            parent_attempt_id=parent_attempt_id,
            context_candidates=candidates,
            allowed_context_categories=categories,
            runtime_capabilities=runtime_capabilities,
            requested_operations=requested_operations,
            principal_grants=frozenset(requested_operations),
            project_grants=frozenset(requested_operations),
        )
        snapshots = getattr(request.app.state, "agent_execution_contexts", None)
        if snapshots is None:
            raise HTTPException(status_code=503, detail={"code": "context_store_unavailable"})
        await snapshots.persist(prepared.context_snapshot)
        prepared_request = replace(
            prepared.request,
            metadata={
                **prepared.request.metadata,
                "share_project_memory": body.share_project_memory,
                "share_chat_memory": body.share_chat_memory,
                "allow_project_recall": body.allow_project_recall,
                "edit_workspace": wants_edit,
            },
        )
        if selection_receipt is None:
            return prepared_request
        return replace(
            prepared_request,
            metadata={
                **prepared_request.metadata,
                "selection": asdict(selection_receipt),
                "requested_target_id": selection_receipt.requested_ref,
                "actual_target_id": selection_receipt.actual_target_id,
                "selection_layer": selection_receipt.selector_layer,
                "selection_reason": selection_receipt.decision_reason or selection_receipt.reason_code,
                "selection_confidence": selection_receipt.decision_confidence or 0.0,
                "selection_call_id": selection_receipt.decision_call_id or "",
            },
        )
    except ExecutionAdmissionDenied as exc:
        message = {
            "operation_confirmation_required": (
                "Your contract requires confirmation for live recall. "
                "Turn off live recall until exact per-call approvals are available."
            ),
            "operation_contract_blocked": "Your contract blocks live project recall.",
            "operation_runtime_not_capable": (
                "The selected agent does not support qualified project recall."
            ),
            "operation_principal_not_granted": "Live project recall was not granted.",
            "operation_project_not_granted": "This project does not grant live recall.",
            "privacy_local_only": (
                "Your contract is local-only, but this subscription agent sends inference "
                "to its provider cloud. Choose a local model or change the privacy policy."
            ),
            "project_memory_contract_blocked": (
                "Your contract blocks sharing project memory with this cloud agent."
            ),
            "project_memory_confirmation_required": (
                "Your contract requires confirmation before project memory can be shared. "
                "Turn off project memory until an exact sharing approval is available."
            ),
            "edit_workspace_fields_incomplete": (
                "Choose a source folder and at least one explicit file to edit."
            ),
            "mixed_recall_operations_unqualified": (
                "Codex live recall runs in a read-only workspace. "
                "Turn off live recall for this edit, or start a separate read-only run."
            ),
        }.get(exc.reason_code, "Agent runtime is not ready")
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code, "message": message},
        ) from exc
    except ContextSnapshotConflict as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code, "message": "Context snapshot could not be persisted"},
        ) from exc


def _execution_error(exc: Exception) -> HTTPException:
    reason = getattr(exc, "reason_code", str(exc))
    status = 404 if reason in {"execution_not_found", "execution_not_owned"} else 409
    return HTTPException(
        status_code=status,
        detail={"code": reason, "message": "Agent execution could not start"},
    )


async def _ensure_qualified_runtime(service, backend: str) -> RuntimeCapabilities:  # noqa: ANN001
    try:
        capabilities = await service.capabilities(backend)
    except ExecutionUnavailable as exc:
        raise _execution_error(exc) from exc
    if capabilities.sandbox_profile in {"", "unavailable"}:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "isolation_not_qualified",
                "message": "This runtime profile has not passed isolation checks",
            },
        )
    return capabilities


def _runtime_selection_constraints(request: Request):  # noqa: ANN202
    from agntspace.llm.selection_policy import SelectionConstraints

    contract = getattr(request.app.state, "contract", None)
    local_only = bool(
        contract is not None
        and getattr(getattr(contract, "rules", None), "privacy_mode", "cloud") == "local"
    )
    return SelectionConstraints(
        allowed_locations=(
            frozenset({"this_machine", "remote_node"})
            if local_only
            else frozenset({"cloud"})
        ),
        allowed_billing=frozenset({"subscription", "free", "api", "unknown"}),
    )


async def _select_manual_runtime_target(
    request: Request,
    target_id: str,
    *,
    required_operations: frozenset[str] = frozenset(),
):  # noqa: ANN202
    from agntspace.llm.selection_policy import (
        ModelSelectionService,
        SelectionRefused,
        SelectionSelectors,
    )

    targets = await _runtime_target_catalog(
        request,
        required_operations=required_operations,
    )
    service = getattr(request.app.state, "model_selection", None) or ModelSelectionService()
    try:
        receipt = await service.select(
            targets=targets,
            selectors=SelectionSelectors(explicit=target_id),
            constraints=_runtime_selection_constraints(request),
        )
    except SelectionRefused as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": exc.reason_code,
                "message": "The selected agent target is not currently eligible",
            },
        ) from exc
    return receipt.actual_target_id, receipt


async def _select_start_target(request: Request, body: StartExecution):  # noqa: ANN202
    """Admit the target through one policy path before any disclosure.

    A manual target is an explicit selector and therefore wins without a Jev
    call, but it still has to be current, ready, capability-compatible and
    permitted by the active privacy/location policy. Jev remains a separate
    opt-in that can only recommend from that same eligible target set.
    """

    from agntspace.llm.jev_selection import (
        DecisionRouterJevRecommender,
        JevSelectionCoordinator,
        load_model_choice_policy,
    )
    from agntspace.llm.selection_policy import (
        SelectionRefused,
        SelectionSelectors,
    )
    required_operations = frozenset(
        operation
        for operation, enabled in (
            ("recall:read", body.allow_project_recall),
            ("workspace:read", bool(body.edit_source_root or body.edit_files)),
            ("workspace:write", bool(body.edit_source_root or body.edit_files)),
        )
        if enabled
    )
    selector = getattr(request.app.state, "model_selection", None)
    if body.selection_mode == "manual":
        return await _select_manual_runtime_target(
            request,
            body.target_id,
            required_operations=required_operations,
        )
    targets = await _runtime_target_catalog(
        request,
        required_operations=required_operations,
    )
    policy = load_model_choice_policy(getattr(request.app.state, "settings_service", None))
    decision_router = getattr(request.app.state, "decision_router", None)
    recommender = (
        DecisionRouterJevRecommender(decision_router)
        if decision_router is not None
        else None
    )
    coordinator = JevSelectionCoordinator(selector)
    try:
        receipt = await coordinator.select(
            targets=targets,
            selectors=SelectionSelectors(default=body.target_id),
            constraints=_runtime_selection_constraints(request),
            policy=policy.jev,
            recommender=recommender,
            state={
                "task": body.instruction,
                "project": body.project_id,
                "memory_shared": body.share_project_memory or body.share_chat_memory,
                "live_recall": body.allow_project_recall,
            },
        )
    except SelectionRefused as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code, "message": "No eligible agent target could be selected"},
        ) from exc
    return receipt.actual_target_id, receipt


async def _runtime_target_catalog(
    request: Request,
    *,
    required_operations: frozenset[str] = frozenset(),
) -> list[dict]:
    from agntspace.llm.target_catalog import build_model_targets

    accounts = getattr(request.app.state, "agent_execution_accounts", None)
    runtime_service = getattr(request.app.state, "agent_execution_service", None)
    if accounts is None or runtime_service is None:
        raise HTTPException(503, detail={"code": "selection_unavailable"})
    rows = await accounts.target_rows()
    for row in rows:
        backend = str(row.get("backend") or "")
        if not subscription_backend_enabled(
            getattr(request.app.state, "settings", None), backend
        ):
            row["readiness"] = "incompatible"
            row["readiness_evidence"] = "subscription-backend-disabled"
            continue
        if row.get("readiness") != "ready":
            continue
        try:
            capabilities = await runtime_service.capabilities(backend)
        except ExecutionUnavailable:
            row["readiness"] = "incompatible"
            continue
        operations = tuple(capabilities.supported_operations)
        if not required_operations.issubset(operations):
            row["readiness"] = "incompatible"
            continue
        row["capabilities"] = {
            "tool_calling": "scoped" if capabilities.scoped_tools else "none",
            "operations": operations,
            "evidence": capabilities.evidence or "runtime-capability-probe",
        }
    # Agent Runs launches isolated vendor processes. A verified Codex account
    # also creates a distinct native ``subscription:`` target for the normal
    # AgntSpace chat loop; that target is not executable by this endpoint and
    # must never enter manual/Jev/failover runtime candidate sets.
    return [
        target
        for target in build_model_targets(cloud=[], local=[], runtimes=rows)
        if target.get("access") == "subscription_runtime"
    ]


def configure_automatic_failover(app) -> None:  # noqa: ANN001
    """Attach failover after all lifespan services are available."""
    service = getattr(app.state, "agent_execution_service", None)
    if service is None:
        return

    async def handle(parent_attempt_id, result):  # noqa: ANN001
        accounts = getattr(app.state, "agent_execution_accounts", None)
        backend = str(getattr(getattr(result, "provenance", None), "backend", "") or "")
        record_runtime_failure = getattr(accounts, "record_runtime_failure", None)
        if callable(record_runtime_failure) and backend and result.reason_code:
            await record_runtime_failure(backend, str(result.reason_code), attempt_id=parent_attempt_id)
        if result.status is ExecutionStatus.COMPLETED:
            from agntspace.agent_execution.edit_workspace import (
                finalize_edit_workspace_proposal,
            )

            settings = getattr(app.state, "settings", None)
            store = getattr(app.state, "agent_execution_store", None)
            if settings is not None and accounts is not None and store is not None:
                await finalize_edit_workspace_proposal(
                    store=store,
                    accounts=accounts,
                    attempt_id=parent_attempt_id,
                    vault_dir=settings.vault_dir,
                )
            return
        if result.status in {ExecutionStatus.FAILED, ExecutionStatus.INTERRUPTED}:
            await _automatic_failover(
                Request({"type": "http", "app": app}), parent_attempt_id, result
            )

    service.set_terminal_handler(handle)


async def _automatic_failover(request: Request, parent_attempt_id: str, result) -> None:  # noqa: ANN001
    from agntspace.llm.jev_selection import JevSelectionCoordinator, load_model_choice_policy
    from agntspace.llm.selection_policy import SelectionRefused

    store, service = _services(request)
    if not subscription_agents_enabled(
        getattr(request.app.state, "settings", None)
    ):
        return
    policy = load_model_choice_policy(getattr(request.app.state, "settings_service", None))
    if not policy.failover.enabled:
        return
    parent_request = await store.get_attempt_request(parent_attempt_id)
    if parent_request is None or any(
        operation != "recall:read" for operation in parent_request.allowed_operations
    ):
        return
    current_target_id = str(
        parent_request.metadata.get("actual_target_id")
        or parent_request.metadata.get("target_id")
        or ""
    )
    if not current_target_id:
        return
    targets = await _runtime_target_catalog(
        request,
        required_operations=frozenset(parent_request.allowed_operations),
    )
    attempted = await store.attempted_target_ids(
        parent_request.execution_id,
        exclude_attempt_id=parent_attempt_id,
    )
    cooling_down = await store.failed_target_ids_since(
        seconds=policy.failover.cooldown_seconds
    )
    coordinator = JevSelectionCoordinator(getattr(request.app.state, "model_selection", None))
    try:
        receipt = await coordinator.failover(
            targets=targets,
            current_target_id=current_target_id,
            failure_reason=str(result.reason_code or ""),
            attempted_target_ids=attempted,
            constraints=_runtime_selection_constraints(request),
            policy=policy.failover,
            cooldown_target_ids=cooling_down,
        )
    except SelectionRefused:
        return
    metadata = parent_request.metadata
    request_hash = hashlib.sha256(receipt.actual_target_id.encode()).hexdigest()[:12]
    body = StartExecution(
        target_id=receipt.actual_target_id,
        project_id=parent_request.project_id,
        instruction=parent_request.instruction,
        request_id=f"failover-{parent_attempt_id}-{request_hash}",
        conversation_id=str(metadata.get("conversation_id") or ""),
        label=str(metadata.get("ui_label") or "")[:120],
        share_project_memory=bool(metadata.get("share_project_memory")),
        share_chat_memory=bool(metadata.get("share_chat_memory")),
        allow_project_recall=bool(metadata.get("allow_project_recall")),
    )
    snapshots = getattr(request.app.state, "agent_execution_contexts", None)
    results = getattr(request.app.state, "agent_execution_results", None)
    if snapshots is None:
        return
    continuation = await build_continuation_material(
        parent_attempt_id=parent_attempt_id,
        store=store,
        results=results,
        snapshots=snapshots,
    )
    if continuation.unresolved_effects:
        return
    prepared = await _prepared_request(
        request,
        body,
        execution_id=parent_request.execution_id,
        parent_attempt_id=parent_attempt_id,
        project_id=parent_request.project_id,
        selection_receipt=receipt,
        continuation=continuation,
    )
    backend, _runtime_id, _model = parse_runtime_target(receipt.actual_target_id)
    await _ensure_qualified_runtime(service, backend)
    dispatch = await service.switch_as_new_attempt(
        backend,
        prepared,
        parent_attempt_id=parent_attempt_id,
        lease_owner="automatic-failover",
        automatic_failover=True,
    )
    if dispatch.identity.created:
        service.schedule_drain(dispatch)


@router.post("")
async def start_agent_execution(request: Request, body: StartExecution) -> dict:
    return await start_agent_execution_coordinated(request, body, launch_source="user")


async def start_agent_execution_coordinated(
    request: Request,
    body: StartExecution,
    *,
    launch_source: Literal["user", "routine"] = "user",
    launch_metadata: dict | None = None,
) -> dict:
    """One launch coordinator for HTTP and governed unattended routines."""
    try:
        requested_backend, _runtime_id, _model = parse_runtime_target(body.target_id)
    except ExecutionAdmissionDenied as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    _require_new_runtime_work(request, requested_backend)
    store, service = _services(request)
    selected_target_id, selection_receipt = await _select_start_target(request, body)
    selected_body = body.model_copy(update={"target_id": selected_target_id})
    prepared = await _prepared_request(
        request, selected_body, selection_receipt=selection_receipt
    )
    prepared = replace(
        prepared,
        metadata={**prepared.metadata, **(launch_metadata or {}), "launch_source": launch_source},
    )
    backend, _runtime_id, _model = parse_runtime_target(selected_target_id)
    _require_new_runtime_work(request, backend)
    await _ensure_qualified_runtime(service, backend)
    existing = await store.get_execution_record(prepared.attempt_id)
    if existing is not None:
        try:
            await store.create(prepared, backend_id=backend)
        except ExecutionStoreConflict as exc:
            raise _execution_error(exc) from exc
        await _record_manual_action(
            request,
            action="runtime_start",
            attempt_id=prepared.attempt_id,
            details={"backend": backend, "created": False},
            triggered_by="automation" if launch_source == "routine" else "user_action",
        )
        return {"execution": _owned(existing, _principal_id(request)), "created": False}
    edit_workspace = None
    staging_parent = None
    if selected_body.edit_source_root and selected_body.edit_files:
        accounts = getattr(request.app.state, "agent_execution_accounts", None)
        settings = getattr(request.app.state, "settings", None)
        account = await accounts.get(backend) if accounts is not None else None
        if settings is None or account is None:
            raise HTTPException(status_code=503, detail={"code": "edit_workspace_unavailable"})
        staging_parent = settings.vault_dir / "runtime-workspaces"
        journal_root = settings.vault_dir / "runtime-patch-journals"
        staging_parent.mkdir(parents=True, exist_ok=True)
        journal_root.mkdir(parents=True, exist_ok=True)
        try:
            source_root = Path(selected_body.edit_source_root)
            vault_paths = getattr(request.app.state, "vault_paths", None)
            if vault_paths is None and getattr(settings, "root_dir", None) is not None:
                vault_paths = VaultPaths(Path(settings.root_dir))
            contract = getattr(request.app.state, "contract", None)
            for relative_path in selected_body.edit_files:
                try:
                    candidate = source_root.joinpath(
                        *PurePosixPath(relative_path.replace("\\", "/")).parts
                    ).resolve(strict=True)
                except OSError:
                    continue
                vault_relative = _logical_vault_path(
                    candidate,
                    vault_dir=settings.vault_dir,
                    vault_paths=vault_paths,
                )
                if vault_relative is None:
                    continue
                if contract is None:
                    raise SourceStageRefused("edit_workspace_contract_unavailable")
                try:
                    gated = contract.gated_folder_touching(vault_relative)
                except Exception as exc:
                    raise SourceStageRefused("edit_workspace_contract_unavailable") from exc
                if gated is not None:
                    raise SourceStageRefused("edit_source_gated", relative_path)
            staged = await asyncio.to_thread(
                stage_source_files,
                source_root=source_root,
                staging_parent=staging_parent,
                execution_id=prepared.execution_id,
                attempt_id=prepared.attempt_id,
                relative_paths=tuple(selected_body.edit_files),
            )
            edit_workspace = create_edit_workspace_binding(
                staged=staged,
                journal_root=journal_root,
                account=account,
                vault_dir=settings.vault_dir,
                verification_recipe_id=selected_body.verification_recipe_id,
            )
        except SourceStageRefused as exc:
            await asyncio.to_thread(
                cleanup_staged_source,
                staging_parent=staging_parent,
                execution_id=prepared.execution_id,
                attempt_id=prepared.attempt_id,
            )
            raise HTTPException(
                status_code=409,
                detail={"code": exc.reason_code, "message": "The staged edit workspace was refused"},
            ) from exc
    try:
        dispatch = await service.start(
            backend,
            prepared,
            lease_owner="api",
            edit_workspace=edit_workspace,
        )
        if dispatch.identity.created:
            service.schedule_drain(dispatch)
        record = _owned(
            await store.get_execution_record(dispatch.identity.attempt_id),
            _principal_id(request),
        )
        await _record_manual_action(
            request,
            action="runtime_start",
            attempt_id=record["attempt_id"],
            details={"backend": backend, "created": dispatch.identity.created},
            triggered_by="automation" if launch_source == "routine" else "user_action",
        )
        return {
            "execution": record,
            "created": dispatch.identity.created,
            "selection": asdict(selection_receipt) if selection_receipt else None,
        }
    except (ExecutionUnavailable, ExecutionStoreConflict) as exc:
        if edit_workspace is not None and staging_parent is not None:
            await asyncio.to_thread(
                cleanup_staged_source,
                staging_parent=staging_parent,
                execution_id=prepared.execution_id,
                attempt_id=prepared.attempt_id,
            )
        if getattr(exc, "reason_code", "") == "idempotent_attempt_exists":
            record = _owned(
                await store.get_execution_record(prepared.attempt_id),
                _principal_id(request),
            )
            return {"execution": record, "created": False}
        raise _execution_error(exc) from exc


@router.post("/{attempt_id}/continue")
async def continue_agent_execution(
    request: Request,
    attempt_id: str,
    body: ContinueExecution,
) -> dict:
    try:
        requested_backend, _runtime_id, _model = parse_runtime_target(body.target_id)
    except ExecutionAdmissionDenied as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    _require_new_runtime_work(request, requested_backend)
    store, service = _services(request)
    principal_id = _principal_id(request)
    parent = _owned(await store.get_execution_record(attempt_id), principal_id)
    if parent["status"] not in {
        ExecutionStatus.COMPLETED.value,
        ExecutionStatus.FAILED.value,
        ExecutionStatus.CANCELLED.value,
        ExecutionStatus.INTERRUPTED.value,
    }:
        raise HTTPException(status_code=409, detail={"code": "parent_attempt_not_terminal"})
    required_operations = (
        frozenset({"recall:read"}) if body.allow_project_recall else frozenset()
    )
    selected_target_id, selection_receipt = await _select_manual_runtime_target(
        request,
        body.target_id,
        required_operations=required_operations,
    )
    selected_body = body.model_copy(update={"target_id": selected_target_id})
    snapshots = getattr(request.app.state, "agent_execution_contexts", None)
    results = getattr(request.app.state, "agent_execution_results", None)
    if snapshots is None:
        raise HTTPException(status_code=503, detail={"code": "context_store_unavailable"})
    continuation = await build_continuation_material(
        parent_attempt_id=attempt_id,
        store=store,
        results=results,
        snapshots=snapshots,
    )
    if continuation.unresolved_effects:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "continuation_effect_reconciliation_required",
                "effects": list(continuation.unresolved_effects),
            },
        )
    prepared = await _prepared_request(
        request,
        selected_body,
        execution_id=parent["execution_id"],
        parent_attempt_id=attempt_id,
        project_id=parent["project_id"],
        selection_receipt=selection_receipt,
        continuation=continuation,
    )
    backend, _runtime_id, _model = parse_runtime_target(selected_target_id)
    capabilities = await _ensure_qualified_runtime(service, backend)
    try:
        if body.mode == "resume":
            if backend != parent["backend_id"]:
                raise ExecutionUnavailable("resume_backend_changed")
            results = getattr(request.app.state, "agent_execution_results", None)
            result = await results.load(attempt_id) if results is not None else None
            checkpoint_ref = result.checkpoint_ref if result is not None else ""
            parent_request = await store.get_attempt_request(attempt_id)
            prior_snapshot = await snapshots.load(parent["context_snapshot_ref"])
            exported = {(source, digest) for source, _content, digest in prepared.context_payload}
            generation = prepared.metadata.get("runtime_account_generation")
            reusable = (
                bool(checkpoint_ref)
                and capabilities.resume
                and not (backend == "codex" and prepared.allowed_operations)
                and prior_snapshot is not None
                and parent_request is not None
                and parent_request.policy_revision == prepared.policy_revision
                and parent_request.allowed_operations == prepared.allowed_operations
                and generation is not None
                and parent_request.metadata.get("runtime_account_generation") == generation
                and all((entry.source, entry.content_sha256) in exported for entry in prior_snapshot.excerpts)
            )
            prepared = replace(prepared, metadata={
                **prepared.metadata, "vendor_session": "resumed" if reusable else "fresh",
            })
            dispatch = await service.resume_as_new_attempt(
                backend,
                prepared,
                parent_attempt_id=attempt_id,
                checkpoint_ref=checkpoint_ref if reusable else "",
                fresh_session=not reusable,
                lease_owner="api",
            )
        else:
            if backend == parent["backend_id"]:
                raise ExecutionUnavailable("switch_requires_different_backend")
            dispatch = await service.switch_as_new_attempt(
                backend,
                prepared,
                parent_attempt_id=attempt_id,
                lease_owner="api",
            )
        service.schedule_drain(dispatch)
        record = _owned(
            await store.get_execution_record(dispatch.identity.attempt_id), principal_id
        )
        await _record_manual_action(
            request,
            action=f"runtime_{body.mode}",
            attempt_id=record["attempt_id"],
            details={"backend": backend, "parent_attempt_id": attempt_id},
        )
        return {
            "execution": record,
            "created": dispatch.identity.created,
            "selection": asdict(selection_receipt),
        }
    except (ExecutionUnavailable, ExecutionStoreConflict) as exc:
        raise _execution_error(exc) from exc


@router.post("/{attempt_id}/effects/reconcile")
async def reconcile_agent_execution_effect(
    request: Request,
    attempt_id: str,
    body: EffectReconciliation,
) -> dict:
    store, _service = _services(request)
    principal_id = _principal_id(request)
    _owned(await store.get_execution_record(attempt_id), principal_id)
    reconciled = await store.reconcile_effect(
        attempt_id,
        body.call_id,
        principal_id=principal_id,
        resolution=body.resolution,
    )
    if not reconciled:
        raise HTTPException(
            status_code=409,
            detail={"code": "effect_not_unresolved_or_already_reconciled"},
        )
    await _record_manual_action(
        request,
        action="runtime_effect_reconciled",
        attempt_id=attempt_id,
        details={"call_id": body.call_id, "resolution": body.resolution},
    )
    return {
        "attempt_id": attempt_id,
        "call_id": body.call_id,
        "resolution": body.resolution,
        "reconciled": True,
    }


@router.get("")
async def list_agent_executions(
    request: Request,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    store, _service = _services(request)
    items, total = await store.list_execution_records(
        principal_id=_principal_id(request),
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "has_more": offset + len(items) < total}


@router.get("/{attempt_id}")
async def get_agent_execution(request: Request, attempt_id: str) -> dict:
    store, _service = _services(request)
    record = _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    results = getattr(request.app.state, "agent_execution_results", None)
    result = await results.load(attempt_id) if results is not None else None
    result_projection = None
    deliveries: list[dict[str, object]] = []
    if result is not None:
        result_projection = {
            "status": result.status.value,
            "output_text": result.output_text,
            "artifact_refs": list(result.artifact_refs),
            "verification": result.verification.value,
            "reason_code": result.reason_code,
            "provider_cost": result.provider_cost,
            "usage": result.usage.__dict__ if result.usage is not None else None,
            "provenance": {
                "backend": result.provenance.backend,
                "runtime_id": result.provenance.runtime_id,
                "model": result.provenance.model,
                "model_source": result.provenance.model_source,
                "billing": result.provenance.billing.value,
                "machine": result.provenance.machine,
                "runtime_version": result.provenance.runtime_version,
                "profile": result.provenance.profile,
            },
        }
        deliveries = await results.delivery_records(attempt_id)
    return {
        "execution": record,
        "events": [event.__dict__ for event in await store.list_events(attempt_id)],
        "effects": list(await store.continuation_effects(attempt_id)),
        "result": result_projection,
        "deliveries": deliveries,
    }


@router.get("/{attempt_id}/context")
async def get_agent_execution_context(request: Request, attempt_id: str) -> dict:
    store, _service = _services(request)
    record = _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    snapshots = getattr(request.app.state, "agent_execution_contexts", None)
    if snapshots is None:
        raise HTTPException(status_code=503, detail={"code": "context_store_unavailable"})
    snapshot = await snapshots.load(record["context_snapshot_ref"])
    if snapshot is None:
        raise HTTPException(status_code=404, detail={"code": "context_snapshot_not_found"})
    return {
        "snapshot_id": snapshot.snapshot_id,
        "recipient": snapshot.recipient,
        "project_id": snapshot.project_id,
        "policy_revision": snapshot.policy_revision,
        "excerpts": [
            {
                "source": item.source,
                "provenance": item.provenance,
                "trust": item.trust,
                "category": item.category,
                "content_sha256": item.content_sha256,
            }
            for item in snapshot.excerpts
        ],
        "omissions": [item.__dict__ for item in snapshot.omissions],
    }


@router.put("/{attempt_id}/quota-wait")
@router.delete("/{attempt_id}/quota-wait")
async def update_quota_wait(request: Request, attempt_id: str) -> dict:
    store, _service = _services(request)
    _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    cancel = request.method == "DELETE"
    if not await store.set_quota_wait(attempt_id, cancel=cancel):
        raise HTTPException(status_code=409, detail={"code": "quota_wait_unavailable"})
    state = "cancelled" if cancel else "waiting"
    await _record_manual_action(request, action="runtime_quota_wait", attempt_id=attempt_id, details={"state": state})
    return {"quota_wait": state}


@router.post("/{attempt_id}/cancel")
async def cancel_agent_execution(request: Request, attempt_id: str) -> dict:
    store, service = _services(request)
    principal_id = _principal_id(request)
    _owned(await store.get_execution_record(attempt_id), principal_id)
    try:
        interrupted = await service.interrupt_owned(attempt_id, principal_id=principal_id)
    except ExecutionUnavailable as exc:
        status = 409 if exc.reason_code == "execution_not_active" else 404
        raise HTTPException(
            status_code=status,
            detail={"code": exc.reason_code, "message": "Agent execution cannot be cancelled"},
        ) from exc
    await _record_manual_action(
        request,
        action="runtime_cancel",
        attempt_id=attempt_id,
        details={"cancelled": interrupted},
    )
    return {"cancelled": interrupted, "attempt_id": attempt_id}


@router.get("/{attempt_id}/patch-proposal")
async def get_patch_proposal(request: Request, attempt_id: str) -> dict:
    store, _service = _services(request)
    _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    try:
        proposal = await store.get_patch_proposal(attempt_id)
    except ExecutionStoreConflict as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": str(exc), "message": "Patch proposal could not be verified"},
        ) from exc
    if proposal is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "patch_proposal_not_found", "message": "Patch proposal was not found"},
        )
    return {"proposal": proposal}


@router.post("/{attempt_id}/patch-proposal/prepare")
async def retry_patch_preparation(request: Request, attempt_id: str) -> dict:
    """Let the owner retry a failed proposal freeze under current authority."""
    from agntspace.agent_execution.edit_workspace import finalize_edit_workspace_proposal

    store, _service = _services(request)
    record = _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    if record["status"] != "completed" or record["edit_workspace_state"] != "staged":
        raise HTTPException(status_code=409, detail={"code": "patch_preparation_not_retryable"})
    if not record["edit_workspace_error_code"]:
        raise HTTPException(status_code=409, detail={"code": "patch_preparation_in_progress"})
    accounts = getattr(request.app.state, "agent_execution_accounts", None)
    settings = getattr(request.app.state, "settings", None)
    if accounts is None or settings is None:
        raise HTTPException(status_code=503, detail={"code": "patch_preparation_unavailable"})
    try:
        changed = await finalize_edit_workspace_proposal(
            store=store, accounts=accounts, attempt_id=attempt_id,
            vault_dir=settings.vault_dir,
        )
    except Exception as exc:
        current = await store.get_execution_record(attempt_id)
        code = str((current or {}).get("edit_workspace_error_code") or "patch_preparation_failed")
        raise HTTPException(status_code=409, detail={"code": code}) from exc
    await _record_manual_action(
        request, action="patch_preparation_retried", attempt_id=attempt_id,
        details={"proposal_created": changed},
    )
    return {"proposal": await store.get_patch_proposal(attempt_id), "no_changes": not changed}


@router.get("/{attempt_id}/patch-proposal/preview")
async def get_patch_preview(request: Request, attempt_id: str) -> dict:
    """Return a bounded inert diff only for the owner-bound exact workspace."""
    store, _service = _services(request)
    _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    accounts = getattr(request.app.state, "agent_execution_accounts", None)
    settings = getattr(request.app.state, "settings", None)
    if accounts is None or settings is None:
        raise HTTPException(status_code=503, detail={"code": "patch_preview_unavailable"})
    manifest = await store.load_patch_manifest(attempt_id)
    binding = await store.load_patch_workspace(attempt_id)
    if manifest is None or binding is None:
        raise HTTPException(status_code=404, detail={"code": "patch_proposal_not_found"})
    account = await accounts.get(binding.runtime_backend)
    if account is None:
        raise HTTPException(status_code=409, detail={"code": "patch_runtime_account_not_found"})
    try:
        staged = revalidate_patch_workspace_binding(
            binding=binding,
            manifest=manifest,
            account=account,
            vault_dir=settings.vault_dir,
        )
        preview = await asyncio.to_thread(
            build_patch_preview,
                source_root=binding.source_root,
                staged=staged,
                manifest=manifest,
        )
        return {"preview": preview}
    except (SourceStageRefused, ExecutionStoreConflict) as exc:
        reason = getattr(exc, "reason_code", "") or str(exc)
        raise HTTPException(
            status_code=409,
            detail={"code": reason, "message": "Patch preview could not be verified"},
        ) from exc


@router.get("/{attempt_id}/patch-proposal/preview/download")
async def download_patch_preview(request: Request, attempt_id: str) -> Response:
    """Download the freshly verified, bounded review snapshot as inert text."""
    preview = (await get_patch_preview(request, attempt_id))["preview"]
    body = json.dumps(preview, ensure_ascii=True, indent=2) + "\n"
    return Response(
        content=body,
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="agntspace-review-{preview["manifest_sha256"]}.txt"'
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


@router.post("/{attempt_id}/patch-proposal/request-review")
async def request_patch_review(request: Request, attempt_id: str) -> dict:
    store, _service = _services(request)
    principal_id = _principal_id(request)
    record = _owned(await store.get_execution_record(attempt_id), principal_id)
    approvals = getattr(request.app.state, "agent_execution_approvals", None)
    if approvals is None:
        raise HTTPException(status_code=503, detail={"code": "approval_service_unavailable"})
    manifest = await store.load_patch_manifest(attempt_id)
    proposal = await store.get_patch_proposal(attempt_id)
    if manifest is None or proposal is None:
        raise HTTPException(status_code=404, detail={"code": "patch_proposal_not_found"})
    if proposal["state"] != "proposed":
        return {"proposal": proposal, "created": False}
    payload = patch_approval_payload(manifest)
    operation = "workspace:apply_patch"
    approval_id = f"patch-review-{manifest.manifest_sha256}"
    created_at = datetime.fromisoformat(proposal["created_at"])
    expires_at = (created_at + timedelta(days=7)).isoformat()
    try:
        created = await approvals.request(ApprovalRequest(
            approval_id=approval_id,
            execution_id=manifest.execution_id,
            attempt_id=manifest.attempt_id,
            principal_id=principal_id,
            vendor_request_id=f"patch:{manifest.manifest_sha256}",
            operation=operation,
            payload_digest=operation_digest(operation, payload),
            policy_revision=record["policy_revision"],
            expires_at=expires_at,
            payload=payload,
        ))
        await store.bind_patch_approval(attempt_id=attempt_id, approval_id=approval_id)
    except ApprovalConflict as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    except ExecutionStoreConflict as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
    await _record_manual_action(
        request,
        action="patch_request_review",
        attempt_id=attempt_id,
        details={"approval_id": approval_id, "created": created},
    )
    return {
        "proposal": await store.get_patch_proposal(attempt_id),
        "created": created,
    }


@router.post("/{attempt_id}/patch-proposal/apply")
async def apply_patch_proposal(request: Request, attempt_id: str) -> dict:
    """Apply only an exact approved proposal through the fenced host writer."""
    store, _service = _services(request)
    record = _owned(await store.get_execution_record(attempt_id), _principal_id(request))
    accounts = getattr(request.app.state, "agent_execution_accounts", None)
    settings = getattr(request.app.state, "settings", None)
    if accounts is None or settings is None:
        raise HTTPException(status_code=503, detail={"code": "patch_apply_unavailable"})
    manifest = await store.load_patch_manifest(attempt_id)
    binding = await store.load_patch_workspace(attempt_id)
    proposal = await store.get_patch_proposal(attempt_id)
    if manifest is None or binding is None or proposal is None:
        raise HTTPException(status_code=404, detail={"code": "patch_proposal_not_found"})
    if proposal["state"] == "applied":
        try:
            receipt = await store.get_patch_apply_receipt(attempt_id)
        except ExecutionStoreConflict as exc:
            raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
        return {
            "proposal": proposal,
            "already_applied": True,
            "receipt": asdict(receipt),
        }
    if proposal["state"] != "approved" or not proposal["approval_id"]:
        raise HTTPException(status_code=409, detail={"code": "patch_not_approved"})
    account = await accounts.get(binding.runtime_backend)
    if account is None:
        raise HTTPException(status_code=409, detail={"code": "patch_runtime_account_not_found"})
    try:
        staged = revalidate_patch_workspace_binding(
            binding=binding,
            manifest=manifest,
            account=account,
            vault_dir=settings.vault_dir,
        )
        actions = _patch_contract_actions(
            source_root=binding.source_root,
            manifest=manifest,
            vault_dir=settings.vault_dir,
            vault_paths=getattr(request.app.state, "vault_paths", None),
        )
        contract = getattr(request.app.state, "contract", None)
        if actions and contract is None:
            raise SourceStageRefused("patch_contract_unavailable")
        target_id = str(
            record["metadata"].get("actual_target_id")
            or record["metadata"].get("target_id")
            or ""
        )
        if target_id:
            try:
                current_policy_revision = policy_revision_for(
                    contract,
                    backend=binding.runtime_backend,
                    target_id=target_id,
                )
            except ExecutionAdmissionDenied as exc:
                raise SourceStageRefused("patch_contract_unavailable") from exc
            if current_policy_revision != record["policy_revision"]:
                raise SourceStageRefused("patch_policy_changed")
        for action in actions:
            try:
                decision = contract.check(action)
            except Exception as exc:
                raise SourceStageRefused("patch_contract_unavailable", action) from exc
            if not decision.allowed:
                raise SourceStageRefused("patch_contract_denied", action)
        lease = await store.begin_patch_apply(
            attempt_id=attempt_id,
            approval_id=proposal["approval_id"],
            owner=f"api-{uuid4().hex}",
        )
        if lease is None:
            return {
                "proposal": await store.get_patch_proposal(attempt_id),
                "already_applied": True,
                "receipt": asdict(await store.get_patch_apply_receipt(attempt_id)),
            }
        receipt = await asyncio.to_thread(
            apply_patch_files,
            source_root=binding.source_root,
            staged=staged,
            manifest=lease.manifest,
            approval_id=lease.approval_id,
            journal_root=binding.journal_root,
        )
        await store.complete_patch_apply(lease, receipt)
        await _record_manual_action(
            request,
            action="patch_apply",
            attempt_id=attempt_id,
            contract_result="confirmed",
            details={"approval_id": lease.approval_id},
        )
        return {
            "proposal": await store.get_patch_proposal(attempt_id),
            "already_applied": False,
            "receipt": asdict(receipt),
        }
    except (SourceStageRefused, ExecutionStoreConflict) as exc:
        reason = getattr(exc, "reason_code", "") or str(exc)
        raise HTTPException(
            status_code=409,
            detail={"code": reason, "message": "Approved patch could not be applied"},
        ) from exc


@router.get("/approvals/pending")
async def list_pending_approvals(request: Request) -> dict:
    approvals = getattr(request.app.state, "agent_execution_approvals", None)
    if approvals is None:
        raise HTTPException(status_code=503, detail={"code": "service_unavailable"})
    return {"items": await approvals.list_pending(principal_id=_principal_id(request))}


@router.post("/approval-decisions/{approval_id}")
async def decide_approval(request: Request, approval_id: str, body: ApprovalDecision) -> dict:
    store, service = _services(request)
    if body.operation == "workspace:apply_patch":
        record = _owned(
            await store.get_execution_record(body.attempt_id),
            _principal_id(request),
        )
        approvals = getattr(request.app.state, "agent_execution_approvals", None)
        if approvals is None:
            raise HTTPException(status_code=503, detail={"code": "approval_service_unavailable"})
        try:
            decision_state = await approvals.respond(
                approval_id,
                principal_id=_principal_id(request),
                operation=body.operation,
                payload=body.payload,
                policy_revision=body.policy_revision,
                approved=body.approved,
            )
            proposal_state = await store.record_patch_review(
                attempt_id=body.attempt_id,
                approval_id=approval_id,
            )
        except ApprovalConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={"code": exc.reason_code, "message": "Approval is no longer valid"},
            ) from exc
        except ExecutionStoreConflict as exc:
            raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
        await _record_manual_action(
            request,
            action="approval_decision",
            attempt_id=body.attempt_id,
            contract_result="confirmed" if body.approved else "blocked",
            details={"approval_id": approval_id, "approved": body.approved},
        )
        return {
            "approval_id": approval_id,
            "state": decision_state.value,
            "proposal_state": proposal_state,
            "attempt_id": record["attempt_id"],
        }
    try:
        decision_state = await service.respond_approval(
            approval_id,
            attempt_id=body.attempt_id,
            principal_id=_principal_id(request),
            operation=body.operation,
            payload=body.payload,
            policy_revision=body.policy_revision,
            approved=body.approved,
        )
    except ApprovalConflict as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code, "message": "Approval is no longer valid"},
        ) from exc
    except ExecutionUnavailable as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code, "message": "Approval could not be delivered"},
        ) from exc
    await _record_manual_action(
        request,
        action="approval_decision",
        attempt_id=body.attempt_id,
        contract_result="confirmed" if body.approved else "blocked",
        details={"approval_id": approval_id, "approved": body.approved},
    )
    return {"approval_id": approval_id, "state": decision_state.value}
