from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import ImportVitalsUser as ImportVitalsUserPayload
from .vendor_models import WhoopActivityIdMappingResponse as WhoopActivityIdMappingResponsePayload
from .vendor_models import WhoopCycle as WhoopCyclePayload
from .vendor_models import WhoopLabRequisition as WhoopLabRequisitionPayload
from .vendor_models import WhoopOAuthTokenResponse as WhoopOAuthTokenResponsePayload
from .vendor_models import WhoopPaginatedCycleResponse as WhoopPaginatedCycleResponsePayload
from .vendor_models import WhoopPaginatedSleepResponse as WhoopPaginatedSleepResponsePayload
from .vendor_models import WhoopPartnerTokenResponse as WhoopPartnerTokenResponsePayload
from .vendor_models import WhoopRecovery as WhoopRecoveryPayload
from .vendor_models import WhoopSleep as WhoopSleepPayload
from .vendor_models import WhoopUserBasicProfile as WhoopUserBasicProfilePayload
from .vendor_models import WhoopUserBodyMeasurement as WhoopUserBodyMeasurementPayload
from .vendor_models import WhoopWorkout as WhoopWorkoutPayload


@dataclass
class WhoopBuildAuthorizationUrlResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopBuildAuthorizationUrlResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopExchangeAuthorizationCodeResponse(ConnectorResponse):
    data: WhoopOAuthTokenResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopOAuthTokenResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopExchangeAuthorizationCodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopRefreshAccessTokenResponse(ConnectorResponse):
    data: WhoopOAuthTokenResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopOAuthTokenResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopRefreshAccessTokenResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetPartnerTokenResponse(ConnectorResponse):
    data: WhoopPartnerTokenResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopPartnerTokenResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetPartnerTokenResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopRevokeUserOauthAccessResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopRevokeUserOauthAccessResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetUserProfileResponse(ConnectorResponse):
    data: WhoopUserBasicProfilePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopUserBasicProfilePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetUserProfileResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetUserBodyMeasurementResponse(ConnectorResponse):
    data: WhoopUserBodyMeasurementPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopUserBodyMeasurementPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetUserBodyMeasurementResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetCycleResponse(ConnectorResponse):
    data: WhoopCyclePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopCyclePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetCycleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetCyclesResponse(ConnectorListResponse):
    items: list[WhoopPaginatedCycleResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = WhoopPaginatedCycleResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetCyclesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetAllCyclesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetAllCyclesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetSleepResponse(ConnectorResponse):
    data: WhoopSleepPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopSleepPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetSleepResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetSleepForCycleResponse(ConnectorResponse):
    data: WhoopSleepPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopSleepPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetSleepForCycleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetSleepsResponse(ConnectorListResponse):
    items: list[WhoopPaginatedSleepResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = WhoopPaginatedSleepResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetSleepsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetAllSleepsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetAllSleepsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetRecoveryForCycleResponse(ConnectorResponse):
    data: WhoopRecoveryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopRecoveryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetRecoveryForCycleResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetRecoveriesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetRecoveriesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetAllRecoveriesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetAllRecoveriesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetWorkoutResponse(ConnectorResponse):
    data: WhoopWorkoutPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopWorkoutPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetWorkoutResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetWorkoutsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetWorkoutsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetAllWorkoutsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetAllWorkoutsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class WhoopGetActivityMappingResponse(ConnectorResponse):
    data: WhoopActivityIdMappingResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopActivityIdMappingResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetActivityMappingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetLabRequisitionResponse(ConnectorResponse):
    data: WhoopLabRequisitionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = WhoopLabRequisitionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetLabRequisitionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopGetServiceRequestResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopGetServiceRequestResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopUpdateServiceRequestStatusResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopUpdateServiceRequestStatusResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopUploadDiagnosticReportResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopUploadDiagnosticReportResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopAddTestDataResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopAddTestDataResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class WhoopSubmitVitalsFromDeviceResponse(ConnectorResponse):
    data: ImportVitalsUserPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ImportVitalsUserPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> WhoopSubmitVitalsFromDeviceResponse:  # type: ignore[override]
        return cls(data=data)
