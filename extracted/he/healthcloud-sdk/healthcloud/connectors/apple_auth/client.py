from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    AppleAuthDecodeIdTokenRequest,
    AppleAuthExchangeCodeRequest,
)
from .models import (
    AppleAuthDecodeIdTokenResponse,
    AppleAuthExchangeCodeResponse,
    AppleAuthGenerateClientSecretResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "apple-auth"


class AppleAuthClient(ConnectorClient):
    """SDK client for the Apple Auth connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        team_id: str,
        client_id: str,
        key_id: str,
        redirect_uri: str,
        private_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials(
            "apple_auth",
            team_id=team_id,
            client_id=client_id,
            key_id=key_id,
            redirect_uri=redirect_uri,
            private_key=private_key,
        )
        self._creds: dict[str, JsonValue] = {
            "team_id": team_id,
            "client_id": client_id,
            "key_id": key_id,
            "redirect_uri": redirect_uri,
            "private_key": private_key,
        }

    def generate_client_secret(self) -> AppleAuthGenerateClientSecretResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "generate-client-secret"), body)
        return AppleAuthGenerateClientSecretResponse.from_dict(raw)

    def exchange_code(self, request: AppleAuthExchangeCodeRequest) -> AppleAuthExchangeCodeResponse:
        authorization_code = request.authorization_code
        body = self._merge(self._creds, {"authorization_code": authorization_code})
        raw = self._post_raw(self._make_path(_SLUG, "exchange-code"), body)
        return AppleAuthExchangeCodeResponse.from_dict(raw)

    def decode_id_token(self, request: AppleAuthDecodeIdTokenRequest) -> AppleAuthDecodeIdTokenResponse:
        id_token = request.id_token
        body = self._merge(self._creds, {"id_token": id_token})
        raw = self._post_raw(self._make_path(_SLUG, "decode-id-token"), body)
        return AppleAuthDecodeIdTokenResponse.from_dict(raw)
