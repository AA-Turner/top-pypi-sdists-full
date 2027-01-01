from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import CalAvailableSlotsResponse as CalAvailableSlotsResponsePayload
from .vendor_models import CalBookingData as CalBookingDataPayload
from .vendor_models import CalEventDetails as CalEventDetailsPayload
from .vendor_models import CalSchedule as CalSchedulePayload
from .vendor_models import CalSyncResult as CalSyncResultPayload


@dataclass
class CalGetAllBookingsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalGetAllBookingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class CalCreateBookingResponse(ConnectorResponse):
    data: CalBookingDataPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CalBookingDataPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalCreateBookingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalGetEventTypesResponse(ConnectorResponse):
    data: CalEventDetailsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CalEventDetailsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalGetEventTypesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalGetAvailableSlotsResponse(ConnectorResponse):
    data: CalAvailableSlotsResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CalAvailableSlotsResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalGetAvailableSlotsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalGetScheduleForEventTypeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalGetScheduleForEventTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalGetScheduleByIdResponse(ConnectorResponse):
    data: CalSchedulePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CalSchedulePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalGetScheduleByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalCreateScheduleResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalCreateScheduleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalAssignScheduleToEventTypeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalAssignScheduleToEventTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalUpdateScheduleResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalUpdateScheduleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalUpdateAvailabilityFromAthenaSlotsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalUpdateAvailabilityFromAthenaSlotsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CalSyncWithAthenaResponse(ConnectorResponse):
    data: CalSyncResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CalSyncResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CalSyncWithAthenaResponse:  # type: ignore[override]
        return cls(data=data)
