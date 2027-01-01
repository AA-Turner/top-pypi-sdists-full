"""Bound HTTPX clients for managed or explicitly authenticated ontology access."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import unquote

import httpx

from segmentstream._ontology_credentials import (
    OntologyCredentials,
    OntologyCredentialsProvider,
    bearer_value,
    ontology_url,
)
from segmentstream._runtime_context import RuntimeContextError


@dataclass(frozen=True, repr=False)
class _ApiKeyProvider:
    credentials: OntologyCredentials

    def get_ontology_credentials(self) -> OntologyCredentials:
        return self.credentials


class Ontology:
    """Ontology handle with explicit credentials for external or local use.

    In a pipeline run on SegmentStream (a managed run, or a step of the deployed
    SegmentStream engine), use ``segmentstream.get_ontology()`` for the workspace's own
    ontology instead. This constructor deliberately reads no environment credentials or
    default grant.
    """

    def __init__(self, *, ontology_url: str, api_key: str) -> None:
        self._provider: OntologyCredentialsProvider = _ApiKeyProvider(
            OntologyCredentials(_normalize_url(ontology_url), bearer_value(api_key))
        )

    @classmethod
    def _managed(cls, provider: OntologyCredentialsProvider) -> Ontology:
        result = cls.__new__(cls)
        result._provider = provider
        return result

    def get_http_client(self) -> httpx.Client:
        """Return a standard HTTPX client with run credentials refreshed on requests."""
        base_url = self._provider.get_ontology_credentials().ontology_url
        return httpx.Client(
            base_url=base_url,
            transport=_OntologyTransport(base_url, self._provider),
            timeout=285,
            follow_redirects=False,
            trust_env=False,
        )

    def get_async_http_client(self) -> httpx.AsyncClient:
        """Return an asynchronous HTTPX client sharing the same credential cache."""
        base_url = self._provider.get_ontology_credentials().ontology_url
        return httpx.AsyncClient(
            base_url=base_url,
            transport=_AsyncOntologyTransport(base_url, self._provider),
            timeout=285,
            follow_redirects=False,
            trust_env=False,
        )


def _normalize_url(value: str) -> str:
    return ontology_url(value)


def _check_target(request: httpx.Request, base_url: str) -> None:
    base = httpx.URL(base_url)
    path = unquote(request.url.path)
    if (
        (request.url.scheme, request.url.host, request.url.port)
        != (base.scheme, base.host, base.port)
        or request.url.userinfo
        or not path.startswith(unquote(base.path))
        or "\\" in path
        or any(segment in {".", ".."} for segment in path.split("/"))
        or re.search(r"%(?:2e|2f|5c|25)", path, re.IGNORECASE)
        or request.headers.get("host") != request.url.netloc.decode("ascii")
    ):
        raise ValueError("Ontology requests must stay within the configured origin and path.")


def _authenticated_request(
    request: httpx.Request, base_url: str, credentials: OntologyCredentials
) -> httpx.Request:
    if credentials.ontology_url != base_url:
        raise RuntimeContextError("The ontology URL changed; create a new ontology HTTP client.")
    if credentials.expires_at is not None and credentials.expires_at <= datetime.now(UTC):
        raise RuntimeContextError("SegmentStream ontology credential has expired.")
    headers = httpx.Headers(request.headers)
    headers.pop("proxy-authorization", None)
    headers["Authorization"] = f"Bearer {credentials.access_token}"
    # The caller's request and client headers retain no managed credential.
    return httpx.Request(
        request.method,
        request.url,
        headers=headers,
        stream=request.stream,
        extensions=request.extensions,
    )


class _OntologyTransport(httpx.BaseTransport):
    def __init__(self, base_url: str, provider: OntologyCredentialsProvider) -> None:
        self._base_url = base_url
        self._provider = provider
        self._inner = httpx.HTTPTransport(trust_env=False, retries=0)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        _check_target(request, self._base_url)
        credentials = self._provider.get_ontology_credentials()
        return self._inner.handle_request(
            _authenticated_request(request, self._base_url, credentials)
        )

    def close(self) -> None:
        self._inner.close()


class _AsyncOntologyTransport(httpx.AsyncBaseTransport):
    def __init__(self, base_url: str, provider: OntologyCredentialsProvider) -> None:
        self._base_url = base_url
        self._provider = provider
        self._inner = httpx.AsyncHTTPTransport(trust_env=False, retries=0)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        _check_target(request, self._base_url)
        credentials = await asyncio.to_thread(self._provider.get_ontology_credentials)
        return await self._inner.handle_async_request(
            _authenticated_request(request, self._base_url, credentials)
        )

    async def aclose(self) -> None:
        await self._inner.aclose()
