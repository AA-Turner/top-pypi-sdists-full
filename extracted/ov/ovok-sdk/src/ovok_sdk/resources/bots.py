"""The `ovok.bots` namespace: run server-side bots."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import to_query_string


class BotsResource:
    """Runs bots deployed to the project.

    Created by `Ovok`; access it as `ovok.bots`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def execute(
        self,
        identifier: str,
        input: dict[str, Any],
        *,
        options: RequestOptions | None = None,
    ) -> dict[str, Any]:
        """Run a bot by its identifier and return its output.

        Args:
            identifier: The bot's identifier.
            input: The JSON input the bot receives.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The bot's JSON output.
        """
        return self._http.post(
            f"bots{to_query_string({'identifier': identifier})}", input, options=options
        )
