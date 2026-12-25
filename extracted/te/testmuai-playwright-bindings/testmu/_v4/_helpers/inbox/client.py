"""The inbox service's HTTP API, called directly (as V2 auteur-utils ``UIActions`` does).

Routes (auteur-inbox-service ``pkg/transport/http/server/handlers.go``):

- ``POST /v1/inboxes/{name}/addresses`` ``{ownerType, ownerId}``: the owner's address;
- ``GET /v1/messages?address=&limit=``: ``{"emails": [...]}``, newest first;
- ``POST /v1/owners/end`` ``{ownerPrefix}``: ends every address under the prefix;
- ``GET /v1/inboxes/{name}``: the inbox, with its ``type`` (``fixed`` or ``unique``).

Auth is Basic with the user's LambdaTest username and access key. A status of 400 or more
raises ``InboxError`` with the service's ``message``, and so does a redirect (never followed); a network error is raised as is, so a
poll can retry it.
"""

from __future__ import annotations

import base64
import os
from typing import Any
from urllib.parse import quote

import httpx

from .session import InboxError

# V2's last fallback (UIActions._test_inbox_request); runs set TEST_INBOX_URL.
DEFAULT_INBOX_URL = "https://api.lambdatest.com/test-inbox"
TIMEOUT_S = 30.0
VALUES_TIMEOUT_S = 90.0


def inbox_url_from_env() -> str:
    """``TEST_INBOX_URL``, or prod when it is unset or empty (``or``, as V2 reads it)."""
    return (os.getenv("TEST_INBOX_URL") or DEFAULT_INBOX_URL).rstrip("/")


def _headers(username: str, access_key: str) -> dict[str, str]:
    token = base64.b64encode(f"{username}:{access_key}".encode()).decode()
    return {"Content-Type": "application/json", "Authorization": f"Basic {token}"}


def _answer(response: httpx.Response) -> Any:
    if 300 <= response.status_code < 400:  # redirects are not followed: nothing to read in one
        raise InboxError(response.status_code, f"the inbox service answered {response.status_code}, "
                                               "a redirect; check TEST_INBOX_URL")
    if response.status_code >= 400:
        try:
            message = response.json().get("message") or response.text
        except (ValueError, AttributeError):
            message = response.text
        raise InboxError(response.status_code, message)
    return response.json() if response.content else {}


def _address_path(name: str) -> str:
    return f"/v1/inboxes/{quote(name, safe='')}/addresses"


class ServiceInboxClient:
    """An ``InboxClientProtocol`` over the service, for async callers."""

    def __init__(self, base_url: str, username: str, access_key: str, *,
                 transport: httpx.AsyncBaseTransport | None = None):
        self._client = httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=TIMEOUT_S,
                                         headers=_headers(username, access_key),
                                         transport=transport)

    async def address(self, name: str, owner_type: str, owner_id: str) -> dict[str, Any]:
        return _answer(await self._client.post(
            _address_path(name), json={"ownerType": owner_type, "ownerId": owner_id}))

    async def list_emails(self, address: str, limit: int = 10) -> list[dict[str, Any]]:
        answer = _answer(await self._client.get(
            "/v1/messages", params={"address": address, "limit": limit}))
        return list(answer.get("emails") or [])

    async def end_owner(self, prefix: str) -> None:
        _answer(await self._client.post("/v1/owners/end", json={"ownerPrefix": prefix}))

    async def get_inbox(self, name: str) -> dict[str, Any]:
        return _answer(await self._client.get(f"/v1/inboxes/{quote(name, safe='')}"))

    async def next_email(self, inbox: str, *, address: str, claimed_by: str, after: str,
                         wait: int) -> dict[str, Any]:
        """Classic Kane's email step: wait up to ``wait`` seconds for the newest unclaimed email
        to ``address`` that the inbox reads, claim it, and read the inbox's values from it."""
        return _answer(await self._client.get(
            f"/v1/inboxes/{quote(inbox, safe='')}/next",
            params={"address": address, "claimedBy": claimed_by, "after": after, "wait": wait},
            timeout=wait + TIMEOUT_S))

    async def email_values(self, email_id: str, inbox: str, prompt: str = "") -> dict[str, Any]:
        """The values the inbox's saved variables (or ``prompt``, saving nothing) find in an
        email. The service may ask its model, so this waits longer than other calls."""
        params = {"inbox": inbox, **({"prompt": prompt} if prompt else {})}
        return _answer(await self._client.get(
            f"/v1/messages/{quote(str(email_id), safe='')}/values", params=params,
            timeout=VALUES_TIMEOUT_S))

    async def aclose(self) -> None:
        await self._client.aclose()


class SyncServiceInboxClient:
    """The same calls, blocking: an exported test's ``var()`` and its teardown."""

    def __init__(self, base_url: str, username: str, access_key: str, *,
                 transport: httpx.BaseTransport | None = None):
        self._client = httpx.Client(base_url=base_url.rstrip("/"), timeout=TIMEOUT_S,
                                    headers=_headers(username, access_key),
                                    transport=transport)

    def address(self, name: str, owner_type: str, owner_id: str) -> dict[str, Any]:
        return _answer(self._client.post(
            _address_path(name), json={"ownerType": owner_type, "ownerId": owner_id}))

    def list_emails(self, address: str, limit: int = 10) -> list[dict[str, Any]]:
        answer = _answer(self._client.get(
            "/v1/messages", params={"address": address, "limit": limit}))
        return list(answer.get("emails") or [])

    def end_owner(self, prefix: str) -> None:
        _answer(self._client.post("/v1/owners/end", json={"ownerPrefix": prefix}))

    def close(self) -> None:
        self._client.close()
