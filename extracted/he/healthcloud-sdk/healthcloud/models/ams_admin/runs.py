"""Strict read models for the AMS utility-agent run (invocation) contract."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["AgentInvocation", "AgentRun", "AgentRunAction", "InvocationMetrics"]


class AgentRunAction(BaseModel):
    """One output action embedded in a run-list row.

    ``GET /agents/{agent_id}/invocations`` builds these from a bounded per-run
    ``SELECT`` (name, description, severity, patient, metadata). The row is the
    server's own shape: nothing here is derived locally.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    name: StrictStr
    description: StrictStr | None = None
    severity: StrictStr | None = None
    target_agent_id: StrictStr | None = None
    patient_id: StrictStr
    tenant_id: StrictStr
    metadata: dict[str, Any]

    @field_validator("name", "patient_id", "tenant_id")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required run-action fields must be nonblank strings")
        return value


class AgentRun(BaseModel):
    """One row of ``GET /agents/{agent_id}/invocations`` (``UtilityAgentRunResponse``).

    The served row is a bare list member: no ``total``/``limit``/``offset``
    envelope. ``status`` is left as the server's string (no local enum) so a new
    server state is readable, not a validation failure.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    agent_id: StrictStr
    patient_id: StrictStr
    status: StrictStr
    start_time: StrictStr
    end_time: StrictStr | None = None
    output_actions: list[AgentRunAction]
    logs: StrictStr
    error_message: StrictStr | None = None
    execution_time_ms: int

    @field_validator("id", "agent_id", "patient_id", "status", "start_time")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required run fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("run ID must not be a dot segment")
        return value


class AgentInvocation(BaseModel):
    """The full record of ``GET /agents/{agent_id}/invocations/{invocation_id}``.

    Grounded in the server's ``UtilityAgentInvocation`` model: the record carries
    the run's prompt/context snapshots, token accounting, execution log and error
    trace. Projection to public output happens in the CLI, never here.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    agent_id: StrictStr
    tenant_id: StrictStr
    patient_id: StrictStr
    invoked_by_user_id: StrictStr | None = None
    triggered_by_schedule_id: StrictStr | None = None
    status: StrictStr
    model_used: StrictStr | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    patient_context_snapshot: dict[str, Any] | None = None
    input_metadata: dict[str, Any]
    output_metadata: dict[str, Any]
    tags: list[StrictStr]
    start_time: StrictStr
    end_time: StrictStr | None = None
    execution_time_ms: int | None = None
    model_tokens_prompt: int | None = None
    model_tokens_completion: int | None = None
    model_tokens_total: int | None = None
    estimated_cost_usd: float | None = None
    execution_log: StrictStr | None = None
    error_message: StrictStr | None = None
    error_trace: StrictStr | None = None
    actions_count: int
    result_summary: StrictStr | None = None
    status_changed_at: StrictStr | None = None
    is_archived: bool
    archived_at: StrictStr | None = None
    created_at: StrictStr
    updated_at: StrictStr

    @field_validator(
        "id",
        "agent_id",
        "tenant_id",
        "patient_id",
        "status",
        "start_time",
        "created_at",
        "updated_at",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required invocation fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("invocation ID must not be a dot segment")
        return value


class InvocationMetrics(BaseModel):
    """The server's run aggregates for one agent (``InvocationMetrics``).

    Grounded in ``app/models/utility_execution.py:InvocationMetrics``: eight
    aggregate numbers over the tenant's invocations for one agent inside the last
    ``days`` window, archived rows excluded. There is no free text anywhere in
    this shape.

    The route has **no** agent-existence check: the service always returns an
    aggregate row (zeros when nothing matched), so a bogus or foreign agent ID is
    a 200 of zeros and never a 404. Nothing here is recomputed client-side.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    total_runs: int
    successful_runs: int
    failed_runs: int
    success_rate: float
    avg_execution_time_ms: float
    total_tokens: int
    total_cost_usd: float
    avg_cost_per_run: float

    @field_validator("total_runs", "successful_runs", "failed_runs", "total_tokens")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("invocation metric counts must not be negative")
        return value

    @field_validator("success_rate", "avg_execution_time_ms", "total_cost_usd", "avg_cost_per_run")
    @classmethod
    def _non_negative_amounts(cls, value: float) -> float:
        if value < 0:
            raise ValueError("invocation metric amounts must not be negative")
        return value
