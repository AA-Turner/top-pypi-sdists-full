"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class PaymentCardValidateResult(ApiModel):
    card_token: Optional[str] = None
    last4: Optional[str] = None
    brand: Optional[str] = None
    valid: Optional[bool] = None

@dataclass
class PaymentChargeResult(ApiModel):
    payment_id: Optional[str] = None
    stripe_payment_intent_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    status: Optional[str] = None
    last4: Optional[str] = None
    brand: Optional[str] = None
    receipt_url: Optional[str] = None

@dataclass
class PaymentIntentCreateResult(ApiModel):
    session_id: Optional[str] = None
    reference_id: Optional[str] = None
    expires_at: Optional[JsonValue] = None
    stripe_publishable_key: Optional[str] = None
    stripe_payment_intent_id: Optional[str] = None
    payment_intent_client_secret: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    amount: Optional[int] = None
    currency: Optional[str] = None

@dataclass
class PaymentIntentStatusResult(ApiModel):
    session_id: Optional[str] = None
    stripe_payment_intent_id: Optional[str] = None
    status: Optional[str] = None
    last4: Optional[str] = None
    brand: Optional[str] = None
    receipt_url: Optional[str] = None

@dataclass
class StripeErrorInfo(ApiModel):
    code: Optional[str] = None
    message: Optional[str] = None
    status: Optional[int] = None
    field: Optional[str] = None

@dataclass
class PaymentOperationResult(ApiModel):
    success: bool = None
    data: Optional[dict[str, JsonValue]] = None
    error: Optional[StripeErrorInfo] = None

@dataclass
class StripeProduct(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    active: Optional[bool] = None
    description: Optional[str] = None
    default_price: Optional[JsonValue] = None

@dataclass
class StripePrice(ApiModel):
    id: Optional[str] = None
    product: Optional[str] = None
    unit_amount: Optional[int] = None
    currency: Optional[str] = None
    active: Optional[bool] = None
    type: Optional[str] = None
    recurring: Optional[dict[str, JsonValue]] = None

@dataclass
class StripeCustomer(ApiModel):
    id: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[dict[str, JsonValue]] = None

@dataclass
class StripeSubscription(ApiModel):
    id: Optional[str] = None
    customer: Optional[str] = None
    status: Optional[str] = None
    current_period_end: Optional[int] = None
    current_period_start: Optional[int] = None
    latest_invoice: Optional[JsonValue] = None
    cancel_at_period_end: Optional[bool] = None

@dataclass
class StripeCheckoutSession(ApiModel):
    id: Optional[str] = None
    url: Optional[str] = None
    status: Optional[str] = None
    payment_status: Optional[str] = None
    amount_total: Optional[int] = None
    currency: Optional[str] = None
    customer_email: Optional[str] = None
