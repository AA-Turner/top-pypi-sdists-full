"""The HTTP code every built-in provider that streams over `httpx` runs around a model call.

A provider borrows a pooled client for the call (or uses, then closes, its own), opens the stream
with bounded retry and, when the host gives one, its credential, and normalizes the events its
subclass parses into the completion stream. Each subclass gives its wire: the path, the API error,
the key's header, and `_provider_events`, which builds the payload and parses the stream.
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Mapping
from contextvars import ContextVar
from functools import partial
from typing import Any, ClassVar

import httpx

from ...http import shown_origin
from ...http_pool import HttpRequestClient, HttpTransportPool
from ..credentials import ProviderCredentialSnapshot
from ..models import CompletionRequest, CompletionStreamItem
from ..provider import DescribedCompletionProvider
from ..retry import RetryConfig
from . import utils
from .host_credential import HostCredential, credential_headers, stream_http_status
from .stream_normalization import ProviderEvent, provider_events_to_completion_stream

# The pooled client the current call borrowed, with the provider that borrowed it, for the stream
# open: the credential replay calls the open again with the credential alone. Only that provider
# uses it, so a model call a host runs inside the open never sends to another provider's host.
_ACTIVE_POOLED_CLIENT: ContextVar[tuple["HttpStreamProvider", HttpRequestClient] | None] = (
    ContextVar("_http_stream_active_pooled_client", default=None)
)


class HttpStreamProvider(DescribedCompletionProvider, ABC):
    """A completion provider that streams one model call over HTTP."""

    # Names the provider's retry log event, such as `openai_stream_retry`.
    _LOG_NAME: ClassVar[str]
    # The `_meta` key that keeps the provider's own call id, or None for a wire without one.
    _CALL_ID_META_KEY: ClassVar[str | None]
    # Whether an empty text delta reaches the stream, as a reply that is only empty text needs.
    _KEEP_EMPTY_TEXT: ClassVar[bool] = False

    # Set by each subclass's constructor.
    _model: str
    _base_url: str
    _timeout: float
    _client: httpx.AsyncClient | None
    _owns_client: bool
    _http_transport_pool: HttpTransportPool | None
    _retry: RetryConfig
    # The host's credential replaces the key, and sends none when it holds none.
    _credentials: HostCredential | None = None

    @property
    def model(self) -> str:
        return self._model

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy-initialize the HTTP client on first access."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout),
                headers=self._client_headers(),
            )
        return self._client

    def _key_header(self) -> dict[str, str]:
        """The key's header on every request; none here, and none when the host's credential
        replaces it."""
        return {}

    def _client_headers(self) -> dict[str, str]:
        """The headers every request of this provider carries."""
        return {**self._key_header(), "Content-Type": "application/json"}

    def _host_token_header(self, token: str) -> dict[str, str]:
        """The header that carries a host credential's token."""
        return {"Authorization": f"Bearer {token}"}

    def _request_headers(self, payload: dict[str, Any]) -> dict[str, str]:
        """Headers that depend on one request's payload; a host credential's headers win."""
        del payload
        return {}

    def _auth(self) -> httpx.Auth | None:
        """What authorizes each attempt of this call's request, taken once per call; None when
        the client's headers carry the key."""
        return None

    @abstractmethod
    def _stream_path(self) -> str:
        """The path of the streaming endpoint, under the base URL."""

    @abstractmethod
    def _api_error(
        self, status_code: int, body: str, headers: Mapping[str, str]
    ) -> utils.StreamHTTPError:
        """The provider's error for a refused stream open."""

    def _status_of(self, error: BaseException) -> int | None:
        """The HTTP status a stream open failed with, as the credential replay reads it."""
        return stream_http_status(error)

    @abstractmethod
    def _provider_events(
        self, request: CompletionRequest, *, http_client: HttpRequestClient | None = None
    ) -> AsyncIterator[ProviderEvent]:
        """Build the request's payload, open the stream with `_open_stream_on`, and parse it."""

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        return self._complete_and_close(request)

    async def _complete_and_close(
        self, request: CompletionRequest
    ) -> AsyncIterator[CompletionStreamItem]:
        if self._client is None and self._http_transport_pool is not None:
            async with (
                self._http_transport_pool.borrow_client(
                    pool_class="completion",
                    base_url=self._base_url,
                    timeout=httpx.Timeout(self._timeout),
                    headers=self._client_headers(),
                ) as pooled_client,
                utils.aclosing_iter(
                    self._stream_items(request, http_client=pooled_client)
                ) as items,
            ):
                async for item in items:
                    yield item
            return
        try:
            async with utils.aclosing_iter(self._stream_items(request)) as items:
                async for item in items:
                    yield item
        finally:
            if self._owns_client and self._client is not None:
                client = self._client
                self._client = None
                await client.aclose()

    async def _stream_items(
        self,
        request: CompletionRequest,
        *,
        http_client: HttpRequestClient | None = None,
    ) -> AsyncIterator[CompletionStreamItem]:
        try:
            async with (
                utils.aclosing_iter(
                    self._provider_events(request, http_client=http_client)
                ) as events,
                utils.aclosing_iter(
                    provider_events_to_completion_stream(
                        events,
                        action_id=request.action_id,
                        history=request.messages,
                        provider_call_id_key=self._CALL_ID_META_KEY,
                        keep_empty_text=self._KEEP_EMPTY_TEXT,
                    )
                ) as stream_items,
            ):
                async for item in stream_items:
                    yield item
        except utils.PROVIDER_ERRORS as error:
            raise utils.completion_error_from_provider_error(
                error, model=self.model, route_origin=shown_origin(self._base_url)
            ) from error

    async def _open_stream_on(
        self, payload: dict[str, Any], http_client: HttpRequestClient | None
    ) -> httpx.Response:
        """Open the stream on the call's pooled client, when it borrowed one."""
        token = _ACTIVE_POOLED_CLIENT.set((self, http_client)) if http_client is not None else None
        try:
            return await self._open_stream(payload)
        finally:
            if token is not None:
                _ACTIVE_POOLED_CLIENT.reset(token)

    async def _open_stream(self, payload: dict[str, Any]) -> httpx.Response:
        """Open the streaming response, with the host's credential when it passes one."""
        attempts = partial(self._open_stream_attempts, payload)
        if self._credentials is None:
            return await attempts(None)
        return await self._credentials.open_with_replay(attempts, self._status_of)

    async def _open_stream_attempts(
        self, payload: dict[str, Any], credential: ProviderCredentialSnapshot | None
    ) -> httpx.Response:
        """Open the streaming response with bounded retry."""
        active = _ACTIVE_POOLED_CLIENT.get()
        active_client = active[1] if active is not None and active[0] is self else self.client
        auth = self._auth()
        host_headers = credential_headers(credential, self._host_token_header)
        # A header the host's credential sets, in any case, replaces the request's own.
        host_names = {name.lower() for name in host_headers}
        request_headers = {
            name: value
            for name, value in self._request_headers(payload).items()
            if name.lower() not in host_names
        } | host_headers
        async for attempt in utils.build_stream_open_retrying(
            config=self._retry, log_event=f"{self._LOG_NAME}_stream_retry", model=self.model
        ):
            with attempt:
                request = active_client.build_request(
                    "POST",
                    self._stream_path(),
                    json=payload,
                    headers=request_headers,
                    timeout=utils.stream_http_timeout(self._timeout),
                )
                response = await active_client.send(
                    request,
                    # Without a provider auth, the client's own default auth applies.
                    auth=httpx.USE_CLIENT_DEFAULT if auth is None else auth,
                    stream=True,
                )
                if response.is_success:
                    return response

                body = (await response.aread()).decode("utf-8", errors="replace")
                headers = dict(response.headers)
                await response.aclose()
                raise self._api_error(response.status_code, body, headers)

        msg = "stream retry loop exited without returning or raising"
        raise RuntimeError(msg)


__all__ = ["HttpStreamProvider"]
