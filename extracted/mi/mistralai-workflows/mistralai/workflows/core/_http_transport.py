import functools
import os
import ssl
from collections.abc import Iterable
from typing import Any, Callable, cast

import httpx
from httpx._utils import get_environment_proxies

from mistralai.workflows._mistral_http import HttpBackend
from mistralai.workflows.core.config.config import HttpRoute, config


def sync_client_options(http: HttpBackend = httpx) -> dict[str, Any]:
    """An `http2=True` client built with these options speaks HTTP/1.1: give it its own SSL context.

    Clients verifying with the default trust store share one SSL context, which offers HTTP/1.1 only.
    """
    transport = sync_transport(http)
    return {
        # httpx only reads the client-level `verify` when it builds the default transport itself.
        "verify": verify(http=http) if transport is None else True,
        "transport": transport,
        "mounts": sync_mounts(http),
        "limits": limits(http),
    }


def async_client_options(http: HttpBackend = httpx) -> dict[str, Any]:
    """An `http2=True` client built with these options speaks HTTP/1.1: give it its own SSL context.

    Clients verifying with the default trust store share one SSL context, which offers HTTP/1.1 only.
    """
    transport = async_transport(http)
    return {
        "verify": verify(http=http) if transport is None else True,
        "transport": transport,
        "mounts": async_mounts(http),
        "limits": limits(http),
    }


def verify(route: HttpRoute | None = None, *, http: HttpBackend) -> ssl.SSLContext | bool:
    verifies = config.http.route_verify(route)
    client_identity = config.common.mtls_client_identity
    if client_identity is None and not (verifies and config.common.ca_bundle):
        return (_default_ssl_context(http) or True) if verifies else False
    context = _verifying_ssl_context(http) if verifies else httpx.create_ssl_context(verify=False)
    if client_identity is not None:
        context.load_cert_chain(*client_identity)
    return context


@functools.cache
def _default_ssl_context(http: HttpBackend) -> ssl.SSLContext | None:
    # Building a context loads the whole trust store (~15-20 ms of CPU, on the event loop for an async
    # client), so every client verifying with the default trust store shares one per process. The cache
    # is per library: httpx trusts certifi's bundle, httpx2 the system store.
    context = http.create_ssl_context()
    if not _is_stdlib_ssl_context(context):
        # httpx2 returns a truststore.SSLContext unless SSL_CERT_FILE or SSL_CERT_DIR is set, and so does
        # httpx after truststore.inject_into_ssl(). On macOS and Windows, truststore before 0.10.5 turns
        # verification off on it around each handshake and restores it with no lock: two concurrent
        # handshakes on a shared one can leave verification off for every client. Such a context is not
        # shared: each client builds its own, as before.
        return None
    context.set_alpn_protocols(["http/1.1"])
    # httpcore sets the ALPN protocols on the context again at every connection. That frees the buffer
    # a handshake in another thread may be copying, a use-after-free that can crash the process
    # (https://github.com/python/cpython/issues/141012), and an http2=True client would change them for
    # every client sharing the context. So they are set once, above, and later calls do nothing.
    context.set_alpn_protocols = _keep_alpn_protocols  # type: ignore[method-assign]
    return context


def _is_stdlib_ssl_context(context: ssl.SSLContext) -> bool:
    # Not `type(context) is ssl.SSLContext`: truststore.inject_into_ssl() replaces `ssl.SSLContext` with
    # its own class, before or after this module is imported.
    context_type = type(context)
    return context_type.__module__ == "ssl" and context_type.__qualname__ == "SSLContext"


def _keep_alpn_protocols(alpn_protocols: Iterable[str]) -> None:
    """Leave the shared context's ALPN protocols as they were set when it was built."""


def _verifying_ssl_context(http: HttpBackend) -> ssl.SSLContext:
    ca_bundle = config.common.ca_bundle
    if ca_bundle is None:
        return http.create_ssl_context()
    if os.path.isdir(ca_bundle):
        return ssl.create_default_context(capath=ca_bundle)
    return ssl.create_default_context(cafile=ca_bundle)


