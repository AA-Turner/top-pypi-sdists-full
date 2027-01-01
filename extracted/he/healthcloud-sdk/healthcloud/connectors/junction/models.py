from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import JunctionLabTestResponse as JunctionLabTestResponsePayload
from .vendor_models import JunctionOrderResponse as JunctionOrderResponsePayload
from .vendor_models import JunctionOrdersResponse as JunctionOrdersResponsePayload


@dataclass
class JunctionOrderTestkitResponse(ConnectorResponse):
    data: JunctionOrderResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = JunctionOrderResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> JunctionOrderTestkitResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class JunctionRegisterTestkitResponse(ConnectorResponse):
    data: JunctionOrderResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = JunctionOrderResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> JunctionRegisterTestkitResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class JunctionGetTestsResponse(ConnectorListResponse):
    items: list[JunctionLabTestResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = JunctionLabTestResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> JunctionGetTestsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class JunctionGetOrdersResponse(ConnectorListResponse):
    items: list[JunctionOrdersResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = JunctionOrdersResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> JunctionGetOrdersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])
