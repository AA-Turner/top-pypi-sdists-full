from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import SenaiteAnalysisCategory as SenaiteAnalysisCategoryPayload
from .vendor_models import SenaiteAnalysisService as SenaiteAnalysisServicePayload
from .vendor_models import SenaiteClient as SenaiteClientPayload
from .vendor_models import SenaiteContact as SenaiteContactPayload
from .vendor_models import SenaiteDepartment as SenaiteDepartmentPayload
from .vendor_models import SenaiteLoginResponse as SenaiteLoginResponsePayload
from .vendor_models import SenaiteSample as SenaiteSamplePayload
from .vendor_models import SenaiteSampleType as SenaiteSampleTypePayload
from .vendor_models import SenaiteUser as SenaiteUserPayload


@dataclass
class SenaiteLoginResponse(ConnectorResponse):
    data: SenaiteLoginResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteLoginResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteLoginResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteLogoutResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteLogoutResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetCurrentUserResponse(ConnectorResponse):
    data: SenaiteUserPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteUserPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetCurrentUserResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetAllClientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetAllClientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SenaiteGetClientByIdResponse(ConnectorResponse):
    data: SenaiteClientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteClientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetClientByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetClientByUidResponse(ConnectorResponse):
    data: SenaiteClientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteClientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetClientByUidResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateClientResponse(ConnectorResponse):
    data: SenaiteClientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteClientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateClientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteUpdateClientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteUpdateClientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteDeactivateClientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteDeactivateClientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetAllSamplesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetAllSamplesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class SenaiteGetSamplesByClientIdResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetSamplesByClientIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetSampleByIdResponse(ConnectorResponse):
    data: SenaiteSamplePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteSamplePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetSampleByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetSampleByUidResponse(ConnectorResponse):
    data: SenaiteSamplePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteSamplePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetSampleByUidResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateSampleResponse(ConnectorResponse):
    data: SenaiteSamplePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteSamplePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateSampleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteUpdateSampleResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteUpdateSampleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCancelSampleResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCancelSampleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateContactResponse(ConnectorResponse):
    data: SenaiteContactPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteContactPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateContactResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetContactsForClientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetContactsForClientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetSampleTypesResponse(ConnectorResponse):
    data: SenaiteSampleTypePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteSampleTypePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetSampleTypesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateSampleTypeResponse(ConnectorResponse):
    data: SenaiteSampleTypePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteSampleTypePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateSampleTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetAnalysisServicesResponse(ConnectorResponse):
    data: SenaiteAnalysisServicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteAnalysisServicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetAnalysisServicesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateAnalysisServiceResponse(ConnectorResponse):
    data: SenaiteAnalysisServicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteAnalysisServicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateAnalysisServiceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateDepartmentResponse(ConnectorResponse):
    data: SenaiteDepartmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteDepartmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateDepartmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteCreateAnalysisCategoryResponse(ConnectorResponse):
    data: SenaiteAnalysisCategoryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = SenaiteAnalysisCategoryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteCreateAnalysisCategoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteGetCatalogsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteGetCatalogsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteSearchResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteSearchResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class SenaiteEnsureSenaiteClientForTenantResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SenaiteEnsureSenaiteClientForTenantResponse:  # type: ignore[override]
        return cls(data=data)
