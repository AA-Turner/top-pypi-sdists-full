from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import OpenAIAgentProfile as OpenAIAgentProfilePayload


@dataclass
class OpenAIChatResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIChatResponse:  # type: ignore[override]
        return cls(data=data if isinstance(data, str) else str(data or ""))


@dataclass
class OpenAIChatJsonResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIChatJsonResponse:  # type: ignore[override]
        return cls(data=data if isinstance(data, dict) else {})


@dataclass
class OpenAIEmbedResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIEmbedResponse:  # type: ignore[override]
        return cls(data=data if isinstance(data, list) else [])


@dataclass
class OpenAIModerateResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIModerateResponse:  # type: ignore[override]
        return cls(data=data if isinstance(data, dict) else {})


@dataclass
class OpenAIBuildResponseCreatePayloadResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIBuildResponseCreatePayloadResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OpenAICreateAssistantResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAICreateAssistantResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OpenAIUpdateAssistantResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIUpdateAssistantResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OpenAIDeleteAssistantResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIDeleteAssistantResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OpenAIGetAssistantResponse(ConnectorResponse):
    data: OpenAIAgentProfilePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OpenAIAgentProfilePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OpenAIGetAssistantResponse:  # type: ignore[override]
        return cls(data=data)
