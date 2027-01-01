from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import TwilioMessage as TwilioMessagePayload


@dataclass
class TwilioSendSmsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> TwilioSendSmsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class TwilioGetMessageResponse(ConnectorResponse):
    data: TwilioMessagePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = TwilioMessagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> TwilioGetMessageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class TwilioListMessagesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> TwilioListMessagesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])
