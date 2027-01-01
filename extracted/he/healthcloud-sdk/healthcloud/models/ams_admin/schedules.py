"""Strict read model for the AMS agent-schedule contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictBool, StrictStr, field_validator

__all__ = ["Schedule"]


class Schedule(BaseModel):
    """One row of ``GET /schedules`` (the server's ``Schedule``).

    Grounded in ``app/models/schedule.py`` at ``healthcloud-ams-services@cb94918``:
    ``Schedule(AMSAuditableModel)`` plus ``name``, ``agent_id``,
    ``cron_expression``, an optional ``description`` and ``active``.

    ``cron_expression`` is deliberately **not** validated here. A saved row may
    hold any structurally-parseable expression the server accepted - including
    one with no bounds check behind it (``99 * * * *`` is stored and never
    matches) - so a strict client-side grammar would reject rows the server
    serves. ``active`` is a real boolean column, not prose.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_date: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    name: StrictStr
    agent_id: StrictStr
    cron_expression: StrictStr
    description: StrictStr | None = None
    active: StrictBool

    @field_validator(
        "id",
        "tenant_id",
        "created_by_user_id",
        "created_date",
        "created_at",
        "updated_at",
        "name",
        "agent_id",
        "cron_expression",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required schedule fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("schedule ID must not be a dot segment")
        return value
