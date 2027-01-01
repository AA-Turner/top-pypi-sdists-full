"""Mantle-owned types for the event broker public surface."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator


class _FrozenMapping(Mapping[str, Any]):
    """Serializable mapping that rejects top-level mutation."""

    def __init__(self, values: Mapping[str, Any]) -> None:
        self._values = dict(values)

    def __getitem__(self, key: str) -> Any:
        return self._values[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


class EventBrokerSettings(BaseModel):
    """Connection settings for a Mantle event broker.

    Custom brokers and builtins read connection keys from ``params``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    params: Mapping[str, Any] = Field(default_factory=dict)

    @field_validator("params")
    @classmethod
    def _freeze_params(cls, params: Mapping[str, Any]) -> Mapping[str, Any]:
        """Copy and freeze the public settings mapping."""
        return _FrozenMapping(params)

    @field_serializer("params")
    def _serialize_params(self, params: Mapping[str, Any]) -> dict[str, Any]:
        """Serialize the immutable mapping as ordinary JSON data."""
        return dict(params)


__all__ = ["EventBrokerSettings"]
