from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import PlaidIdentityVerification as PlaidIdentityVerificationPayload


@dataclass
class PlaidCreateIdentityVerificationResponse(ConnectorResponse):
    data: PlaidIdentityVerificationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = PlaidIdentityVerificationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> PlaidCreateIdentityVerificationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class PlaidGetIdentityVerificationResponse(ConnectorResponse):
    data: PlaidIdentityVerificationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = PlaidIdentityVerificationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> PlaidGetIdentityVerificationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class PlaidListIdentityVerificationsResponse(ConnectorListResponse):
    items: list[PlaidIdentityVerificationPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = PlaidIdentityVerificationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> PlaidListIdentityVerificationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])
