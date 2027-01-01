from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import ImpiloAlertConfiguration as ImpiloAlertConfigurationPayload
from .vendor_models import ImpiloBloodGlucoseReading as ImpiloBloodGlucoseReadingPayload
from .vendor_models import ImpiloBloodGlucoseReadingListResponse as ImpiloBloodGlucoseReadingListResponsePayload
from .vendor_models import ImpiloBloodOxygenReading as ImpiloBloodOxygenReadingPayload
from .vendor_models import ImpiloBloodOxygenReadingListResponse as ImpiloBloodOxygenReadingListResponsePayload
from .vendor_models import ImpiloBloodPressureReading as ImpiloBloodPressureReadingPayload
from .vendor_models import ImpiloBloodPressureReadingListResponse as ImpiloBloodPressureReadingListResponsePayload
from .vendor_models import ImpiloClinicalNote as ImpiloClinicalNotePayload
from .vendor_models import ImpiloClinicalNoteListResponse as ImpiloClinicalNoteListResponsePayload
from .vendor_models import ImpiloDevice as ImpiloDevicePayload
from .vendor_models import ImpiloDeviceListResponse as ImpiloDeviceListResponsePayload
from .vendor_models import ImpiloDeviceValidationResponse as ImpiloDeviceValidationResponsePayload
from .vendor_models import ImpiloHeartRateReading as ImpiloHeartRateReadingPayload
from .vendor_models import ImpiloHeartRateReadingListResponse as ImpiloHeartRateReadingListResponsePayload
from .vendor_models import ImpiloItemDetail as ImpiloItemDetailPayload
from .vendor_models import ImpiloItemListResponse as ImpiloItemListResponsePayload
from .vendor_models import ImpiloKit as ImpiloKitPayload
from .vendor_models import ImpiloKitInventoryListResponse as ImpiloKitInventoryListResponsePayload
from .vendor_models import ImpiloKitListResponse as ImpiloKitListResponsePayload
from .vendor_models import ImpiloOrder as ImpiloOrderPayload
from .vendor_models import ImpiloOrderListResponse as ImpiloOrderListResponsePayload
from .vendor_models import ImpiloPatient as ImpiloPatientPayload
from .vendor_models import ImpiloPatientListResponse as ImpiloPatientListResponsePayload
from .vendor_models import ImpiloProcurementListResponse as ImpiloProcurementListResponsePayload
from .vendor_models import ImpiloSiteInventoryListResponse as ImpiloSiteInventoryListResponsePayload
from .vendor_models import ImpiloSpirometryReadingListResponse as ImpiloSpirometryReadingListResponsePayload
from .vendor_models import ImpiloTemperatureReading as ImpiloTemperatureReadingPayload
from .vendor_models import ImpiloTemperatureReadingListResponse as ImpiloTemperatureReadingListResponsePayload
from .vendor_models import ImpiloWeightReading as ImpiloWeightReadingPayload
from .vendor_models import ImpiloWeightReadingListResponse as ImpiloWeightReadingListResponsePayload


