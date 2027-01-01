"""Machine-client authentication with the OAuth client-credentials grant."""

from __future__ import annotations

from ovok_sdk.auth.access_token import AccessToken, expires_at_for
from ovok_sdk.auth.single_flight import SingleFlight
from ovok_sdk.auth.token_endpoint import TokenEndpoint
from ovok_sdk.clock import Clock, epoch_ms
from ovok_sdk.config import MachineClient

CLIENT_CREDENTIALS_GRANT = "client_credentials"


class ClientCredentials:
    """A machine client's own token, fetched from the OAuth endpoint and renewed before it expires.

    Args:
        endpoint: The OAuth token endpoint.
        client: The machine client's credentials.
        clock: Current time in epoch milliseconds.
    """

    def __init__(self, endpoint: TokenEndpoint, client: MachineClient, clock: Clock = epoch_ms) -> None:
        self._endpoint = endpoint
        self._client = client
        self._clock = clock
        self._token: AccessToken | None = None
        self._flight: SingleFlight[AccessToken] = SingleFlight()

    def access_token(self) -> str:
        """Return a fresh access token, requesting a new one when the current one is stale."""
        token = self._token
        if token is None or token.is_stale_at(self._clock()):
            token = self._flight.run(self._request_token)
        return token.value

    def refresh(self) -> bool:
        """Request a new token.

        Returns:
            Always True; a failed request raises instead.
        """
        self._flight.run(self._request_token)
        return True

    def _request_token(self) -> AccessToken:
        response = self._endpoint.request(
            {
                "grant_type": CLIENT_CREDENTIALS_GRANT,
                "client_id": self._client.client_id,
                "client_secret": self._client.client_secret,
            }
        )
        self._token = AccessToken(response.access_token, expires_at_for(response.expires_in, self._clock()))
        return self._token
