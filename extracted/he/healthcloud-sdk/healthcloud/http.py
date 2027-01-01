from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

import httpx

from ._problem_details import project_http_failure
from .config import Environment, ServiceName, join_service_url, normalize_base_url, resolve_base_url
from .errors import HealthCloudHTTPError, HealthCloudNetworkError


class APIClient:
    def __init__(
        self,
        environment: Environment,
        service: ServiceName,
        access_token: str | None = None,
        timeout: float = 30.0,
        base_url_override: str | None = None,
    ):
        self.environment = environment
        self.service = service
        default_url = resolve_base_url(environment, service)
        self.base_url = normalize_base_url(base_url_override if base_url_override is not None else default_url)
        self.access_token = access_token
        self._client = httpx.Client(timeout=timeout, verify=True, follow_redirects=False)

    def set_access_token(self, token: str | None) -> None:
        self.access_token = token

    def close(self) -> None:
        self._client.close()

    def _headers(self, auth: bool = True, headers: Mapping[str, str] | None = None) -> dict[str, str]:
        out = {"Accept": "application/json"}
        if headers:
            out.update(dict(headers))
        if auth and self.access_token:
            out["Authorization"] = f"Bearer {self.access_token}"
        return out

    def request(
        self,
        method: str,
        path: str,
        *,
        auth: bool = True,
        params: Mapping[str, Any] | None = None,
        json: Any | None = None,
        headers: Mapping[str, str] | None = None,
        text: bool = False,
        binary: bool = False,
        files: Any | None = None,
        data: Any | None = None,
    ) -> Any:
        """
        Raises
        ------
        HealthCloudHTTPError
            On HTTP 4xx or 5xx responses. ``parsed_body`` contains the status
            and approved fields, with optional safe HTTP metadata.
        HealthCloudNetworkError
            On transport-level failures: DNS resolution errors, connection
            refused, or request timeouts. For writes, these failures do not establish whether the service
            committed the request. Reconcile the original operation key before
            proceeding; do not treat a timeout as proof of no effect.
        ValueError
            When ``text=True`` and the 2xx body is not valid UTF-8; the body is
            never decoded leniently, and when ``text`` and ``binary`` are both
            requested (one answer has one body).

        ``binary=True`` returns the answer's raw ``bytes`` instead of decoding
        or parsing them, so an arbitrary media type (a file download) survives
        byte-for-byte. It returns ``bytes`` for every accepted answer, empty
        ``b""`` included: an empty body is a zero-byte answer, and only the
        caller knows whether that is a legitimately empty file. It is never
        ``None``, so a caller can never mistake a body-less answer for a parsed
        null. A non-2xx status raises exactly like the other modes (a redirect
        page is never returned as content). Existing callers are unaffected:
        the flag defaults to ``False``.

        ``files``/``data`` are forwarded unchanged for the few multipart
        endpoints (AMS session attachments). They default to ``None`` — httpx
        then sends exactly the JSON request it sent before, so every existing
        caller's wire bytes are unchanged.
        """
        if text and binary:
            raise ValueError("text and binary responses are mutually exclusive")
        url = join_service_url(self.base_url, path)
        try:
            resp = self._client.request(
                method,
                url,
                params=params,
                json=json,
                headers=self._headers(auth, headers),
                files=files,
                data=data,
            )
        except httpx.TimeoutException as exc:
            raise HealthCloudNetworkError(f"Request timed out: {method} {url}", cause=exc) from exc
        except httpx.ConnectError as exc:
            raise HealthCloudNetworkError(f"Connection error: {method} {url}", cause=exc) from exc
        except httpx.TransportError as exc:
            raise HealthCloudNetworkError(f"Transport error: {method} {url}", cause=exc) from exc

        self._raise_for_status(resp, method, path, require_success=text or binary)
        if text:
            # Strict UTF-8 over the raw bytes, ignoring any declared charset, so callers
            # that re-encode get the server's bytes back or nothing at all.
            try:
                return resp.content.decode("utf-8")
            except UnicodeDecodeError:
                raise ValueError("response body is not valid UTF-8 text") from None
        if binary:
            # Raw bytes, never decoded: a download's media type is the server's own.
            return resp.content
        if not resp.content:
            return None
        try:
            return resp.json()
        except Exception:
            return resp.text

    @contextmanager
    def stream_bytes(
        self,
        method: str,
        path: str,
        *,
        auth: bool = True,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Iterator[Iterator[bytes]]:
        """Yield a bounded byte iterator; consume it inside the context.

        The response closes on completion, early exit, or failure; the SDK still
        owns the client. Content decoding matches ``binary=True`` (for example,
        gzip is decompressed), without text decoding or buffering a successful
        body. HTTP errors carry the same safe projection as buffered calls. Network
        failures during either opening or reading use HealthCloudNetworkError.
        """
        url = join_service_url(self.base_url, path)
        try:
            with self._client.stream(method, url, params=params, headers=self._headers(auth, headers)) as resp:
                self._raise_for_status(resp, method, path, require_success=True)
                yield resp.iter_bytes(chunk_size=65536)
        except httpx.TimeoutException as exc:
            raise HealthCloudNetworkError(f"Request timed out: {method} {url}", cause=exc) from exc
        except httpx.ConnectError as exc:
            raise HealthCloudNetworkError(f"Connection error: {method} {url}", cause=exc) from exc
        except httpx.TransportError as exc:
            raise HealthCloudNetworkError(f"Transport error: {method} {url}", cause=exc) from exc

    def _raise_for_status(self, resp: httpx.Response, method: str, path: str, *, require_success: bool) -> None:
        if 300 <= resp.status_code < 400:
            # Do not expose redirect Location/body: either can contain credentials.
            raise HealthCloudHTTPError(resp.status_code, "Service redirects are not allowed")
        if resp.status_code >= 400 or (require_success and not resp.is_success):
            try:
                content = resp.read()
            except (
                httpx.RequestError,
                httpx.StreamError,  # The response stream could not be read.
            ):
                # A known HTTP failure keeps its status if its body cannot be read.
                content = b""
            request_path = (
                httpx.URL(f"https://sdk.invalid/{path.lstrip('/')}").raw_path.split(b"?", 1)[0].decode("ascii")
            )
            projection, metadata = project_http_failure(
                resp.status_code, resp.headers, content, self.service, method.upper(), request_path
            )
            raise HealthCloudHTTPError(
                resp.status_code, f"HTTP {resp.status_code}", None, projection, metadata=metadata
            )

    def get(self, path: str, **kwargs: Any) -> Any:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> Any:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> Any:
        return self.request("PUT", path, **kwargs)

    def patch(self, path: str, **kwargs: Any) -> Any:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> Any:
        return self.request("DELETE", path, **kwargs)
