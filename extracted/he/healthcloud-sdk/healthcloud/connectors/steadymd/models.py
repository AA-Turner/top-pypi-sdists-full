from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import SteadyMDClinician as SteadyMDClinicianPayload
from .vendor_models import SteadyMDClinicianListResponse as SteadyMDClinicianListResponsePayload
from .vendor_models import SteadyMDConsult as SteadyMDConsultPayload
from .vendor_models import SteadyMDConsultIssue as SteadyMDConsultIssuePayload
from .vendor_models import SteadyMDConsultListResponse as SteadyMDConsultListResponsePayload
from .vendor_models import SteadyMDConsultOption as SteadyMDConsultOptionPayload
from .vendor_models import SteadyMDConsultPatientUI as SteadyMDConsultPatientUIPayload
from .vendor_models import SteadyMDEpisode as SteadyMDEpisodePayload
from .vendor_models import SteadyMDIdentityClaim as SteadyMDIdentityClaimPayload
from .vendor_models import SteadyMDIntake as SteadyMDIntakePayload
from .vendor_models import SteadyMDIntakeListResponse as SteadyMDIntakeListResponsePayload
from .vendor_models import SteadyMDLabOrder as SteadyMDLabOrderPayload
from .vendor_models import SteadyMDLabOrderListResponse as SteadyMDLabOrderListResponsePayload
from .vendor_models import SteadyMDLabRequisition as SteadyMDLabRequisitionPayload
from .vendor_models import SteadyMDLabResult as SteadyMDLabResultPayload
from .vendor_models import SteadyMDLabResultListResponse as SteadyMDLabResultListResponsePayload
from .vendor_models import SteadyMDMessage as SteadyMDMessagePayload
from .vendor_models import SteadyMDMessageListResponse as SteadyMDMessageListResponsePayload
from .vendor_models import SteadyMDPatient as SteadyMDPatientPayload
from .vendor_models import SteadyMDPharmacyResponse as SteadyMDPharmacyResponsePayload
from .vendor_models import SteadyMDProgram as SteadyMDProgramPayload
from .vendor_models import SteadyMDProgramLabTest as SteadyMDProgramLabTestPayload
from .vendor_models import SteadyMDProgramListResponse as SteadyMDProgramListResponsePayload
from .vendor_models import SteadyMDSignedDocument as SteadyMDSignedDocumentPayload


@dataclass
class SteadyMDCreatePatientResponse(ConnectorResponse):
    data: SteadyMDPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetPatientResponse(ConnectorResponse):
    data: SteadyMDPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDCreateEpisodeResponse(ConnectorResponse):
    data: SteadyMDEpisodePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDEpisodePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateEpisodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetEpisodeResponse(ConnectorResponse):
    data: SteadyMDEpisodePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDEpisodePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetEpisodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDUpdateEpisodeResponse(ConnectorResponse):
    data: SteadyMDEpisodePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDEpisodePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDUpdateEpisodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDPatchEpisodeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDPatchEpisodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetEpisodeSignedDocumentsResponse(ConnectorResponse):
    data: SteadyMDSignedDocumentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDSignedDocumentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetEpisodeSignedDocumentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDCreateEpisodeLabRequisitionResponse(ConnectorResponse):
    data: SteadyMDLabRequisitionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDLabRequisitionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateEpisodeLabRequisitionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetEpisodeLabRequisitionResponse(ConnectorResponse):
    data: SteadyMDLabRequisitionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDLabRequisitionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetEpisodeLabRequisitionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListConsultsResponse(ConnectorListResponse):
    items: list[SteadyMDConsultListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDConsultListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListConsultsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDCreateConsultResponse(ConnectorResponse):
    data: SteadyMDConsultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateConsultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetConsultResponse(ConnectorResponse):
    data: SteadyMDConsultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetConsultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDSendConsultMessageResponse(ConnectorResponse):
    data: SteadyMDMessagePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDMessagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDSendConsultMessageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetConsultPatientUiResponse(ConnectorResponse):
    data: SteadyMDConsultPatientUIPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultPatientUIPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetConsultPatientUiResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDScheduleConsultAppointmentResponse(ConnectorResponse):
    data: SteadyMDConsultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDScheduleConsultAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetConsultAvailabilityResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetConsultAvailabilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDUpdateConsultStatusResponse(ConnectorResponse):
    data: SteadyMDConsultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDUpdateConsultStatusResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDCreateConsultIssueResponse(ConnectorResponse):
    data: SteadyMDConsultIssuePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultIssuePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateConsultIssueResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListProgramsResponse(ConnectorListResponse):
    items: list[SteadyMDProgramListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDProgramListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListProgramsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDGetProgramResponse(ConnectorResponse):
    data: SteadyMDProgramPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDProgramPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetProgramResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetProgramAppointmentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetProgramAppointmentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListProgramCliniciansResponse(ConnectorListResponse):
    items: list[SteadyMDClinicianListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDClinicianListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListProgramCliniciansResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDGetProgramConsultOptionsResponse(ConnectorResponse):
    data: SteadyMDConsultOptionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDConsultOptionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetProgramConsultOptionsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetProgramLabsResponse(ConnectorResponse):
    data: SteadyMDProgramLabTestPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDProgramLabTestPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetProgramLabsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListIntakesResponse(ConnectorListResponse):
    items: list[SteadyMDIntakeListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDIntakeListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListIntakesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDCreateIntakeResponse(ConnectorResponse):
    data: SteadyMDIntakePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDIntakePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateIntakeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetIntakeResponse(ConnectorResponse):
    data: SteadyMDIntakePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDIntakePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetIntakeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDUpdateIntakeResponse(ConnectorResponse):
    data: SteadyMDIntakePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDIntakePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDUpdateIntakeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDAddAllergyIntoleranceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDAddAllergyIntoleranceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListLabOrdersResponse(ConnectorListResponse):
    items: list[SteadyMDLabOrderListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDLabOrderListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListLabOrdersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDCreateLabOrderResponse(ConnectorResponse):
    data: SteadyMDLabOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDLabOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateLabOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetLabOrderResponse(ConnectorResponse):
    data: SteadyMDLabOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDLabOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetLabOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetLabOrderPdfResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetLabOrderPdfResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListLabOrderResultsResponse(ConnectorListResponse):
    items: list[SteadyMDLabResultListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDLabResultListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListLabOrderResultsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDCreateLabOrderResultResponse(ConnectorResponse):
    data: SteadyMDLabResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDLabResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateLabOrderResultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetLabOrderResultResponse(ConnectorResponse):
    data: SteadyMDLabResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDLabResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetLabOrderResultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetLabResultPdfResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetLabResultPdfResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListMessagesResponse(ConnectorListResponse):
    items: list[SteadyMDMessageListResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDMessageListResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListMessagesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDCreateMessageResponse(ConnectorResponse):
    data: SteadyMDMessagePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDMessagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDCreateMessageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDGetMessageResponse(ConnectorResponse):
    data: SteadyMDMessagePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDMessagePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetMessageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDClaimIdentityVerificationResponse(ConnectorResponse):
    data: SteadyMDIdentityClaimPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDIdentityClaimPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDClaimIdentityVerificationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SteadyMDListPharmaciesResponse(ConnectorListResponse):
    items: list[SteadyMDPharmacyResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = SteadyMDPharmacyResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDListPharmaciesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SteadyMDGetClinicianResponse(ConnectorResponse):
    data: SteadyMDClinicianPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SteadyMDClinicianPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SteadyMDGetClinicianResponse:  # type: ignore[override]
        return cls(data=data)
