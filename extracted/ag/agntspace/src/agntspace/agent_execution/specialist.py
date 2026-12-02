"""Bridge opted-in specialist dispatches into the shared execution coordinator."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace

from agntspace.agent_execution.admission import prepare_instruction_only_admission
from agntspace.agent_execution.service import ExecutionUnavailable


@dataclass(frozen=True)
class SpecialistDispatchResult:
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""


class SpecialistExecutionAdapter:
    """Prepare and synchronously collect one governed specialist execution.

    The orchestrator remains responsible for specialist selection, contract
    admission, grants, accounting and delivery. This adapter only translates
    that already-authorized dispatch into the same immutable request and
    lifecycle used by explicit Agent Runs starts.
    """

    def __init__(self, service, accounts, contexts, contract) -> None:  # noqa: ANN001
        self._service = service
        self._accounts = accounts
        self._contexts = contexts
        self._contract = contract

    async def dispatch(
        self,
        *,
        backend: str,
        specialist_key: str,
        specialist_name: str,
        instruction: str,
        project_id: str,
        request_id: str,
        allowed_operations: tuple[str, ...] = (),
    ):
        backend = backend.strip().lower()
        account = await self._accounts.get(backend)
        capabilities = await self._service.capabilities(backend)
        if account is None:
            raise ExecutionUnavailable("runtime_account_not_connected")
        target_id = f"runtime:{backend}:{account.runtime_id}:{account.model}"
        prepared = prepare_instruction_only_admission(
            target_id=target_id,
            account=account,
            contract=self._contract,
            principal_id="local-owner",
            project_id=project_id.strip() or "workspace",
            instruction=instruction,
            request_id=request_id.strip() or f"specialist-{uuid.uuid4()}",
            ui_label=specialist_name,
            runtime_capabilities=capabilities,
            requested_operations=allowed_operations,
            principal_grants=frozenset(allowed_operations),
            project_grants=frozenset(allowed_operations),
        )
        request = replace(
            prepared.request,
            metadata={
                **prepared.request.metadata,
                "call_kind": "specialist_subscription_agent",
                "specialist_key": specialist_key,
            },
        )
        await self._contexts.persist(prepared.context_snapshot)
        dispatch = await self._service.start(
            backend,
            request,
            lease_owner=f"specialist:{specialist_key}",
        )
        result = await self._service.drain(dispatch)
        if result is None:
            raise ExecutionUnavailable("result_unavailable")
        usage = result.usage
        return SpecialistDispatchResult(
            content=result.output_text,
            input_tokens=usage.input_tokens if usage is not None else 0,
            output_tokens=usage.output_tokens if usage is not None else 0,
            model=result.provenance.model,
        )
