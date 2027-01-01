"""HTTP transport implementation."""

import logging
import math
import time
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional

import httpx

from ..auth import ApiKeyAuth, AuthProvider
from ..errors import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
)
from ..telemetry import TelemetryEvent, TelemetryHook, safe_call
from .base import DEFAULT_TIMEOUT, BaseAsyncTransport, BaseTransport
from .retry import RetryPolicy

logger = logging.getLogger(__name__)


def _parse_retry_after(retry_after: Any) -> Optional[float]:
    """Parse the server's ``retryAfter`` body field into seconds.

    The API emits ``retryAfter`` in only two formats:

    - A duration with an ``s`` suffix (e.g. ``"30s"``, ``"60s"``) on
      429 / 5xx error responses.
    - An ISO-8601 UTC timestamp (e.g. ``"2026-04-15T05:52:10Z"``) on
      ``/browse`` errors and 202 responses.

    Anything else returns ``None`` (with a warning) so the caller falls
    back to exponential backoff.
    """
    if retry_after is None:
        return None
    if not isinstance(retry_after, str):
        logger.warning(f"Unexpected retry_after type: {type(retry_after).__name__}")
        return None

    s = retry_after.strip()
    if not s:
        return None

    # Duration form: "<float>s" (e.g. "30s"). Reject the legacy "ms" suffix.
    if s.endswith("s") and not s.endswith("ms"):
        try:
            val = float(s[:-1])
            if math.isfinite(val) and val >= 0:
                return val
        except ValueError:
            pass

    # ISO-8601 absolute timestamp (browse 202 body).
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = (dt - datetime.now(timezone.utc)).total_seconds()
        return max(0.0, delta)
    except ValueError:
        pass

    logger.warning(f"Unable to parse retry_after value: {retry_after!r}")
    return None


def _extract_metadata(body: Any, headers: Optional[Mapping[str, str]] = None) -> tuple:
    """Extract traceId, retryAfter, and requestId from the response.

    The server emits an ``x-traceid`` HTTP header on every response (success
    and error). Prefer the header value because non-JSON or empty bodies
    would otherwise leave us without a trace id. Fall back to the body's
    ``traceId`` field for backward compatibility. ``requestId`` is only
    present in error bodies; the server does not send it as a header.
    """
    body_trace_id = None
    body_retry_after = None
    body_request_id = None
    if isinstance(body, dict):
        body_trace_id = body.get("traceId")
        body_retry_after = body.get("retryAfter")
        body_request_id = body.get("requestId")

    header_trace_id = None
    if headers is not None:
        header_trace_id = headers.get("x-traceid")

    return header_trace_id or body_trace_id, body_retry_after, body_request_id


