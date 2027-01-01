from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import PaymentCardValidateResult as PaymentCardValidateResultPayload
from .vendor_models import PaymentChargeResult as PaymentChargeResultPayload
from .vendor_models import PaymentIntentCreateResult as PaymentIntentCreateResultPayload
from .vendor_models import PaymentIntentStatusResult as PaymentIntentStatusResultPayload
from .vendor_models import StripeCheckoutSession as StripeCheckoutSessionPayload
from .vendor_models import StripeCustomer as StripeCustomerPayload
from .vendor_models import StripePrice as StripePricePayload
from .vendor_models import StripeSubscription as StripeSubscriptionPayload


@dataclass
class StripeCreateSessionResponse(ConnectorResponse):
    data: StripeCheckoutSessionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = StripeCheckoutSessionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeCreateSessionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeListProductsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeListProductsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class StripeCreateCopayPriceResponse(ConnectorResponse):
    data: StripePricePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = StripePricePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeCreateCopayPriceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeVerifyConnectionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeVerifyConnectionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeValidateAndTokenizeCardResponse(ConnectorResponse):
    data: PaymentCardValidateResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = PaymentCardValidateResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeValidateAndTokenizeCardResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeChargePaymentSessionResponse(ConnectorResponse):
    data: PaymentChargeResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = PaymentChargeResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeChargePaymentSessionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeCreatePaymentIntentResponse(ConnectorResponse):
    data: PaymentIntentCreateResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = PaymentIntentCreateResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeCreatePaymentIntentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeGetPaymentIntentStatusResponse(ConnectorResponse):
    data: PaymentIntentStatusResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = PaymentIntentStatusResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeGetPaymentIntentStatusResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeCreateCustomerResponse(ConnectorResponse):
    data: StripeCustomerPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = StripeCustomerPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeCreateCustomerResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class StripeCreateSubscriptionResponse(ConnectorResponse):
    data: StripeSubscriptionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = StripeSubscriptionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> StripeCreateSubscriptionResponse:  # type: ignore[override]
        return cls(data=data)
