from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import StediEligibilityCheckResponse as StediEligibilityCheckResponsePayload


@dataclass
class StediCheckEligibilityResponse(ConnectorResponse):
    data: StediEligibilityCheckResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = StediEligibilityCheckResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediCheckEligibilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediDiscoverInsuranceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediDiscoverInsuranceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediGetInsuranceDiscoveryResultsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediGetInsuranceDiscoveryResultsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediCheckCoordinationOfBenefitsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediCheckCoordinationOfBenefitsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediSubmitProfessionalClaimResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediSubmitProfessionalClaimResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediSubmitInstitutionalClaimResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediSubmitInstitutionalClaimResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediGet835EraReportResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediGet835EraReportResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediCheckClaimStatusResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediCheckClaimStatusResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediSubmitClaimResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediSubmitClaimResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StediVerifyProviderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StediVerifyProviderResponse:  # type: ignore[override]
        return cls(data=data)
