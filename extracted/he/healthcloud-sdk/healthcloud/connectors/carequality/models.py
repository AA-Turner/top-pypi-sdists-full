from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import CQPatientMatch as CQPatientMatchPayload
from .vendor_models import CQRetrievedDocument as CQRetrievedDocumentPayload


@dataclass
class CareQualityDiscoverPatientResponse(ConnectorResponse):
    data: CQPatientMatchPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CQPatientMatchPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CareQualityDiscoverPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CareQualityQueryDocumentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CareQualityQueryDocumentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CareQualityRetrieveDocumentsResponse(ConnectorResponse):
    data: CQRetrievedDocumentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = CQRetrievedDocumentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> CareQualityRetrieveDocumentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class CareQualityImportPatientDocumentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> CareQualityImportPatientDocumentsResponse:  # type: ignore[override]
        return cls(data=data)
