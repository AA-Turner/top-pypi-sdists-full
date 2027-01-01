"""The `ovok.auth.sessions` namespace: the account's server-side sessions."""

from __future__ import annotations

from typing import Any

from ovok_sdk.auth.user_session import UserSession
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment

SESSIONS_PATH = "auth/session"
CURRENT_SESSION = "current"


class AuthSessionsResource:
    """The account's sessions on the server.

    Access it as `ovok.auth.sessions`.
    """

    def __init__(self, http: HttpClient, session: UserSession | None) -> None:
        self._http = http
        self._session = session

    def list(self, *, options: RequestOptions | None = None) -> list[dict[str, Any]]:
        """List the account's active sessions.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            One entry per session, as the API returns them.
        """
        return self._http.get(SESSIONS_PATH, options=options)

    def revoke(self, option: str, *, options: RequestOptions | None = None) -> None:
        """Revoke one or more sessions.

        Revoking "current" also ends the session stored by this client.

        Args:
            option: A session ID, or "current", "other" or "all".
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(f"{SESSIONS_PATH}/{path_segment(option)}", options=options)
        if option == CURRENT_SESSION and self._session is not None:
            self._session.end()