def limits(http: HttpBackend = httpx) -> httpx.Limits:
    return http.Limits(
        max_connections=config.http.max_connections,
        max_keepalive_connections=config.http.max_keepalive_connections,
    )


def pool_wait_cap(is_async: bool) -> Callable[[httpx.Request], Any] | None:
    """A request hook that caps the wait for a pooled connection at `pool_timeout`, or None if unset.

    It sets only the `pool` timeout, and at request time: a per-request timeout (the SDKs' `timeout_ms`)
    replaces the client's whole timeout, so a client-level pool timeout would not survive it.
    """
    pool_timeout = config.http.pool_timeout
    if pool_timeout is None:
        return None

    def cap(request: httpx.Request) -> None:
        timeouts = dict(request.extensions.get("timeout", {}))
        current = timeouts.get("pool")
        timeouts["pool"] = pool_timeout if current is None else min(current, pool_timeout)
        request.extensions["timeout"] = timeouts

    async def cap_async(request: httpx.Request) -> None:
        cap(request)

    return cap_async if is_async else cap


def sync_transport(http: HttpBackend = httpx) -> httpx.BaseTransport | None:
    if config.http.transport_factory is not None:
        return cast(httpx.BaseTransport, config.http.transport_factory(http.Client))
    if not _needs_transport():
        return None
    return _sync_http_transport(proxy=config.http.proxy, verify=verify(http=http), http=http)


def async_transport(http: HttpBackend = httpx) -> httpx.AsyncBaseTransport | None:
    if config.http.transport_factory is not None:
        return cast(httpx.AsyncBaseTransport, config.http.transport_factory(http.AsyncClient))
    if not _needs_transport():
        return None
    return _async_http_transport(proxy=config.http.proxy, verify=verify(http=http), http=http)


def sync_mounts(http: HttpBackend = httpx) -> dict[str, httpx.BaseTransport | None] | None:
    return _mounts(lambda **kwargs: _sync_http_transport(http=http, **kwargs), http)


def async_mounts(http: HttpBackend = httpx) -> dict[str, httpx.AsyncBaseTransport | None] | None:
    return _mounts(lambda **kwargs: _async_http_transport(http=http, **kwargs), http)


def _mounts(make_transport: Callable[..., Any], http: HttpBackend) -> dict[str, Any] | None:
    if config.http.routes:
        return {
            pattern: make_transport(proxy=config.http.route_proxy(route), verify=verify(route, http=http))
            for pattern, route in config.http.routes.items()
        }
    if _needs_transport() and not _sdk_resolves_proxies():
        resolved_verify = verify(http=http)
        return {
            pattern: None if url is None else make_transport(proxy=url, verify=resolved_verify)
            for pattern, url in get_environment_proxies().items()
        }
    return None


def _needs_transport() -> bool:
    return bool(config.http.proxy or config.http.routes or config.http.retries)


def _sdk_resolves_proxies() -> bool:
    return bool(config.http.proxy or config.http.routes or config.http.transport_factory)


def _sync_http_transport(
    *, proxy: str | None, verify: ssl.SSLContext | bool, http: HttpBackend = httpx
) -> httpx.HTTPTransport:
    return http.HTTPTransport(**_transport_kwargs(proxy=proxy, verify=verify, http=http))


def _async_http_transport(
    *, proxy: str | None, verify: ssl.SSLContext | bool, http: HttpBackend = httpx
) -> httpx.AsyncHTTPTransport:
    return http.AsyncHTTPTransport(**_transport_kwargs(proxy=proxy, verify=verify, http=http))


def _transport_kwargs(*, proxy: str | None, verify: ssl.SSLContext | bool, http: HttpBackend = httpx) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"verify": verify, "limits": limits(http)}
    if proxy is not None:
        kwargs["proxy"] = proxy
    if config.http.retries:
        kwargs["retries"] = config.http.retries
    return kwargs
