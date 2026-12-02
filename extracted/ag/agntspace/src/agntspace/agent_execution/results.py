"""Canonical result intake and retry-safe conversation delivery outbox."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import PurePosixPath

from agntspace.agent_execution.models import (
    BillingKind,
    ExecutionProvenance,
    ExecutionResult,
    ExecutionStatus,
    ExecutionUsage,
    VerificationState,
)
from agntspace.agent_execution.store import AttemptLease, fence_attempt_in_transaction

log = logging.getLogger(__name__)


class ResultConflict(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


@dataclass(frozen=True)
class OutboxLease:
    outbox_id: str
    owner: str
    generation: int
    expires_at: str


def _now() -> datetime:
    return datetime.now(UTC)


def _result_identity(result: ExecutionResult) -> tuple:
    provenance = asdict(result.provenance)
    if not provenance["model_source"]:
        # Preserve the serialized identity of receipts predating this field.
        del provenance["model_source"]
    return (
        result.execution_id,
        result.status.value,
        result.output_text,
        hashlib.sha256(result.output_text.encode("utf-8")).hexdigest(),
        json.dumps(provenance, sort_keys=True),
        result.checkpoint_ref,
        json.dumps(result.artifact_refs),
        result.verification.value,
        result.reason_code,
        result.provider_cost,
        json.dumps(asdict(result.usage), sort_keys=True) if result.usage else "{}",
    )


class ExecutionResultService:
    def __init__(
        self,
        db,
        *,
        connection_lock: asyncio.Lock | None = None,
        artifact_resolver: Callable[[str, str], bool] | None = None,
        outbox_wakeup: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:  # noqa: ANN001
        self._db = db
        self._lock = connection_lock or asyncio.Lock()
        self._artifact_resolver = artifact_resolver
        self._outbox_wakeup = outbox_wakeup

    def set_outbox_wakeup(
        self,
        callback: Callable[[str], Awaitable[None]] | None,
    ) -> None:
        """Attach the runtime queue after both services finish booting."""
        self._outbox_wakeup = callback

    async def _validate_identity_and_artifacts(self, result: ExecutionResult) -> None:
        cursor = await self._db.execute(
            "SELECT a.execution_id, e.project_id FROM agent_execution_attempts a "
            "JOIN agent_executions e ON e.execution_id = a.execution_id "
            "WHERE a.attempt_id = ?",
            (result.attempt_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise ResultConflict("result_attempt_unknown")
        if str(row[0]) != result.execution_id:
            raise ResultConflict("result_execution_mismatch")
        refs = result.artifact_refs
        if len(refs) > 20 or len(set(refs)) != len(refs):
            raise ResultConflict("artifact_refs_invalid")
        project_id = str(row[1])
        prefix = f"projects/{project_id}/output/"
        for ref in refs:
            if (
                not ref
                or len(ref) > 512
                or "\\" in ref
                or any(ord(char) < 32 for char in ref)
                or not ref.startswith(prefix)
            ):
                raise ResultConflict("artifact_ref_outside_project")
            relative = ref[len(prefix):]
            path = PurePosixPath(relative)
            if (
                not relative
                or path.is_absolute()
                or len(path.parts) != 1
                or path.name in {".", ".."}
            ):
                raise ResultConflict("artifact_ref_outside_project")
            if self._artifact_resolver is None:
                raise ResultConflict("artifact_validation_unavailable")
            try:
                exists = self._artifact_resolver(project_id, path.name)
            except (OSError, ValueError):
                exists = False
            if not exists:
                raise ResultConflict("artifact_ref_missing")

    async def intake(
        self, result: ExecutionResult, *, conversation_id: str = "", channel_target: str = "",
        terminal_lease: AttemptLease | None = None,
    ) -> bool:
        """Commit an immutable result and all of its delivery destinations together."""
        destinations = []
        if conversation_id:
            destinations.append(("conversation", conversation_id))
        if channel_target:
            destinations.append(("channel_target", channel_target))
        await self._validate_identity_and_artifacts(result)
        if terminal_lease is not None and terminal_lease.attempt_id != result.attempt_id:
            raise ResultConflict("result_attempt_mismatch")
        identity = _result_identity(result)
        async with self._lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                if terminal_lease is not None:
                    await fence_attempt_in_transaction(
                        self._db, terminal_lease, result.status, result.reason_code,
                    )
                cursor = await self._db.execute(
                    "SELECT execution_id, status, output_text, output_sha256, "
                    "provenance_json, checkpoint_ref, artifact_refs_json, verification, "
                    "reason_code, provider_cost, usage_json FROM agent_execution_results WHERE attempt_id = ?",
                    (result.attempt_id,),
                )
                row = await cursor.fetchone()
                if row is not None and tuple(row) != identity:
                    raise ResultConflict("result_replay_mismatch")
                if row is None:
                    await self._db.execute(
                        "INSERT INTO agent_execution_results "
                        "(attempt_id, execution_id, status, output_text, output_sha256, "
                        "provenance_json, checkpoint_ref, artifact_refs_json, verification, "
                        "reason_code, provider_cost, usage_json, received_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (result.attempt_id, *identity, _now().isoformat()),
                    )
                outbox_ids = [
                    await self._insert_destination(result.attempt_id, result.execution_id, kind, target)
                    for kind, target in destinations
                ]
                await self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

        if self._outbox_wakeup is not None:
            for outbox_id in outbox_ids:
                try:
                    await self._outbox_wakeup(outbox_id)
                except Exception:
                    log.exception("Delivery wakeup failed for pending outbox %s", outbox_id)
        return row is None

    async def _insert_destination(
        self, attempt_id: str, execution_id: str, kind: str, destination: str,
    ) -> str:
        if kind == "channel_target" and not destination.startswith("channel:"):
            raise ResultConflict("channel_target_invalid")
        outbox_id = f"execution-result:{attempt_id}:{kind.replace('_', '-')}:{destination}"
        await self._db.execute(
            "INSERT OR IGNORE INTO agent_execution_outbox "
            "(outbox_id, execution_id, attempt_id, destination_kind, destination_id, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (outbox_id, execution_id, attempt_id, kind, destination, _now().isoformat()),
        )
        return outbox_id

    async def outbox_destination(self, outbox_id: str) -> tuple[str, str] | None:
        cursor = await self._db.execute(
            "SELECT destination_kind, destination_id FROM agent_execution_outbox WHERE outbox_id = ?",
            (outbox_id,),
        )
        row = await cursor.fetchone()
        return (str(row[0]), str(row[1])) if row is not None else None

    async def deliver_channel_target(self, lease: OutboxLease, deliverer) -> str:  # noqa: ANN001
        cursor = await self._db.execute(
            "SELECT o.destination_id, r.attempt_id, r.output_text FROM agent_execution_outbox o "
            "JOIN agent_execution_results r ON r.attempt_id = o.attempt_id WHERE o.outbox_id = ?",
            (lease.outbox_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise ResultConflict("outbox_not_found")
        receipt = await deliverer(str(row[0]), str(row[2]), f"agent-execution-{row[1]}")
        status = str((receipt or {}).get("status") or "") if isinstance(receipt, dict) else ""
        # ``queued`` from the channel layer means no transport accepted the
        # message; ``deferred`` means quiet hours. Neither is a delivery
        # receipt, so keep the durable outbox pending for a later retry.
        if status != "sent":
            raise ResultConflict(f"channel_delivery_{status or 'failed'}")
        delivered_ref = str((receipt or {}).get("delivery_id") or (receipt or {}).get("channel") or status)
        async with self._lock:
            updated = await self._db.execute(
                "UPDATE agent_execution_outbox SET state = 'delivered', delivered_ref = ?, "
                "delivered_at = ?, lease_expires_at = NULL WHERE outbox_id = ? "
                "AND lease_owner = ? AND lease_generation = ? AND state = 'delivering'",
                (delivered_ref, _now().isoformat(), lease.outbox_id, lease.owner, lease.generation),
            )
            await self._db.commit()
            if updated.rowcount != 1:
                raise ResultConflict("stale_delivery_lease")
        return delivered_ref

    async def pending_outbox_ids(self) -> tuple[str, ...]:
        """Return retryable rows, including leases orphaned by a crash."""
        cursor = await self._db.execute(
            "SELECT outbox_id FROM agent_execution_outbox "
            "WHERE state = 'pending' OR (state = 'delivering' AND "
            "(lease_expires_at IS NULL OR lease_expires_at <= ?)) "
            "ORDER BY created_at",
            (_now().isoformat(),),
        )
        return tuple(str(row[0]) for row in await cursor.fetchall())

    async def delivery_records(self, attempt_id: str) -> list[dict[str, object]]:
        """Return a secret-free delivery receipt for owner and audit surfaces."""
        cursor = await self._db.execute(
            "SELECT destination_kind, state, attempts, delivered_ref, delivered_at "
            "FROM agent_execution_outbox WHERE attempt_id = ? "
            "ORDER BY created_at, outbox_id",
            (attempt_id,),
        )
        return [
            {
                "destination_kind": str(row[0]),
                "state": str(row[1]),
                "attempts": int(row[2]),
                "delivered": str(row[1]) == "delivered" and bool(row[3]),
                "delivered_at": str(row[4] or ""),
            }
            for row in await cursor.fetchall()
        ]

    async def claim(
        self,
        outbox_id: str,
        owner: str,
        *,
        lease_seconds: int = 60,
    ) -> OutboxLease | None:
        if not owner or lease_seconds < 1:
            raise ValueError("owner and positive lease_seconds are required")
        async with self._lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT state, lease_owner, lease_generation, lease_expires_at "
                    "FROM agent_execution_outbox WHERE outbox_id = ?",
                    (outbox_id,),
                )
                row = await cursor.fetchone()
                now = _now()
                if row is None or str(row[0]) == "delivered":
                    await self._db.commit()
                    return None
                current_owner = str(row[1] or "")
                expiry = datetime.fromisoformat(str(row[3])) if row[3] else None
                if current_owner and current_owner != owner and expiry and expiry > now:
                    await self._db.commit()
                    return None
                generation = int(row[2]) + 1
                expires_at = (now + timedelta(seconds=lease_seconds)).isoformat()
                await self._db.execute(
                    "UPDATE agent_execution_outbox SET state = 'delivering', "
                    "lease_owner = ?, lease_generation = ?, lease_expires_at = ?, "
                    "attempts = attempts + 1 WHERE outbox_id = ?",
                    (owner, generation, expires_at, outbox_id),
                )
                await self._db.commit()
                return OutboxLease(outbox_id, owner, generation, expires_at)
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def deliver_conversation(
        self,
        memory,  # noqa: ANN001
        lease: OutboxLease,
        *,
        after_persist: Callable[[str, str, str], Awaitable[None]] | None = None,
    ) -> str:
        cursor = await self._db.execute(
            "SELECT o.destination_id, r.execution_id, r.attempt_id, r.output_text, "
            "r.provenance_json, r.verification, r.reason_code, r.artifact_refs_json, "
            "r.usage_json "
            "FROM agent_execution_outbox o JOIN agent_execution_results r "
            "ON r.attempt_id = o.attempt_id WHERE o.outbox_id = ?",
            (lease.outbox_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise ResultConflict("outbox_not_found")
        provenance = json.loads(row[4])
        message_provenance = {
            "kind": "agent_execution_result",
            "execution_id": str(row[1]),
            "attempt_id": str(row[2]),
            "backend": provenance.get("backend", ""),
            "runtime_id": provenance.get("runtime_id", ""),
            "model": provenance.get("model", ""),
            "billing": provenance.get("billing", BillingKind.UNKNOWN.value),
            "verification": str(row[5]),
            "reason_code": str(row[6] or ""),
            "artifact_refs": json.loads(row[7] or "[]"),
        }
        usage = json.loads(row[8] or "{}")
        if provenance.get("model_source"):
            message_provenance["model_source"] = provenance["model_source"]
        if usage:
            message_provenance["usage"] = usage
        message_id = f"agent-execution-result-{row[2]}"
        delivered_ref = await memory.add_message(
            str(row[0]),
            "assistant",
            str(row[3]),
            provenance=message_provenance,
            message_id=message_id,
        )
        # External delivery is queued only after the canonical conversation
        # row exists, but before this outbox row is acknowledged. A crash can
        # therefore replay this callback; every downstream effect must use the
        # deterministic message id as its idempotency key.
        if after_persist is not None:
            await after_persist(str(row[0]), str(row[3]), message_id)
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_outbox SET state = 'delivered', delivered_ref = ?, "
                "delivered_at = ?, lease_expires_at = NULL WHERE outbox_id = ? "
                "AND lease_owner = ? AND lease_generation = ? AND state = 'delivering'",
                (
                    delivered_ref,
                    _now().isoformat(),
                    lease.outbox_id,
                    lease.owner,
                    lease.generation,
                ),
            )
            await self._db.commit()
            if cursor.rowcount != 1:
                raise ResultConflict("stale_delivery_lease")
        return delivered_ref

    async def fail(self, lease: OutboxLease, error: str) -> bool:
        """Release a failed delivery for queue retry without losing fencing."""
        async with self._lock:
            cursor = await self._db.execute(
                "UPDATE agent_execution_outbox SET state = 'pending', "
                "lease_owner = '', lease_expires_at = NULL, last_error = ? "
                "WHERE outbox_id = ? AND lease_owner = ? AND "
                "lease_generation = ? AND state = 'delivering'",
                (str(error)[:500], lease.outbox_id, lease.owner, lease.generation),
            )
            await self._db.commit()
            return cursor.rowcount == 1

    async def load(self, attempt_id: str) -> ExecutionResult | None:
        cursor = await self._db.execute(
            "SELECT execution_id, status, output_text, provenance_json, checkpoint_ref, "
            "artifact_refs_json, verification, reason_code, provider_cost, usage_json "
            "FROM agent_execution_results WHERE attempt_id = ?",
            (attempt_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        provenance_data = json.loads(row[3])
        provenance_data["billing"] = BillingKind(provenance_data.get("billing", "unknown"))
        usage_data = json.loads(row[9] or "{}")
        return ExecutionResult(
            execution_id=str(row[0]),
            attempt_id=attempt_id,
            status=ExecutionStatus(str(row[1])),
            output_text=str(row[2]),
            provenance=ExecutionProvenance(**provenance_data),
            checkpoint_ref=str(row[4]),
            artifact_refs=tuple(json.loads(row[5] or "[]")),
            verification=VerificationState(str(row[6])),
            reason_code=str(row[7]),
            provider_cost=float(row[8]) if row[8] is not None else None,
            usage=ExecutionUsage(**usage_data) if usage_data else None,
        )

