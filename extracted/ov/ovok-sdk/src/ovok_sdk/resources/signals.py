"""Signals enablement, the proxied Signals API and undeliverable-config repair."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Literal

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_search_query

JsonObject = Mapping[str, Any]


class UndeliverableResource:
    """Signals configurations that could not be delivered; access it as `ovok.signals.undeliverable`."""

    PATH = "signals/config/undeliverable"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> Any:
        """List the Signals configurations that could not be delivered.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's JSON response.
        """
        return self._http.get(self.PATH, options=options)

    def repair(self, request: JsonObject | None = None, *, options: RequestOptions | None = None) -> Any:
        """Retry delivering undeliverable Signals configurations.

        Args:
            request: Optional repair options, sent as JSON.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's JSON response.
        """
        return self._http.post(f"{self.PATH}/repair", request or {}, options=options)


class SignalsGatewayResource:
    """Proxies requests to the Signals API through Ovok; access it as `ovok.signals.gateway`."""

    PATH = "v1/signals/api"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def request(
        self,
        method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"],
        path: list[str],
        *,
        query: QueryParams | None = None,
        body: Any = None,
        options: RequestOptions | None = None,
    ) -> Any:
        """Send a request to the Signals API through the Ovok gateway.

        Args:
            method: HTTP method.
            path: Path segments under the Signals API, such as `["patient"]`.
            query: Query parameters; a list value repeats its parameter.
            body: JSON request body.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The decoded JSON response.

        Raises:
            OvokValidationError: A path segment is empty, `.` or `..`, or holds a slash or
                control character.

        Examples:
            ```python
            patients = ovok.signals.gateway.request("GET", ["patient"], query={"limit": 5})
            ```
        """
        encoded_path = _signals_path(path)
        query_string = to_search_query(query or {})
        return self._http.send(
            HttpRequest(method, f"{self.PATH}/{encoded_path}{query_string}", body), options=options
        )


class SignalsResource:
    """Signals monitoring for patients; created by `Ovok`, access it as `ovok.signals`.

    Attributes `gateway` and `undeliverable` hold the proxied Signals API and repair routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.gateway = SignalsGatewayResource(http)
        self.undeliverable = UndeliverableResource(http)

    def enable(self, patient_id: str, *, options: RequestOptions | None = None) -> Any:
        """Enable Signals monitoring for a patient.

        Args:
            patient_id: The Patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The API's JSON response.
        """
        patient = path_segment(patient_id)
        return self._http.post(f"fhir/Patient/{patient}/$enable-signals", options=options)


def _signals_path(segments: list[str]) -> str:
    if not segments or any(not _is_safe_segment(segment) for segment in segments):
        raise OvokValidationError(
            OvokErrorDetails("Signals gateway paths need non-empty, safe path segments.")
        )
    return "/".join(path_segment(segment) for segment in segments)


def _is_safe_segment(segment: Any) -> bool:
    return (
        isinstance(segment, str)
        and segment != ""
        and segment not in {".", ".."}
        and "/" not in segment
        and "\\" not in segment
        and not any(ord(character) <= 0x1F or ord(character) == 0x7F for character in segment)
    )
