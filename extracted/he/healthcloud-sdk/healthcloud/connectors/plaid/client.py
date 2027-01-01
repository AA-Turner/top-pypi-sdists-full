from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    PlaidCreateIdentityVerificationRequest,
    PlaidGetIdentityVerificationRequest,
    PlaidListIdentityVerificationsRequest,
)
from .models import (
    PlaidCreateIdentityVerificationResponse,
    PlaidGetIdentityVerificationResponse,
    PlaidListIdentityVerificationsResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "plaid"


class PlaidClient(ConnectorClient):
    """SDK client for the Plaid connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        client_id: str,
        secret: str,
        template_id: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("plaid", client_id=client_id, secret=secret, template_id=template_id)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {
            "client_id": client_id,
            "secret": secret,
            "template_id": template_id,
            "mode": mode,
        }

    def create_identity_verification(
        self, request: PlaidCreateIdentityVerificationRequest
    ) -> PlaidCreateIdentityVerificationResponse:
        client_user_id = request.client_user_id
        email_address = request.email_address
        phone_number = request.phone_number
        date_of_birth = request.date_of_birth
        given_name = request.given_name
        family_name = request.family_name
        street = request.street
        city = request.city
        region = request.region
        postal_code = request.postal_code
        country = request.country
        is_shareable = request.is_shareable
        gave_consent = request.gave_consent
        body = self._merge(
            self._creds,
            {
                "client_user_id": client_user_id,
                "email_address": email_address,
                "phone_number": phone_number,
                "date_of_birth": date_of_birth,
                "given_name": given_name,
                "family_name": family_name,
                "street": street,
                "city": city,
                "region": region,
                "postal_code": postal_code,
                "country": country,
                "is_shareable": is_shareable,
                "gave_consent": gave_consent,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-identity-verification"), body)
        return PlaidCreateIdentityVerificationResponse.from_dict(raw)

    def get_identity_verification(
        self, request: PlaidGetIdentityVerificationRequest
    ) -> PlaidGetIdentityVerificationResponse:
        identity_verification_id = request.identity_verification_id
        body = self._merge(self._creds, {"identity_verification_id": identity_verification_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-identity-verification"), body)
        return PlaidGetIdentityVerificationResponse.from_dict(raw)

    def list_identity_verifications(
        self, request: PlaidListIdentityVerificationsRequest
    ) -> PlaidListIdentityVerificationsResponse:
        client_user_id = request.client_user_id
        body = self._merge(self._creds, {"client_user_id": client_user_id})
        raw = self._post_raw(self._make_path(_SLUG, "list-identity-verifications"), body)
        return PlaidListIdentityVerificationsResponse.from_dict(raw)
