"""Fail-closed adapter boundary for the unmodified Claude Code CLI.

The concrete subprocess transport is injected and owns CLI I/O.  This module
never reads or stores Claude credentials: the end user authenticates directly
with Anthropic through the published ``claude`` binary.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping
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


class ClaudeCodeAdapterUnavailable(RuntimeError):
    """Raised when the CLI, auth, protocol, or isolation profile is unqualified."""


@dataclass(frozen=True)
class ClaudeCodeCompatibility:
    runtime_version: str
    protocol_revision: str
    profile: str
    protocol_compatible: bool = False
    isolation_qualified: bool = False
    subscription_verified: bool = False
    auth_method: str = ""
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
            and self.auth_method == "claude.ai"
            and bool(self.protocol_revision)
        )


class ClaudeCodeTransport(Protocol):
    """Transport for a published Claude Code CLI; implementations scrub secrets."""

    async def inspect(self) -> ClaudeCodeCompatibility: ...

    async def start(self, request: ExecutionRequest) -> str: ...

    def events(self, attempt_id: str, *, after_sequence: int = 0) -> AsyncIterator[Mapping[str, Any]]: ...

    async def approve(self, attempt_id: str, approval_id: str, *, approved: bool) -> bool: ...

    async def interrupt(self, attempt_id: str) -> bool: ...

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool: ...

    async def result(self, attempt_id: str) -> Mapping[str, Any] | None: ...


_EVENT_KINDS = {kind.value: kind for kind in ExecutionEventKind}
_RESULT_STATUSES = {status.value: status for status in ExecutionStatus}
_VERIFICATION_STATES = {state.value: state for state in VerificationState}
_USAGE_FIELDS = {  # arch:deterministic — fixed normalized ExecutionUsage schema, not routing strategy
    "input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_output_tokens",
    "total_tokens",
}


class ClaudeCodeAgentExecutionBackend:
    """Normalize a qualified Claude Code transport into AgntSpace contracts."""

    backend_id = "claude_code"

    def __init__(
        self,
        transport: ClaudeCodeTransport,
        *,
        supported_operations: tuple[str, ...] = (),
    ) -> None:
        self._transport = transport
        self._supported_operations = tuple(sorted(set(supported_operations)))

    async def _inspect(self) -> ClaudeCodeCompatibility:
        return await self._transport.inspect()

    async def capabilities(self) -> RuntimeCapabilities:
        observation = await self._inspect()
        return RuntimeCapabilities(
            backend=self.backend_id,
            version=observation.runtime_version,
            start=observation.ready,
            resume=observation.ready,
            interrupt=observation.ready,
            approvals=False,
            scoped_tools=bool(self._supported_operations),
            read_only=True,
            editing=False,
            billing=BillingKind.SUBSCRIPTION,
            sandbox_profile=observation.profile if observation.ready else "unavailable",
            evidence=observation.evidence,
            supported_operations=self._supported_operations,
        )

    async def _require_ready(self) -> ClaudeCodeCompatibility:
        observation = await self._inspect()
        if not observation.protocol_compatible:
            raise ClaudeCodeAdapterUnavailable("protocol_incompatible")
        if not observation.isolation_qualified:
            raise ClaudeCodeAdapterUnavailable("isolation_not_qualified")
        if observation.auth_method != "claude.ai":
            raise ClaudeCodeAdapterUnavailable("subscription_auth_required")
        if not observation.subscription_verified:
            raise ClaudeCodeAdapterUnavailable("subscription_not_verified")
        if not observation.protocol_revision:
            raise ClaudeCodeAdapterUnavailable("protocol_revision_missing")
        return observation

    async def start(self, request: ExecutionRequest) -> str:
        await self._require_ready()
        attempt_id = await self._transport.start(request)
        if attempt_id != request.attempt_id:
            raise ClaudeCodeAdapterUnavailable("attempt_identity_mismatch")
        return attempt_id

    async def events(
        self,
        attempt_id: str,
        *,
        after_sequence: int = 0,
    ) -> AsyncIterator[ExecutionEvent]:
        await self._require_ready()
        async for raw in self._transport.events(attempt_id, after_sequence=after_sequence):
            yield self._normalize_event(attempt_id, raw)

    def _normalize_event(self, attempt_id: str, raw: Mapping[str, Any]) -> ExecutionEvent:
        kind = _EVENT_KINDS.get(str(raw.get("kind", "")))
        if kind is None:
            raise ClaudeCodeAdapterUnavailable("unknown_event_kind")
        if str(raw.get("attempt_id", "")) != attempt_id:
            raise ClaudeCodeAdapterUnavailable("event_attempt_mismatch")
        event_id = str(raw.get("event_id", ""))
        execution_id = str(raw.get("execution_id", ""))
        sequence = raw.get("sequence")
        if not event_id or not execution_id or not isinstance(sequence, int) or sequence < 1:
            raise ClaudeCodeAdapterUnavailable("malformed_event")
        payload = raw.get("payload", {})
        if not isinstance(payload, dict):
            raise ClaudeCodeAdapterUnavailable("malformed_event_payload")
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
        return await self._transport.approve(attempt_id, approval_id, approved=approved)

    async def interrupt(self, attempt_id: str) -> bool:
        await self._require_ready()
        return await self._transport.interrupt(attempt_id)

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool:
        await self._require_ready()
        return await self._transport.resume(request, checkpoint_ref)

    async def result(self, attempt_id: str) -> ExecutionResult | None:
        observation = await self._require_ready()
        raw = await self._transport.result(attempt_id)
        if raw is None:
            return None
        if str(raw.get("attempt_id", "")) != attempt_id:
            raise ClaudeCodeAdapterUnavailable("result_attempt_mismatch")
        status = _RESULT_STATUSES.get(str(raw.get("status", "")))
        verification = _VERIFICATION_STATES.get(str(raw.get("verification", "unknown")))
        execution_id = str(raw.get("execution_id", ""))
        if status is None or verification is None or not execution_id:
            raise ClaudeCodeAdapterUnavailable("malformed_result")
        artifact_refs = raw.get("artifact_refs", ())
        if not isinstance(artifact_refs, (list, tuple)) or not all(
            isinstance(item, str) for item in artifact_refs
        ):
            raise ClaudeCodeAdapterUnavailable("malformed_artifact_refs")
        usage_data = raw.get("usage")
        if usage_data is not None and (
            not isinstance(usage_data, dict)
            or set(usage_data) != _USAGE_FIELDS
            or any(type(value) is not int or value < 0 for value in usage_data.values())
        ):
            raise ClaudeCodeAdapterUnavailable("malformed_usage")
        return ExecutionResult(
            execution_id=execution_id,
            attempt_id=attempt_id,
            status=status,
            provenance=ExecutionProvenance(
                backend=self.backend_id,
                runtime_id="claude-code-cli",
                account_ref=observation.account_ref,
                model=str(raw.get("model") or observation.model),
                model_source="provider_reported" if raw.get("model") else "requested",
                billing=BillingKind.SUBSCRIPTION,
                machine=observation.machine,
                runtime_version=observation.runtime_version,
                profile=observation.profile,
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
        close = getattr(self._transport, "close", None)
        if close is not None:
            await close()
