"""Durable approvals bound to one principal, operation and exact payload."""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class ApprovalConflict(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


class ApprovalState(StrEnum):
    PENDING = "pending"
    APPROVING = "approving"
    DENYING = "denying"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"


_ACTIVE_APPROVAL_STATES = frozenset({
    ApprovalState.PENDING,
    ApprovalState.APPROVING,
    ApprovalState.DENYING,
})


@dataclass(frozen=True)
class ApprovalRequest:
    approval_id: str
    execution_id: str
    attempt_id: str
    principal_id: str
    vendor_request_id: str
    operation: str
    payload_digest: str
    policy_revision: str
    expires_at: str
    state: ApprovalState = ApprovalState.PENDING
    payload: dict[str, Any] | None = None


def operation_digest(operation: str, payload: dict[str, Any]) -> str:
    canonical = json.dumps(
        {"operation": operation, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


class ApprovalService:
    def __init__(self, db, *, connection_lock: asyncio.Lock | None = None) -> None:  # noqa: ANN001 - aiosqlite connection
        self._db = db
        self._lock = connection_lock or asyncio.Lock()

    async def request(self, approval: ApprovalRequest) -> bool:
        if approval.state is not ApprovalState.PENDING:
            raise ApprovalConflict("approval_initial_state_invalid")
        if datetime.fromisoformat(approval.expires_at) <= _now():
            raise ApprovalConflict("approval_already_expired")
        payload = dict(approval.payload or {})
        if operation_digest(approval.operation, payload) != approval.payload_digest:
            raise ApprovalConflict("approval_payload_digest_mismatch")
        async with self._lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT execution_id, attempt_id, principal_id, vendor_request_id, "
                    "operation, payload_digest, policy_revision, expires_at, payload_json "
                    "FROM agent_execution_approvals WHERE approval_id = ?",
                    (approval.approval_id,),
                )
                row = await cursor.fetchone()
                expected = (
                    approval.execution_id,
                    approval.attempt_id,
                    approval.principal_id,
                    approval.vendor_request_id,
                    approval.operation,
                    approval.payload_digest,
                    approval.policy_revision,
                    approval.expires_at,
                    json.dumps(payload, sort_keys=True, separators=(",", ":")),
                )
                if row is not None:
                    if tuple(row) != expected:
                        raise ApprovalConflict("approval_identity_conflict")
                    await self._db.commit()
                    return False
                vendor_cursor = await self._db.execute(
                    "SELECT approval_id FROM agent_execution_approvals "
                    "WHERE attempt_id = ? AND vendor_request_id = ?",
                    (approval.attempt_id, approval.vendor_request_id),
                )
                vendor_row = await vendor_cursor.fetchone()
                if vendor_row is not None:
                    raise ApprovalConflict("approval_vendor_request_conflict")
                await self._db.execute(
                    "INSERT INTO agent_execution_approvals "
                    "(approval_id, execution_id, attempt_id, principal_id, "
                    "vendor_request_id, operation, payload_digest, payload_json, policy_revision, "
                    "state, created_at, expires_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        approval.approval_id,
                        *expected[:6],
                        expected[8],
                        expected[6],
                        str(approval.state),
                        _now().isoformat(),
                        expected[7],
                    ),
                )
                await self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def list_pending(self, *, principal_id: str) -> list[dict[str, Any]]:
        async with self._lock:
            active_values = tuple(state.value for state in _ACTIVE_APPROVAL_STATES)
            expiry_cursor = await self._db.execute(
                "SELECT approval_id, state, expires_at FROM agent_execution_approvals "
                "WHERE principal_id = ? AND state IN (?, ?, ?)",
                (principal_id, *active_values),
            )
            now = _now()
            expired = [
                (str(row[0]), str(row[1]))
                for row in await expiry_cursor.fetchall()
                if datetime.fromisoformat(str(row[2])) <= now
            ]
            for approval_id, state in expired:
                await self._db.execute(
                    "UPDATE agent_execution_approvals SET state = ?, responded_at = ? "
                    "WHERE approval_id = ? AND state = ?",
                    (ApprovalState.EXPIRED.value, now.isoformat(), approval_id, state),
                )
            if expired:
                await self._db.commit()
            cursor = await self._db.execute(
                "SELECT approval_id, execution_id, attempt_id, operation, payload_json, "
                "policy_revision, state, created_at, expires_at FROM agent_execution_approvals "
                "WHERE principal_id = ? AND state IN (?, ?, ?) ORDER BY created_at",
                (
                    principal_id,
                    ApprovalState.PENDING.value,
                    ApprovalState.APPROVING.value,
                    ApprovalState.DENYING.value,
                ),
            )
            rows = await cursor.fetchall()
        return [
            {
                "approval_id": str(row[0]),
                "execution_id": str(row[1]),
                "attempt_id": str(row[2]),
                "operation": str(row[3]),
                "payload": json.loads(row[4] or "{}"),
                "policy_revision": str(row[5]),
                "state": str(row[6]),
                "created_at": str(row[7]),
                "expires_at": str(row[8]),
            }
            for row in rows
        ]

    async def state(self, approval_id: str) -> ApprovalState:
        """Return the durable decision state, expiring an untouched request in place."""
        async with self._lock:
            cursor = await self._db.execute(
                "SELECT state, expires_at FROM agent_execution_approvals "
                "WHERE approval_id = ?",
                (approval_id,),
            )
            row = await cursor.fetchone()
            if row is None:
                raise ApprovalConflict("approval_not_found")
            state = ApprovalState(str(row[0]))
            if (
                state in _ACTIVE_APPROVAL_STATES
                and datetime.fromisoformat(str(row[1])) <= _now()
            ):
                cursor = await self._db.execute(
                    "UPDATE agent_execution_approvals SET state = ?, responded_at = ? "
                    "WHERE approval_id = ? AND state = ?",
                    (
                        ApprovalState.EXPIRED.value,
                        _now().isoformat(),
                        approval_id,
                        state.value,
                    ),
                )
                await self._db.commit()
                if cursor.rowcount == 1:
                    return ApprovalState.EXPIRED
                cursor = await self._db.execute(
                    "SELECT state FROM agent_execution_approvals WHERE approval_id = ?",
                    (approval_id,),
                )
                current = await cursor.fetchone()
                return ApprovalState(str(current[0]))
            return state

    async def wait_for_terminal(
        self,
        approval_id: str,
        *,
        poll_seconds: float = 0.05,
    ) -> ApprovalState:
        """Wait for the committed durable decision; transport acknowledgement is insufficient."""
        while True:
            state = await self.state(approval_id)
            if state in {
                ApprovalState.APPROVED,
                ApprovalState.DENIED,
                ApprovalState.EXPIRED,
            }:
                return state
            await asyncio.sleep(poll_seconds)

    async def expire_pending(self, approval_id: str) -> bool:
        """Withdraw an uncommitted request when its run authority disappears."""
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_approvals SET state = ?, responded_at = ? "
                "WHERE approval_id = ? AND state IN (?, ?, ?)",
                (
                    ApprovalState.EXPIRED.value,
                    _now().isoformat(),
                    approval_id,
                    *(state.value for state in _ACTIVE_APPROVAL_STATES),
                ),
            )
            await self._db.commit()
            return cursor.rowcount == 1

    async def expire_attempt(self, attempt_id: str) -> int:
        """Withdraw every uncommitted callback when its owning attempt ends."""
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_approvals SET state = ?, responded_at = ? "
                "WHERE attempt_id = ? AND state IN (?, ?, ?)",
                (
                    ApprovalState.EXPIRED.value,
                    _now().isoformat(),
                    attempt_id,
                    ApprovalState.PENDING.value,
                    ApprovalState.APPROVING.value,
                    ApprovalState.DENYING.value,
                ),
            )
            await self._db.commit()
            return cursor.rowcount

    async def prepare_response(
        self,
        approval_id: str,
        *,
        principal_id: str,
        operation: str,
        payload: dict[str, Any],
        policy_revision: str,
        approved: bool,
    ) -> ApprovalState:
        desired = ApprovalState.APPROVING if approved else ApprovalState.DENYING
        async with self._lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT principal_id, operation, payload_digest, policy_revision, "
                    "state, expires_at FROM agent_execution_approvals WHERE approval_id = ?",
                    (approval_id,),
                )
                row = await cursor.fetchone()
                if row is None:
                    raise ApprovalConflict("approval_not_found")
                if str(row[0]) != principal_id:
                    raise ApprovalConflict("approval_wrong_principal")
                if str(row[1]) != operation or str(row[2]) != operation_digest(operation, payload):
                    raise ApprovalConflict("approval_payload_changed")
                if str(row[3]) != policy_revision:
                    raise ApprovalConflict("approval_policy_changed")
                current = ApprovalState(str(row[4]))
                if current == desired:
                    await self._db.commit()
                    return desired
                if current != ApprovalState.PENDING:
                    raise ApprovalConflict("approval_already_responded")
                if datetime.fromisoformat(str(row[5])) <= _now():
                    await self._db.execute(
                        "UPDATE agent_execution_approvals SET state = ?, responded_at = ? "
                        "WHERE approval_id = ? AND state = ?",
                        (ApprovalState.EXPIRED.value, _now().isoformat(), approval_id, current.value),
                    )
                    await self._db.commit()
                    raise ApprovalConflict("approval_expired")
                await self._db.execute(
                    "UPDATE agent_execution_approvals SET state = ? WHERE approval_id = ? AND state = ?",
                    (desired.value, approval_id, ApprovalState.PENDING.value),
                )
                await self._db.commit()
                return desired
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def commit_response(self, approval_id: str, *, approved: bool) -> ApprovalState:
        prepared = ApprovalState.APPROVING if approved else ApprovalState.DENYING
        final = ApprovalState.APPROVED if approved else ApprovalState.DENIED
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_approvals SET state = ?, responded_at = ? "
                "WHERE approval_id = ? AND state = ?",
                (final.value, _now().isoformat(), approval_id, prepared.value),
            )
            await self._db.commit()
            if cursor.rowcount != 1:
                raise ApprovalConflict("approval_not_prepared")
        return final

    async def respond(
        self,
        approval_id: str,
        *,
        principal_id: str,
        operation: str,
        payload: dict[str, Any],
        policy_revision: str,
        approved: bool,
    ) -> ApprovalState:
        await self.prepare_response(
            approval_id,
            principal_id=principal_id,
            operation=operation,
            payload=payload,
            policy_revision=policy_revision,
            approved=approved,
        )
        return await self.commit_response(approval_id, approved=approved)