class HttpTransport(BaseTransport):
    """Synchronous HTTP transport using httpx."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: Optional[str] = None,
        auth: Optional[AuthProvider] = None,
        telemetry_hook: Optional[TelemetryHook] = None,
        retry: Optional[RetryPolicy] = None,
        timeout: float = DEFAULT_TIMEOUT,
        http_client: Optional[httpx.Client] = None,
        app_id: Optional[str] = None,
    ):
        # Support both api_key (backwards compat) and auth provider
        if auth:
            self._auth = auth
        elif api_key:
            self._auth = ApiKeyAuth(api_key)
        else:
            raise ValueError("Either api_key or auth must be provided")

        self._default_timeout = timeout
        self._params = {"appid": app_id} if app_id else None
        self._external_client = http_client is not None

        if http_client is not None:
            self.client = http_client
        else:
            self.client = httpx.Client(
                base_url=base_url,
                headers={"content-type": "application/json"},
                timeout=timeout,
            )

        self.telemetry = telemetry_hook
        self.retry = retry or RetryPolicy()
        self._closed = False

    def request(
        self,
        *,
        method: str,
        path: str,
        json: Optional[Dict[str, Any]],
        timeout: Optional[float] = None,
    ) -> Any:
        effective_timeout = timeout if timeout is not None else self._default_timeout
        attempt = 0
        while True:
            if self._closed:
                raise APIConnectionError("Transport is closed")
            attempt += 1
            start = time.monotonic()
            try:
                # Get auth headers (token refresh handled automatically)
                headers = self._auth.get_headers()
                r = self.client.request(
                    method,
                    path,
                    json=json,
                    headers=headers,
                    timeout=effective_timeout,
                    params=httpx.URL(path).params.merge(self._params),
                )
            except httpx.HTTPError as e:
                safe_call(
                    self.telemetry,
                    TelemetryEvent(method, path, "http", attempt, error=e),
                )
                if isinstance(e, httpx.TimeoutException):
                    # Client-side timeout: retrying with the same budget would likely time out again.
                    raise APIConnectionError(f"Request timed out after {effective_timeout}s") from e
                if attempt <= self.retry.max_retries:
                    time.sleep(self.retry.compute_delay(attempt, None))
                    continue
                raise APIConnectionError(str(e)) from e

            # Parse JSON response, handling non-JSON gracefully
            body = None
            if r.content:
                try:
                    body = r.json()
                except Exception as e:
                    # JSON parsing failed, fall back to raw text content
                    logger.debug(f"Failed to parse JSON response: {e}")
                    body = {"raw_content": r.text[:500]} if r.text else None

            trace_id, retry_after, request_id = _extract_metadata(body, r.headers)
            elapsed = int((time.monotonic() - start) * 1000)

            safe_call(
                self.telemetry,
                TelemetryEvent(
                    method,
                    path,
                    "http",
                    attempt,
                    status_code=r.status_code,
                    request_id=request_id,
                    trace_id=trace_id,
                    retry_after=retry_after,
                    elapsed_ms=elapsed,
                    response_size_bytes=len(r.content),
                    error_body=body if r.status_code >= 400 else None,
                ),
            )

            if r.status_code == 401:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise AuthenticationError(
                    r.status_code,
                    msg or "Unauthorized",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code == 403:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise PermissionDeniedError(
                    r.status_code,
                    msg or "Forbidden",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code in (429, 430):
                # Rate-limit / concurrency-limit errors are never auto-retried;
                # the caller gets a RateLimitError so they can choose their own
                # back-off strategy. Optional body retryAfter guidance is
                # exposed unchanged on error.retry_after.
                msg = body.get("userMessage") if isinstance(body, dict) else None
                default_msg = (
                    "Concurrent request limit exceeded"
                    if r.status_code == 430
                    else "Rate limit exceeded"
                )
                raise RateLimitError(
                    r.status_code,
                    msg or default_msg,
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code in self.retry.retry_on_status and attempt <= self.retry.max_retries:
                delay = self.retry.compute_delay(attempt, _parse_retry_after(retry_after))
                time.sleep(delay)
                continue

            if r.status_code == 400:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise BadRequestError(
                    r.status_code,
                    msg or "Bad request",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code == 404:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise NotFoundError(
                    r.status_code,
                    msg or "Not found",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code >= 400:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise APIStatusError(
                    r.status_code,
                    msg or f"HTTP {r.status_code}",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            return body

    def close(self) -> None:
        """Close the HTTP client (only if internally created)."""
        self._closed = True
        if not self._external_client:
            self.client.close()


class AsyncHttpTransport(BaseAsyncTransport):
    """Asynchronous HTTP transport using httpx."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: Optional[str] = None,
        auth: Optional[AuthProvider] = None,
        telemetry_hook: Optional[TelemetryHook] = None,
        retry: Optional[RetryPolicy] = None,
        timeout: float = DEFAULT_TIMEOUT,
        http_client: Optional[httpx.AsyncClient] = None,
        app_id: Optional[str] = None,
    ):
        # Support both api_key (backwards compat) and auth provider
        if auth:
            self._auth = auth
        elif api_key:
            self._auth = ApiKeyAuth(api_key)
        else:
            raise ValueError("Either api_key or auth must be provided")

        self._default_timeout = timeout
        self._params = {"appid": app_id} if app_id else None
        self._external_client = http_client is not None

        if http_client is not None:
            self.client = http_client
        else:
            self.client = httpx.AsyncClient(
                base_url=base_url,
                headers={"content-type": "application/json"},
                timeout=timeout,
            )

        self.telemetry = telemetry_hook
        self.retry = retry or RetryPolicy()
        self._closed = False

    async def request(
        self,
        *,
        method: str,
        path: str,
        json: Optional[Dict[str, Any]],
        timeout: Optional[float] = None,
    ) -> Any:
        import asyncio

        effective_timeout = timeout if timeout is not None else self._default_timeout
        attempt = 0
        while True:
            if self._closed:
                raise APIConnectionError("Transport is closed")
            attempt += 1
            start = time.monotonic()
            try:
                # Resolve auth headers off the event loop (the sync
                # AuthProvider.get_headers() can block on token refresh).
                headers = await self._auth.get_headers_async()
                r = await self.client.request(
                    method,
                    path,
                    json=json,
                    headers=headers,
                    timeout=effective_timeout,
                    params=httpx.URL(path).params.merge(self._params),
                )
            except httpx.HTTPError as e:
                safe_call(
                    self.telemetry,
                    TelemetryEvent(method, path, "http", attempt, error=e),
                )
                if isinstance(e, httpx.TimeoutException):
                    # Client-side timeout: retrying with the same budget would likely time out again.
                    raise APIConnectionError(f"Request timed out after {effective_timeout}s") from e
                if attempt <= self.retry.max_retries:
                    await asyncio.sleep(self.retry.compute_delay(attempt, None))
                    continue
                raise APIConnectionError(str(e)) from e

            # Parse JSON response, handling non-JSON gracefully
            body = None
            if r.content:
                try:
                    body = r.json()
                except Exception as e:
                    # JSON parsing failed, fall back to raw text content
                    logger.debug(f"Failed to parse JSON response: {e}")
                    body = {"raw_content": r.text[:500]} if r.text else None

            trace_id, retry_after, request_id = _extract_metadata(body, r.headers)
            elapsed = int((time.monotonic() - start) * 1000)

            safe_call(
                self.telemetry,
                TelemetryEvent(
                    method,
                    path,
                    "http",
                    attempt,
                    status_code=r.status_code,
                    request_id=request_id,
                    trace_id=trace_id,
                    retry_after=retry_after,
                    elapsed_ms=elapsed,
                    response_size_bytes=len(r.content),
                    error_body=body if r.status_code >= 400 else None,
                ),
            )

            if r.status_code == 401:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise AuthenticationError(
                    r.status_code,
                    msg or "Unauthorized",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code == 403:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise PermissionDeniedError(
                    r.status_code,
                    msg or "Forbidden",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code in (429, 430):
                # Rate-limit / concurrency-limit errors are never auto-retried;
                # the caller gets a RateLimitError so they can choose their own
                # back-off strategy. Optional body retryAfter guidance is
                # exposed unchanged on error.retry_after.
                msg = body.get("userMessage") if isinstance(body, dict) else None
                default_msg = (
                    "Concurrent request limit exceeded"
                    if r.status_code == 430
                    else "Rate limit exceeded"
                )
                raise RateLimitError(
                    r.status_code,
                    msg or default_msg,
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code in self.retry.retry_on_status and attempt <= self.retry.max_retries:
                delay = self.retry.compute_delay(attempt, _parse_retry_after(retry_after))
                await asyncio.sleep(delay)
                continue

            if r.status_code == 400:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise BadRequestError(
                    r.status_code,
                    msg or "Bad request",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code == 404:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise NotFoundError(
                    r.status_code,
                    msg or "Not found",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            if r.status_code >= 400:
                msg = body.get("userMessage") if isinstance(body, dict) else None
                raise APIStatusError(
                    r.status_code,
                    msg or f"HTTP {r.status_code}",
                    body=body,
                    request_id=request_id,
                    trace_id=trace_id,
                )

            return body

    async def aclose(self) -> None:
        """Close the HTTP client (only if internally created)."""
        self._closed = True
        if not self._external_client:
            await self.client.aclose()
