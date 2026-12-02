"""Run-scoped capability tokens for the constrained async tool bridge."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import secrets
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from agntspace.agent_execution.approvals import (
    ApprovalConflict,
    ApprovalRequest,
    ApprovalService,
    ApprovalState,
    operation_digest,
)
from agntspace.agent_execution.models import ExecutionRequest


class CapabilityRefused(PermissionError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


class ToolBridgeRefused(PermissionError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


@dataclass(frozen=True)
class IssuedCapability:
    token: str
    principal_id: str
    project_id: str
    execution_id: str
    attempt_id: str
    operations: tuple[str, ...]
    policy_revision: str
    expires_at: str


ToolHandler = Callable[[ExecutionRequest, dict[str, Any]], Awaitable[Any]]
ApprovalCallback = Callable[[ApprovalRequest], Awaitable[None]]


@dataclass(frozen=True)
class RunToolDefinition:
    """One host-owned tool mapped to exactly one governed operation."""

    name: str
    operation: str
    description: str
    input_schema: Mapping[str, Any]
    handler: ToolHandler
    requires_confirmation: bool = False


_TOOL_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_MAX_TOOL_RESULT_BYTES = 64 * 1024


def _now() -> datetime:
    return datetime.now(UTC)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class RunCapabilityService:
    """Issue opaque bearer capabilities; persist hashes, never token values."""

    def __init__(self, db, *, connection_lock: asyncio.Lock | None = None) -> None:  # noqa: ANN001
        self._db = db
        self._lock = connection_lock or asyncio.Lock()

    async def issue(
        self,
        *,
        principal_id: str,
        project_id: str,
        execution_id: str,
        attempt_id: str,
        operations: tuple[str, ...],
        policy_revision: str,
        ttl_seconds: int = 300,
    ) -> IssuedCapability:
        if not all((principal_id, project_id, execution_id, attempt_id, policy_revision)):
            raise ValueError("capability scope fields are required")
        normalized = tuple(sorted({item.strip() for item in operations if item.strip()}))
        if not normalized or ttl_seconds < 1:
            raise ValueError("operations and positive ttl_seconds are required")
        token = secrets.token_urlsafe(32)
        now = _now()
        expires_at = (now + timedelta(seconds=ttl_seconds)).isoformat()
        async with self._lock:
            await self._db.execute(
                "INSERT INTO agent_execution_capabilities "
                "(token_hash, principal_id, project_id, execution_id, attempt_id, "
                "operations_json, policy_revision, created_at, expires_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    _token_hash(token),
                    principal_id,
                    project_id,
                    execution_id,
                    attempt_id,
                    json.dumps(normalized),
                    policy_revision,
                    now.isoformat(),
                    expires_at,
                ),
            )
            await self._db.commit()
        return IssuedCapability(
            token,
            principal_id,
            project_id,
            execution_id,
            attempt_id,
            normalized,
            policy_revision,
            expires_at,
        )

    async def authorize(
        self,
        token: str,
        *,
        principal_id: str,
        project_id: str,
        execution_id: str,
        attempt_id: str,
        operation: str,
        policy_revision: str,
    ) -> None:
        cursor = await self._db.execute(
            "SELECT principal_id, project_id, execution_id, attempt_id, operations_json, "
            "policy_revision, expires_at, revoked_at FROM agent_execution_capabilities "
            "WHERE token_hash = ?",
            (_token_hash(token),),
        )
        row = await cursor.fetchone()
        if row is None:
            raise CapabilityRefused("capability_unknown")
        if row[7]:
            raise CapabilityRefused("capability_revoked")
        if datetime.fromisoformat(str(row[6])) <= _now():
            raise CapabilityRefused("capability_expired")
        expected_scope = (principal_id, project_id, execution_id, attempt_id)
        if tuple(str(value) for value in row[:4]) != expected_scope:
            raise CapabilityRefused("capability_scope_mismatch")
        if str(row[5]) != policy_revision:
            raise CapabilityRefused("capability_policy_changed")
        operations = frozenset(json.loads(row[4] or "[]"))
        if operation not in operations:
            raise CapabilityRefused("capability_operation_denied")

    async def revoke_attempt(self, attempt_id: str) -> int:
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_capabilities SET revoked_at = ? "
                "WHERE attempt_id = ? AND revoked_at IS NULL",
                (_now().isoformat(), attempt_id),
            )
            await self._db.commit()
            return cursor.rowcount


class RunToolSession:
    """In-memory tool surface whose authority is a persisted run capability."""

    def __init__(
        self,
        capabilities: RunCapabilityService,
        request: ExecutionRequest,
        issued: IssuedCapability,
        definitions: tuple[RunToolDefinition, ...],
        approval_service: ApprovalService | None = None,
        effect_store=None,  # noqa: ANN001
    ) -> None:
        self._capabilities = capabilities
        self._request = request
        self._issued = issued
        self._definitions = {definition.name: definition for definition in definitions}
        self._approval_service = approval_service
        self._effect_store = effect_store

    @property
    def dynamic_tools(self) -> tuple[dict[str, Any], ...]:
        return tuple({
            "type": "function",
            "name": definition.name,
            "description": definition.description,
            "inputSchema": dict(definition.input_schema),
        } for definition in self._definitions.values())

    async def execute(
        self,
        tool: str,
        arguments: Any,
        *,
        vendor_request_id: str = "",
        approval_callback: ApprovalCallback | None = None,
    ) -> Any:
        definition = self._definitions.get(tool)
        if definition is None:
            raise ToolBridgeRefused("tool_not_exposed")
        if not isinstance(arguments, dict):
            raise ToolBridgeRefused("tool_arguments_invalid")
        try:
            await self._capabilities.authorize(
                self._issued.token,
                principal_id=self._request.principal_id,
                project_id=self._request.project_id,
                execution_id=self._request.execution_id,
                attempt_id=self._request.attempt_id,
                operation=definition.operation,
                policy_revision=self._request.policy_revision,
            )
        except CapabilityRefused as exc:
            raise ToolBridgeRefused(exc.reason_code) from exc
        if definition.requires_confirmation:
            if (
                self._approval_service is None
                or approval_callback is None
                or not vendor_request_id
            ):
                raise ToolBridgeRefused("approval_callback_unavailable")
            payload = dict(arguments)
            digest = operation_digest(definition.operation, payload)
            identity = hashlib.sha256(
                (
                    f"{self._request.attempt_id}\0{vendor_request_id}\0"
                    f"{definition.operation}\0{digest}"
                ).encode()
            ).hexdigest()[:32]
            approval = ApprovalRequest(
                approval_id=f"approval-{identity}",
                execution_id=self._request.execution_id,
                attempt_id=self._request.attempt_id,
                principal_id=self._request.principal_id,
                vendor_request_id=vendor_request_id,
                operation=definition.operation,
                payload_digest=digest,
                policy_revision=self._request.policy_revision,
                # Bind approval lifetime to the already-issued capability so a
                # retried vendor callback has one stable durable identity.
                expires_at=self._issued.expires_at,
                payload=payload,
            )
            try:
                created = await self._approval_service.request(approval)
            except ApprovalConflict as exc:
                raise ToolBridgeRefused(exc.reason_code) from exc
            if not created:
                # A durable decision is authority for exactly one execution.
                # Vendor retries must never turn an old approval into a fresh
                # live read of mutable host data.
                raise ToolBridgeRefused("approval_callback_replayed")
            await approval_callback(approval)
            try:
                while True:
                    decision = await self._approval_service.state(approval.approval_id)
                    if decision in {
                        ApprovalState.APPROVED,
                        ApprovalState.DENIED,
                        ApprovalState.EXPIRED,
                    }:
                        break
                    await self._capabilities.authorize(
                        self._issued.token,
                        principal_id=self._request.principal_id,
                        project_id=self._request.project_id,
                        execution_id=self._request.execution_id,
                        attempt_id=self._request.attempt_id,
                        operation=definition.operation,
                        policy_revision=self._request.policy_revision,
                    )
                    await asyncio.sleep(0.05)
            except asyncio.CancelledError:
                await self._approval_service.expire_pending(approval.approval_id)
                raise
            except CapabilityRefused as exc:
                await self._approval_service.expire_pending(approval.approval_id)
                raise ToolBridgeRefused(exc.reason_code) from exc
            if decision != ApprovalState.APPROVED:
                reason = (
                    "approval_expired"
                    if decision == ApprovalState.EXPIRED
                    else "approval_denied"
                )
                raise ToolBridgeRefused(reason)
            # Authority may have been revoked while the user was deciding.
            try:
                await self._capabilities.authorize(
                    self._issued.token,
                    principal_id=self._request.principal_id,
                    project_id=self._request.project_id,
                    execution_id=self._request.execution_id,
                    attempt_id=self._request.attempt_id,
                    operation=definition.operation,
                    policy_revision=self._request.policy_revision,
                )
            except CapabilityRefused as exc:
                raise ToolBridgeRefused(exc.reason_code) from exc
        effectful = not (
            definition.operation == "recall:read"
            or definition.operation.endswith(":read")
        )
        if self._effect_store is not None and vendor_request_id and effectful:
            await self._effect_store.begin_effect(
                self._request.attempt_id,
                vendor_request_id,
                tool=definition.name,
            )
        result = await definition.handler(self._request, dict(arguments))
        if self._effect_store is not None and vendor_request_id and effectful:
            await self._effect_store.complete_effect(
                self._request.attempt_id,
                vendor_request_id,
                tool=definition.name,
            )
        try:
            canonical = json.dumps(
                result, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
        except (TypeError, ValueError) as exc:
            raise ToolBridgeRefused("tool_result_not_serializable") from exc
        if len(canonical.encode("utf-8")) > _MAX_TOOL_RESULT_BYTES:
            raise ToolBridgeRefused("tool_result_too_large")
        return json.loads(canonical)


class RunToolBridge:
    """Create a filtered tool session from server-admitted operations only."""

    def __init__(
        self,
        capabilities: RunCapabilityService,
        approval_service: ApprovalService | None = None,
        effect_store=None,  # noqa: ANN001
    ) -> None:
        self._capabilities = capabilities
        self._approval_service = approval_service
        self._effect_store = effect_store

    async def open(
        self,
        request: ExecutionRequest,
        definitions: tuple[RunToolDefinition, ...],
        *,
        ttl_seconds: int = 300,
    ) -> RunToolSession:
        allowed = frozenset(request.allowed_operations)
        selected: list[RunToolDefinition] = []
        names: set[str] = set()
        for definition in definitions:
            if (
                not _TOOL_NAME.fullmatch(definition.name)
                or not definition.operation.strip()
                or not definition.description.strip()
                or not isinstance(definition.input_schema, Mapping)
            ):
                raise ToolBridgeRefused("tool_definition_invalid")
            if definition.name in names:
                raise ToolBridgeRefused("tool_name_duplicate")
            names.add(definition.name)
            if definition.operation in allowed:
                selected.append(definition)
        if not selected:
            raise ToolBridgeRefused("no_tools_authorized")
        operations = tuple(definition.operation for definition in selected)
        issued = await self._capabilities.issue(
            principal_id=request.principal_id,
            project_id=request.project_id,
            execution_id=request.execution_id,
            attempt_id=request.attempt_id,
            operations=operations,
            policy_revision=request.policy_revision,
            ttl_seconds=ttl_seconds,
        )
        return RunToolSession(
            self._capabilities,
            request,
            issued,
            tuple(selected),
            self._approval_service,
            self._effect_store,
        )

