"""Strict read model for the AMS skill catalog contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["Skill"]


class Skill(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    created_date: StrictStr
    name: StrictStr
    description: StrictStr | None = None
    tool_ids: list[StrictStr]

    @field_validator(
        "id",
        "tenant_id",
        "created_by_user_id",
        "created_at",
        "updated_at",
        "created_date",
        "name",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required skill fields must be nonblank strings")
        return value

    @field_validator("tool_ids")
    @classmethod
    def _nonblank_tool_ids(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("tool IDs must be nonblank strings")
        return value
