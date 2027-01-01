"""The authenticated JSON client every namespace sends through."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any

from ovok_sdk.auth.credentials import NO_CREDENTIALS, Credentials
from ovok_sdk.config import OvokSettings
from ovok_sdk.errors import OvokConnectionError
from ovok_sdk.http.error_response import error_from_response
from ovok_sdk.http.request import HttpRequest, RequestOptions, timeout_for
from ovok_sdk.http.retry import RetryPolicy, retry_after_ms
from ovok_sdk.http.transport import OvokRequest, OvokResponse
from ovok_sdk.http.url import join_path

UNAUTHORIZED = 401
JSON_TYPE = "application/json"
RETRY_AFTER_HEADER = "retry-after"
COMPACT_JSON = (",", ":")


@dataclass(frozen=True)
class HttpContext:
    """What every `HttpClient` shares.

    Attributes:
        settings: The client's settings.
        credentials: Supplies the bearer token.
        retry_policy: Decides when to retry.
    """

    settings: OvokSettings
    credentials: Credentials
    retry_policy: RetryPolicy


class HttpClient:
    """JSON over the Ovok API: bearer auth, one refresh after a 401, and retries for safe requests.

    Args:
        context: Settings, credentials and retry policy.
        base_path: Path every request is relative to.
    """

    def __init__(self, context: HttpContext, base_path: str = "") -> None:
        self._context = context
        self._base_path = base_path

    def under(self, path: str) -> HttpClient:
        """Return a client whose requests are relative to `path` under this one."""
        return HttpClient(self._context, join_path(self._base_path, path))

    def anonymous(self) -> HttpClient:
        """Return a client that sends no credentials."""
        return HttpClient(replace(self._context, credentials=NO_CREDENTIALS), self._base_path)

    def with_credentials(self, credentials: Credentials) -> HttpClient:
        """Return a client that authenticates with `credentials` instead."""
        return HttpClient(replace(self._context, credentials=credentials), self._base_path)

    def get(self, path: str, *, options: RequestOptions | None = None) -> Any:
        """Send a GET; see `send`."""
        return self.send(HttpRequest("GET", path), options=options)

    def post(self, path: str, body: Any = None, *, options: RequestOptions | None = None) -> Any:
        """Send a POST with an optional JSON body; see `send`."""
        return self.send(HttpRequest("POST", path, body), options=options)

    def put(self, path: str, body: Any, *, options: RequestOptions | None = None) -> Any:
        """Send a PUT with a JSON body; see `send`."""
        return self.send(HttpRequest("PUT", path, body), options=options)

    def patch(self, path: str, body: Any, *, options: RequestOptions | None = None) -> Any:
        """Send a PATCH with a JSON body; see `send`."""
        return self.send(HttpRequest("PATCH", path, body), options=options)

    def delete(self, path: str, *, options: RequestOptions | None = None) -> Any:
        """Send a DELETE; see `send`."""
        return self.send(HttpRequest("DELETE", path), options=options)

    def send(self, request: HttpRequest, *, options: RequestOptions | None = None) -> Any:
        """Send `request` with auth, retries and one refresh after a 401.

        Args:
            request: The call to send.
            options: Per-request options; every retry and the resend after a refresh keep them.

        Returns:
            The parsed JSON body, or None when it is empty.

        Raises:
            OvokError: The subclass for the response status, or `OvokConnectionError`.
        """
        response = self._send_authorized(request, options)
        if response.is_success:
            return response.json()
        raise error_from_response(response)

    def _send_authorized(self, request: HttpRequest, options: RequestOptions | None) -> OvokResponse:
        response = self._send_with_retries(request, options)
        if response.status == UNAUTHORIZED and self._context.credentials.refresh():
            return self._send_with_retries(request, options)
        return response

    def _send_with_retries(
        self, request: HttpRequest, options: RequestOptions | None, attempt: int = 0
    ) -> OvokResponse:
        policy = self._context.retry_policy
        try:
            response = self._transmit(request, options)
        except OvokConnectionError:
            if policy.allows(request, attempt):
                return self._retry(request, options, attempt, None)
            raise
        if policy.allows(request, attempt) and policy.is_retryable_status(response.status):
            return self._retry(request, options, attempt, retry_after_ms(response.header(RETRY_AFTER_HEADER)))
        return response

    def _retry(
        self, request: HttpRequest, options: RequestOptions | None, attempt: int, wait_ms: int | None
    ) -> OvokResponse:
        self._context.retry_policy.pause(attempt, wait_ms)
        return self._send_with_retries(request, options, attempt + 1)

    def _transmit(self, request: HttpRequest, options: RequestOptions | None) -> OvokResponse:
        settings = self._context.settings
        return settings.transport(
            OvokRequest(
                method=request.method,
                url=f"{settings.base_url}{join_path(self._base_path, request.path)}",
                headers=self._headers_for(request),
                body=_encoded(request.body),
                timeout=timeout_for(options, settings.timeout),
            )
        )

    def _headers_for(self, request: HttpRequest) -> dict[str, str]:
        token = self._context.credentials.access_token()
        content_type = {} if request.body is None else {"Content-Type": JSON_TYPE}
        authorization = {"Authorization": f"Bearer {token}"} if token else {}
        return {"Accept": JSON_TYPE, **content_type, **request.headers, **authorization}


def _encoded(body: Any) -> str | None:
    if body is None or isinstance(body, str):
        return body
    return json.dumps(body, separators=COMPACT_JSON)
