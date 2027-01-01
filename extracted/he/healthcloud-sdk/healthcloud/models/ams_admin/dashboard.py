"""Strict read models for the AMS agents-dashboard analytics contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = [
    "AgentDashboardAnalytics",
    "AgentUsageRankItem",
    "DashboardCountItem",
    "ToolFrequencyItem",
]


class DashboardCountItem(BaseModel):
    """One bucket of an agents-by-X series (``key``, ``label``, ``count``).

    ``key`` and ``label`` are server-derived names (an agent type or a department
    name), not model output, so the CLI may print them as-is.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    key: StrictStr
    label: StrictStr
    count: int

    @field_validator("count")
    @classmethod
    def _non_negative_count(cls, value: int) -> int:
        if value < 0:
            raise ValueError("dashboard counts must not be negative")
        return value


class AgentUsageRankItem(BaseModel):
    """One row of ``top_agents_by_usage`` (``agent_id``, ``agent_name``, numbers)."""

    model_config = ConfigDict(extra="ignore", strict=True)

    agent_id: StrictStr
    agent_name: StrictStr
    events: int
    tokens: int
    cost: float

    @field_validator("events", "tokens")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("dashboard usage counts must not be negative")
        return value

    @field_validator("cost")
    @classmethod
    def _non_negative_cost(cls, value: float) -> float:
        if value < 0:
            raise ValueError("dashboard usage cost must not be negative")
        return value


class ToolFrequencyItem(BaseModel):
    """One row of ``top_tools_by_frequency`` (``tool_id``, ``tool_name``, ``agent_count``)."""

    model_config = ConfigDict(extra="ignore", strict=True)

    tool_id: StrictStr
    tool_name: StrictStr
    agent_count: int

    @field_validator("agent_count")
    @classmethod
    def _non_negative_count(cls, value: int) -> int:
        if value < 0:
            raise ValueError("dashboard agent counts must not be negative")
        return value


class AgentDashboardAnalytics(BaseModel):
    """The four dashboard series (``GET /analytics/agents-dashboard``).

    Grounded in the server's ``app/models/agent_dashboard.py:AgentDashboardAnalytics``.
    Each ranked series is capped server-side at ``TOP_N = 10``; the CLI renders
    the rows it is given and never re-ranks or re-caps them.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    agents_by_type: list[DashboardCountItem]
    agents_by_department: list[DashboardCountItem]
    top_agents_by_usage: list[AgentUsageRankItem]
    top_tools_by_frequency: list[ToolFrequencyItem]
