from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    StripeChargePaymentSessionRequest,
    StripeCreateCopayPriceRequest,
    StripeCreateCustomerRequest,
    StripeCreatePaymentIntentRequest,
    StripeCreateSessionRequest,
    StripeCreateSubscriptionRequest,
    StripeGetPaymentIntentStatusRequest,
    StripeListProductsRequest,
    StripeValidateAndTokenizeCardRequest,
)
from .models import (
    StripeChargePaymentSessionResponse,
    StripeCreateCopayPriceResponse,
    StripeCreateCustomerResponse,
    StripeCreatePaymentIntentResponse,
    StripeCreateSessionResponse,
    StripeCreateSubscriptionResponse,
    StripeGetPaymentIntentStatusResponse,
    StripeListProductsResponse,
    StripeValidateAndTokenizeCardResponse,
    StripeVerifyConnectionResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "stripe"


class StripeClient(ConnectorClient):
    """SDK client for the Stripe connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("stripe", api_key=api_key)
        # The public constructor keeps the historical ``api_key`` name, but
        # the connectors gateway instantiates StripeConnector(secret_key=...).
        self._creds: dict[str, JsonValue] = {"secret_key": api_key}

    def create_session(self, request: StripeCreateSessionRequest) -> StripeCreateSessionResponse:
        item_price = request.item_price
        quantity = request.quantity
        return_origin = request.return_origin
        customer_email = request.customer_email
        body = self._merge(
            self._creds,
            {
                "item_price": item_price,
                "quantity": quantity,
                "return_origin": return_origin,
                "customer_email": customer_email,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-session"), body)
        return StripeCreateSessionResponse.from_dict(raw)

    def list_products(self, request: StripeListProductsRequest) -> StripeListProductsResponse:
        limit = request.limit
        body = self._merge(self._creds, {"limit": limit})
        raw = self._post_raw(self._make_path(_SLUG, "list-products"), body)
        return StripeListProductsResponse.from_dict(raw)

    def create_copay_price(self, request: StripeCreateCopayPriceRequest) -> StripeCreateCopayPriceResponse:
        name = request.name
        price = request.price
        currency = request.currency
        body = self._merge(self._creds, {"name": name, "price": price, "currency": currency})
        raw = self._post_raw(self._make_path(_SLUG, "create-copay-price"), body)
        return StripeCreateCopayPriceResponse.from_dict(raw)

    def verify_connection(self) -> StripeVerifyConnectionResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "verify-connection"), body)
        return StripeVerifyConnectionResponse.from_dict(raw)

    def validate_and_tokenize_card(
        self, request: StripeValidateAndTokenizeCardRequest
    ) -> StripeValidateAndTokenizeCardResponse:
        card_number = request.card_number
        expiry_month = request.expiry_month
        expiry_year = request.expiry_year
        cvv = request.cvv
        zip_code = request.zip_code
        body = self._merge(
            self._creds,
            {
                "card_number": card_number,
                "expiry_month": expiry_month,
                "expiry_year": expiry_year,
                "cvv": cvv,
                "zip_code": zip_code,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "validate-and-tokenize-card"), body)
        return StripeValidateAndTokenizeCardResponse.from_dict(raw)

    def charge_payment_session(self, request: StripeChargePaymentSessionRequest) -> StripeChargePaymentSessionResponse:
        amount = request.amount
        card_token = request.card_token
        wallet_token = request.wallet_token
        currency = request.currency
        email = request.email
        reference_id = request.reference_id
        product_id = request.product_id
        tenant_id = request.tenant_id
        user_id = request.user_id
        body = self._merge(
            self._creds,
            {
                "amount": amount,
                "card_token": card_token,
                "wallet_token": wallet_token,
                "currency": currency,
                "email": email,
                "reference_id": reference_id,
                "product_id": product_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "charge-payment-session"), body)
        return StripeChargePaymentSessionResponse.from_dict(raw)

    def create_payment_intent(self, request: StripeCreatePaymentIntentRequest) -> StripeCreatePaymentIntentResponse:
        amount = request.amount
        currency = request.currency
        email = request.email
        reference_id = request.reference_id
        product_id = request.product_id
        session_id = request.session_id
        tenant_id = request.tenant_id
        user_id = request.user_id
        expires_at = request.expires_at
        body = self._merge(
            self._creds,
            {
                "amount": amount,
                "currency": currency,
                "email": email,
                "reference_id": reference_id,
                "product_id": product_id,
                "session_id": session_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "expires_at": expires_at,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-payment-intent"), body)
        return StripeCreatePaymentIntentResponse.from_dict(raw)

    def get_payment_intent_status(
        self, request: StripeGetPaymentIntentStatusRequest
    ) -> StripeGetPaymentIntentStatusResponse:
        stripe_payment_intent_id = request.stripe_payment_intent_id
        session_id = request.session_id
        body = self._merge(
            self._creds, {"stripe_payment_intent_id": stripe_payment_intent_id, "session_id": session_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-payment-intent-status"), body)
        return StripeGetPaymentIntentStatusResponse.from_dict(raw)

    def create_customer(self, request: StripeCreateCustomerRequest) -> StripeCreateCustomerResponse:
        email = request.email
        tenant_id = request.tenant_id
        user_id = request.user_id
        metadata = request.metadata
        body = self._merge(
            self._creds, {"email": email, "tenant_id": tenant_id, "user_id": user_id, "metadata": metadata}
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-customer"), body)
        return StripeCreateCustomerResponse.from_dict(raw)

    def create_subscription(self, request: StripeCreateSubscriptionRequest) -> StripeCreateSubscriptionResponse:
        customer = request.customer
        price = request.price
        quantity = request.quantity
        metadata = request.metadata
        body = self._merge(
            self._creds, {"customer": customer, "price": price, "quantity": quantity, "metadata": metadata}
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-subscription"), body)
        return StripeCreateSubscriptionResponse.from_dict(raw)
