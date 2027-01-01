"""Strict read models for the AMS agent-usage reporting contract."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, StrictStr, field_validator

__all__ = ["AIAgentUsage", "UsageAnalytics", "UsageBreakdownItem"]


class AIAgentUsage(BaseModel):
    """One usage record (``GET /usage`` row, ``GET /usage/{usage_id}``).

    Grounded in the server's ``app/models/ai_agent_usage.py:AIAgentUsage``. Two
    fields can carry arbitrary content: ``request_summary`` is free prose written
    by the usage producer, and ``metadata`` is an unmodelled dict. Neither is
    printed by the CLI projection; they stay on the model because the served row
    carries them.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    agent_id: StrictStr
    occurred_at: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    tokens_used: int = 0
    cost: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)
    request_summary: StrictStr | None = None
    event_key: StrictStr | None = None
    event_hash: StrictStr | None = None

    @field_validator(
        "id",
        "tenant_id",
        "agent_id",
        "occurred_at",
        "created_at",
        "updated_at",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required usage fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("usage ID must not be a dot segment")
        return value

    @field_validator("tokens_used")
    @classmethod
    def _non_negative_tokens(cls, value: int) -> int:
        if value < 0:
            raise ValueError("usage token counts must not be negative")
        return value

    @field_validator("cost")
    @classmethod
    def _non_negative_cost(cls, value: float) -> float:
        if value < 0:
            raise ValueError("usage cost must not be negative")
        return value


class UsageBreakdownItem(BaseModel):
    """One row of a ``UsageAnalytics`` breakdown (``key``, ``events``, ``tokens``, ``cost``).

    ``key`` is the server's own grouping key (an agent ID or a tenant ID), so it
    is an identifier, not prose.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    key: StrictStr
    events: int
    tokens: int
    cost: float

    @field_validator("events", "tokens")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("usage breakdown counts must not be negative")
        return value

    @field_validator("cost")
    @classmethod
    def _non_negative_cost(cls, value: float) -> float:
        if value < 0:
            raise ValueError("usage breakdown cost must not be negative")
        return value


class UsageAnalytics(BaseModel):
    """The usage aggregates (``GET /usage/analytics``, ``UsageAnalytics``).

    Three totals plus two breakdowns. The route is registered before
    ``/usage/{usage_id}``, so it is not shadowed by the record read. Nothing in
    this shape is free text and nothing here is recomputed client-side.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    total_events: int
    total_tokens: int
    total_cost: float
    by_agent: list[UsageBreakdownItem]
    by_tenant: list[UsageBreakdownItem]

    @field_validator("total_events", "total_tokens")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("usage totals must not be negative")
        return value

    @field_validator("total_cost")
    @classmethod
    def _non_negative_cost(cls, value: float) -> float:
        if value < 0:
            raise ValueError("usage total cost must not be negative")
        return value
