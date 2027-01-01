from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import ElevenLabsAgent as ElevenLabsAgentPayload
from .vendor_models import ElevenLabsConversation as ElevenLabsConversationPayload
from .vendor_models import ElevenLabsTool as ElevenLabsToolPayload
from .vendor_models import ElevenLabsToolDependentAgent as ElevenLabsToolDependentAgentPayload
from .vendor_models import ElevenLabsUser as ElevenLabsUserPayload
from .vendor_models import ElevenLabsVoice as ElevenLabsVoicePayload


@dataclass
class ElevenLabsSynthesizeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsSynthesizeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsListVoicesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsListVoicesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ElevenLabsGetVoiceResponse(ConnectorResponse):
    data: ElevenLabsVoicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsVoicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetVoiceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsGetUserResponse(ConnectorResponse):
    data: ElevenLabsUserPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsUserPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetUserResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsGetAllAgentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetAllAgentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ElevenLabsGetAgentResponse(ConnectorResponse):
    data: ElevenLabsAgentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsAgentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetAgentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsCreateAgentResponse(ConnectorResponse):
    data: ElevenLabsAgentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsAgentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsCreateAgentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsUpdateAgentResponse(ConnectorResponse):
    data: ElevenLabsAgentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsAgentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsUpdateAgentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsDeleteAgentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsDeleteAgentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsDuplicateAgentResponse(ConnectorResponse):
    data: ElevenLabsAgentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsAgentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsDuplicateAgentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsGetAllToolsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetAllToolsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ElevenLabsGetToolResponse(ConnectorResponse):
    data: ElevenLabsToolPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsToolPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetToolResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsGetToolDependentAgentsResponse(ConnectorResponse):
    data: ElevenLabsToolDependentAgentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsToolDependentAgentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetToolDependentAgentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsCreateToolResponse(ConnectorResponse):
    data: ElevenLabsToolPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsToolPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsCreateToolResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsUpdateToolResponse(ConnectorResponse):
    data: ElevenLabsToolPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsToolPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsUpdateToolResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsDeleteToolResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsDeleteToolResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ElevenLabsGetAllConversationsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetAllConversationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ElevenLabsGetConversationResponse(ConnectorResponse):
    data: ElevenLabsConversationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ElevenLabsConversationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ElevenLabsGetConversationResponse:  # type: ignore[override]
        return cls(data=data)
