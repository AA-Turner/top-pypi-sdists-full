from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import OuraDailyActivity as OuraDailyActivityPayload
from .vendor_models import OuraDailyCardiovascularAge as OuraDailyCardiovascularAgePayload
from .vendor_models import OuraDailyReadiness as OuraDailyReadinessPayload
from .vendor_models import OuraDailyResilience as OuraDailyResiliencePayload
from .vendor_models import OuraDailySleep as OuraDailySleepPayload
from .vendor_models import OuraDailySpO2 as OuraDailySpO2Payload
from .vendor_models import OuraDailyStress as OuraDailyStressPayload
from .vendor_models import OuraEnhancedTag as OuraEnhancedTagPayload
from .vendor_models import OuraOAuthTokenResponse as OuraOAuthTokenResponsePayload
from .vendor_models import OuraPersonalInfo as OuraPersonalInfoPayload
from .vendor_models import OuraRestModePeriod as OuraRestModePeriodPayload
from .vendor_models import OuraRingConfiguration as OuraRingConfigurationPayload
from .vendor_models import OuraSleep as OuraSleepPayload
from .vendor_models import OuraSleepTime as OuraSleepTimePayload
from .vendor_models import OuraTimeSeriesResponse as OuraTimeSeriesResponsePayload
from .vendor_models import OuraVO2Max as OuraVO2MaxPayload
from .vendor_models import OuraWorkout as OuraWorkoutPayload


@dataclass
class OuraBuildAuthorizationUrlResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraBuildAuthorizationUrlResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraExchangeAuthorizationCodeResponse(ConnectorResponse):
    data: OuraOAuthTokenResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraOAuthTokenResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraExchangeAuthorizationCodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraRefreshAccessTokenResponse(ConnectorResponse):
    data: OuraOAuthTokenResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraOAuthTokenResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraRefreshAccessTokenResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetPersonalInfoResponse(ConnectorResponse):
    data: OuraPersonalInfoPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraPersonalInfoPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetPersonalInfoResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetDailyActivitiesResponse(ConnectorListResponse):
    items: list[OuraDailyActivityPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraDailyActivityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyActivitiesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetDailyActivityResponse(ConnectorResponse):
    data: OuraDailyActivityPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailyActivityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyActivityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetDailySleepsResponse(ConnectorListResponse):
    items: list[OuraDailySleepPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraDailySleepPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailySleepsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetDailySleepResponse(ConnectorResponse):
    data: OuraDailySleepPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailySleepPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailySleepResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetSleepsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetSleepsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetSleepResponse(ConnectorResponse):
    data: OuraSleepPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraSleepPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetSleepResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetAllSleepsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetAllSleepsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetDailyReadinessResponse(ConnectorListResponse):
    items: list[OuraDailyReadinessPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraDailyReadinessPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyReadinessResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetDailyReadinessByIdResponse(ConnectorResponse):
    data: OuraDailyReadinessPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailyReadinessPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyReadinessByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetHeartRatesResponse(ConnectorListResponse):
    items: list[OuraTimeSeriesResponsePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraTimeSeriesResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetHeartRatesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetWorkoutsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetWorkoutsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetWorkoutResponse(ConnectorResponse):
    data: OuraWorkoutPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraWorkoutPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetWorkoutResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetDailySpo2Response(ConnectorResponse):
    data: OuraDailySpO2Payload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailySpO2Payload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailySpo2Response:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetDailyStressResponse(ConnectorResponse):
    data: OuraDailyStressPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailyStressPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyStressResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetDailyResilienceResponse(ConnectorResponse):
    data: OuraDailyResiliencePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailyResiliencePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyResilienceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetDailyCardiovascularAgeResponse(ConnectorResponse):
    data: OuraDailyCardiovascularAgePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = OuraDailyCardiovascularAgePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetDailyCardiovascularAgeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class OuraGetVo2MaxResponse(ConnectorListResponse):
    items: list[OuraVO2MaxPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraVO2MaxPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetVo2MaxResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetRingConfigurationsResponse(ConnectorListResponse):
    items: list[OuraRingConfigurationPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraRingConfigurationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetRingConfigurationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetSessionsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetSessionsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetSleepTimesResponse(ConnectorListResponse):
    items: list[OuraSleepTimePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraSleepTimePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetSleepTimesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetTagsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetTagsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetEnhancedTagsResponse(ConnectorListResponse):
    items: list[OuraEnhancedTagPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraEnhancedTagPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetEnhancedTagsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class OuraGetRestModePeriodsResponse(ConnectorListResponse):
    items: list[OuraRestModePeriodPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = OuraRestModePeriodPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> OuraGetRestModePeriodsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])
