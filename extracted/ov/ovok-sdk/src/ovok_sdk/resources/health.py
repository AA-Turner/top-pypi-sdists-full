"""The `ovok.health` namespace: the API health check."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions

HEALTHCHECK_PATH = "healthcheck"


class HealthResource:
    """Reads the API health check.

    Created by `Ovok`; access it as `ovok.health`. It sends no credentials.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def check(self, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Read the API health response.

        The route always answers 200, so read `ok` in the body, not the status.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The health body; `ok` tells whether the API is healthy.

        Examples:
            >>> ovok.health.check()["ok"]
            True
        """
        return self._http.get(HEALTHCHECK_PATH, options=options)
