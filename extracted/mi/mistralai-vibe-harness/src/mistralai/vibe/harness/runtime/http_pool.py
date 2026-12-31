"""Process-shared HTTP transport pool with per-call credential and cookie isolation."""

from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from types import ModuleType
from typing import Annotated, Any

import httpx
from pydantic import ConfigDict, Field

from ._http_pool_core import (
    CoreHttpTransportPool,
    HttpPoolSettings,
    HttpRequestClient,
    PoolClass,
    ScopedAsyncClient,
    borrowed_transport_for,
    unused_sync_client,
    wrap_stream_for_keepalive,
)
from .http import (
    ClientCertificate,
    build_ssl_context,
    egress_proxy_transport,
    env_proxy_transport,
    keepalive_socket_options,
    proxy_settings,
    ssl_cache_key,
)
from .model import RuntimeModel


class HttpTransportPoolPolicy(RuntimeModel):
    """Typed operational policy for the process-shared HTTP transport pool."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_transports: Annotated[int, Field(ge=1)] = 8
    max_connections: Annotated[int, Field(ge=1)] | None = None
    max_keepalive_connections: Annotated[int, Field(ge=0)] = 20
    keepalive_expiry_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 30.0
    pool_acquire_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = 10.0
    system_proxies_ttl_seconds: Annotated[float, Field(ge=0, allow_inf_nan=False)] = 60.0
    keepalive_idle_seconds: Annotated[int, Field(ge=1)] = 30
    keepalive_interval_seconds: Annotated[int, Field(ge=1)] = 10
    keepalive_probes: Annotated[int, Field(ge=1)] = 3
    stream_tail_drain_max_bytes: Annotated[int, Field(ge=0)] = 1024
    stream_tail_drain_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 0.05

    def to_settings(self) -> HttpPoolSettings:
        return HttpPoolSettings(
            max_transports=self.max_transports,
            max_connections=self.max_connections,
            max_keepalive_connections=self.max_keepalive_connections,
            keepalive_expiry_seconds=self.keepalive_expiry_seconds,
            pool_acquire_timeout_seconds=self.pool_acquire_timeout_seconds,
            stream_tail_drain_max_bytes=self.stream_tail_drain_max_bytes,
            stream_tail_drain_timeout_seconds=self.stream_tail_drain_timeout_seconds,
        )


DEFAULT_HTTP_TRANSPORT_POOL_POLICY = HttpTransportPoolPolicy()
UNUSED_SYNC_HTTP_CLIENT: httpx.Client = unused_sync_client(httpx)


@dataclass(frozen=True, slots=True)
class HttpTlsConfig:
    """TLS trust-store and optional mTLS client certificate selection."""

    use_system_trust_store: bool = False
    client_certificate: ClientCertificate | None = None


def _wrap_stream_for_keepalive(
    http_module: ModuleType, stream: Any, policy: HttpTransportPoolPolicy
) -> Any:
    return wrap_stream_for_keepalive(http_module, stream, policy.to_settings())


def _build_transport(
    *,
    http_module: ModuleType,
    proxies: Mapping[str, str],
    verify: Any,
    limits: Any,
    policy: HttpTransportPoolPolicy,
    egress_proxy_url: str | None = None,
) -> Any:
    socket_options = keepalive_socket_options(
        idle_seconds=policy.keepalive_idle_seconds,
        interval_seconds=policy.keepalive_interval_seconds,
        probes=policy.keepalive_probes,
    )
    if egress_proxy_url is not None:
        return egress_proxy_transport(
            http_module,
            proxy_url=egress_proxy_url,
            verify=verify,
            limits=limits,
            socket_options=socket_options,
        )
    return env_proxy_transport(
        http_module=http_module,
        proxies=proxies,
        verify=verify,
        limits=limits,
        socket_options=socket_options,
    )


class HttpTransportPool:
    """Bounded LRU pool of HTTP transports keyed by library, class, TLS, proxy, and limits."""

    def __init__(
        self,
        *,
        policy: HttpTransportPoolPolicy = DEFAULT_HTTP_TRANSPORT_POOL_POLICY,
        tls: HttpTlsConfig | None = None,
        tls_provider: Callable[[], HttpTlsConfig] | None = None,
        closed: bool = False,
    ) -> None:
        self._policy = policy
        self._settings = policy.to_settings()
        self._tls = tls or HttpTlsConfig()
        self._tls_provider = tls_provider
        self._core = CoreHttpTransportPool(self._settings, closed=closed)

    @property
    def policy(self) -> HttpTransportPoolPolicy:
        return self._policy

    @property
    def is_closed(self) -> bool:
        return self._core.is_closed

    @property
    def _entries(self) -> Any:
        return self._core._entries

    def _effective_tls(self, tls: HttpTlsConfig | None) -> HttpTlsConfig:
        if tls is not None:
            return tls
        if self._tls_provider is not None:
            return self._tls_provider()
        return self._tls

    @asynccontextmanager
    async def borrow_transport(
        self,
        *,
        pool_class: PoolClass = "completion",
        tls: HttpTlsConfig | None = None,
        http_module: ModuleType = httpx,
        egress_proxy_url: str | None = None,
    ) -> AsyncIterator[Any]:
        effective_tls = self._effective_tls(tls)
        entry, owned = await self._core.acquire(
            http_module=http_module,
            pool_class=pool_class,
            ssl_key=ssl_cache_key(
                use_system_trust_store=effective_tls.use_system_trust_store,
                client_certificate=effective_tls.client_certificate,
            ),
            build_ssl=partial(
                build_ssl_context,
                use_system_trust_store=effective_tls.use_system_trust_store,
                client_certificate=effective_tls.client_certificate,
            ),
            read_proxies=partial(
                proxy_settings, ttl_seconds=self._policy.system_proxies_ttl_seconds
            ),
            build_transport=lambda proxies, verify, limits: _build_transport(
                http_module=http_module,
                proxies=proxies,
                verify=verify,
                limits=limits,
                policy=self._policy,
                egress_proxy_url=egress_proxy_url,
            ),
            with_client=False,
            egress_proxy_url=egress_proxy_url,
        )
        try:
            yield borrowed_transport_for(http_module, entry.transport, self._settings)
        finally:
            await self._core.release(entry, owned=owned)

    @asynccontextmanager
    async def borrow_client(
        self,
        *,
        pool_class: PoolClass = "completion",
        tls: HttpTlsConfig | None = None,
        base_url: str = "",
        timeout: Any = None,
        follow_redirects: bool = False,
        headers: Mapping[str, str] | None = None,
        transform_request: Callable[[Any], Any] | None = None,
        http_module: ModuleType = httpx,
        egress_proxy_url: str | None = None,
    ) -> AsyncIterator[ScopedAsyncClient]:
        effective_tls = self._effective_tls(tls)
        entry, owned = await self._core.acquire(
            http_module=http_module,
            pool_class=pool_class,
            ssl_key=ssl_cache_key(
                use_system_trust_store=effective_tls.use_system_trust_store,
                client_certificate=effective_tls.client_certificate,
            ),
            build_ssl=partial(
                build_ssl_context,
                use_system_trust_store=effective_tls.use_system_trust_store,
                client_certificate=effective_tls.client_certificate,
            ),
            read_proxies=partial(
                proxy_settings, ttl_seconds=self._policy.system_proxies_ttl_seconds
            ),
            build_transport=lambda proxies, verify, limits: _build_transport(
                http_module=http_module,
                proxies=proxies,
                verify=verify,
                limits=limits,
                policy=self._policy,
                egress_proxy_url=egress_proxy_url,
            ),
            with_client=True,
            egress_proxy_url=egress_proxy_url,
        )
        assert entry.client is not None
        scoped: ScopedAsyncClient | None = None
        try:
            scoped = ScopedAsyncClient(
                entry.client,
                http_module=http_module,
                base_url=base_url,
                timeout=timeout,
                follow_redirects=follow_redirects,
                headers=headers,
                transform_request=transform_request,
                pool_acquire_timeout_seconds=self._policy.pool_acquire_timeout_seconds,
            )
            yield scoped
        finally:
            if scoped is not None:
                await scoped.aclose()
            await self._core.release(entry, owned=owned)

    async def aclose(self) -> None:
        await self._core.aclose()


__all__ = [
    "DEFAULT_HTTP_TRANSPORT_POOL_POLICY",
    "UNUSED_SYNC_HTTP_CLIENT",
    "HttpRequestClient",
    "HttpTlsConfig",
    "HttpTransportPool",
    "HttpTransportPoolPolicy",
    "PoolClass",
    "ScopedAsyncClient",
]
