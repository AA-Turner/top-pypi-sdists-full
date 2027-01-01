"""The `ovok.invites` namespace: create and accept invitations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.auth.user_session import UserSession
from ovok_sdk.errors import OvokConfigError, OvokErrorDetails
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions

JsonObject = Mapping[str, Any]
INVITES_PATH = "v1/invites"


class InviteFlowResource:
    """Creates and accepts one kind of invitation.

    Access it as `ovok.invites.<flow>`, such as `ovok.invites.care`.
    """

    def __init__(self, http: HttpClient, path: str) -> None:
        self._http = http
        self._path = path

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create an invitation.

        Args:
            body: The invitation as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created invitation.
        """
        return self._http.post(self._path, body, options=options)

    def accept(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Accept an invitation.

        Args:
            body: The acceptance as the route takes it, usually the invite token.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post(f"{self._path}/accept", body, options=options)


class InvitesResource:
    """Invitation flows: record shares, care, practitioners and patients.

    Created by `Ovok`; access it as `ovok.invites`.
    """

    def __init__(self, http: HttpClient, session: UserSession | None = None) -> None:
        self._session = session
        self.record_shares = InviteFlowResource(http, f"{INVITES_PATH}/record-share")
        self.care = InviteFlowResource(http, f"{INVITES_PATH}/care")
        self.practitioners = InviteFlowResource(http, f"{INVITES_PATH}/practitioner")
        self.patients = InviteFlowResource(http, f"{INVITES_PATH}/patient")

    def accept(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Accept an invitation through the flow that fits the signed-in profile.

        A Practitioner accepts a record share; a Patient accepts a care invitation.

        Args:
            body: The acceptance as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.

        Raises:
            OvokConfigError: No Patient or Practitioner is signed in.
        """
        session = None if self._session is None else self._session.current()
        profile_type = None if session is None else session.profile.reference.split("/", 1)[0]

        if profile_type == "Practitioner":
            return self.record_shares.accept(body, options=options)
        if profile_type == "Patient":
            return self.care.accept(body, options=options)
        raise OvokConfigError(
            OvokErrorDetails("Accepting an invite requires a signed-in Patient or Practitioner profile.")
        )
