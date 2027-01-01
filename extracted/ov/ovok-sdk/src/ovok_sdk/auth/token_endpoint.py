"""The OAuth token endpoint."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode

from ovok_sdk.config import OvokSettings
from ovok_sdk.http.error_response import error_from_response
from ovok_sdk.http.transport import OvokRequest

TOKEN_PATH = "oauth2/token"
FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}


@dataclass(frozen=True)
class TokenResponse:
    """A successful token endpoint response.

    Attributes:
        access_token: The new bearer token; never shown in `repr`.
        expires_in: Lifetime of the access token in seconds.
        refresh_token: A new refresh token, when the endpoint issues one.
    """

    access_token: str = field(repr=False)
    expires_in: float
    refresh_token: str | None = field(default=None, repr=False)

    @classmethod
    def from_json(cls, body: Mapping[str, Any]) -> TokenResponse:
        """Read the snake_case OAuth response body."""
        return cls(body["access_token"], body["expires_in"], body.get("refresh_token"))


class TokenEndpoint:
    """Ovok's OAuth token endpoint: one plain form POST, without retries or credentials.

    Args:
        settings: The client's settings.
    """

    def __init__(self, settings: OvokSettings) -> None:
        self._settings = settings

    def request(self, form: Mapping[str, str]) -> TokenResponse:
        """Post `form` to the token endpoint.

        Args:
            form: OAuth form fields, such as `grant_type`.

        Returns:
            The issued tokens.

        Raises:
            OvokError: The endpoint answered with an error.
        """
        response = self._settings.transport(
            OvokRequest(
                method="POST",
                url=f"{self._settings.base_url}{TOKEN_PATH}",
                headers=FORM_HEADERS,
                body=urlencode(form),
                timeout=self._settings.timeout,
            )
        )
        if response.is_success:
            return TokenResponse.from_json(response.json())
        raise error_from_response(response)
