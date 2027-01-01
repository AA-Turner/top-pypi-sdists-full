from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import GrokEncounterReason as GrokEncounterReasonPayload


@dataclass
class GrokGetUmlsCodesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokGetUmlsCodesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokConvertCcdaToFhirResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokConvertCcdaToFhirResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokConvertFhirToCcdaResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokConvertFhirToCcdaResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokGeneralGrokRequestResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokGeneralGrokRequestResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokConvertFhirToCcdaWithChunkingResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokConvertFhirToCcdaWithChunkingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokCreateClinicalNotesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokCreateClinicalNotesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokChooseEncounterReasonsFromListResponse(ConnectorResponse):
    data: GrokEncounterReasonPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = GrokEncounterReasonPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokChooseEncounterReasonsFromListResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokChooseTemplatesFromListResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokChooseTemplatesFromListResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokCreateHpiSummaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokCreateHpiSummaryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokCreateScreeningSummaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokCreateScreeningSummaryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokChooseHealthServiceFromListResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokChooseHealthServiceFromListResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class GrokCreateEhrSummaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> GrokCreateEhrSummaryResponse:  # type: ignore[override]
        return cls(data=data)
