from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import SalesforceAccountAssets as SalesforceAccountAssetsPayload
from .vendor_models import SalesforceCallLog as SalesforceCallLogPayload
from .vendor_models import SalesforceCampaign as SalesforceCampaignPayload
from .vendor_models import SalesforceCase as SalesforceCasePayload
from .vendor_models import SalesforceContact as SalesforceContactPayload
from .vendor_models import SalesforceEvent as SalesforceEventPayload
from .vendor_models import SalesforcePatient as SalesforcePatientPayload
from .vendor_models import SalesforceSegment as SalesforceSegmentPayload


@dataclass
class SalesforceQueryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceQueryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdateResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdateResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDescribeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDescribeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetConfigurationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetConfigurationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListAccountsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListAccountsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetAccountResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetAccountResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetAccountByTenantResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetAccountByTenantResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetHealthcareOrgIdByTenantResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetHealthcareOrgIdByTenantResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateAccountResponse(ConnectorResponse):
    data: SalesforceAccountAssetsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceAccountAssetsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateAccountResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdateAccountResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdateAccountResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdateAccountAssetsResponse(ConnectorResponse):
    data: SalesforceAccountAssetsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceAccountAssetsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdateAccountAssetsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeleteAccountResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeleteAccountResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceSetAccountSenaiteIdResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceSetAccountSenaiteIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListCampaignsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListCampaignsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetCampaignResponse(ConnectorResponse):
    data: SalesforceCampaignPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceCampaignPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetCampaignResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateCampaignResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateCampaignResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdateCampaignResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdateCampaignResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeleteCampaignResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeleteCampaignResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListSegmentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListSegmentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetSegmentResponse(ConnectorResponse):
    data: SalesforceSegmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceSegmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetSegmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateSegmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateSegmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdateSegmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdateSegmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeleteSegmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeleteSegmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetContactResponse(ConnectorResponse):
    data: SalesforceContactPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceContactPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetContactResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateContactResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateContactResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListPatientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetPatientResponse(ConnectorResponse):
    data: SalesforcePatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforcePatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetPatientByEmailResponse(ConnectorResponse):
    data: SalesforcePatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforcePatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetPatientByEmailResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetPatientByPhoneResponse(ConnectorResponse):
    data: SalesforcePatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforcePatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetPatientByPhoneResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreatePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdatePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeletePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeletePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceBuildCaseDescriptionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceBuildCaseDescriptionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateCaseResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateCaseResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListCasesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListCasesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetCaseResponse(ConnectorResponse):
    data: SalesforceCasePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceCasePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetCaseResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeleteCaseResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeleteCaseResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListCallLogsResponse(ConnectorListResponse):
    items: list[SalesforceCallLogPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SalesforceCallLogPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListCallLogsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetCallLogResponse(ConnectorResponse):
    data: SalesforceCallLogPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceCallLogPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetCallLogResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateCallLogResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateCallLogResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceUpdateCallLogResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceUpdateCallLogResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeleteCallLogResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeleteCallLogResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceListEventsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceListEventsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SalesforceGetEventResponse(ConnectorResponse):
    data: SalesforceEventPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SalesforceEventPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetEventResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceCreateEventResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceCreateEventResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceDeleteEventResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceDeleteEventResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetAvailableSlotsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetAvailableSlotsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceGetNotScheduledEventsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceGetNotScheduledEventsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SalesforceScheduleEventResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SalesforceScheduleEventResponse:  # type: ignore[override]
        return cls(data=data)
