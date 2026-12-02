"""Fail-closed Codex app-server adapter.

The subprocess/JSONL transport is deliberately injected.  This keeps protocol
I/O, account discovery and Windows sandbox qualification outside the lifecycle
adapter and makes it impossible for merely importing this module to launch or
authenticate Codex.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from agntspace.agent_execution.models import (
    BillingKind,
    ExecutionEvent,
    ExecutionEventKind,
    ExecutionProvenance,
    ExecutionRequest,
    ExecutionResult,
    ExecutionStatus,
    ExecutionUsage,
    RuntimeCapabilities,
    VerificationState,
)


class CodexAdapterUnavailable(RuntimeError):
    """Raised when the pinned protocol or isolation profile is not qualified."""


@dataclass(frozen=True)
class CodexCompatibility:
    runtime_version: str
    protocol_revision: str
    profile: str
    protocol_compatible: bool = False
    isolation_qualified: bool = False
    subscription_verified: bool = False
    evidence: str = ""
    model: str = ""
    machine: str = ""
    account_ref: str = ""

    @property
    def ready(self) -> bool:
        return (
            self.protocol_compatible
            and self.isolation_qualified
            and self.subscription_verified
            and bool(self.protocol_revision)
        )


class CodexTransport(Protocol):
    """Pinned app-server transport; implementations must scrub secrets."""

    async def inspect(self) -> CodexCompatibility: ...

    async def start(self, request: ExecutionRequest) -> str: ...

    def events(self, attempt_id: str, *, after_sequence: int = 0) -> AsyncIterator[Mapping[str, Any]]: ...

    async def approve(self, attempt_id: str, approval_id: str, *, approved: bool) -> bool: ...

    async def interrupt(self, attempt_id: str) -> bool: ...

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool: ...

    async def result(self, attempt_id: str) -> Mapping[str, Any] | None: ...


_EVENT_KINDS = {kind.value: kind for kind in ExecutionEventKind}
_RESULT_STATUSES = {status.value: status for status in ExecutionStatus}
_VERIFICATION_STATES = {state.value: state for state in VerificationState}


class CodexAgentExecutionBackend:
    """Normalize a qualified Codex transport into AgntSpace contracts."""

    backend_id = "codex"

    def __init__(
        self,
        transport: CodexTransport,
        *,
        supported_operations: tuple[str, ...] = (),
        recall_transport: CodexTransport | None = None,
        edit_transport_factory: Callable[[ExecutionRequest], CodexTransport] | None = None,
    ) -> None:
        self._transport = transport
        self._supported_operations = tuple(sorted(set(supported_operations)))
        self._recall_transport = recall_transport
        self._edit_transport_factory = edit_transport_factory
        self._attempt_transports: dict[str, CodexTransport] = {}
        self._observation: CodexCompatibility | None = None

    def _attempt_transport(self, attempt_id: str) -> CodexTransport:
        return self._attempt_transports.get(attempt_id, self._transport)

    async def _inspect(self) -> CodexCompatibility:
        self._observation = await self._transport.inspect()
        return self._observation

    async def capabilities(self) -> RuntimeCapabilities:
        observation = await self._inspect()
        return RuntimeCapabilities(
            backend=self.backend_id,
            version=observation.runtime_version,
            start=observation.ready,
            resume=observation.ready,
            interrupt=observation.ready,
            approvals=self._recall_transport is not None,
            scoped_tools=self._recall_transport is not None,
            read_only=True,
            editing=self._edit_transport_factory is not None,
            billing=BillingKind.SUBSCRIPTION,
            sandbox_profile=observation.profile if observation.ready else "unavailable",
            evidence=observation.evidence,
            supported_operations=self._supported_operations,
        )

    async def _require_ready(self) -> CodexCompatibility:
        observation = await self._inspect()
        if not observation.protocol_compatible:
            raise CodexAdapterUnavailable("protocol_incompatible")
        if not observation.isolation_qualified:
            raise CodexAdapterUnavailable("isolation_not_qualified")
        if not observation.subscription_verified:
            raise CodexAdapterUnavailable("subscription_not_verified")
        if not observation.protocol_revision:
            raise CodexAdapterUnavailable("protocol_revision_missing")
        return observation

    async def start(self, request: ExecutionRequest) -> str:
        await self._require_ready()
        wants_workspace = bool(
            {"workspace:read", "workspace:write"}.intersection(request.allowed_operations)
        )
        transport = self._transport
        if "recall:read" in request.allowed_operations:
            if set(request.allowed_operations) != {"recall:read"}:
                raise CodexAdapterUnavailable("mixed_recall_operations_unqualified")
            if self._recall_transport is None:
                raise CodexAdapterUnavailable("recall_transport_unavailable")
            transport = self._recall_transport
        elif wants_workspace:
            if self._edit_transport_factory is None:
                raise CodexAdapterUnavailable("workspace_transport_unavailable")
            transport = self._edit_transport_factory(request)
        self._attempt_transports[request.attempt_id] = transport
        attempt_id = await transport.start(request)
        if attempt_id != request.attempt_id:
            raise CodexAdapterUnavailable("attempt_identity_mismatch")
        return attempt_id

    async def events(
        self,
        attempt_id: str,
        *,
        after_sequence: int = 0,
    ) -> AsyncIterator[ExecutionEvent]:
        await self._require_ready()
        async for raw in self._attempt_transport(attempt_id).events(
            attempt_id, after_sequence=after_sequence
        ):
            yield self._normalize_event(attempt_id, raw)

    def _normalize_event(self, attempt_id: str, raw: Mapping[str, Any]) -> ExecutionEvent:
        kind = _EVENT_KINDS.get(str(raw.get("kind", "")))
        if kind is None:
            raise CodexAdapterUnavailable("unknown_event_kind")
        raw_attempt_id = str(raw.get("attempt_id", ""))
        if raw_attempt_id != attempt_id:
            raise CodexAdapterUnavailable("event_attempt_mismatch")
        event_id = str(raw.get("event_id", ""))
        execution_id = str(raw.get("execution_id", ""))
        sequence = raw.get("sequence")
        if not event_id or not execution_id or not isinstance(sequence, int) or sequence < 1:
            raise CodexAdapterUnavailable("malformed_event")
        payload = raw.get("payload", {})
        if not isinstance(payload, dict):
            raise CodexAdapterUnavailable("malformed_event_payload")
        return ExecutionEvent(
            event_id=event_id,
            execution_id=execution_id,
            attempt_id=attempt_id,
            sequence=sequence,
            kind=kind,
            payload=dict(payload),
            reason_code=str(raw.get("reason_code", "")),
        )

    async def approve(self, attempt_id: str, approval_id: str, *, approved: bool) -> bool:
        await self._require_ready()
        return await self._attempt_transport(attempt_id).approve(
            attempt_id, approval_id, approved=approved
        )

    async def interrupt(self, attempt_id: str) -> bool:
        await self._require_ready()
        return await self._attempt_transport(attempt_id).interrupt(attempt_id)

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool:
        await self._require_ready()
        return await self._transport.resume(request, checkpoint_ref)

    async def result(self, attempt_id: str) -> ExecutionResult | None:
        observation = await self._require_ready()
        raw = await self._attempt_transport(attempt_id).result(attempt_id)
        if raw is None:
            return None
        if str(raw.get("attempt_id", "")) != attempt_id:
            raise CodexAdapterUnavailable("result_attempt_mismatch")
        status = _RESULT_STATUSES.get(str(raw.get("status", "")))
        verification = _VERIFICATION_STATES.get(str(raw.get("verification", "unknown")))
        execution_id = str(raw.get("execution_id", ""))
        if status is None or verification is None or not execution_id:
            raise CodexAdapterUnavailable("malformed_result")
        artifact_refs = raw.get("artifact_refs", ())
        if not isinstance(artifact_refs, (list, tuple)) or not all(
            isinstance(item, str) for item in artifact_refs
        ):
            raise CodexAdapterUnavailable("malformed_artifact_refs")
        usage_data = raw.get("usage")
        if usage_data is not None and (
            not isinstance(usage_data, dict)
            or set(usage_data) != {
                "input_tokens", "cached_input_tokens", "output_tokens",
                "reasoning_output_tokens", "total_tokens",
            }
            or any(type(value) is not int or value < 0 for value in usage_data.values())
        ):
            raise CodexAdapterUnavailable("malformed_usage")
        return ExecutionResult(
            execution_id=execution_id,
            attempt_id=attempt_id,
            status=status,
            provenance=ExecutionProvenance(
                backend=self.backend_id,
                runtime_id="codex-app-server",
                account_ref=observation.account_ref,
                model=str(raw.get("model") or observation.model),
                model_source="provider_reported" if raw.get("model") else "requested",
                billing=BillingKind.SUBSCRIPTION,
                machine=observation.machine,
                runtime_version=observation.runtime_version,
                profile=str(raw.get("profile") or observation.profile),
            ),
            output_text=str(raw.get("output_text", "")),
            checkpoint_ref=str(raw.get("checkpoint_ref", "")),
            artifact_refs=tuple(artifact_refs),
            verification=verification,
            reason_code=str(raw.get("reason_code", "")),
            provider_cost=None,
            usage=ExecutionUsage(**usage_data) if usage_data is not None else None,
        )

    async def close(self) -> None:
        transports = {id(self._transport): self._transport}
        if self._recall_transport is not None:
            transports[id(self._recall_transport)] = self._recall_transport
        transports.update({id(item): item for item in self._attempt_transports.values()})
        for transport in transports.values():
            close = getattr(transport, "close", None)
            if close is not None:
                await close()
        self._attempt_transports.clear()
