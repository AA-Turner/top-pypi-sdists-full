"""Strict read model for the AMS tool catalog contract."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, StrictBool, StrictStr, field_validator, model_validator

__all__ = ["Tool"]


class Tool(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    name: StrictStr
    description: StrictStr
    parameters: list[StrictStr]
    input_schema: dict[str, Any] | None
    read_only: StrictBool
    pip_operation: StrictStr
    agent_type: StrictStr
    requires_confirmation: StrictBool
    required_scope: StrictStr
    audit_event: StrictStr
    connector: StrictStr | None
    connector_operation: StrictStr | None
    activity_label: StrictStr

    @field_validator("id", "name", "agent_type", "required_scope", "audit_event")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required tool fields must be nonblank strings")
        return value

    @field_validator("activity_label")
    @classmethod
    def _empty_or_nonblank_activity_label(cls, value: str) -> str:
        if value and not value.strip():
            raise ValueError("tool activity_label must be empty or nonblank")
        return value

    @field_validator("input_schema", mode="before")
    @classmethod
    def _string_keyed_input_schema(cls, value: Any) -> Any:
        if value is not None and (not isinstance(value, dict) or any(not isinstance(key, str) for key in value)):
            raise ValueError("tool input_schema must be a string-keyed object or null")
        return value

    @model_validator(mode="after")
    def _complete_routing(self) -> Tool:
        connector_values = (self.connector, self.connector_operation)
        if any(value is not None for value in connector_values):
            if any(value is None or not value.strip() for value in connector_values):
                raise ValueError("connector routing must be complete and nonblank")
        elif not self.pip_operation.strip():
            raise ValueError("tool routing must identify a PIP or connector operation")
        return self
