"""Durable execution lifecycle with idempotent starts and fenced leases."""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta

from agntspace.agent_execution.edit_workspace import (
    EditWorkspaceBinding,
    deserialize_edit_workspace,
    serialize_edit_workspace,
)
from agntspace.agent_execution.models import ExecutionEvent, ExecutionRequest, ExecutionStatus
from agntspace.agent_execution.patch_workspace import (
    PatchWorkspaceBinding,
    deserialize_patch_workspace_binding,
    serialize_patch_workspace_binding,
)
from agntspace.agent_execution.patch_writer import (
    AppliedPatchFile,
    PatchApplyReceipt,
    validate_patch_receipt,
)
from agntspace.agent_execution.sandbox import (
    PatchManifest,
    SourceStageRefused,
    deserialize_patch_manifest,
    patch_approval_payload,
    serialize_patch_manifest,
)


class ExecutionStoreConflict(RuntimeError):
    """A stale owner or conflicting durable identity attempted a write."""


@dataclass(frozen=True)
class ExecutionIdentity:
    execution_id: str
    attempt_id: str
    created: bool


@dataclass(frozen=True)
class AttemptLease:
    attempt_id: str
    owner: str
    generation: int
    expires_at: str
    account_backend: str = ""
    account_slot: int | None = None
    account_generation: int | None = None


@dataclass(frozen=True)
class PatchApplyLease:
    attempt_id: str
    approval_id: str
    owner: str
    generation: int
    expires_at: str
    manifest: PatchManifest


_SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_executions (
    execution_id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    principal_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    instruction TEXT NOT NULL,
    context_snapshot_ref TEXT NOT NULL,
    policy_revision TEXT NOT NULL,
    allowed_operations_json TEXT NOT NULL,
    parent_call_id TEXT NOT NULL DEFAULT '',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_execution_attempts (
    attempt_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    backend_id TEXT NOT NULL DEFAULT '',
    parent_attempt_id TEXT NOT NULL DEFAULT '',
    context_snapshot_ref TEXT NOT NULL DEFAULT '',
    policy_revision TEXT NOT NULL DEFAULT '',
    allowed_operations_json TEXT NOT NULL DEFAULT '[]',
    instruction TEXT NOT NULL DEFAULT '',
    parent_call_id TEXT NOT NULL DEFAULT '',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    checkpoint_ref TEXT NOT NULL DEFAULT '',
    transition_kind TEXT NOT NULL DEFAULT 'initial',
    quota_wait TEXT NOT NULL DEFAULT '',
    reason_code TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    lease_owner TEXT NOT NULL DEFAULT '',
    lease_generation INTEGER NOT NULL DEFAULT 0,
    lease_expires_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (execution_id) REFERENCES agent_executions(execution_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_attempts_execution
    ON agent_execution_attempts(execution_id);
CREATE TABLE IF NOT EXISTS agent_execution_events (
    event_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    attempt_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    kind TEXT NOT NULL,
    created_at TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    reason_code TEXT NOT NULL DEFAULT '',
    UNIQUE(attempt_id, sequence, event_id),
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_events_cursor
    ON agent_execution_events(attempt_id, sequence);
CREATE TABLE IF NOT EXISTS agent_execution_effects (
    attempt_id TEXT NOT NULL,
    call_id TEXT NOT NULL,
    tool TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'unknown',
    resolution TEXT NOT NULL DEFAULT '',
    started_at TEXT NOT NULL,
    completed_at TEXT,
    reconciled_at TEXT,
    PRIMARY KEY (attempt_id, call_id),
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_effects_unresolved
    ON agent_execution_effects(attempt_id, state, resolution);
CREATE TABLE IF NOT EXISTS agent_execution_approvals (
    approval_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    attempt_id TEXT NOT NULL,
    principal_id TEXT NOT NULL,
    vendor_request_id TEXT NOT NULL,
    operation TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    policy_revision TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    responded_at TEXT,
    UNIQUE(attempt_id, vendor_request_id),
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_approvals_pending
    ON agent_execution_approvals(principal_id, state, expires_at);
CREATE TABLE IF NOT EXISTS agent_execution_capabilities (
    token_hash TEXT PRIMARY KEY,
    principal_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    execution_id TEXT NOT NULL,
    attempt_id TEXT NOT NULL,
    operations_json TEXT NOT NULL,
    policy_revision TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_capabilities_attempt
    ON agent_execution_capabilities(attempt_id, expires_at);
CREATE TABLE IF NOT EXISTS agent_execution_accounts (
    backend TEXT PRIMARY KEY,
    account_ref TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    entitlement_status TEXT NOT NULL,
    billing TEXT NOT NULL,
    credential_service TEXT NOT NULL,
    runtime_id TEXT NOT NULL DEFAULT '',
    runtime_version TEXT NOT NULL DEFAULT '',
    runtime_profile TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    quota_json TEXT NOT NULL DEFAULT '{}',
    readiness_evidence TEXT NOT NULL DEFAULT '',
    reason_code TEXT NOT NULL DEFAULT '',
    generation INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    verified_at TEXT
);
CREATE TABLE IF NOT EXISTS agent_execution_account_slots (
    backend TEXT NOT NULL,
    slot_number INTEGER NOT NULL,
    attempt_id TEXT NOT NULL UNIQUE,
    lease_owner TEXT NOT NULL,
    lease_generation INTEGER NOT NULL DEFAULT 0,
    lease_expires_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (backend, slot_number),
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_execution_account_slots_attempt
    ON agent_execution_account_slots(attempt_id);
CREATE TABLE IF NOT EXISTS agent_execution_context_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    recipient TEXT NOT NULL,
    project_id TEXT NOT NULL,
    policy_revision TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_execution_results (
    attempt_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    status TEXT NOT NULL,
    output_text TEXT NOT NULL,
    output_sha256 TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    checkpoint_ref TEXT NOT NULL DEFAULT '',
    artifact_refs_json TEXT NOT NULL DEFAULT '[]',
    verification TEXT NOT NULL,
    reason_code TEXT NOT NULL DEFAULT '',
    provider_cost REAL,
    usage_json TEXT NOT NULL DEFAULT '{}',
    received_at TEXT NOT NULL,
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE TABLE IF NOT EXISTS agent_execution_outbox (
    outbox_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    attempt_id TEXT NOT NULL,
    destination_kind TEXT NOT NULL,
    destination_id TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending',
    lease_owner TEXT NOT NULL DEFAULT '',
    lease_generation INTEGER NOT NULL DEFAULT 0,
    lease_expires_at TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT NOT NULL DEFAULT '',
    delivered_ref TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    delivered_at TEXT,
    UNIQUE(attempt_id, destination_kind, destination_id),
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_results(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_execution_outbox_pending
    ON agent_execution_outbox(state, lease_expires_at);
CREATE TABLE IF NOT EXISTS agent_execution_patch_manifests (
    attempt_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    manifest_sha256 TEXT NOT NULL UNIQUE,
    manifest_json TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'proposed',
    approval_id TEXT NOT NULL DEFAULT '',
    reviewed_at TEXT,
    apply_owner TEXT NOT NULL DEFAULT '',
    apply_generation INTEGER NOT NULL DEFAULT 0,
    apply_lease_expires_at TEXT,
    applying_at TEXT,
    applied_at TEXT,
    receipt_json TEXT NOT NULL DEFAULT '',
    workspace_json TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
CREATE INDEX IF NOT EXISTS idx_agent_patch_manifests_execution
    ON agent_execution_patch_manifests(execution_id, created_at);
CREATE TABLE IF NOT EXISTS agent_execution_edit_workspaces (
    attempt_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    workspace_json TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'staged',
    error_code TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    finalized_at TEXT,
    FOREIGN KEY (attempt_id) REFERENCES agent_execution_attempts(attempt_id)
);
"""


def _now() -> datetime:
    return datetime.now(UTC)


async def fence_attempt_in_transaction(db, lease: AttemptLease, status: ExecutionStatus, reason_code: str) -> None:
    """Fence the attempt on the caller's locked connection; the caller commits or rolls back."""
    now = _now().isoformat()
    if lease.account_backend:
        slot_cursor = await db.execute(
            "DELETE FROM agent_execution_account_slots WHERE backend = ? "
            "AND slot_number = ? AND attempt_id = ? AND lease_owner = ? "
            "AND lease_generation = ?",
            (
                lease.account_backend,
                lease.account_slot,
                lease.attempt_id,
                lease.owner,
                lease.account_generation,
            ),
        )
        if slot_cursor.rowcount != 1:
            raise ExecutionStoreConflict("stale_or_expired_account_slot")
    cursor = await db.execute(
        "UPDATE agent_execution_attempts SET status = ?, reason_code = ?, lease_owner = '', "
        "lease_generation = lease_generation + 1, lease_expires_at = NULL, "
        "updated_at = ? WHERE attempt_id = ? AND lease_owner = ? "
        "AND lease_generation = ?",
        (
            status.value,
            reason_code,
            now,
            lease.attempt_id,
            lease.owner,
            lease.generation,
        ),
    )
    if cursor.rowcount != 1:
        raise ExecutionStoreConflict("stale_or_expired_lease")


class AgentExecutionStore:
    def __init__(self, db) -> None:  # noqa: ANN001 - aiosqlite connection is optional at runtime
        self._db = db
        self._connection_lock = asyncio.Lock()

    @property
    def connection_lock(self) -> asyncio.Lock:
        """The transaction lock for services sharing this SQLite connection."""
        return self._connection_lock

    async def init(self) -> None:
        async with self._connection_lock:
            await self._db.executescript(_SCHEMA)
            columns = await self._db.execute("PRAGMA table_info(agent_execution_attempts)")
            column_names = {str(row[1]) for row in await columns.fetchall()}
            if "backend_id" not in column_names:
                await self._db.execute(
                    "ALTER TABLE agent_execution_attempts "
                    "ADD COLUMN backend_id TEXT NOT NULL DEFAULT ''"
                )
            attempt_additions = {
                "parent_attempt_id": "TEXT NOT NULL DEFAULT ''",
                "context_snapshot_ref": "TEXT NOT NULL DEFAULT ''",
                "policy_revision": "TEXT NOT NULL DEFAULT ''",
                "allowed_operations_json": "TEXT NOT NULL DEFAULT '[]'",
                "instruction": "TEXT NOT NULL DEFAULT ''",
                "parent_call_id": "TEXT NOT NULL DEFAULT ''",
                "metadata_json": "TEXT NOT NULL DEFAULT '{}'",
                "checkpoint_ref": "TEXT NOT NULL DEFAULT ''",
                "transition_kind": "TEXT NOT NULL DEFAULT 'initial'",
                "quota_wait": "TEXT NOT NULL DEFAULT ''",
                "reason_code": "TEXT NOT NULL DEFAULT ''",
            }
            for name, definition in attempt_additions.items():
                if name not in column_names:
                    await self._db.execute(
                        f"ALTER TABLE agent_execution_attempts ADD COLUMN {name} {definition}"  # noqa: S608 - fixed map
                    )
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_agent_attempts_parent ON agent_execution_attempts(parent_attempt_id)"
            )
            await self._db.execute(
                "UPDATE agent_execution_attempts SET "
                "context_snapshot_ref = COALESCE(NULLIF(context_snapshot_ref, ''), "
                "(SELECT context_snapshot_ref FROM agent_executions e "
                "WHERE e.execution_id = agent_execution_attempts.execution_id)), "
                "policy_revision = COALESCE(NULLIF(policy_revision, ''), "
                "(SELECT policy_revision FROM agent_executions e "
                "WHERE e.execution_id = agent_execution_attempts.execution_id)), "
                "allowed_operations_json = CASE WHEN allowed_operations_json = '[]' THEN "
                "COALESCE((SELECT allowed_operations_json FROM agent_executions e "
                "WHERE e.execution_id = agent_execution_attempts.execution_id), '[]') "
                "ELSE allowed_operations_json END, "
                "instruction = COALESCE(NULLIF(instruction, ''), "
                "(SELECT instruction FROM agent_executions e "
                "WHERE e.execution_id = agent_execution_attempts.execution_id)), "
                "parent_call_id = COALESCE(NULLIF(parent_call_id, ''), "
                "(SELECT parent_call_id FROM agent_executions e "
                "WHERE e.execution_id = agent_execution_attempts.execution_id)), "
                "metadata_json = CASE WHEN metadata_json = '{}' THEN "
                "COALESCE((SELECT metadata_json FROM agent_executions e "
                "WHERE e.execution_id = agent_execution_attempts.execution_id), '{}') "
                "ELSE metadata_json END"
            )
            approval_columns = await self._db.execute(
                "PRAGMA table_info(agent_execution_approvals)"
            )
            approval_column_names = {str(row[1]) for row in await approval_columns.fetchall()}
            if "payload_json" not in approval_column_names:
                await self._db.execute(
                    "ALTER TABLE agent_execution_approvals "
                    "ADD COLUMN payload_json TEXT NOT NULL DEFAULT '{}'"
                )
            account_columns = await self._db.execute(
                "PRAGMA table_info(agent_execution_accounts)"
            )
            account_column_names = {
                str(row[1]) for row in await account_columns.fetchall()
            }
            if "model" not in account_column_names:
                await self._db.execute(
                    "ALTER TABLE agent_execution_accounts "
                    "ADD COLUMN model TEXT NOT NULL DEFAULT ''"
                )
            result_columns = await self._db.execute(
                "PRAGMA table_info(agent_execution_results)"
            )
            result_column_names = {str(row[1]) for row in await result_columns.fetchall()}
            if "usage_json" not in result_column_names:
                await self._db.execute(
                    "ALTER TABLE agent_execution_results "
                    "ADD COLUMN usage_json TEXT NOT NULL DEFAULT '{}'"
                )
            patch_columns = await self._db.execute(
                "PRAGMA table_info(agent_execution_patch_manifests)"
            )
            patch_column_names = {str(row[1]) for row in await patch_columns.fetchall()}
            patch_additions = {
                "approval_id": "TEXT NOT NULL DEFAULT ''",
                "reviewed_at": "TEXT",
                "apply_owner": "TEXT NOT NULL DEFAULT ''",
                "apply_generation": "INTEGER NOT NULL DEFAULT 0",
                "apply_lease_expires_at": "TEXT",
                "applying_at": "TEXT",
                "applied_at": "TEXT",
                "receipt_json": "TEXT NOT NULL DEFAULT ''",
                "workspace_json": "TEXT NOT NULL DEFAULT ''",
            }
            for name, definition in patch_additions.items():
                if name not in patch_column_names:
                    await self._db.execute(
                        f"ALTER TABLE agent_execution_patch_manifests ADD COLUMN {name} {definition}"  # noqa: S608 - fixed map
                    )
            edit_columns = await self._db.execute(
                "PRAGMA table_info(agent_execution_edit_workspaces)"
            )
            if "error_code" not in {str(row[1]) for row in await edit_columns.fetchall()}:
                await self._db.execute(
                    "ALTER TABLE agent_execution_edit_workspaces "
                    "ADD COLUMN error_code TEXT NOT NULL DEFAULT ''"
                )
            await self._db.commit()

    async def create(self, request: ExecutionRequest, *, backend_id: str = "") -> ExecutionIdentity:
        """Create one execution/attempt, or return the prior idempotent pair."""
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT execution_id, principal_id, project_id, instruction, "
                    "context_snapshot_ref, policy_revision, allowed_operations_json, "
                    "parent_call_id, metadata_json FROM agent_executions "
                    "WHERE idempotency_key = ?",
                    (request.idempotency_key,),
                )
                row = await cursor.fetchone()
                if row is not None:
                    expected = (
                        request.execution_id,
                        request.principal_id,
                        request.project_id,
                        request.instruction,
                        request.context_snapshot_ref,
                        request.policy_revision,
                        json.dumps(request.allowed_operations),
                        request.parent_call_id,
                        json.dumps(request.metadata, sort_keys=True),
                    )
                    if tuple(row) != expected:
                        raise ExecutionStoreConflict("idempotency_identity_conflict")
                    attempt = await self._db.execute(
                        "SELECT attempt_id FROM agent_execution_attempts "
                        "WHERE execution_id = ? ORDER BY created_at, attempt_id LIMIT 1",
                        (request.execution_id,),
                    )
                    attempt_row = await attempt.fetchone()
                    await self._db.commit()
                    if attempt_row is None:
                        raise ExecutionStoreConflict("execution_missing_attempt")
                    return ExecutionIdentity(request.execution_id, str(attempt_row[0]), False)

                now = _now().isoformat()
                await self._db.execute(
                    "INSERT INTO agent_executions "
                    "(execution_id, idempotency_key, principal_id, project_id, instruction, "
                    "context_snapshot_ref, policy_revision, allowed_operations_json, "
                    "parent_call_id, metadata_json, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        request.execution_id,
                        request.idempotency_key,
                        request.principal_id,
                        request.project_id,
                        request.instruction,
                        request.context_snapshot_ref,
                        request.policy_revision,
                        json.dumps(request.allowed_operations),
                        request.parent_call_id,
                        json.dumps(request.metadata, sort_keys=True),
                        now,
                    ),
                )
                await self._db.execute(
                    "INSERT INTO agent_execution_attempts "
                    "(attempt_id, execution_id, backend_id, context_snapshot_ref, "
                    "policy_revision, allowed_operations_json, instruction, parent_call_id, "
                    "metadata_json, status, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        request.attempt_id,
                        request.execution_id,
                        backend_id,
                        request.context_snapshot_ref,
                        request.policy_revision,
                        json.dumps(request.allowed_operations),
                        request.instruction,
                        request.parent_call_id,
                        json.dumps(request.metadata, sort_keys=True),
                        ExecutionStatus.QUEUED.value,
                        now,
                        now,
                    ),
                )
                await self._db.commit()
                return ExecutionIdentity(request.execution_id, request.attempt_id, True)
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def create_followup(
        self,
        request: ExecutionRequest,
        *,
        backend_id: str,
        parent_attempt_id: str,
        transition_kind: str,
        checkpoint_ref: str = "",
    ) -> ExecutionIdentity:
        """Create one reauthorized resume/switch attempt under an existing execution."""
        if transition_kind not in {"resume", "switch", "failover"}:
            raise ValueError("invalid_transition_kind")
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                existing = await self._db.execute(
                    "SELECT execution_id, parent_attempt_id, backend_id, context_snapshot_ref, "
                    "policy_revision, allowed_operations_json, instruction, parent_call_id, "
                    "metadata_json, checkpoint_ref, transition_kind "
                    "FROM agent_execution_attempts WHERE attempt_id = ?",
                    (request.attempt_id,),
                )
                existing_row = await existing.fetchone()
                expected = (
                    request.execution_id,
                    parent_attempt_id,
                    backend_id,
                    request.context_snapshot_ref,
                    request.policy_revision,
                    json.dumps(request.allowed_operations),
                    request.instruction,
                    request.parent_call_id,
                    json.dumps(request.metadata, sort_keys=True),
                    checkpoint_ref,
                    transition_kind,
                )
                if existing_row is not None:
                    if tuple(existing_row) != expected:
                        raise ExecutionStoreConflict("followup_identity_conflict")
                    await self._db.commit()
                    return ExecutionIdentity(request.execution_id, request.attempt_id, False)
                execution = await self._db.execute(
                    "SELECT principal_id, project_id FROM agent_executions WHERE execution_id = ?",
                    (request.execution_id,),
                )
                execution_row = await execution.fetchone()
                if execution_row is None:
                    raise ExecutionStoreConflict("execution_not_found")
                if tuple(execution_row) != (request.principal_id, request.project_id):
                    raise ExecutionStoreConflict("followup_owner_or_project_changed")
                parent = await self._db.execute(
                    "SELECT execution_id, status, quota_wait FROM agent_execution_attempts WHERE attempt_id = ?",
                    (parent_attempt_id,),
                )
                parent_row = await parent.fetchone()
                if parent_row is None or str(parent_row[0]) != request.execution_id:
                    raise ExecutionStoreConflict("parent_attempt_not_found")
                if transition_kind == "failover" and parent_row[2]:
                    raise ExecutionStoreConflict("owner_deferred_quota_recovery")
                if str(parent_row[1]) not in {
                    ExecutionStatus.COMPLETED.value,
                    ExecutionStatus.FAILED.value,
                    ExecutionStatus.CANCELLED.value,
                    ExecutionStatus.INTERRUPTED.value,
                }:
                    raise ExecutionStoreConflict("parent_attempt_not_terminal")
                # A follow-up is a hard authority boundary. Invalidate any
                # stale worker lease even if terminal cleanup was interrupted.
                await self._db.execute(
                    "UPDATE agent_execution_attempts SET lease_owner = '', "
                    "lease_generation = lease_generation + 1, lease_expires_at = NULL, "
                    "quota_wait = CASE WHEN quota_wait != '' THEN 'continued' ELSE '' END "
                    "WHERE attempt_id = ?",
                    (parent_attempt_id,),
                )
                now = _now().isoformat()
                await self._db.execute(
                    "INSERT INTO agent_execution_attempts "
                    "(attempt_id, execution_id, backend_id, parent_attempt_id, "
                    "context_snapshot_ref, policy_revision, allowed_operations_json, "
                    "instruction, parent_call_id, metadata_json, checkpoint_ref, "
                    "transition_kind, status, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        request.attempt_id,
                        request.execution_id,
                        backend_id,
                        parent_attempt_id,
                        request.context_snapshot_ref,
                        request.policy_revision,
                        json.dumps(request.allowed_operations),
                        request.instruction,
                        request.parent_call_id,
                        json.dumps(request.metadata, sort_keys=True),
                        checkpoint_ref,
                        transition_kind,
                        ExecutionStatus.QUEUED.value,
                        now,
                        now,
                    ),
                )
                await self._db.commit()
                return ExecutionIdentity(request.execution_id, request.attempt_id, True)
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def get_execution_record(self, attempt_id: str) -> dict | None:
        """Return a secret-free execution projection for API/CLI/UI consumers."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT e.execution_id, a.attempt_id, a.backend_id, a.status, "
                "e.principal_id, e.project_id, a.context_snapshot_ref, a.policy_revision, "
                "a.allowed_operations_json, a.parent_call_id, a.metadata_json, "
                "e.created_at, a.updated_at, a.parent_attempt_id, "
                "EXISTS (SELECT 1 FROM agent_execution_results r WHERE r.attempt_id = a.attempt_id "
                "AND r.execution_id = a.execution_id AND r.checkpoint_ref <> ''), "
                "a.transition_kind, a.reason_code, a.quota_wait, "
                "EXISTS(SELECT 1 FROM agent_execution_attempts c WHERE c.parent_attempt_id=a.attempt_id), "
                "(SELECT w.state FROM agent_execution_edit_workspaces w WHERE w.attempt_id=a.attempt_id), "
                "(SELECT w.error_code FROM agent_execution_edit_workspaces w WHERE w.attempt_id=a.attempt_id) "
                "FROM agent_execution_attempts a "
                "JOIN agent_executions e ON e.execution_id = a.execution_id "
                "WHERE a.attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        return self._record(row) if row is not None else None

    async def get_attempt_request(self, attempt_id: str) -> ExecutionRequest | None:
        """Return the private canonical request for trusted recovery code only."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT a.execution_id, a.attempt_id, e.idempotency_key, e.principal_id, "
                "e.project_id, a.instruction, a.context_snapshot_ref, a.policy_revision, "
                "a.allowed_operations_json, a.parent_call_id, a.metadata_json "
                "FROM agent_execution_attempts a JOIN agent_executions e "
                "ON e.execution_id = a.execution_id WHERE a.attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        if row is None:
            return None
        return ExecutionRequest(
            execution_id=str(row[0]),
            attempt_id=str(row[1]),
            idempotency_key=str(row[2]),
            principal_id=str(row[3]),
            project_id=str(row[4]),
            instruction=str(row[5]),
            context_snapshot_ref=str(row[6]),
            policy_revision=str(row[7]),
            allowed_operations=tuple(json.loads(row[8] or "[]")),
            parent_call_id=str(row[9] or ""),
            metadata=json.loads(row[10] or "{}"),
        )

    async def save_patch_manifest(self, manifest: PatchManifest) -> bool:
        """Persist one immutable proposal per attempt; identical replay is a no-op."""
        manifest_json = serialize_patch_manifest(manifest)
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                attempt = await self._db.execute(
                    "SELECT execution_id FROM agent_execution_attempts WHERE attempt_id = ?",
                    (manifest.attempt_id,),
                )
                attempt_row = await attempt.fetchone()
                if attempt_row is None:
                    raise ExecutionStoreConflict("patch_manifest_attempt_unknown")
                if str(attempt_row[0]) != manifest.execution_id:
                    raise ExecutionStoreConflict("patch_manifest_execution_mismatch")
                existing = await self._db.execute(
                    "SELECT execution_id, manifest_sha256, manifest_json "
                    "FROM agent_execution_patch_manifests WHERE attempt_id = ?",
                    (manifest.attempt_id,),
                )
                row = await existing.fetchone()
                expected = (manifest.execution_id, manifest.manifest_sha256, manifest_json)
                if row is not None:
                    if tuple(row) != expected:
                        raise ExecutionStoreConflict("patch_manifest_replay_mismatch")
                    await self._db.commit()
                    return False
                await self._db.execute(
                    "INSERT INTO agent_execution_patch_manifests "
                    "(attempt_id, execution_id, manifest_sha256, manifest_json, created_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        manifest.attempt_id,
                        manifest.execution_id,
                        manifest.manifest_sha256,
                        manifest_json,
                        _now().isoformat(),
                    ),
                )
                await self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def save_edit_workspace(self, binding: EditWorkspaceBinding) -> bool:
        """Persist one immutable staged workspace after the attempt is admitted."""
        serialized = serialize_edit_workspace(binding)
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                attempt = await self._db.execute(
                    "SELECT execution_id FROM agent_execution_attempts WHERE attempt_id = ?",
                    (binding.attempt_id,),
                )
                attempt_row = await attempt.fetchone()
                if attempt_row is None:
                    raise ExecutionStoreConflict("edit_workspace_attempt_unknown")
                if str(attempt_row[0]) != binding.execution_id:
                    raise ExecutionStoreConflict("edit_workspace_execution_mismatch")
                existing = await self._db.execute(
                    "SELECT execution_id, workspace_json FROM agent_execution_edit_workspaces "
                    "WHERE attempt_id = ?",
                    (binding.attempt_id,),
                )
                row = await existing.fetchone()
                if row is not None:
                    if tuple(row) != (binding.execution_id, serialized):
                        raise ExecutionStoreConflict("edit_workspace_replay_mismatch")
                    await self._db.commit()
                    return False
                await self._db.execute(
                    "INSERT INTO agent_execution_edit_workspaces "
                    "(attempt_id, execution_id, workspace_json, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (binding.attempt_id, binding.execution_id, serialized, _now().isoformat()),
                )
                await self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def load_edit_workspace(self, attempt_id: str) -> EditWorkspaceBinding | None:
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT execution_id, workspace_json FROM agent_execution_edit_workspaces "
                "WHERE attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        if row is None:
            return None
        try:
            binding = deserialize_edit_workspace(str(row[1]))
        except SourceStageRefused as exc:
            raise ExecutionStoreConflict("edit_workspace_corrupt") from exc
        if binding.execution_id != str(row[0]) or binding.attempt_id != attempt_id:
            raise ExecutionStoreConflict("edit_workspace_corrupt")
        return binding

    async def finalize_edit_workspace(self, attempt_id: str) -> bool:
        """Mark staging finalized only after its immutable patch proposal persists."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_edit_workspaces SET state = 'finalized', error_code = '', "
                "finalized_at = COALESCE(finalized_at, ?) WHERE attempt_id = ? "
                "AND state IN ('staged', 'finalized')",
                (_now().isoformat(), attempt_id),
            )
            await self._db.commit()
        if cursor.rowcount != 1:
            raise ExecutionStoreConflict("edit_workspace_not_found")
        return True

    async def record_edit_workspace_failure(self, attempt_id: str, error_code: str) -> bool:
        """Keep a safe reason visible while a completed edit remains retryable."""
        if not error_code or not error_code.isascii() or not all(
            char.islower() or char.isdigit() or char == "_" for char in error_code
        ) or len(error_code) > 80:
            raise ValueError("invalid_edit_workspace_error_code")
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_edit_workspaces SET error_code = ? "
                "WHERE attempt_id = ? AND state = 'staged'",
                (error_code, attempt_id),
            )
            await self._db.commit()
        return cursor.rowcount == 1

    async def pending_edit_workspace_attempt_ids(self) -> tuple[str, ...]:
        """Return completed attempts whose staged proposal was not yet frozen."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT w.attempt_id FROM agent_execution_edit_workspaces w "
                "JOIN agent_execution_attempts a ON a.attempt_id = w.attempt_id "
                "WHERE w.state = 'staged' AND a.status = ? "
                "ORDER BY w.created_at, w.attempt_id",
                (ExecutionStatus.COMPLETED.value,),
            )
            rows = await cursor.fetchall()
        return tuple(str(row[0]) for row in rows)

    async def load_patch_manifest(self, attempt_id: str) -> PatchManifest | None:
        """Load and integrity-check a durable proposal after restart."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT manifest_sha256, manifest_json "
                "FROM agent_execution_patch_manifests WHERE attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        if row is None:
            return None
        try:
            manifest = deserialize_patch_manifest(str(row[1]))
        except SourceStageRefused as exc:
            raise ExecutionStoreConflict("patch_manifest_corrupt") from exc
        if manifest.manifest_sha256 != str(row[0]) or manifest.attempt_id != attempt_id:
            raise ExecutionStoreConflict("patch_manifest_corrupt")
        return manifest

    async def bind_patch_workspace(
        self, *, attempt_id: str, binding: PatchWorkspaceBinding
    ) -> bool:
        """Persist one immutable, host-qualified recovery workspace."""
        serialized = serialize_patch_workspace_binding(binding)
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT execution_id, manifest_json, workspace_json "
                    "FROM agent_execution_patch_manifests WHERE attempt_id = ?",
                    (attempt_id,),
                )
                row = await cursor.fetchone()
                if row is None:
                    raise ExecutionStoreConflict("patch_manifest_not_found")
                try:
                    manifest = deserialize_patch_manifest(str(row[1]))
                except SourceStageRefused as exc:
                    raise ExecutionStoreConflict("patch_manifest_corrupt") from exc
                if (
                    attempt_id != binding.attempt_id
                    or str(row[0]) != binding.execution_id
                    or manifest.execution_id != binding.execution_id
                    or manifest.attempt_id != binding.attempt_id
                ):
                    raise ExecutionStoreConflict("patch_workspace_identity_mismatch")
                existing = str(row[2] or "")
                if existing:
                    if existing != serialized:
                        raise ExecutionStoreConflict("patch_workspace_replay_mismatch")
                    await self._db.commit()
                    return False
                updated = await self._db.execute(
                    "UPDATE agent_execution_patch_manifests SET workspace_json = ? "
                    "WHERE attempt_id = ? AND workspace_json = ''",
                    (serialized, attempt_id),
                )
                if updated.rowcount != 1:
                    raise ExecutionStoreConflict("patch_workspace_replay_mismatch")
                await self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def load_patch_workspace(
        self, attempt_id: str
    ) -> PatchWorkspaceBinding | None:
        """Load integrity-checked internal recovery metadata."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT execution_id, workspace_json FROM agent_execution_patch_manifests "
                "WHERE attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        if row is None or not row[1]:
            return None
        try:
            binding = deserialize_patch_workspace_binding(str(row[1]))
        except SourceStageRefused as exc:
            raise ExecutionStoreConflict("patch_workspace_corrupt") from exc
        if binding.execution_id != str(row[0]) or binding.attempt_id != attempt_id:
            raise ExecutionStoreConflict("patch_workspace_corrupt")
        return binding

    async def bind_patch_approval(self, *, attempt_id: str, approval_id: str) -> bool:
        """Bind a pending exact-payload owner approval to one immutable proposal."""
        from agntspace.agent_execution.approvals import ApprovalState, operation_digest

        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                proposal_cursor = await self._db.execute(
                    "SELECT p.execution_id, p.manifest_json, p.state, p.approval_id, "
                    "e.principal_id, a.policy_revision "
                    "FROM agent_execution_patch_manifests p "
                    "JOIN agent_execution_attempts a ON a.attempt_id = p.attempt_id "
                    "JOIN agent_executions e ON e.execution_id = p.execution_id "
                    "WHERE p.attempt_id = ?",
                    (attempt_id,),
                )
                proposal = await proposal_cursor.fetchone()
                if proposal is None:
                    raise ExecutionStoreConflict("patch_manifest_not_found")
                already_bound = (
                    str(proposal[2]) == "review_pending" and str(proposal[3]) == approval_id
                )
                if not already_bound and (str(proposal[2]) != "proposed" or str(proposal[3])):
                    raise ExecutionStoreConflict("patch_review_already_bound")
                try:
                    manifest = deserialize_patch_manifest(str(proposal[1]))
                except SourceStageRefused as exc:
                    raise ExecutionStoreConflict("patch_manifest_corrupt") from exc
                approval_cursor = await self._db.execute(
                    "SELECT execution_id, attempt_id, principal_id, operation, payload_digest, "
                    "payload_json, policy_revision, state FROM agent_execution_approvals "
                    "WHERE approval_id = ?",
                    (approval_id,),
                )
                approval = await approval_cursor.fetchone()
                if approval is None:
                    raise ExecutionStoreConflict("patch_approval_not_found")
                payload = patch_approval_payload(manifest)
                operation = "workspace:apply_patch"
                expected = (
                    str(proposal[0]),
                    attempt_id,
                    str(proposal[4]),
                    operation,
                    operation_digest(operation, payload),
                    json.dumps(payload, sort_keys=True, separators=(",", ":")),
                    str(proposal[5]),
                    ApprovalState.PENDING.value,
                )
                if tuple(approval) != expected:
                    raise ExecutionStoreConflict("patch_approval_binding_mismatch")
                if already_bound:
                    await self._db.commit()
                    return False
                cursor = await self._db.execute(
                    "UPDATE agent_execution_patch_manifests "
                    "SET state = 'review_pending', approval_id = ? "
                    "WHERE attempt_id = ? AND state = 'proposed' AND approval_id = ''",
                    (approval_id, attempt_id),
                )
                if cursor.rowcount != 1:
                    raise ExecutionStoreConflict("patch_review_already_bound")
                await self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def record_patch_review(self, *, attempt_id: str, approval_id: str) -> str:
        """Project a committed approval decision into proposal state exactly once."""
        from agntspace.agent_execution.approvals import ApprovalState

        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT p.state, p.approval_id, a.state "
                    "FROM agent_execution_patch_manifests p "
                    "JOIN agent_execution_approvals a ON a.approval_id = p.approval_id "
                    "WHERE p.attempt_id = ?",
                    (attempt_id,),
                )
                row = await cursor.fetchone()
                if row is None or str(row[1]) != approval_id:
                    raise ExecutionStoreConflict("patch_approval_binding_mismatch")
                approval_state = ApprovalState(str(row[2]))
                if approval_state not in {ApprovalState.APPROVED, ApprovalState.DENIED}:
                    raise ExecutionStoreConflict("patch_approval_not_terminal")
                desired = "approved" if approval_state is ApprovalState.APPROVED else "denied"
                if str(row[0]) == desired:
                    await self._db.commit()
                    return desired
                if str(row[0]) != "review_pending":
                    raise ExecutionStoreConflict("patch_review_state_conflict")
                updated = await self._db.execute(
                    "UPDATE agent_execution_patch_manifests SET state = ?, reviewed_at = ? "
                    "WHERE attempt_id = ? AND approval_id = ? AND state = 'review_pending'",
                    (desired, _now().isoformat(), attempt_id, approval_id),
                )
                if updated.rowcount != 1:
                    raise ExecutionStoreConflict("patch_review_state_conflict")
                await self._db.commit()
                return desired
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def get_patch_proposal(self, attempt_id: str) -> dict | None:
        """Return a secret-free proposal summary suitable for review surfaces."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT manifest_json, state, approval_id, created_at, reviewed_at, "
                "applied_at, receipt_json "
                "FROM agent_execution_patch_manifests WHERE attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        if row is None:
            return None
        try:
            manifest = deserialize_patch_manifest(str(row[0]))
        except SourceStageRefused as exc:
            raise ExecutionStoreConflict("patch_manifest_corrupt") from exc
        return {
            "execution_id": manifest.execution_id,
            "attempt_id": manifest.attempt_id,
            "manifest_sha256": manifest.manifest_sha256,
            "state": str(row[1]),
            "approval_id": str(row[2]),
            "created_at": str(row[3]),
            "reviewed_at": str(row[4] or ""),
            "applied_at": str(row[5] or ""),
            "receipt_available": bool(row[6]),
            "files": patch_approval_payload(manifest)["files"],
            "verification": patch_approval_payload(manifest)["verification"],
        }

    async def get_patch_apply_receipt(self, attempt_id: str) -> PatchApplyReceipt:
        """Read and verify the durable receipt for an already applied proposal."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT manifest_json, state, approval_id, receipt_json "
                "FROM agent_execution_patch_manifests WHERE attempt_id = ?",
                (attempt_id,),
            )
            row = await cursor.fetchone()
        if row is None or str(row[1]) != "applied" or not row[3]:
            raise ExecutionStoreConflict("patch_apply_receipt_unavailable")
        try:
            manifest = deserialize_patch_manifest(str(row[0]))
            payload = json.loads(str(row[3]))
            required = {
                "execution_id", "attempt_id", "approval_id", "manifest_sha256",
                "files", "applied_at", "receipt_sha256",
            }
            if not isinstance(payload, dict) or set(payload) != required:
                raise ValueError("receipt shape")
            if not isinstance(payload["files"], list) or any(
                not isinstance(item, dict)
                or set(item) != {"path", "operation", "content_sha256"}
                for item in payload["files"]
            ):
                raise ValueError("receipt files")
            receipt = PatchApplyReceipt(
                execution_id=payload["execution_id"],
                attempt_id=payload["attempt_id"],
                approval_id=payload["approval_id"],
                manifest_sha256=payload["manifest_sha256"],
                files=tuple(AppliedPatchFile(**item) for item in payload["files"]),
                applied_at=payload["applied_at"],
                receipt_sha256=payload["receipt_sha256"],
            )
            if receipt.attempt_id != attempt_id or receipt.approval_id != str(row[2]):
                raise ValueError("receipt identity")
            validate_patch_receipt(
                receipt=receipt,
                manifest=manifest,
                approval_id=str(row[2]),
            )
        except (SourceStageRefused, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ExecutionStoreConflict("patch_apply_receipt_corrupt") from exc
        return receipt

    async def begin_patch_apply(
        self,
        *,
        attempt_id: str,
        approval_id: str,
        owner: str,
        lease_seconds: int = 60,
    ) -> PatchApplyLease | None:
        """Acquire a fenced host-writer lease after rechecking exact approval."""
        from agntspace.agent_execution.approvals import ApprovalState, operation_digest

        if not owner or lease_seconds < 1:
            raise ValueError("owner and positive lease_seconds are required")
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT p.execution_id, p.manifest_json, p.manifest_sha256, p.state, "
                    "p.approval_id, p.apply_owner, p.apply_generation, p.apply_lease_expires_at, "
                    "e.principal_id, a.policy_revision, r.execution_id, r.attempt_id, "
                    "r.principal_id, r.operation, r.payload_digest, r.payload_json, "
                    "r.policy_revision, r.state "
                    "FROM agent_execution_patch_manifests p "
                    "JOIN agent_execution_attempts a ON a.attempt_id = p.attempt_id "
                    "JOIN agent_executions e ON e.execution_id = p.execution_id "
                    "JOIN agent_execution_approvals r ON r.approval_id = p.approval_id "
                    "WHERE p.attempt_id = ?",
                    (attempt_id,),
                )
                row = await cursor.fetchone()
                if row is None or str(row[4]) != approval_id:
                    raise ExecutionStoreConflict("patch_approval_binding_mismatch")
                try:
                    manifest = deserialize_patch_manifest(str(row[1]))
                except SourceStageRefused as exc:
                    raise ExecutionStoreConflict("patch_manifest_corrupt") from exc
                payload = patch_approval_payload(manifest)
                operation = "workspace:apply_patch"
                expected_approval = (
                    str(row[0]),
                    attempt_id,
                    str(row[8]),
                    operation,
                    operation_digest(operation, payload),
                    json.dumps(payload, sort_keys=True, separators=(",", ":")),
                    str(row[9]),
                    ApprovalState.APPROVED.value,
                )
                if tuple(row[10:18]) != expected_approval:
                    raise ExecutionStoreConflict("patch_approval_binding_mismatch")
                state = str(row[3])
                if state == "applied":
                    await self._db.commit()
                    return None
                now = _now()
                expiry = datetime.fromisoformat(str(row[7])) if row[7] else None
                if state == "applying" and str(row[5]) != owner and expiry and expiry > now:
                    raise ExecutionStoreConflict("patch_apply_lease_held")
                if state not in {"approved", "applying"}:
                    raise ExecutionStoreConflict("patch_not_approved")
                generation = int(row[6]) + 1
                expires_at = (now + timedelta(seconds=lease_seconds)).isoformat()
                updated = await self._db.execute(
                    "UPDATE agent_execution_patch_manifests SET state = 'applying', "
                    "apply_owner = ?, apply_generation = ?, apply_lease_expires_at = ?, "
                    "applying_at = COALESCE(applying_at, ?) WHERE attempt_id = ? "
                    "AND state IN ('approved', 'applying')",
                    (owner, generation, expires_at, now.isoformat(), attempt_id),
                )
                if updated.rowcount != 1:
                    raise ExecutionStoreConflict("patch_apply_state_conflict")
                await self._db.commit()
                return PatchApplyLease(
                    attempt_id,
                    approval_id,
                    owner,
                    generation,
                    expires_at,
                    manifest,
                )
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def complete_patch_apply(
        self,
        lease: PatchApplyLease,
        receipt: PatchApplyReceipt,
    ) -> bool:
        """Commit one exact writer receipt only while the fence is current."""
        if (
            receipt.execution_id != lease.manifest.execution_id
            or receipt.attempt_id != lease.attempt_id
            or receipt.approval_id != lease.approval_id
            or receipt.manifest_sha256 != lease.manifest.manifest_sha256
        ):
            raise ExecutionStoreConflict("patch_apply_receipt_mismatch")
        try:
            validate_patch_receipt(
                receipt=receipt,
                manifest=lease.manifest,
                approval_id=lease.approval_id,
            )
        except SourceStageRefused as exc:
            raise ExecutionStoreConflict("patch_apply_receipt_mismatch") from exc
        receipt_json = json.dumps(asdict(receipt), sort_keys=True, separators=(",", ":"))
        async with self._connection_lock:
            now = _now()
            cursor = await self._db.execute(
                "UPDATE agent_execution_patch_manifests SET state = 'applied', "
                "applied_at = ?, receipt_json = ?, apply_lease_expires_at = NULL "
                "WHERE attempt_id = ? AND approval_id = ? AND state = 'applying' "
                "AND apply_owner = ? AND apply_generation = ? AND apply_lease_expires_at > ?",
                (
                    receipt.applied_at,
                    receipt_json,
                    lease.attempt_id,
                    lease.approval_id,
                    lease.owner,
                    lease.generation,
                    now.isoformat(),
                ),
            )
            await self._db.commit()
            if cursor.rowcount != 1:
                raise ExecutionStoreConflict("patch_apply_lease_stale")
        return True

    async def expired_patch_applies(self, *, at: datetime | None = None) -> tuple[tuple[str, str], ...]:
        """Return only interrupted applies whose prior writer fence has expired."""
        cutoff = (at or _now()).isoformat()
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT attempt_id, approval_id FROM agent_execution_patch_manifests "
                "WHERE state = 'applying' AND approval_id != '' "
                "AND apply_lease_expires_at IS NOT NULL AND apply_lease_expires_at <= ? "
                "ORDER BY applying_at, attempt_id",
                (cutoff,),
            )
            rows = await cursor.fetchall()
        return tuple((str(row[0]), str(row[1])) for row in rows)

    async def attempted_target_ids(self, execution_id: str, *, exclude_attempt_id: str = "") -> tuple[str, ...]:
        """Return prior target IDs in stable attempt order for failover limits."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT attempt_id, metadata_json FROM agent_execution_attempts "
                "WHERE execution_id = ? ORDER BY created_at, attempt_id",
                (execution_id,),
            )
            rows = await cursor.fetchall()
        target_ids: list[str] = []
        for attempt, raw_metadata in rows:
            if str(attempt) == exclude_attempt_id:
                continue
            metadata = json.loads(raw_metadata or "{}")
            target_id = str(metadata.get("target_id") or metadata.get("actual_target_id") or "")
            if target_id:
                target_ids.append(target_id)
        return tuple(target_ids)

    async def failed_target_ids_since(self, *, seconds: int) -> tuple[str, ...]:
        """Targets with eligible terminal failures inside a durable cooldown window."""
        if seconds <= 0:
            return ()
        cutoff = (_now() - timedelta(seconds=seconds)).isoformat()
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT metadata_json FROM agent_execution_attempts "
                "WHERE status IN (?, ?) AND reason_code IN (?, ?, ?, ?) AND updated_at >= ?",
                (
                    ExecutionStatus.FAILED.value,
                    ExecutionStatus.INTERRUPTED.value,
                    "quota_exhausted",
                    "rate_limited",
                    "provider_outage",
                    "provider_unavailable",
                    cutoff,
                ),
            )
            rows = await cursor.fetchall()
        targets = []
        for (raw_metadata,) in rows:
            metadata = json.loads(raw_metadata or "{}")
            target_id = str(metadata.get("actual_target_id") or metadata.get("target_id") or "")
            if target_id:
                targets.append(target_id)
        return tuple(dict.fromkeys(targets))

    async def list_execution_records(
        self,
        *,
        principal_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """List only one principal's executions; instructions are never projected."""
        bounded_limit = max(1, min(int(limit), 100))
        bounded_offset = max(0, int(offset))
        async with self._connection_lock:
            count_cursor = await self._db.execute(
                "SELECT COUNT(*) FROM agent_execution_attempts a "
                "JOIN agent_executions e ON e.execution_id = a.execution_id "
                "WHERE e.principal_id = ?",
                (principal_id,),
            )
            total = int((await count_cursor.fetchone())[0])
            cursor = await self._db.execute(
                "SELECT e.execution_id, a.attempt_id, a.backend_id, a.status, "
                "e.principal_id, e.project_id, a.context_snapshot_ref, a.policy_revision, "
                "a.allowed_operations_json, a.parent_call_id, a.metadata_json, "
                "e.created_at, a.updated_at, a.parent_attempt_id, "
                "EXISTS (SELECT 1 FROM agent_execution_results r WHERE r.attempt_id = a.attempt_id "
                "AND r.execution_id = a.execution_id AND r.checkpoint_ref <> ''), "
                "a.transition_kind, a.reason_code, a.quota_wait, "
                "EXISTS(SELECT 1 FROM agent_execution_attempts c WHERE c.parent_attempt_id=a.attempt_id), "
                "(SELECT w.state FROM agent_execution_edit_workspaces w WHERE w.attempt_id=a.attempt_id), "
                "(SELECT w.error_code FROM agent_execution_edit_workspaces w WHERE w.attempt_id=a.attempt_id) "
                "FROM agent_execution_attempts a "
                "JOIN agent_executions e ON e.execution_id = a.execution_id "
                "WHERE e.principal_id = ? ORDER BY a.updated_at DESC, a.attempt_id DESC "
                "LIMIT ? OFFSET ?",
                (principal_id, bounded_limit, bounded_offset),
            )
            rows = await cursor.fetchall()
        return [self._record(row) for row in rows], total

    @staticmethod
    def _record(row) -> dict:  # noqa: ANN001
        from agntspace.agent_execution.recovery import recovery_for_reason

        raw_metadata = json.loads(row[10] or "{}")
        public_metadata_keys = {
            "target_id",
            "requested_model",
            "actual_model",
            "billing",
            "execution_location",
            "vendor_session",
            "call_kind",
            "ui_label",
            "conversation_id",
            "context_mode",
            "context_excerpt_count",
            "requested_target_id",
            "actual_target_id",
            "selection_layer",
            "selection_reason",
            "selection_confidence",
            "selection_call_id",
        }
        reason_code = str(row[16] or "")
        return {
            "execution_id": str(row[0]),
            "attempt_id": str(row[1]),
            "backend_id": str(row[2] or ""),
            "status": str(row[3]),
            "principal_id": str(row[4]),
            "project_id": str(row[5]),
            "context_snapshot_ref": str(row[6]),
            "policy_revision": str(row[7]),
            "allowed_operations": json.loads(row[8] or "[]"),
            "parent_call_id": str(row[9] or ""),
            "metadata": {
                key: value
                for key, value in raw_metadata.items()
                if key in public_metadata_keys and isinstance(value, (str, int, float, bool))
            },
            "created_at": str(row[11]),
            "updated_at": str(row[12]),
            "parent_attempt_id": str(row[13] or ""),
            "checkpoint_available": bool(row[14]),
            "transition_kind": str(row[15] or "initial"),
            "reason_code": reason_code,
            "quota_wait": str(row[17]),
            "edit_workspace_state": row[19],
            "edit_workspace_error_code": str(row[20] or ""),
            "can_wait_for_quota": (
                row[3] == "failed" and reason_code in {"rate_limited", "quota_exhausted"}
                and not row[17] and not row[18]
            ),
            "recovery": recovery_for_reason(reason_code).to_dict() if reason_code else None,
        }

    async def set_quota_wait(self, attempt_id: str, *, cancel: bool) -> bool:
        """Serialize the owner's choice against creation of a recovery attempt."""
        target = "cancelled" if cancel else "waiting"
        previous = "waiting" if cancel else ""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_attempts SET quota_wait = ?, updated_at = ? "
                "WHERE attempt_id = ? AND status = 'failed' AND reason_code IN ('quota_exhausted','rate_limited') "
                "AND quota_wait IN (?, ?) AND NOT EXISTS "
                "(SELECT 1 FROM agent_execution_attempts child WHERE child.parent_attempt_id = ?)",
                (target, _now().isoformat(), attempt_id, previous, target, attempt_id),
            )
            await self._db.commit()
            return cursor.rowcount == 1

    async def acquire_lease(
        self,
        attempt_id: str,
        owner: str,
        *,
        lease_seconds: int = 30,
        account_backend: str = "",
        account_slot: int | None = 0,
    ) -> AttemptLease | None:
        if not owner or lease_seconds < 1:
            raise ValueError("owner and positive lease_seconds are required")
        account_backend = account_backend.strip().lower()
        if account_slot is not None and account_slot < 0:
            raise ValueError("account_slot must be non-negative")
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                now = _now()
                cursor = await self._db.execute(
                    "SELECT lease_owner, lease_generation, lease_expires_at, status "
                    "FROM agent_execution_attempts WHERE attempt_id = ?",
                    (attempt_id,),
                )
                row = await cursor.fetchone()
                if row is None:
                    await self._db.commit()
                    return None
                if str(row[3]) in {
                    ExecutionStatus.COMPLETED.value,
                    ExecutionStatus.FAILED.value,
                    ExecutionStatus.CANCELLED.value,
                }:
                    await self._db.commit()
                    return None
                current_owner = str(row[0] or "")
                current_expiry = datetime.fromisoformat(row[2]) if row[2] else None
                if current_owner and current_owner != owner and current_expiry and current_expiry > now:
                    await self._db.commit()
                    return None
                generation = int(row[1]) + 1
                expires_at = (now + timedelta(seconds=lease_seconds)).isoformat()
                account_generation: int | None = None
                if account_backend:
                    if account_slot is None:
                        prior_cursor = await self._db.execute(
                            "SELECT slot_number FROM agent_execution_account_slots "
                            "WHERE backend = ? AND attempt_id = ?",
                            (account_backend, attempt_id),
                        )
                        prior_slot = await prior_cursor.fetchone()
                        if prior_slot is not None:
                            account_slot = int(prior_slot[0])
                        else:
                            slots_cursor = await self._db.execute(
                                "SELECT slot_number, lease_expires_at "
                                "FROM agent_execution_account_slots "
                                "WHERE backend = ? ORDER BY slot_number",
                                (account_backend,),
                            )
                            active_slots = {
                                int(slot_row[0])
                                for slot_row in await slots_cursor.fetchall()
                                if datetime.fromisoformat(str(slot_row[1])) > now
                            }
                            account_slot = 0
                            while account_slot in active_slots:
                                account_slot += 1
                    slot_cursor = await self._db.execute(
                        "SELECT attempt_id, lease_owner, lease_generation, lease_expires_at "
                        "FROM agent_execution_account_slots "
                        "WHERE backend = ? AND slot_number = ?",
                        (account_backend, account_slot),
                    )
                    slot_row = await slot_cursor.fetchone()
                    if slot_row is not None:
                        slot_expiry = datetime.fromisoformat(str(slot_row[3]))
                        if str(slot_row[0]) != attempt_id and slot_expiry > now:
                            await self._db.commit()
                            return None
                        account_generation = int(slot_row[2]) + 1
                    else:
                        account_generation = 1
                    await self._db.execute(
                        "INSERT INTO agent_execution_account_slots "
                        "(backend, slot_number, attempt_id, lease_owner, lease_generation, "
                        "lease_expires_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT(backend, slot_number) DO UPDATE SET "
                        "attempt_id = excluded.attempt_id, lease_owner = excluded.lease_owner, "
                        "lease_generation = excluded.lease_generation, "
                        "lease_expires_at = excluded.lease_expires_at, "
                        "updated_at = excluded.updated_at",
                        (
                            account_backend,
                            account_slot,
                            attempt_id,
                            owner,
                            account_generation,
                            expires_at,
                            now.isoformat(),
                        ),
                    )
                await self._db.execute(
                    "UPDATE agent_execution_attempts SET lease_owner = ?, "
                    "lease_generation = ?, lease_expires_at = ?, status = ?, updated_at = ? "
                    "WHERE attempt_id = ?",
                    (
                        owner,
                        generation,
                        expires_at,
                        ExecutionStatus.RUNNING.value,
                        now.isoformat(),
                        attempt_id,
                    ),
                )
                await self._db.commit()
                return AttemptLease(
                    attempt_id,
                    owner,
                    generation,
                    expires_at,
                    account_backend,
                    account_slot if account_backend else None,
                    account_generation,
                )
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def renew_lease(self, lease: AttemptLease, *, lease_seconds: int) -> None:
        """Extend both live ownership records without changing their fencing generations."""
        if lease_seconds < 1:
            raise ValueError("positive lease_seconds required")
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                now = _now()
                expiry = (now + timedelta(seconds=lease_seconds)).isoformat()
                attempt = await self._db.execute(
                    "UPDATE agent_execution_attempts SET lease_expires_at = ? "
                    "WHERE attempt_id = ? AND lease_owner = ? AND lease_generation = ? "
                    "AND lease_expires_at > ?",
                    (expiry, lease.attempt_id, lease.owner, lease.generation, now.isoformat()),
                )
                if attempt.rowcount != 1:
                    raise ExecutionStoreConflict("stale_or_expired_lease")
                if lease.account_backend:
                    slot = await self._db.execute(
                        "UPDATE agent_execution_account_slots SET lease_expires_at = ?, updated_at = ? "
                        "WHERE backend = ? AND slot_number = ? AND attempt_id = ? "
                        "AND lease_owner = ? AND lease_generation = ? AND lease_expires_at > ?",
                        (expiry, now.isoformat(), lease.account_backend, lease.account_slot,
                         lease.attempt_id, lease.owner, lease.account_generation, now.isoformat()),
                    )
                    if slot.rowcount != 1:
                        raise ExecutionStoreConflict("stale_or_expired_account_slot")
                await self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def append_event(self, event: ExecutionEvent, lease: AttemptLease) -> bool:
        """Persist an event once, rejecting every stale or expired owner."""
        async with self._connection_lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT execution_id, lease_owner, lease_generation, lease_expires_at "
                    "FROM agent_execution_attempts WHERE attempt_id = ?",
                    (event.attempt_id,),
                )
                row = await cursor.fetchone()
                now = _now()
                if (
                    row is None
                    or str(row[0]) != event.execution_id
                    or str(row[1]) != lease.owner
                    or int(row[2]) != lease.generation
                    or not row[3]
                    or datetime.fromisoformat(row[3]) <= now
                ):
                    raise ExecutionStoreConflict("stale_or_expired_lease")
                if lease.account_backend:
                    slot_cursor = await self._db.execute(
                        "SELECT attempt_id, lease_owner, lease_generation, lease_expires_at "
                        "FROM agent_execution_account_slots "
                        "WHERE backend = ? AND slot_number = ?",
                        (lease.account_backend, lease.account_slot),
                    )
                    slot = await slot_cursor.fetchone()
                    if (
                        slot is None
                        or str(slot[0]) != lease.attempt_id
                        or str(slot[1]) != lease.owner
                        or int(slot[2]) != lease.account_generation
                        or datetime.fromisoformat(str(slot[3])) <= now
                    ):
                        raise ExecutionStoreConflict("stale_or_expired_account_slot")
                cursor = await self._db.execute(
                    "INSERT OR IGNORE INTO agent_execution_events "
                    "(event_id, execution_id, attempt_id, sequence, kind, created_at, "
                    "payload_json, reason_code) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        event.event_id,
                        event.execution_id,
                        event.attempt_id,
                        event.sequence,
                        event.kind.value,
                        event.created_at,
                        json.dumps(event.payload, sort_keys=True),
                        event.reason_code,
                    ),
                )
                inserted = cursor.rowcount == 1
                await self._db.commit()
                return inserted
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def continuation_effects(self, attempt_id: str) -> tuple[dict, ...]:
        """Return identifier-only effect receipts and unresolved uncertainty."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "SELECT call_id, tool, state, resolution, started_at, completed_at, "
                "reconciled_at FROM agent_execution_effects WHERE attempt_id = ? "
                "ORDER BY started_at, call_id",
                (attempt_id,),
            )
            rows = await cursor.fetchall()
        return tuple(
            {
                "call_id": str(row[0]),
                "tool": str(row[1]),
                "state": str(row[2]),
                "resolution": str(row[3] or ""),
                "started_at": str(row[4]),
                "completed_at": str(row[5] or ""),
                "reconciled_at": str(row[6] or ""),
            }
            for row in rows
        )

    async def begin_effect(
        self, attempt_id: str, call_id: str, *, tool: str
    ) -> bool:
        """Commit the uncertainty marker immediately before host execution."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "INSERT OR IGNORE INTO agent_execution_effects "
                "(attempt_id, call_id, tool, state, started_at) "
                "SELECT attempt_id, ?, ?, 'unknown', ? "
                "FROM agent_execution_attempts WHERE attempt_id = ?",
                (call_id, tool[:160], _now().isoformat(), attempt_id),
            )
            await self._db.commit()
        return cursor.rowcount == 1

    async def complete_effect(
        self, attempt_id: str, call_id: str, *, tool: str
    ) -> bool:
        """Turn the pre-execution uncertainty marker into a durable receipt."""
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_effects SET tool = ?, state = 'completed', "
                "completed_at = ?, resolution = '', reconciled_at = NULL "
                "WHERE attempt_id = ? AND call_id = ? AND state = 'unknown'",
                (tool[:160], _now().isoformat(), attempt_id, call_id),
            )
            await self._db.commit()
        return cursor.rowcount == 1

    async def reconcile_effect(
        self,
        attempt_id: str,
        call_id: str,
        *,
        principal_id: str,
        resolution: str,
    ) -> bool:
        """Resolve one uncertain effect without replaying it."""
        if resolution not in {"confirmed_applied", "confirmed_not_applied"}:
            raise ValueError("effect_resolution_invalid")
        async with self._connection_lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_effects SET resolution = ?, reconciled_at = ? "
                "WHERE attempt_id = ? AND call_id = ? AND state = 'unknown' "
                "AND resolution = '' AND EXISTS (SELECT 1 FROM agent_execution_attempts a "
                "JOIN agent_executions e ON e.execution_id = a.execution_id "
                "WHERE a.attempt_id = agent_execution_effects.attempt_id "
                "AND e.principal_id = ?)",
                (resolution, _now().isoformat(), attempt_id, call_id, principal_id),
            )
            await self._db.commit()
        return cursor.rowcount == 1

    async def set_status(
        self,
        lease: AttemptLease,
        status: ExecutionStatus,
        *,
        reason_code: str = "",
    ) -> bool:
        """Advance status only while the caller still owns the lease fence."""
        async with self._connection_lock:
            now = _now()
            if lease.account_backend:
                slot_cursor = await self._db.execute(
                    "SELECT attempt_id, lease_owner, lease_generation, lease_expires_at "
                    "FROM agent_execution_account_slots "
                    "WHERE backend = ? AND slot_number = ?",
                    (lease.account_backend, lease.account_slot),
                )
                slot = await slot_cursor.fetchone()
                if (
                    slot is None
                    or str(slot[0]) != lease.attempt_id
                    or str(slot[1]) != lease.owner
                    or int(slot[2]) != lease.account_generation
                    or datetime.fromisoformat(str(slot[3])) <= now
                ):
                    raise ExecutionStoreConflict("stale_or_expired_account_slot")
            cursor = await self._db.execute(
                "UPDATE agent_execution_attempts SET status = ?, reason_code = ?, updated_at = ? "
                "WHERE attempt_id = ? AND lease_owner = ? AND lease_generation = ? "
                "AND lease_expires_at > ? AND (status NOT IN (?, ?, ?) OR status = ?)",
                (
                    status.value,
                    reason_code,
                    now.isoformat(),
                    lease.attempt_id,
                    lease.owner,
                    lease.generation,
                    now.isoformat(),
                    ExecutionStatus.COMPLETED.value,
                    ExecutionStatus.FAILED.value,
                    ExecutionStatus.CANCELLED.value,
                    status.value,
                ),
            )
            await self._db.commit()
            if cursor.rowcount != 1:
                raise ExecutionStoreConflict("stale_or_expired_lease")
            return True

    async def get_status(self, attempt_id: str) -> ExecutionStatus | None:
        cursor = await self._db.execute(
            "SELECT status FROM agent_execution_attempts WHERE attempt_id = ?",
            (attempt_id,),
        )
        row = await cursor.fetchone()
        return ExecutionStatus(str(row[0])) if row is not None else None

    async def fence_attempt(
        self,
        lease: AttemptLease,
        status: ExecutionStatus,
        *,
        reason_code: str = "",
    ) -> bool:
        """Set status and invalidate the current owner generation atomically."""
        async with self._connection_lock:
            try:
                await fence_attempt_in_transaction(self._db, lease, status, reason_code)
                await self._db.commit()
            except BaseException:
                await self._db.rollback()
                raise
            return True

    async def reconcile_orphaned_attempts(self) -> tuple[str, ...]:
        """Interrupt nonterminal owned attempts whose lease expired on restart."""
        async with self._connection_lock:
            now = _now().isoformat()
            cursor = await self._db.execute(
                "SELECT attempt_id FROM agent_execution_attempts WHERE status IN (?, ?) "
                "AND lease_owner != '' AND (lease_expires_at IS NULL OR lease_expires_at <= ?)",
                (
                    ExecutionStatus.RUNNING.value,
                    ExecutionStatus.WAITING_APPROVAL.value,
                    now,
                ),
            )
            attempt_ids = tuple(str(row[0]) for row in await cursor.fetchall())
            if attempt_ids:
                placeholders = ",".join("?" for _ in attempt_ids)
                await self._db.execute(
                    f"DELETE FROM agent_execution_account_slots "  # noqa: S608 - placeholders only
                    f"WHERE attempt_id IN ({placeholders})",
                    attempt_ids,
                )
                await self._db.execute(
                    f"UPDATE agent_execution_attempts SET status = ?, reason_code = ?, lease_owner = '', "  # noqa: S608 - placeholders only
                    f"lease_generation = lease_generation + 1, lease_expires_at = NULL, "
                    f"updated_at = ? WHERE attempt_id IN ({placeholders})",
                    (
                        ExecutionStatus.INTERRUPTED.value,
                        "startup_orphaned",
                        now,
                        *attempt_ids,
                    ),
                )
                await self._db.commit()
            return attempt_ids

    async def list_events(
        self,
        attempt_id: str,
        *,
        after_sequence: int = 0,
    ) -> list[ExecutionEvent]:
        from agntspace.agent_execution.models import ExecutionEventKind

        cursor = await self._db.execute(
            "SELECT event_id, execution_id, attempt_id, sequence, kind, created_at, "
            "payload_json, reason_code FROM agent_execution_events "
            "WHERE attempt_id = ? AND sequence > ? ORDER BY sequence, rowid",
            (attempt_id, after_sequence),
        )
        rows = await cursor.fetchall()
        return [
            ExecutionEvent(
                event_id=str(row[0]),
                execution_id=str(row[1]),
                attempt_id=str(row[2]),
                sequence=int(row[3]),
                kind=ExecutionEventKind(str(row[4])),
                created_at=str(row[5]),
                payload=json.loads(row[6] or "{}"),
                reason_code=str(row[7] or ""),
            )
            for row in rows
        ]

