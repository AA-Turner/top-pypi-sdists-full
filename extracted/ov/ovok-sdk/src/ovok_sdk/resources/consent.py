"""The `ovok.consent` namespace: the signed-in user's legal and medical consent."""

from __future__ import annotations

from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment

LEGAL_CONSENT_PATH = "v1/me/consent/legal"
MEDICAL_CONSENT_PATH = "v1/me/consent/medical"
SIGNATURE_PATH = "consent/signature/{consent_id}"


class LegalConsentResource:
    """The user's acceptance of the terms and conditions.

    Access it as `ovok.consent.legal`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Read the user's legal consent.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The consent state as the API returns it.
        """
        return self._http.get(LEGAL_CONSENT_PATH, options=options)

    def set(self, accepted: bool, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Accept or decline the terms and conditions.

        Args:
            accepted: True to accept, False to decline.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated consent state.
        """
        return self._http.post(LEGAL_CONSENT_PATH, {"termsAndConditionsConsent": accepted}, options=options)


class MedicalConsentResource:
    """The user's consent to medical settings notifications.

    Access it as `ovok.consent.medical`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Read the user's medical consent.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The consent state as the API returns it.
        """
        return self._http.get(MEDICAL_CONSENT_PATH, options=options)

    def set(self, accepted: bool, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Give or withdraw medical consent.

        Args:
            accepted: True to give consent, False to withdraw it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated consent state.
        """
        return self._http.post(MEDICAL_CONSENT_PATH, {"medicalSettingsNotificationsConsent": accepted}, options=options)


class ConsentResource:
    """Legal and medical consent, and consent signature requests.

    Created by `Ovok`; access it as `ovok.consent`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.legal = LegalConsentResource(http)
        self.medical = MedicalConsentResource(http)

    def request_signature(self, consent_id: str, *, options: RequestOptions | None = None) -> dict[str, Any]:
        """Ask for a FHIR Consent to be signed.

        Args:
            consent_id: The ID of the Consent resource.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's response to the signature request.
        """
        return self._http.post(SIGNATURE_PATH.format(consent_id=path_segment(consent_id)), options=options)
