"""An HTTP client for tests that read a live platform's API without the SDK."""

from __future__ import annotations

from typing import Any

import httpx

from cmpnd_ingest.endpoints import Endpoints


class PlatformHTTP(httpx.Client):
    """Sends each ``/api/…`` path to the address the platform at ``endpoint`` states for it.

    ``endpoint`` is the app's address, the one a user names. The app answers no
    API route where the API runs as its own service, so a client that kept
    ``endpoint`` as its base URL would meet a 404 there.
    """

    def __init__(self, endpoint: str, api_key: str, *, timeout: float = 30.0, **kwargs: Any) -> None:
        super().__init__(headers={"X-API-Key": api_key}, timeout=timeout, **kwargs)
        self._endpoints = Endpoints(endpoint, api_key)

    def request(self, method: str, url: httpx.URL | str, **kwargs: Any) -> httpx.Response:
        return super().request(method, self._endpoints.url(method, str(url)), **kwargs)
