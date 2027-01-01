"""Strict read models for the AMS utility-agent action contract."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["AgentAction", "AgentActionRow", "AgentActionStatistics"]


class AgentActionRow(BaseModel):
    """One row of ``GET /agents/{agent_id}/actions``.

    The served route returns a bare ``list[dict]`` over a bounded twelve-column
    ``SELECT``. Nullable columns stay optional here because the row is the raw
    database projection, not a server-built model.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    invocation_id: StrictStr
    agent_id: StrictStr
    patient_id: StrictStr
    action_name: StrictStr
    action_description: StrictStr | None = None
    severity: StrictStr
    status: StrictStr
    follow_up_required: bool | None = None
    follow_up_days: int | None = None
    priority_score: int | None = None
    created_at: StrictStr

    @field_validator("id", "invocation_id", "agent_id", "patient_id", "action_name", "severity", "status", "created_at")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required action fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("action ID must not be a dot segment")
        return value


class AgentAction(BaseModel):
    """The full record of ``GET /agents/{agent_id}/actions/{action_id}``.

    Grounded in the server's ``UtilityAgentAction`` model: the record carries the
    supporting evidence, clinical rationale, guideline references and metadata.
    Projection to public output happens in the CLI, never here.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    invocation_id: StrictStr
    agent_id: StrictStr
    tenant_id: StrictStr
    patient_id: StrictStr
    action_name: StrictStr
    action_description: StrictStr | None = None
    severity: StrictStr
    category: StrictStr | None = None
    status: StrictStr
    recommended_intervention: StrictStr | None = None
    supporting_evidence: dict[str, Any] | None = None
    clinical_rationale: StrictStr | None = None
    references_guidelines: dict[str, Any] | None = None
    priority_score: int | None = None
    target_role: StrictStr | None = None
    follow_up_required: bool
    follow_up_days: int | None = None
    action_metadata: dict[str, Any]
    tags: list[StrictStr]
    status_changed_at: StrictStr | None = None
    acknowledged_at: StrictStr | None = None
    acknowledged_by_user_id: StrictStr | None = None
    is_archived: bool
    archived_at: StrictStr | None = None
    created_at: StrictStr
    updated_at: StrictStr

    @field_validator(
        "id",
        "invocation_id",
        "agent_id",
        "tenant_id",
        "patient_id",
        "action_name",
        "severity",
        "status",
        "created_at",
        "updated_at",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required action fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("action ID must not be a dot segment")
        return value


class AgentActionStatistics(BaseModel):
    """The server's action counts for one agent (``ActionStatistics``).

    Every field is a server count: ``by_severity``/``by_status`` are the server's
    own maps (over ``info|warning|critical`` and
    ``generated|acknowledged|acted_on|dismissed|expired``), never recomputed and
    never padded with zeros the server did not send.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    total_actions: int
    by_severity: dict[StrictStr, int]
    by_status: dict[StrictStr, int]
    critical_unaddressed: int
    follow_ups_due: int

    @field_validator("total_actions", "critical_unaddressed", "follow_ups_due")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("action statistics counts must not be negative")
        return value

    @field_validator("by_severity", "by_status")
    @classmethod
    def _non_negative_group_counts(cls, value: dict[str, int]) -> dict[str, int]:
        if any(not key.strip() for key in value):
            raise ValueError("action statistics keys must be nonblank strings")
        if any(count < 0 for count in value.values()):
            raise ValueError("action statistics counts must not be negative")
        return value
