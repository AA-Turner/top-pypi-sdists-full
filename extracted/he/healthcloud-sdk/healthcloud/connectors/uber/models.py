from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import UberDelivery as UberDeliveryPayload
from .vendor_models import UberDeliveryQuote as UberDeliveryQuotePayload


@dataclass
class UberCreateDeliveryResponse(ConnectorResponse):
    data: UberDeliveryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = UberDeliveryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberCreateDeliveryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class UberCreateQuoteResponse(ConnectorResponse):
    data: UberDeliveryQuotePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = UberDeliveryQuotePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberCreateQuoteResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class UberGetDeliveriesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberGetDeliveriesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class UberGetUndeliveredOrdersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberGetUndeliveredOrdersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class UberGetDeliveryResponse(ConnectorResponse):
    data: UberDeliveryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = UberDeliveryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberGetDeliveryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class UberUpdateDeliveryResponse(ConnectorResponse):
    data: UberDeliveryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = UberDeliveryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberUpdateDeliveryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class UberCancelDeliveryResponse(ConnectorResponse):
    data: UberDeliveryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = UberDeliveryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberCancelDeliveryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class UberFindStoresResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> UberFindStoresResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])
