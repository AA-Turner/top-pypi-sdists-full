"""Strict read model for the AMS agent model catalog contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["AgentModelCatalog"]


class AgentModelCatalog(BaseModel):
    """The suggested model IDs an agent may be configured with, plus the default.

    Both fields are server-authored: ``models`` is the suggested list (the server
    documents that an agent may use other IDs) and ``default`` is the ID a new or
    unconfigured agent gets. Nothing here is derived or sorted locally.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    models: list[StrictStr]
    default: StrictStr

    @field_validator("models")
    @classmethod
    def _nonblank_model_ids(cls, value: list[str]) -> list[str]:
        if any(not model.strip() for model in value):
            raise ValueError("model IDs must be nonblank strings")
        return value

    @field_validator("default")
    @classmethod
    def _nonblank_default(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("the default model ID must be a nonblank string")
        return value