@dataclass
class ImpiloCreatePatientResponse(ConnectorResponse):
    data: ImpiloPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloCreatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetPatientResponse(ConnectorResponse):
    data: ImpiloPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListPatientsResponse(ConnectorListResponse):
    items: list[ImpiloPatientListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloPatientListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloUpdatePatientResponse(ConnectorResponse):
    data: ImpiloPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloUpdatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetDeviceResponse(ConnectorResponse):
    data: ImpiloDevicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloDevicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetDeviceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListDevicesResponse(ConnectorListResponse):
    items: list[ImpiloDeviceListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloDeviceListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListDevicesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloAssociateDeviceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloAssociateDeviceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloDisassociateDeviceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloDisassociateDeviceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloEnableReadingsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloEnableReadingsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloDisableReadingsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloDisableReadingsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloValidateDeviceResponse(ConnectorResponse):
    data: ImpiloDeviceValidationResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloDeviceValidationResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloValidateDeviceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetKitResponse(ConnectorResponse):
    data: ImpiloKitPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloKitPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetKitResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListKitsResponse(ConnectorListResponse):
    items: list[ImpiloKitListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloKitListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListKitsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloLinkKitToPatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloLinkKitToPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloUnlinkKitFromPatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloUnlinkKitFromPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloCreateOrderResponse(ConnectorResponse):
    data: ImpiloOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloCreateOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetOrderResponse(ConnectorResponse):
    data: ImpiloOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListOrdersResponse(ConnectorListResponse):
    items: list[ImpiloOrderListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloOrderListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListOrdersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloGetOrderSummaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetOrderSummaryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloRecordBloodPressureReadingResponse(ConnectorResponse):
    data: ImpiloBloodPressureReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloBloodPressureReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRecordBloodPressureReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetBloodPressureReadingResponse(ConnectorResponse):
    data: ImpiloBloodPressureReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloBloodPressureReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetBloodPressureReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListBloodPressureReadingsResponse(ConnectorListResponse):
    items: list[ImpiloBloodPressureReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloBloodPressureReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListBloodPressureReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloRecordBloodGlucoseReadingResponse(ConnectorResponse):
    data: ImpiloBloodGlucoseReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloBloodGlucoseReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRecordBloodGlucoseReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetBloodGlucoseReadingResponse(ConnectorResponse):
    data: ImpiloBloodGlucoseReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloBloodGlucoseReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetBloodGlucoseReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListBloodGlucoseReadingsResponse(ConnectorListResponse):
    items: list[ImpiloBloodGlucoseReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloBloodGlucoseReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListBloodGlucoseReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloRecordBloodOxygenReadingResponse(ConnectorResponse):
    data: ImpiloBloodOxygenReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloBloodOxygenReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRecordBloodOxygenReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetBloodOxygenReadingResponse(ConnectorResponse):
    data: ImpiloBloodOxygenReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloBloodOxygenReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetBloodOxygenReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListBloodOxygenReadingsResponse(ConnectorListResponse):
    items: list[ImpiloBloodOxygenReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloBloodOxygenReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListBloodOxygenReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloRecordWeightReadingResponse(ConnectorResponse):
    data: ImpiloWeightReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloWeightReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRecordWeightReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetWeightReadingResponse(ConnectorResponse):
    data: ImpiloWeightReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloWeightReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetWeightReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListWeightReadingsResponse(ConnectorListResponse):
    items: list[ImpiloWeightReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloWeightReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListWeightReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloRecordTemperatureReadingResponse(ConnectorResponse):
    data: ImpiloTemperatureReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloTemperatureReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRecordTemperatureReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetTemperatureReadingResponse(ConnectorResponse):
    data: ImpiloTemperatureReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloTemperatureReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetTemperatureReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListTemperatureReadingsResponse(ConnectorListResponse):
    items: list[ImpiloTemperatureReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloTemperatureReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListTemperatureReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloRecordHeartRateReadingResponse(ConnectorResponse):
    data: ImpiloHeartRateReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloHeartRateReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRecordHeartRateReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetHeartRateReadingResponse(ConnectorResponse):
    data: ImpiloHeartRateReadingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloHeartRateReadingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetHeartRateReadingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListHeartRateReadingsResponse(ConnectorListResponse):
    items: list[ImpiloHeartRateReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloHeartRateReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListHeartRateReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloListSpirometryReadingsResponse(ConnectorListResponse):
    items: list[ImpiloSpirometryReadingListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloSpirometryReadingListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListSpirometryReadingsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloGetClinicalNoteResponse(ConnectorResponse):
    data: ImpiloClinicalNotePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloClinicalNotePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetClinicalNoteResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListClinicalNotesResponse(ConnectorListResponse):
    items: list[ImpiloClinicalNoteListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloClinicalNoteListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListClinicalNotesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloListSiteInventoryResponse(ConnectorListResponse):
    items: list[ImpiloSiteInventoryListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloSiteInventoryListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListSiteInventoryResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloListKitInventoryResponse(ConnectorListResponse):
    items: list[ImpiloKitInventoryListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloKitInventoryListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListKitInventoryResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloGetPatientAlertConfigResponse(ConnectorResponse):
    data: ImpiloAlertConfigurationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloAlertConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetPatientAlertConfigResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloSetPatientAlertConfigResponse(ConnectorResponse):
    data: ImpiloAlertConfigurationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloAlertConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloSetPatientAlertConfigResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetSiteAlertConfigResponse(ConnectorResponse):
    data: ImpiloAlertConfigurationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloAlertConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetSiteAlertConfigResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloSetSiteAlertConfigResponse(ConnectorResponse):
    data: ImpiloAlertConfigurationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloAlertConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloSetSiteAlertConfigResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetGlobalAlertConfigResponse(ConnectorResponse):
    data: ImpiloAlertConfigurationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloAlertConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetGlobalAlertConfigResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloSetGlobalAlertConfigResponse(ConnectorResponse):
    data: ImpiloAlertConfigurationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloAlertConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloSetGlobalAlertConfigResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloCreateProcurementResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloCreateProcurementResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListProcurementsResponse(ConnectorListResponse):
    items: list[ImpiloProcurementListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloProcurementListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListProcurementsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloFetchProcurementDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloFetchProcurementDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloCreateItemResponse(ConnectorResponse):
    data: ImpiloItemDetailPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloItemDetailPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloCreateItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloGetItemResponse(ConnectorResponse):
    data: ImpiloItemDetailPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImpiloItemDetailPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloGetItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ImpiloListItemsResponse(ConnectorListResponse):
    items: list[ImpiloItemListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ImpiloItemListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloListItemsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ImpiloRegisterWebhooksResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ImpiloRegisterWebhooksResponse:  # type: ignore[override]
        return cls(data=data)
