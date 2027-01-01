from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import ConnectureEligibilityResponse as ConnectureEligibilityResponsePayload
from .vendor_models import ConnectureEnrollmentResponse as ConnectureEnrollmentResponsePayload
from .vendor_models import ConnectureHealthcarePlansResponse as ConnectureHealthcarePlansResponsePayload
from .vendor_models import ConnecturePlanCount as ConnecturePlanCountPayload
from .vendor_models import ConnectureSessionPlan as ConnectureSessionPlanPayload
from .vendor_models import ConnectureSessionPlansResponse as ConnectureSessionPlansResponsePayload
from .vendor_models import ConnectureSessionResponse as ConnectureSessionResponsePayload


@dataclass
class ConnectureGetAccessTokenResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureGetAccessTokenResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureCreateSessionResponse(ConnectorResponse):
    data: ConnectureSessionResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnectureSessionResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureCreateSessionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureGetSessionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureGetSessionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureUpdateSessionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureUpdateSessionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureCheckEligibilityResponse(ConnectorResponse):
    data: ConnectureEligibilityResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnectureEligibilityResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureCheckEligibilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnecturePlanCountResponse(ConnectorResponse):
    data: ConnecturePlanCountPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnecturePlanCountPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnecturePlanCountResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureSessionPlansResponse(ConnectorResponse):
    data: ConnectureSessionPlansResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnectureSessionPlansResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureSessionPlansResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureSessionPlanByIdResponse(ConnectorResponse):
    data: ConnectureSessionPlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnectureSessionPlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureSessionPlanByIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureEnrollResponse(ConnectorResponse):
    data: ConnectureEnrollmentResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnectureEnrollmentResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureEnrollResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class ConnectureLookupPlansResponse(ConnectorResponse):
    data: ConnectureHealthcarePlansResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = ConnectureHealthcarePlansResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> ConnectureLookupPlansResponse:  # type: ignore[override]
        return cls(data=data)
