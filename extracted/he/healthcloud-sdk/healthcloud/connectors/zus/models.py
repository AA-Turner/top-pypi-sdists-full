from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import ZusPatient as ZusPatientPayload
from .vendor_models import ZusUploadResult as ZusUploadResultPayload


@dataclass
class ZusBuildAthenaIdentifierSystemResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusBuildAthenaIdentifierSystemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZusGetGeneralAccessAndRefreshTokensResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusGetGeneralAccessAndRefreshTokensResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZusGetAccessAndRefreshTokensResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusGetAccessAndRefreshTokensResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZusPatientExistsResponse(ConnectorResponse):
    data: ZusPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZusPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusPatientExistsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZusSearchPatientByAthenaIdResponse(ConnectorListResponse):
    items: list[ZusPatientPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ZusPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusSearchPatientByAthenaIdResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ZusSearchPatientResponse(ConnectorListResponse):
    items: list[ZusPatientPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = ZusPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusSearchPatientResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class ZusCreatePatientResponse(ConnectorResponse):
    data: ZusPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZusPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusCreatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ZusUploadCcdResponse(ConnectorResponse):
    data: ZusUploadResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ZusUploadResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ZusUploadCcdResponse:  # type: ignore[override]
        return cls(data=data)
