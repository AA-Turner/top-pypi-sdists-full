"""Typed request and response models for the Anthropic connector."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import AnthropicMessageResponse as AnthropicMessageResponsePayload

# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


@dataclass
class AnthropicMessageResponse(ConnectorResponse):
    """Response envelope for POST /connectors/anthropic/message."""

    payload_type: ClassVar[type[ApiModel]] = AnthropicMessageResponsePayload
    data: AnthropicMessageResponsePayload | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AnthropicMessageResponse:
        return cls(data=data)
