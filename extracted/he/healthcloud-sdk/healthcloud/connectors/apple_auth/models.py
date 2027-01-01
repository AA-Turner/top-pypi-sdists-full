from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorResponse
from .vendor_models import AppleIdTokenClaims as AppleIdTokenClaimsPayload
from .vendor_models import AppleTokenResponse as AppleTokenResponsePayload


@dataclass
class AppleAuthGenerateClientSecretResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AppleAuthGenerateClientSecretResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AppleAuthExchangeCodeResponse(ConnectorResponse):
    data: AppleTokenResponsePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AppleTokenResponsePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AppleAuthExchangeCodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AppleAuthDecodeIdTokenResponse(ConnectorResponse):
    data: AppleIdTokenClaimsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AppleIdTokenClaimsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AppleAuthDecodeIdTokenResponse:  # type: ignore[override]
        return cls(data=data)
