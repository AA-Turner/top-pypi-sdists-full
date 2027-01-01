from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import ZocdocAppointment as ZocdocAppointmentPayload
from .vendor_models import ZocdocAppointmentParticipants as ZocdocAppointmentParticipantsPayload
from .vendor_models import ZocdocAppointmentsPage as ZocdocAppointmentsPagePayload
from .vendor_models import ZocdocAttachmentResult as ZocdocAttachmentResultPayload
from .vendor_models import ZocdocFacilitiesPage as ZocdocFacilitiesPagePayload
from .vendor_models import ZocdocFacility as ZocdocFacilityPayload
from .vendor_models import ZocdocInsuranceMappings as ZocdocInsuranceMappingsPayload
from .vendor_models import ZocdocInsurancePlan as ZocdocInsurancePlanPayload
from .vendor_models import ZocdocInsurancePlansPage as ZocdocInsurancePlansPagePayload
from .vendor_models import ZocdocProviderLocationAvailability as ZocdocProviderLocationAvailabilityPayload
from .vendor_models import ZocdocProviderLocationResult as ZocdocProviderLocationResultPayload
from .vendor_models import ZocdocProviderLocationsPage as ZocdocProviderLocationsPagePayload
from .vendor_models import ZocdocProviderTimeslots as ZocdocProviderTimeslotsPayload
from .vendor_models import ZocdocSchedulableEntitiesPage as ZocdocSchedulableEntitiesPagePayload


@dataclass
class ZocdocGetDirectoryNpisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetDirectoryNpisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetProvidersByNpisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetProvidersByNpisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetProviderByNpiResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetProviderByNpiResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocSearchProviderLocationsResponse(ConnectorListResponse):
    items: list[ZocdocProviderLocationsPagePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ZocdocProviderLocationsPagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocSearchProviderLocationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ZocdocGetProviderLocationByIdResponse(ConnectorResponse):
    data: ZocdocProviderLocationResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocProviderLocationResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetProviderLocationByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetMultipleLocationsAvailabilityResponse(ConnectorResponse):
    data: ZocdocProviderLocationAvailabilityPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocProviderLocationAvailabilityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetMultipleLocationsAvailabilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocCreateAppointmentResponse(ConnectorResponse):
    data: ZocdocAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocCreateAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocListAppointmentsResponse(ConnectorListResponse):
    items: list[ZocdocAppointmentsPagePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ZocdocAppointmentsPagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocListAppointmentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ZocdocGetAppointmentByIdResponse(ConnectorResponse):
    data: ZocdocAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetAppointmentByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocConfirmAppointmentResponse(ConnectorResponse):
    data: ZocdocAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocConfirmAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocRescheduleAppointmentResponse(ConnectorResponse):
    data: ZocdocAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocRescheduleAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocCancelAppointmentResponse(ConnectorResponse):
    data: ZocdocAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocCancelAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetAppointmentParticipantsResponse(ConnectorResponse):
    data: ZocdocAppointmentParticipantsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentParticipantsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetAppointmentParticipantsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocUpdateAppointmentStatusResponse(ConnectorResponse):
    data: ZocdocAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocUpdateAppointmentStatusResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocCreateAppointmentAttachmentResponse(ConnectorResponse):
    data: ZocdocAttachmentResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocAttachmentResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocCreateAppointmentAttachmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocBookAndConfirmAppointmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocBookAndConfirmAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetInsurancePlansResponse(ConnectorListResponse):
    items: list[ZocdocInsurancePlansPagePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ZocdocInsurancePlansPagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetInsurancePlansResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ZocdocGetInsurancePlanByIdResponse(ConnectorResponse):
    data: ZocdocInsurancePlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocInsurancePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetInsurancePlanByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetProviderLocationInsuranceMappingsResponse(ConnectorResponse):
    data: ZocdocInsuranceMappingsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocInsuranceMappingsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetProviderLocationInsuranceMappingsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocUpdateProviderLocationInsuranceMappingsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocUpdateProviderLocationInsuranceMappingsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetSchedulableEntitiesResponse(ConnectorResponse):
    data: ZocdocSchedulableEntitiesPagePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocSchedulableEntitiesPagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetSchedulableEntitiesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocSearchFacilitiesResponse(ConnectorListResponse):
    items: list[ZocdocFacilitiesPagePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ZocdocFacilitiesPagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocSearchFacilitiesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ZocdocGetFacilityByIdResponse(ConnectorResponse):
    data: ZocdocFacilityPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocFacilityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetFacilityByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocGetProviderCalendarTimeslotsResponse(ConnectorResponse):
    data: ZocdocProviderTimeslotsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZocdocProviderTimeslotsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocGetProviderCalendarTimeslotsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZocdocSetProviderCalendarTimeslotsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZocdocSetProviderCalendarTimeslotsResponse:  # type: ignore[override]
        return cls(data=data)
