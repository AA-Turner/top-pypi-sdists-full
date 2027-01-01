"""Strict read model for the AMS health-service catalog contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["HealthService"]


class HealthService(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    created_date: StrictStr
    name: StrictStr
    description: StrictStr | None = None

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
            raise ValueError("required health-service fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("health-service ID must not be a dot segment")
        return value
