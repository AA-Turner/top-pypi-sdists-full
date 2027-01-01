"""Mantle-owned types for the tracker store public surface."""

from __future__ import annotations

from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field


class TrackerStoreSettings(BaseModel):
    """Connection settings for a Mantle tracker store.

    Custom stores and builtins read connection keys from ``params``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    params: Mapping[str, Any] = Field(default_factory=dict)


__all__ = ["TrackerStoreSettings"]
