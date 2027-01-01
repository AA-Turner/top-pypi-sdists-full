"""HTTP client layer for the Cekura SDK. Supports both sync and async usage via httpx."""

from __future__ import annotations

import logging
import os
import re
import time
from typing import Any, Dict, List, Optional, Union

import httpx

from cekura._exceptions import (
    APIError,
    AuthenticationError,
    CekuraError,
    NotFoundError,
    RateLimitError,
    ServerError,
)

DEFAULT_BASE_URL = "https://api.cekura.ai"
DEFAULT_TIMEOUT = 30
MAX_RETRIES = 2
RETRY_BACKOFF = 0.5

logger = logging.getLogger("cekura")


def _resolve_path(path: str, params: Dict[str, Any]) -> tuple:
    """Resolve path parameters and separate query parameters."""
    path_param_names = re.findall(r"\{(\w+)\}", path)
    resolved_path = path
    query_params: Dict[str, Any] = {}

    for key, value in params.items():
        if key in path_param_names:
            resolved_path = resolved_path.replace(f"{{{key}}}", str(value))
        elif value is not None:
            query_params[key] = value

    return resolved_path, query_params


def _build_headers(
    api_key: Optional[str] = None,
    bearer_token: Optional[str] = None,
    client_source: str = "sdk",
) -> Dict[str, str]:
    headers: Dict[str, str] = {
        "Content-Type": "application/json",
        # Tags backend analytics/Sentry with the caller's identity.
        # Set to "cli" by the Cekura CLI, "sdk" (default) for direct SDK use.
        "X-Client-Source": client_source,
    }
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    elif api_key:
        headers["X-CEKURA-API-KEY"] = api_key
    return headers


def _handle_error_response(response: httpx.Response) -> None:
    """Raise the appropriate exception for error HTTP status codes."""
    status = response.status_code
    try:
        body = response.json()
    except Exception:
        body = response.text[:500]

    if status == 401:
        raise AuthenticationError()
    if status == 403:
        raise AuthenticationError("Access forbidden. You may not have permission for this resource.")
    if status == 404:
        raise NotFoundError(response_body=body)
    if status == 429:
        retry_after = response.headers.get("Retry-After")
        msg = f"Rate limit exceeded. Retry after: {retry_after}" if retry_after else "Rate limit exceeded."
        raise RateLimitError(message=msg, retry_after=retry_after, response_body=body)
    if status >= 500:
        raise ServerError(
            message=f"Server error ({status})",
            status_code=status,
            response_body=body,
        )
    raise APIError(
        message=f"Request failed ({status})",
        status_code=status,
        response_body=body,
    )


def _parse_response(response: httpx.Response) -> Any:
    """Parse a successful HTTP response."""
    if response.status_code in (200, 201, 202):
        if not response.content:
            return {}
        try:
            return response.json()
        except Exception:
            return {"result": response.text}
    if response.status_code == 204:
        return {}
    _handle_error_response(response)


class SyncHTTPClient:
    """Synchronous HTTP client for Cekura API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
        max_retries: int = MAX_RETRIES,
        bearer_token: Optional[str] = None,
        client_source: str = "sdk",
    ) -> None:
        self.bearer_token = bearer_token
        self.api_key = api_key or os.environ.get("CEKURA_API_KEY", "")
        if not self.bearer_token and not self.api_key:
            raise AuthenticationError(
                "No credentials provided. Pass api_key= / bearer_token=, or set CEKURA_API_KEY."
            )
        self.base_url = (base_url or os.environ.get("CEKURA_API_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.max_retries = max_retries
        self._client = httpx.Client(
            headers=_build_headers(
                api_key=self.api_key,
                bearer_token=self.bearer_token,
                client_source=client_source,
            ),
            timeout=timeout,
            follow_redirects=True,
        )

    def request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Union[Dict[str, Any], List[Any]]] = None,
    ) -> Any:
        params = params or {}
        resolved_path, query_params = _resolve_path(path, params)
        url = f"{self.base_url}{resolved_path}"

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.request(
                    method=method,
                    url=url,
                    params=query_params or None,
                    json=json_body,
                )
                if response.status_code >= 500 and attempt < self.max_retries:
                    logger.warning(
                        f"API request {method} {resolved_path} failed (status {response.status_code}), "
                        f"retrying... (attempt {attempt + 1}/{self.max_retries + 1})"
                    )
                    time.sleep(RETRY_BACKOFF * (attempt + 1))
                    continue
                return _parse_response(response)
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    logger.warning(
                        f"API request {method} {resolved_path} error: {exc}, "
                        f"retrying... (attempt {attempt + 1}/{self.max_retries + 1})"
                    )
                    time.sleep(RETRY_BACKOFF * (attempt + 1))
                    continue
                logger.error(f"API request {method} {resolved_path} failed after {self.max_retries + 1} attempts: {exc}")
                raise CekuraError(f"Request failed after {self.max_retries + 1} attempts: {exc}") from exc

        raise CekuraError(f"Request failed: {last_exc}") from last_exc

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "SyncHTTPClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


class AsyncHTTPClient:
    """Asynchronous HTTP client for Cekura API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
        max_retries: int = MAX_RETRIES,
        bearer_token: Optional[str] = None,
        client_source: str = "sdk",
    ) -> None:
        self.bearer_token = bearer_token
        self.api_key = api_key or os.environ.get("CEKURA_API_KEY", "")
        if not self.bearer_token and not self.api_key:
            raise AuthenticationError(
                "No credentials provided. Pass api_key= / bearer_token=, or set CEKURA_API_KEY."
            )
        self.base_url = (base_url or os.environ.get("CEKURA_API_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.max_retries = max_retries
        self._client = httpx.AsyncClient(
            headers=_build_headers(
                api_key=self.api_key,
                bearer_token=self.bearer_token,
                client_source=client_source,
            ),
            timeout=timeout,
            follow_redirects=True,
        )

    async def request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Union[Dict[str, Any], List[Any]]] = None,
    ) -> Any:
        params = params or {}
        resolved_path, query_params = _resolve_path(path, params)
        url = f"{self.base_url}{resolved_path}"

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                response = await self._client.request(
                    method=method,
                    url=url,
                    params=query_params or None,
                    json=json_body,
                )
                if response.status_code >= 500 and attempt < self.max_retries:
                    import asyncio
                    logger.warning(
                        f"API request {method} {resolved_path} failed (status {response.status_code}), "
                        f"retrying... (attempt {attempt + 1}/{self.max_retries + 1})"
                    )
                    await asyncio.sleep(RETRY_BACKOFF * (attempt + 1))
                    continue
                return _parse_response(response)
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    import asyncio
                    logger.warning(
                        f"API request {method} {resolved_path} error: {exc}, "
                        f"retrying... (attempt {attempt + 1}/{self.max_retries + 1})"
                    )
                    await asyncio.sleep(RETRY_BACKOFF * (attempt + 1))
                    continue
                logger.error(f"API request {method} {resolved_path} failed after {self.max_retries + 1} attempts: {exc}")
                raise CekuraError(f"Request failed after {self.max_retries + 1} attempts: {exc}") from exc

        raise CekuraError(f"Request failed: {last_exc}") from last_exc

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "AsyncHTTPClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
