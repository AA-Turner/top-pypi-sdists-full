"""Standard HTTPX clients routed through the SegmentStream execution transport."""

from __future__ import annotations

import asyncio
import base64
import weakref
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import httpx

from segmentstream import _proxy_http

if TYPE_CHECKING:
    from segmentstream._credential_provider import ExecutionCredentialsProvider
    from segmentstream.connections._evaluation_client import EvaluationClient
    from segmentstream.connections._ga4_bigquery import Ga4BigQueryClient

_MAX_BODY_BYTES = 2 * 1024 * 1024
_TRANSPORT_HEADERS = {
    "host",
    "connection",
    "accept-encoding",
    "content-length",
    "transfer-encoding",
}


@dataclass(frozen=True, slots=True)
class Connection:
    """A connection handle. Provider credentials remain in the backend."""

    key: str
    _provider: ExecutionCredentialsProvider = field(repr=False)

    def ga4_bigquery_client(self, context: Any) -> Ga4BigQueryClient:
        """Return the limited GA4 query client for this run and model."""
        from segmentstream._deployment_credentials import DeploymentCredentialsProvider
        from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider
        from segmentstream._runtime_context import RuntimeContextError
        from segmentstream.connections._ga4_bigquery import Ga4BigQueryClient

        if not isinstance(
            self._provider, (ManagedExecutionCredentialsProvider, DeploymentCredentialsProvider)
        ):
            raise RuntimeContextError("GA4 BigQuery queries require a deployed model run.")
        return Ga4BigQueryClient(self.key, context, self._provider)

    def evaluation_client(self) -> EvaluationClient:
        """Return the evaluation client for this run's evaluation connection: in a managed run,
        or in a step of the deployed SegmentStream engine."""
        from segmentstream._deployment_credentials import DeploymentCredentialsProvider
        from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider
        from segmentstream._runtime_context import _PIPELINE_RUNS, RuntimeContextError
        from segmentstream.connections._evaluation_client import EvaluationClient

        if isinstance(self._provider, DeploymentCredentialsProvider):
            # The client keeps the step's journal bound here, for a call from another thread.
            return EvaluationClient(self.key, self._provider.evaluations())
        if not isinstance(self._provider, ManagedExecutionCredentialsProvider):
            raise RuntimeContextError(f"Evaluations are available only in {_PIPELINE_RUNS}.")
        return EvaluationClient(self.key, self._provider)

    def get_http_client(self, *, api: str | None = None) -> httpx.Client:
        name, base_url = self._api(api)
        return httpx.Client(
            base_url=base_url,
            transport=_ConnectionTransport(self.key, name, base_url, self._provider),
            timeout=285,
            follow_redirects=False,
            trust_env=False,
        )

    def get_async_http_client(self, *, api: str | None = None) -> httpx.AsyncClient:
        name, base_url = self._api(api)
        return httpx.AsyncClient(
            base_url=base_url,
            transport=_AsyncConnectionTransport(self.key, name, base_url, self._provider),
            timeout=285,
            follow_redirects=False,
            trust_env=False,
        )

    def _api(self, name: str | None) -> tuple[str, str]:
        config = self._provider.get_connection_configuration(self.key)
        selected = name or config.default_api
        if selected is None and len(config.apis) == 1:
            selected = next(iter(config.apis))
        if selected not in config.apis:
            raise ValueError("Select a declared HTTP API with api=, or declare default_api.")
        assert selected is not None
        return selected, config.apis[selected]


class _ConnectionTransport(httpx.BaseTransport):
    def __init__(
        self, key: str, api: str, base_url: str, provider: ExecutionCredentialsProvider
    ) -> None:
        self._key = key
        self._api = api
        self._base_url = httpx.URL(base_url)
        self._provider = provider
        self._responses: weakref.WeakSet[httpx.Response] = weakref.WeakSet()

    def close(self) -> None:
        for response in list(self._responses):
            response.close()
        self._responses.clear()

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        assert isinstance(request.stream, httpx.SyncByteStream)
        content = bytearray()
        for chunk in request.stream:
            if len(content) + len(chunk) > _MAX_BODY_BYTES:
                raise ValueError("HTTP request body exceeds the limit.")
            content.extend(chunk)
        return self._send(request, bytes(content))

    def _send(self, request: httpx.Request, content: bytes) -> httpx.Response:
        payload, timeout_seconds = self._payload(request, content)
        url, headers = self._provider.get_connection_request(self._key)
        response = _proxy_http.open_proxy(url, headers, payload, timeout_seconds=timeout_seconds)
        self._responses.add(response)
        return response

    def _payload(self, request: httpx.Request, content: bytes) -> tuple[dict[str, object], float]:
        base = self._base_url
        if (
            (request.url.scheme, request.url.host, request.url.port)
            != (base.scheme, base.host, base.port)
            or not request.url.raw_path.startswith(base.raw_path)
            or request.url.userinfo
            or len(content) > _MAX_BODY_BYTES
        ):
            raise ValueError("Request must stay within the declared HTTP API and body limit.")
        headers = [
            (name, value)
            for name, value in request.headers.multi_items()
            if name.lower() not in _TRANSPORT_HEADERS
        ]
        read_timeout = request.extensions.get("timeout", {}).get("read")
        timeout_seconds = min(285.0, float(read_timeout)) if read_timeout is not None else 285.0
        return (
            {
                "api": self._api,
                "method": request.method,
                "path": "/" + request.url.raw_path[len(base.raw_path) :].decode("ascii"),
                "headers": headers,
                "body": base64.b64encode(content).decode("ascii"),
            },
            timeout_seconds,
        )


class _AsyncConnectionTransport(httpx.AsyncBaseTransport):
    def __init__(
        self, key: str, api: str, base_url: str, provider: ExecutionCredentialsProvider
    ) -> None:
        self._sync = _ConnectionTransport(key, api, base_url, provider)
        self._responses: weakref.WeakSet[httpx.Response] = weakref.WeakSet()

    async def aclose(self) -> None:
        for response in list(self._responses):
            await response.aclose()
        self._responses.clear()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        assert isinstance(request.stream, httpx.AsyncByteStream)
        content = bytearray()
        async for chunk in request.stream:
            if len(content) + len(chunk) > _MAX_BODY_BYTES:
                raise ValueError("HTTP request body exceeds the limit.")
            content.extend(chunk)
        payload, timeout = self._sync._payload(request, bytes(content))
        # Credential metadata/identity resolution is synchronous; response I/O is
        # native async so cancellation never leaves a blocked reader thread.
        url, headers = await asyncio.to_thread(
            self._sync._provider.get_connection_request, self._sync._key
        )
        response = await _proxy_http.open_async_proxy(
            url, headers, payload, timeout_seconds=timeout
        )
        self._responses.add(response)
        return response
