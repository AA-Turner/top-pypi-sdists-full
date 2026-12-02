"""Native-preserving coordinator for explicitly selected vendor backends."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Coroutine
from dataclasses import dataclass, replace
from typing import Any, TypeVar

from agntspace.agent_execution.base import AgentExecutionBackend
from agntspace.agent_execution.models import (
    ExecutionEventKind,
    ExecutionRequest,
    ExecutionResult,
    ExecutionStatus,
)
from agntspace.agent_execution.store import (
    AgentExecutionStore,
    AttemptLease,
    ExecutionIdentity,
    ExecutionStoreConflict,
)


class ExecutionUnavailable(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


log = logging.getLogger(__name__)
_T = TypeVar("_T")


@dataclass(frozen=True)
class ExecutionDispatch:
    identity: ExecutionIdentity
    backend_id: str
    lease: AttemptLease
    conversation_id: str = ""
    lease_seconds: int = 30


_EVENT_STATUS = {
    ExecutionEventKind.APPROVAL_REQUIRED: ExecutionStatus.WAITING_APPROVAL,
    ExecutionEventKind.STARTED: ExecutionStatus.RUNNING,
    ExecutionEventKind.TOOL_REQUESTED: ExecutionStatus.RUNNING,
}


class AgentExecutionService:
    """Coordinate only registered, capability-qualified external runtimes.

    No backend registered means no behavior change to native Agent routing.
    Callers must choose this service explicitly after selection/policy checks.
    """

    def __init__(
        self,
        store: AgentExecutionStore,
        result_service=None,  # noqa: ANN001
        capability_service=None,  # noqa: ANN001
        approval_service=None,  # noqa: ANN001
        terminal_handler=None,  # noqa: ANN001
    ) -> None:
        self._store = store
        self._result_service = result_service
        self._capability_service = capability_service
        self._approval_service = approval_service
        self._terminal_handler = terminal_handler
        self._backends: dict[str, AgentExecutionBackend] = {}
        self._active: dict[str, ExecutionDispatch] = {}
        self._drain_tasks: dict[str, asyncio.Task] = {}
        self._maintenance: set[str] = set()
        self._starting: dict[str, int] = {}
        self._lifecycle_lock = asyncio.Lock()
        self._emergency_stopped = False

    def set_terminal_handler(self, handler) -> None:  # noqa: ANN001
        self._terminal_handler = handler

    def register(self, backend: AgentExecutionBackend) -> bool:
        """Register one stable control handle without replacing a live runtime.

        Runtime activation is intentionally idempotent. Replacing an existing
        backend would orphan attempts owned by that exact transport and make
        later interrupt calls target the wrong instance. Account or version
        changes must first use ``quiesce_backend``.
        """
        backend_id = backend.backend_id.strip().lower()
        if not backend_id:
            raise ValueError("backend_id is required")
        if backend_id in self._backends:
            return False
        self._backends[backend_id] = backend
        if self._emergency_stopped:
            self._maintenance.add(backend_id)
        else:
            self._maintenance.discard(backend_id)
        return True

    def backend_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._backends))

    def runtime_state(self) -> dict[str, object]:
        """Return non-secret lifecycle state for owner controls and diagnostics."""
        return {
            "emergency_stopped": self._emergency_stopped,
            "active_attempt_ids": tuple(sorted(self._active)),
            "starting": sum(self._starting.values()),
            "registered_backends": self.backend_ids(),
        }

    def _claim_start(self, backend_id: str) -> AgentExecutionBackend:
        normalized = backend_id.strip().lower()
        if self._emergency_stopped:
            raise ExecutionUnavailable("emergency_stopped")
        if normalized in self._maintenance:
            raise ExecutionUnavailable("backend_maintenance")
        backend = self._backends.get(normalized)
        if backend is None:
            raise ExecutionUnavailable("backend_not_registered")
        self._starting[normalized] = self._starting.get(normalized, 0) + 1
        return backend

    def _release_start(self, backend_id: str) -> None:
        normalized = backend_id.strip().lower()
        remaining = self._starting.get(normalized, 0) - 1
        if remaining > 0:
            self._starting[normalized] = remaining
        else:
            self._starting.pop(normalized, None)

    async def quiesce_backend(self, backend_id: str) -> None:
        """Atomically block new starts and close an idle runtime transport."""
        normalized = backend_id.strip().lower()
        if self._starting.get(normalized, 0) or any(
            dispatch.backend_id == normalized for dispatch in self._active.values()
        ):
            raise ExecutionUnavailable("backend_busy")
        self._maintenance.add(normalized)
        backend = self._backends.pop(normalized, None)
        if backend is not None:
            close = getattr(backend, "close", None)
            if close is not None:
                await close()

    def end_backend_maintenance(self, backend_id: str) -> None:
        self._maintenance.discard(backend_id.strip().lower())

    async def capabilities(self, backend_id: str):  # noqa: ANN201
        backend = self._backends.get(backend_id.strip().lower())
        if backend is None:
            raise ExecutionUnavailable("backend_not_registered")
        return await backend.capabilities()

    def schedule_drain(self, dispatch: ExecutionDispatch) -> None:
        """Own one live drain task; startup reconciliation owns crash recovery."""
        attempt_id = dispatch.identity.attempt_id
        existing = self._drain_tasks.get(attempt_id)
        if existing is not None and not existing.done():
            return
        task = asyncio.create_task(
            self.drain(dispatch),
            name=f"agent-execution:{attempt_id}",
        )
        self._drain_tasks[attempt_id] = task

        def done(completed: asyncio.Task) -> None:
            if self._drain_tasks.get(attempt_id) is completed:
                self._drain_tasks.pop(attempt_id, None)
            if completed.cancelled():
                return
            error = completed.exception()
            if error is not None:
                log.warning(
                    "External agent attempt %s stopped: %s",
                    dispatch.identity.attempt_id,
                    error,
                )

        task.add_done_callback(done)

    async def start(
        self,
        backend_id: str,
        request: ExecutionRequest,
        *,
        lease_owner: str,
        lease_seconds: int = 30,
        edit_workspace=None,  # noqa: ANN001
    ) -> ExecutionDispatch:
        async with self._lifecycle_lock:
            backend = self._claim_start(backend_id)
            try:
                return await self._start_claimed(
                    backend,
                    request,
                    lease_owner=lease_owner,
                    lease_seconds=lease_seconds,
                    edit_workspace=edit_workspace,
                )
            finally:
                self._release_start(backend_id)

    async def _while_leased(
        self, lease: AttemptLease, lease_seconds: int, work: Coroutine[Any, Any, _T]
    ) -> _T:
        """Keep a slow vendor operation owned even when it emits no events."""
        task = asyncio.create_task(work)
        try:
            while True:
                done, _ = await asyncio.wait({task}, timeout=lease_seconds / 3)
                if done:
                    return task.result()
                await self._store.renew_lease(lease, lease_seconds=lease_seconds)
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    async def _start_claimed(
        self,
        backend: AgentExecutionBackend,
        request: ExecutionRequest,
        *,
        lease_owner: str,
        lease_seconds: int,
        edit_workspace=None,  # noqa: ANN001
    ) -> ExecutionDispatch:
        capabilities = await backend.capabilities()
        if not capabilities.start:
            raise ExecutionUnavailable("backend_start_unavailable")
        identity = await self._store.create(request, backend_id=backend.backend_id)
        if not identity.created:
            existing = self._active.get(identity.attempt_id)
            if existing is not None:
                return replace(existing, identity=identity)
            raise ExecutionUnavailable("idempotent_attempt_exists")
        lease = await self._store.acquire_lease(
            identity.attempt_id,
            lease_owner,
            lease_seconds=lease_seconds,
            account_backend=backend.backend_id,
            # One authenticated account per backend in the current product
            # scope. Slot zero is a durable cross-process semaphore; dynamic
            # allocation would silently permit unbounded concurrent vendor
            # work and defeat subscription quota admission.
            account_slot=0,
        )
        if lease is None:
            raise ExecutionUnavailable("attempt_owned_elsewhere")
        if edit_workspace is not None:
            if (
                edit_workspace.execution_id != request.execution_id
                or edit_workspace.attempt_id != request.attempt_id
            ):
                await self._store.fence_attempt(
                    lease,
                    ExecutionStatus.FAILED,
                    reason_code="edit_workspace_identity_mismatch",
                )
                raise ExecutionUnavailable("edit_workspace_identity_mismatch")
            try:
                await self._store.save_edit_workspace(edit_workspace)
            except Exception as exc:
                await self._store.fence_attempt(
                    lease,
                    ExecutionStatus.FAILED,
                    reason_code="edit_workspace_persist_failed",
                )
                raise ExecutionUnavailable("edit_workspace_persist_failed") from exc
        backend_request = request
        if edit_workspace is not None:
            # This host path is ephemeral authority for the already-persisted
            # attempt binding. It is intentionally added after store.create so
            # it never becomes ordinary user-controlled or durable metadata.
            backend_request = replace(
                request,
                metadata={
                    **request.metadata,
                    "_agntspace_staged_root": str(edit_workspace.staged_root),
                    "_agntspace_edit_profile": edit_workspace.runtime_profile,
                },
            )
        actual_attempt = await self._while_leased(lease, lease_seconds, backend.start(backend_request))
        if actual_attempt != identity.attempt_id:
            await self._store.fence_attempt(
                lease,
                ExecutionStatus.FAILED,
                reason_code="backend_attempt_identity_mismatch",
            )
            raise ExecutionUnavailable("backend_attempt_identity_mismatch")
        dispatch = ExecutionDispatch(
            identity,
            backend.backend_id,
            lease,
            str(request.metadata.get("conversation_id") or ""),
            lease_seconds,
        )
        self._active[identity.attempt_id] = dispatch
        return dispatch

    async def drain(
        self,
        dispatch: ExecutionDispatch,
        *,
        after_sequence: int = 0,
    ) -> ExecutionResult | None:
        backend = self._backends.get(dispatch.backend_id.strip().lower())
        if backend is None:
            raise ExecutionUnavailable("backend_not_registered")
        async def collect_events() -> ExecutionResult | None:
            async for event in backend.events(
                dispatch.identity.attempt_id,
                after_sequence=after_sequence,
            ):
                await self._store.append_event(event, dispatch.lease)
                next_status = _EVENT_STATUS.get(event.kind)
                if next_status is not None:
                    await self._store.set_status(
                        dispatch.lease,
                        next_status,
                        reason_code=event.reason_code,
                    )
            return await backend.result(dispatch.identity.attempt_id)

        try:
            result = await self._while_leased(dispatch.lease, dispatch.lease_seconds, collect_events())
        except ExecutionStoreConflict:
            raise
        except ConnectionError as exc:
            if self._capability_service is not None:
                await self._capability_service.revoke_attempt(dispatch.identity.attempt_id)
            if self._approval_service is not None:
                await self._approval_service.expire_attempt(dispatch.identity.attempt_id)
            await self._store.fence_attempt(
                dispatch.lease,
                ExecutionStatus.INTERRUPTED,
                reason_code="transport_lost",
            )
            self._active.pop(dispatch.identity.attempt_id, None)
            raise ExecutionUnavailable("transport_lost") from exc
        except Exception as exc:
            if self._capability_service is not None:
                await self._capability_service.revoke_attempt(dispatch.identity.attempt_id)
            if self._approval_service is not None:
                await self._approval_service.expire_attempt(dispatch.identity.attempt_id)
            reason = str(getattr(exc, "reason_code", "") or "backend_error")
            await self._store.fence_attempt(
                dispatch.lease,
                ExecutionStatus.INTERRUPTED,
                reason_code=reason,
            )
            self._active.pop(dispatch.identity.attempt_id, None)
            raise ExecutionUnavailable(reason) from exc
        if result is None:
            if self._capability_service is not None:
                await self._capability_service.revoke_attempt(dispatch.identity.attempt_id)
            if self._approval_service is not None:
                await self._approval_service.expire_attempt(dispatch.identity.attempt_id)
            await self._store.fence_attempt(
                dispatch.lease,
                ExecutionStatus.INTERRUPTED,
                reason_code="result_unavailable",
            )
            self._active.pop(dispatch.identity.attempt_id, None)
            return None
        if result is not None:
            terminal = result.status in {
                ExecutionStatus.COMPLETED,
                ExecutionStatus.FAILED,
                ExecutionStatus.CANCELLED,
                ExecutionStatus.INTERRUPTED,
            }
            # Terminal events are retained in the event log. Publish terminal
            # status with the canonical answer and every required destination.
            if terminal and self._result_service is None:
                await self._store.fence_attempt(
                    dispatch.lease,
                    result.status,
                    reason_code=result.reason_code,
                )
            elif not terminal:
                await self._store.set_status(
                    dispatch.lease,
                    result.status,
                    reason_code=result.reason_code,
                )
            if self._result_service is not None:
                request = await self._store.get_attempt_request(dispatch.identity.attempt_id)
                deliver_to = str((request.metadata if request else {}).get("routine_deliver_to") or "")
                await self._result_service.intake(
                    result,
                    conversation_id=dispatch.conversation_id,
                    channel_target=deliver_to.strip() if deliver_to.startswith("channel:") else "",
                    terminal_lease=dispatch.lease if terminal else None,
                )
            if terminal:
                if self._capability_service is not None:
                    await self._capability_service.revoke_attempt(dispatch.identity.attempt_id)
                self._active.pop(dispatch.identity.attempt_id, None)
                if self._terminal_handler is not None:
                    try:
                        await self._terminal_handler(dispatch.identity.attempt_id, result)
                    except Exception:
                        log.exception(
                            "Automatic recovery handler failed for %s",
                            dispatch.identity.attempt_id,
                        )
        return result

    async def interrupt(self, dispatch: ExecutionDispatch) -> bool:
        backend = self._backends.get(dispatch.backend_id.strip().lower())
        if backend is None:
            raise ExecutionUnavailable("backend_not_registered")
        interrupted = await backend.interrupt(dispatch.identity.attempt_id)
        if interrupted:
            drain_task = self._drain_tasks.pop(dispatch.identity.attempt_id, None)
            if drain_task is not None and drain_task is not asyncio.current_task():
                drain_task.cancel()
                await asyncio.gather(drain_task, return_exceptions=True)
            if self._capability_service is not None:
                await self._capability_service.revoke_attempt(dispatch.identity.attempt_id)
            if self._approval_service is not None:
                await self._approval_service.expire_attempt(dispatch.identity.attempt_id)
            await self._store.fence_attempt(
                dispatch.lease,
                ExecutionStatus.CANCELLED,
                reason_code="user_cancelled",
            )
            self._active.pop(dispatch.identity.attempt_id, None)
        return interrupted

    async def shutdown(self) -> None:
        """Stop owned drains and close registered runtime transports."""
        tasks = tuple(self._drain_tasks.values())
        self._drain_tasks.clear()
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for backend in self._backends.values():
            close = getattr(backend, "close", None)
            if close is not None:
                await close()
        self._active.clear()

    async def emergency_stop(self) -> tuple[str, ...]:
        """Block new starts and revoke every live external-runtime attempt."""
        async with self._lifecycle_lock:
            self._emergency_stopped = True
            self._maintenance.update(self._backends)
            active = tuple(self._active.items())
        stopped: list[str] = []
        for attempt_id, dispatch in active:
            backend = self._backends.get(dispatch.backend_id.strip().lower())
            if backend is not None:
                try:
                    await backend.interrupt(attempt_id)
                except Exception:
                    log.exception("Emergency interrupt failed for %s", attempt_id)
            task = self._drain_tasks.pop(attempt_id, None)
            if task is not None and task is not asyncio.current_task():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            if self._capability_service is not None:
                await self._capability_service.revoke_attempt(attempt_id)
            if self._approval_service is not None:
                await self._approval_service.expire_attempt(attempt_id)
            try:
                await self._store.fence_attempt(
                    dispatch.lease,
                    ExecutionStatus.CANCELLED,
                    reason_code="emergency_stop",
                )
            except ExecutionStoreConflict:
                log.warning("Emergency fence was already stale for %s", attempt_id)
            self._active.pop(attempt_id, None)
            stopped.append(attempt_id)
        # Turning the feature off is a hard runtime boundary, not merely an
        # admission gate.  Terminal attempts can leave a warm app-server
        # transport behind, so close every registered backend after active
        # attempts have been fenced.  Backends remain registered and may
        # lazily recreate their transport when the owner enables the feature.
        for backend in self._backends.values():
            close = getattr(backend, "close", None)
            if close is not None:
                try:
                    await close()
                except Exception:
                    log.exception("Emergency backend close failed for %s", backend.backend_id)
        return tuple(sorted(stopped))

    def resume_after_emergency(self) -> None:
        """Permit fresh, freshly admitted starts after the owner resumes."""
        self._emergency_stopped = False
        self._maintenance.clear()

    async def interrupt_owned(self, attempt_id: str, *, principal_id: str) -> bool:
        record = await self._store.get_execution_record(attempt_id)
        if record is None:
            raise ExecutionUnavailable("execution_not_found")
        if record["principal_id"] != principal_id:
            raise ExecutionUnavailable("execution_not_owned")
        dispatch = self._active.get(attempt_id)
        if dispatch is None:
            raise ExecutionUnavailable("execution_not_active")
        return await self.interrupt(dispatch)

    async def resume_as_new_attempt(
        self,
        backend_id: str,
        request: ExecutionRequest,
        *,
        parent_attempt_id: str,
        checkpoint_ref: str,
        lease_owner: str,
        lease_seconds: int = 30,
        fresh_session: bool = False,
    ) -> ExecutionDispatch:
        """Resume only into a new attempt with freshly compiled context/policy."""
        async with self._lifecycle_lock:
            backend = self._claim_start(backend_id)
            try:
                if fresh_session:
                    return await self._start_followup_claimed(
                        backend, request, parent_attempt_id=parent_attempt_id,
                        lease_owner=lease_owner, transition_kind="resume", lease_seconds=lease_seconds,
                    )
                return await self._resume_claimed(
                    backend,
                    request,
                    parent_attempt_id=parent_attempt_id,
                    checkpoint_ref=checkpoint_ref,
                    lease_owner=lease_owner,
                    lease_seconds=lease_seconds,
                )
            finally:
                self._release_start(backend_id)

    async def _resume_claimed(
        self,
        backend: AgentExecutionBackend,
        request: ExecutionRequest,
        *,
        parent_attempt_id: str,
        checkpoint_ref: str,
        lease_owner: str,
        lease_seconds: int,
    ) -> ExecutionDispatch:
        capabilities = await backend.capabilities()
        if not capabilities.resume or not checkpoint_ref:
            raise ExecutionUnavailable("backend_resume_unavailable")
        await self._invalidate_parent_authority(parent_attempt_id)
        identity = await self._store.create_followup(
            request,
            backend_id=backend.backend_id,
            parent_attempt_id=parent_attempt_id,
            transition_kind="resume",
            checkpoint_ref=checkpoint_ref,
        )
        lease = await self._store.acquire_lease(
            identity.attempt_id,
            lease_owner,
            lease_seconds=lease_seconds,
            account_backend=backend.backend_id,
            account_slot=0,
        )
        if lease is None:
            raise ExecutionUnavailable("attempt_owned_elsewhere")
        if not await self._while_leased(lease, lease_seconds, backend.resume(request, checkpoint_ref)):
            await self._store.fence_attempt(
                lease,
                ExecutionStatus.FAILED,
                reason_code="backend_resume_refused",
            )
            raise ExecutionUnavailable("backend_resume_refused")
        dispatch = ExecutionDispatch(
            identity,
            backend.backend_id,
            lease,
            str(request.metadata.get("conversation_id") or ""),
            lease_seconds,
        )
        self._active[identity.attempt_id] = dispatch
        return dispatch

    async def switch_as_new_attempt(
        self,
        backend_id: str,
        request: ExecutionRequest,
        *,
        parent_attempt_id: str,
        lease_owner: str,
        automatic_failover: bool = False,
        lease_seconds: int = 30,
    ) -> ExecutionDispatch:
        """Switch providers without sharing opaque vendor checkpoint state."""
        async with self._lifecycle_lock:
            backend = self._claim_start(backend_id)
            try:
                return await self._start_followup_claimed(
                    backend,
                    request,
                    parent_attempt_id=parent_attempt_id,
                    lease_owner=lease_owner,
                    transition_kind="failover" if automatic_failover else "switch",
                    lease_seconds=lease_seconds,
                )
            finally:
                self._release_start(backend_id)

    async def _start_followup_claimed(
        self,
        backend: AgentExecutionBackend,
        request: ExecutionRequest,
        *,
        parent_attempt_id: str,
        lease_owner: str,
        transition_kind: str,
        lease_seconds: int,
    ) -> ExecutionDispatch:
        capabilities = await backend.capabilities()
        if not capabilities.start:
            raise ExecutionUnavailable("backend_start_unavailable")
        await self._invalidate_parent_authority(parent_attempt_id)
        identity = await self._store.create_followup(
            request,
            backend_id=backend.backend_id,
            parent_attempt_id=parent_attempt_id,
            transition_kind=transition_kind,
        )
        lease = await self._store.acquire_lease(
            identity.attempt_id,
            lease_owner,
            lease_seconds=lease_seconds,
            account_backend=backend.backend_id,
            account_slot=0,
        )
        if lease is None:
            raise ExecutionUnavailable("attempt_owned_elsewhere")
        actual_attempt = await self._while_leased(lease, lease_seconds, backend.start(request))
        if actual_attempt != identity.attempt_id:
            await self._store.fence_attempt(
                lease,
                ExecutionStatus.FAILED,
                reason_code="backend_attempt_identity_mismatch",
            )
            raise ExecutionUnavailable("backend_attempt_identity_mismatch")
        dispatch = ExecutionDispatch(
            identity,
            backend.backend_id,
            lease,
            str(request.metadata.get("conversation_id") or ""),
            lease_seconds,
        )
        self._active[identity.attempt_id] = dispatch
        return dispatch

    async def _invalidate_parent_authority(self, parent_attempt_id: str) -> None:
        """Expire every attempt-bound authority before admitting a child."""
        if self._capability_service is not None:
            await self._capability_service.revoke_attempt(parent_attempt_id)
        if self._approval_service is not None:
            await self._approval_service.expire_attempt(parent_attempt_id)

    async def respond_approval(
        self,
        approval_id: str,
        *,
        attempt_id: str,
        principal_id: str,
        operation: str,
        payload: dict,
        policy_revision: str,
        approved: bool,
    ):
        """Prepare durably, deliver idempotently, then commit the exact decision."""
        if self._approval_service is None:
            raise ExecutionUnavailable("approval_service_unavailable")
        dispatch = self._active.get(attempt_id)
        if dispatch is None:
            raise ExecutionUnavailable("execution_not_active")
        backend = self._backends.get(dispatch.backend_id)
        if backend is None:
            raise ExecutionUnavailable("backend_not_registered")
        await self._approval_service.prepare_response(
            approval_id,
            principal_id=principal_id,
            operation=operation,
            payload=payload,
            policy_revision=policy_revision,
            approved=approved,
        )
        acknowledged = await backend.approve(attempt_id, approval_id, approved=approved)
        if not acknowledged:
            raise ExecutionUnavailable("approval_delivery_refused")
        return await self._approval_service.commit_response(approval_id, approved=approved)

    async def reconcile_startup(self) -> tuple[str, ...]:
        interrupted = await self._store.reconcile_orphaned_attempts()
        if self._capability_service is not None:
            for attempt_id in interrupted:
                await self._capability_service.revoke_attempt(attempt_id)
        if self._approval_service is not None:
            for attempt_id in interrupted:
                await self._approval_service.expire_attempt(attempt_id)
        return interrupted

