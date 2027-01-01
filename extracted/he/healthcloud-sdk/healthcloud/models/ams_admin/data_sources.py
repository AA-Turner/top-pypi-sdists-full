"""Strict read model for the AMS data-source catalog contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["DataSource"]


class DataSource(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    name: StrictStr
    description: StrictStr

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if not value.strip() or value in {".", ".."}:
            raise ValueError("data-source ID must be nonblank and not a dot segment")
        return value
