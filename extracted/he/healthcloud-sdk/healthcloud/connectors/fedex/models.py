from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import FedexShipment as FedexShipmentPayload
from .vendor_models import FedexTrackResult as FedexTrackResultPayload


@dataclass
class FedexCreateShipmentResponse(ConnectorResponse):
    data: FedexShipmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = FedexShipmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> FedexCreateShipmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class FedexTrackShipmentResponse(ConnectorResponse):
    data: FedexTrackResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = FedexTrackResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> FedexTrackShipmentResponse:  # type: ignore[override]
        return cls(data=data)
