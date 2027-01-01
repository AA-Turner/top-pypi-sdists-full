"""Strict read model for the AMS policy catalog contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictBool, StrictStr, field_validator

__all__ = ["Policy"]


class Policy(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    created_date: StrictStr
    name: StrictStr
    description: StrictStr | None = None
    content: StrictStr | None = None
    department_id: StrictStr
    guardrail_ids: list[StrictStr]
    active: StrictBool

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
            raise ValueError("required policy fields must be nonblank strings")
        return value

    @field_validator("guardrail_ids")
    @classmethod
    def _nonblank_guardrail_ids(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("guardrail IDs must be nonblank strings")
        return value
