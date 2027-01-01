"""Strict read models for the AMS team contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["Team", "TeamEvaluation"]


class _TeamModel(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)


class TeamEvaluation(_TeamModel):
    required_eval_suite_ids: list[StrictStr]

    @field_validator("required_eval_suite_ids")
    @classmethod
    def _nonblank_suite_ids(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("required evaluation suite IDs must be nonblank strings")
        return value


class Team(_TeamModel):
    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    created_date: StrictStr
    name: StrictStr
    department_id: StrictStr
    description: StrictStr | None = None
    key: StrictStr | None = None
    evaluation: TeamEvaluation

    @field_validator(
        "id",
        "tenant_id",
        "created_by_user_id",
        "created_at",
        "updated_at",
        "created_date",
        "name",
        "department_id",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required team fields must be nonblank strings")
        return value
