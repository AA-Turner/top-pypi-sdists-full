"""Strict read model for the AMS guardrail catalog contract."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["Guardrail"]


class Guardrail(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    created_date: StrictStr
    name: StrictStr
    description: StrictStr | None = None
    rules: dict[str, Any]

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
            raise ValueError("required guardrail fields must be nonblank strings")
        return value

    @field_validator("rules", mode="before")
    @classmethod
    def _string_keyed_rules(cls, value: Any) -> Any:
        if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
            raise ValueError("guardrail rules must be a string-keyed object")
        return value
