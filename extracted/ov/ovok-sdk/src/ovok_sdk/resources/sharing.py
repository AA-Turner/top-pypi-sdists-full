"""The `ovok.sharing` namespace: patient record sharing."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment

JsonObject = Mapping[str, Any]


class SharingInvitesResource:
    """Share invitations a patient creates and a recipient redeems.

    Access it as `ovok.sharing.invites`.
    """

    PATH = "v1/patient-sharing/invites"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def create(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create a share invitation.

        Args:
            body: The invitation as the route takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The created invitation.
        """
        return self._http.post(self.PATH, body, options=options)

    def redeem(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Redeem a share invitation.

        Args:
            body: The redemption as the route takes it, usually the invite code.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response.
        """
        return self._http.post(f"{self.PATH}/redeem", body, options=options)


class SharingSettingsResource:
    """The patient's sharing settings.

    Access it as `ovok.sharing.settings`.
    """

    PATH = "v1/patient-sharing/settings"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the sharing settings.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The settings as the API returns them.
        """
        return self._http.get(self.PATH, options=options)

    def update(self, settings: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Replace the sharing settings.

        Args:
            settings: The new settings.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated settings.
        """
        return self._http.put(self.PATH, settings, options=options)


class SharingSharesResource:
    """Active shares of the patient's record.

    Access it as `ovok.sharing.shares`.
    """

    PATH = "v1/patient-sharing/shares"
    NEW_GROUPS = ("practitioners", "relatedPersons", "received")

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> Any:
        """List the active shares.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The shares grouped by kind; `practitioners`, `relatedPersons` and `received`
            are always present, empty when there are none.
        """
        shares = dict(self._http.get(self.PATH, options=options))
        for group in self.NEW_GROUPS:
            shares.setdefault(group, [])
        return shares

    def revoke(self, consent_id: str, *, options: RequestOptions | None = None) -> None:
        """Revoke a share.

        Args:
            consent_id: The ID of the Consent behind the share.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(f"{self.PATH}/{path_segment(consent_id)}", options=options)


class SharingResource:
    """Patient record sharing: invitations, shares and settings.

    Created by `Ovok`; access it as `ovok.sharing`.
    """

    def __init__(self, http: HttpClient) -> None:
        self.invites = SharingInvitesResource(http)
        self.shares = SharingSharesResource(http)
        self.settings = SharingSettingsResource(http)
