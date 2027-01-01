"""The `ovok.realtime` namespace: live notifications of resource changes over a websocket."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.resources.fhir import FhirResource
from ovok_sdk.resources.realtime_connection import RealtimeConnection
from ovok_sdk.resources.session import SessionResource

MISSING_CRITERIA = "A realtime subscription criteria string is required."

RealtimeNotification = dict[str, Any]
RealtimeNotificationHandler = Callable[[RealtimeNotification], None]
RealtimeUnsubscribe = Callable[[], None]


class RealtimeResource:
    """Live notifications of resource changes over a websocket.

    Created by `Ovok`; access it as `ovok.realtime`. Needs the `realtime` extra:
    `pip install "ovok-sdk[realtime]"`.

    Args:
        http: The FHIR HTTP client.
        fhir: Creates and deletes the Subscriptions.
        base_url: The API base URL the socket must stay on.
        session: Pauses the socket on sign-out and rebinds on a new token.
    """

    def __init__(self, http: HttpClient, fhir: FhirResource, base_url: str, session: SessionResource) -> None:
        self._http = http
        self._fhir = fhir
        self._base_url = base_url
        self._session = session

    def subscribe(self, criteria: str | Sequence[str], handler: RealtimeNotificationHandler) -> RealtimeUnsubscribe:
        """Subscribe to resources matching the FHIR search `criteria` and call `handler` for each change.

        Creates one `Subscription` resource per criteria and carries them all over one websocket, so
        several searches (a patient's Observations, Flags and DetectedIssues) cost one connection; a
        notification's `subscription` says which matched. `handler` runs on a background thread and
        receives the `SubscriptionStatus` with the changed resources under `resources`.

        Args:
            criteria: One FHIR search, such as `"Observation?subject=Patient/123"`, or a list of them.
            handler: Called with each event notification.

        Returns:
            A function that unsubscribes from every criteria and deletes their Subscriptions.

        Raises:
            OvokValidationError: No criteria is given or one is empty.
            OvokConfigError: The `realtime` extra is not installed.
            OvokServiceError: The binding's WebSocket URL leaves the API host.

        Examples:
            >>> unsubscribe = ovok.realtime.subscribe(
            ...     "Observation?subject=Patient/123", lambda change: print(change["resources"])
            ... )
            >>> unsubscribe()
        """
        searches = [criteria] if isinstance(criteria, str) else list(criteria)
        if not searches or any(search.strip() == "" for search in searches):
            raise OvokValidationError(OvokErrorDetails(MISSING_CRITERIA))
        connection = RealtimeConnection(self._http, self._fhir, self._base_url, self._session, searches, handler)
        try:
            connection.start()
        except Exception:
            _unsubscribe_after_failed_start(connection)
            raise
        return connection.unsubscribe


def _unsubscribe_after_failed_start(connection: RealtimeConnection) -> None:
    try:
        connection.unsubscribe()
    except Exception:  # the start error is the one the caller needs
        return
