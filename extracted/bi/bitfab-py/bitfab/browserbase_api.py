from __future__ import annotations

import os
from types import SimpleNamespace
from typing import Any

import requests

API_URL = "https://api.browserbase.com/v1/sessions"
REQUEST_SECONDS = 30.0


class BrowserbaseSessions:
    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key

    @property
    def sessions(self) -> BrowserbaseSessions:
        return self

    def create(self, *, browser_settings: dict[str, Any] | None = None) -> Any:
        body = {"browserSettings": browser_settings} if browser_settings else {}
        return self._send("POST", API_URL, body)

    def retrieve(self, session_id: str) -> Any:
        return self._send("GET", f"{API_URL}/{session_id}")

    def update(self, session_id: str, *, status: str) -> Any:
        return self._send("POST", f"{API_URL}/{session_id}", {"status": status})

    def _send(self, method: str, url: str, body: dict[str, Any] | None = None) -> Any:
        api_key = self._api_key or os.environ.get("BROWSERBASE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Set BROWSERBASE_API_KEY, or pass get_browserbase_integration() a "
                "browserbase_client."
            )
        response = requests.request(
            method,
            url,
            json=body,
            headers={"x-bb-api-key": api_key},
            timeout=REQUEST_SECONDS,
        )
        response.raise_for_status()
        answer = response.json()
        return SimpleNamespace(id=answer["id"], connect_url=answer.get("connectUrl"))
