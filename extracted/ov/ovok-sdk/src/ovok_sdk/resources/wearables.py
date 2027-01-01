"""The signed-in user's wearable provider connections."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment

Resource = dict[str, Any]


class WearableConnectionsResource:
    """The signed-in user's provider connections; access it as `ovok.wearables.connections`.

    Args:
        http: The HTTP client scoped to the wearables routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> Resource:
        """List the user's connections.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The connections.
        """
        return self._http.get("connections", options=options)

    def authorize(self, provider: str, *, options: RequestOptions | None = None) -> Resource:
        """Start connecting the user to a provider.

        Args:
            provider: The provider name.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The authorization details, such as the URL to send the user to.
        """
        return self._http.post(f"connections/{path_segment(provider)}/authorize", options=options)

    def sync(self, provider: str, *, options: RequestOptions | None = None) -> Resource:
        """Sync the user's data from a connected provider now.

        Args:
            provider: The provider name.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's sync response.
        """
        return self._http.post(f"connections/{path_segment(provider)}/sync", options=options)

    def delete(self, provider: str, *, options: RequestOptions | None = None) -> None:
        """Disconnect the user from a provider.

        Args:
            provider: The provider name.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(f"connections/{path_segment(provider)}", options=options)


class WearablesResource:
    """The signed-in user's wearable connections.

    Created by `Ovok`; access it as `ovok.wearables`.
    """

    def __init__(self, http: HttpClient) -> None:
        wearables = http.under("v1/wearables")
        self.connections = WearableConnectionsResource(wearables)
