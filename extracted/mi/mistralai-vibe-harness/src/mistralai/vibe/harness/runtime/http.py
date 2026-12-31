"""HTTP helpers shared by Runtime adapters."""

import hashlib
import ipaddress
import math
import os
import socket
import ssl
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from functools import cache, lru_cache
from types import ModuleType
from typing import Any
from urllib.parse import urlparse, urlsplit, urlunsplit
from urllib.request import getproxies, getproxies_environment

import httpx

from .logging import get_logger

logger = get_logger(__name__)

type SocketOption = tuple[int, int, int]
type _FileVersion = tuple[int, int, int, int] | None
type SSLCacheKey = tuple[
    bool,
    tuple[str, str | None, str | None] | None,
    tuple[_FileVersion, ...],
    tuple[str | None, str | None],
]


@dataclass(frozen=True, slots=True)
class ClientCertificate:
    """PEM client certificate presented to servers that ask for one (mTLS)."""

    cert_file: str
    key_file: str | None = None
    key_password: str | None = field(default=None, repr=False)


class _BuildSslContext:
    def __call__(
        self,
        *,
        use_system_trust_store: bool = False,
        client_certificate: ClientCertificate | None = None,
    ) -> ssl.SSLContext:
        """Build a cached SSL context with public, optional system, custom CA, and mTLS roots."""
        return _cached_ssl_context(
            use_system_trust_store,
            client_certificate,
            _file_versions(client_certificate),
            _ssl_env_vars(),
        )

    def cache_clear(self) -> None:
        _cached_ssl_context.cache_clear()

    def cache_info(self) -> Any:
        return _cached_ssl_context.cache_info()


build_ssl_context = _BuildSslContext()


def parse_retry_after(
    value: str | None, *, now: Callable[[], datetime] = lambda: datetime.now(UTC)
) -> float | None:
    """The seconds a ``Retry-After`` value asks to wait, or None when it is absent or unreadable.

    The value holds either delay-seconds or an HTTP-date (RFC 9110, section 10.2.3).
    """
    if value is None:
        return None
    try:
        delay = float(value)
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
        except (ValueError, OverflowError):
            return None
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=UTC)
        delay = max(0.0, (retry_at - now()).total_seconds())
    if not math.isfinite(delay) or delay < 0:
        return None
    return delay


def clear_ssl_context_cache() -> None:
    """Clear every cached SSL context so the next call rebuilds it."""
    _cached_ssl_context.cache_clear()


def ssl_cache_key(
    *,
    use_system_trust_store: bool = False,
    client_certificate: ClientCertificate | None = None,
) -> SSLCacheKey:
    """Stable, secret-free cache key for a TLS context and its backing files."""
    cert_id: tuple[str, str | None, str | None] | None = None
    if client_certificate is not None:
        password_digest = (
            hashlib.sha256(client_certificate.key_password.encode("utf-8")).hexdigest()
            if client_certificate.key_password is not None
            else None
        )
        cert_id = (
            client_certificate.cert_file,
            client_certificate.key_file,
            password_digest,
        )
    return (
        use_system_trust_store,
        cert_id,
        _file_versions(client_certificate),
        _ssl_env_vars(),
    )


# Fixed safety guard capping memoized SSL contexts across in-place certificate renewals.
_SSL_CONTEXT_CACHE_GUARD = 8


@lru_cache(maxsize=_SSL_CONTEXT_CACHE_GUARD)
def _cached_ssl_context(
    use_system_trust_store: bool,
    client_certificate: ClientCertificate | None,
    file_versions: tuple[_FileVersion, ...],
    ssl_env_vars: tuple[str | None, str | None],
) -> ssl.SSLContext:
    del file_versions, ssl_env_vars
    context = _trusting_context(use_system_trust_store=use_system_trust_store)
    if client_certificate is not None:
        _load_client_certificate(context, client_certificate)
    return context


def _ssl_env_vars() -> tuple[str | None, str | None]:
    return (os.getenv("SSL_CERT_FILE"), os.getenv("SSL_CERT_DIR"))


def _file_versions(certificate: ClientCertificate | None) -> tuple[_FileVersion, ...]:
    if certificate is None:
        return ()
    return tuple(_file_version(path) for path in (certificate.cert_file, certificate.key_file))


def _file_version(path: str | None) -> _FileVersion:
    if path is None:
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_ctime_ns, st.st_size, st.st_ino)


def _load_client_certificate(context: ssl.SSLContext, certificate: ClientCertificate) -> None:
    try:
        context.load_cert_chain(
            certfile=certificate.cert_file,
            keyfile=certificate.key_file,
            password=certificate.key_password or "",
        )
    except (OSError, ssl.SSLError) as error:
        logger.warning(
            "Failed to load client certificate",
            cert_file=certificate.cert_file,
            key_file=certificate.key_file,
            error_type=type(error).__name__,
        )


def _system_trust_store_context() -> ssl.SSLContext | None:
    try:
        import truststore  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("System trust store requested but truststore is not installed")
        return None
    injected: type[ssl.SSLContext] = ssl.SSLContext
    if injected is not truststore.SSLContext and injected.__module__.endswith("truststore._api"):
        return injected(ssl.PROTOCOL_TLS_CLIENT)
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def _trusting_context(*, use_system_trust_store: bool) -> ssl.SSLContext:
    context: ssl.SSLContext | None = None
    used_system_store = False
    if use_system_trust_store:
        context = _system_trust_store_context()
        used_system_store = context is not None
    if context is None:
        context = httpx.create_ssl_context(trust_env=False)
    if isinstance(context, ssl.SSLContext):
        context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    if used_system_store:
        try:
            import certifi
        except ImportError:
            certifi = None
        if certifi is not None:
            try:
                context.load_verify_locations(cafile=certifi.where())
            except (OSError, ssl.SSLError) as error:
                logger.warning("Failed to load certifi CA bundle", error_type=type(error).__name__)
    return _add_custom_roots(context)


def _add_custom_roots(ssl_context: ssl.SSLContext) -> ssl.SSLContext:
    ssl_cert_file = os.getenv("SSL_CERT_FILE")
    ssl_cert_dir = os.getenv("SSL_CERT_DIR")
    if not ssl_cert_file and not ssl_cert_dir:
        return ssl_context
    try:
        ssl_context.load_verify_locations(cafile=ssl_cert_file, capath=ssl_cert_dir)
    except (OSError, ssl.SSLError) as error:
        logger.warning(
            "Failed to load custom SSL certificates",
            ssl_cert_file=ssl_cert_file,
            ssl_cert_dir=ssl_cert_dir,
            error_type=type(error).__name__,
        )
    return ssl_context


class _SystemProxies:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._fetched_at: float | None = None
        self._proxies: dict[str, str] = {}

    def read(self, *, ttl_seconds: float) -> dict[str, str]:
        now = self._clock()
        with self._lock:
            if self._fetched_at is not None and 0 <= now - self._fetched_at < ttl_seconds:
                return self._proxies
        proxies = getproxies()
        with self._lock:
            self._proxies = proxies
            self._fetched_at = now
        return proxies


_system_proxies = _SystemProxies()


def proxy_settings(*, ttl_seconds: float) -> dict[str, str]:
    """Return environment or cached OS proxy settings without repeated OS lookups."""
    if getproxies_environment():
        return getproxies()
    return _system_proxies.read(ttl_seconds=ttl_seconds)


@cache
def keepalive_socket_options(
    *, idle_seconds: int, interval_seconds: int, probes: int
) -> tuple[SocketOption, ...]:
    """TCP keepalive socket options accepted by this platform."""
    candidates: list[SocketOption] = [(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)]
    for name, value in (
        ("TCP_KEEPIDLE", idle_seconds),
        ("TCP_KEEPALIVE", idle_seconds),
        ("TCP_KEEPINTVL", interval_seconds),
        ("TCP_KEEPCNT", probes),
    ):
        if (option := getattr(socket, name, None)) is not None:
            candidates.append((socket.IPPROTO_TCP, option, value))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        return tuple(option for option in candidates if _accepts_socket_option(probe, option))


def _accepts_socket_option(probe: socket.socket, option: SocketOption) -> bool:
    try:
        probe.setsockopt(*option)
    except OSError:
        return False
    return True


def env_proxy_transport(
    http_module: ModuleType = httpx,
    *,
    proxies: Mapping[str, str] | None = None,
    verify: ssl.SSLContext | bool = True,
    limits: Any = None,
    socket_options: Sequence[SocketOption] | None = None,
) -> Any:
    """Build an AsyncBaseTransport routing through explicit or environment proxies."""
    proxy_info = getproxies() if proxies is None else proxies
    routes = {
        scheme: proxy_url
        for scheme in ("http", "https", "all")
        if (proxy_url := _normalize_proxy_url(proxy_info.get(scheme)))
    }
    options: dict[str, Any] = {"verify": verify, "trust_env": False}
    if limits is not None:
        options["limits"] = limits
    if socket_options is not None:
        options["socket_options"] = socket_options
    if not routes:
        return http_module.AsyncHTTPTransport(**options)
    no_proxy = tuple(part.strip() for part in proxy_info.get("no", "").split(",") if part.strip())
    return _make_env_proxy_transport(http_module, routes, no_proxy, options)


@cache
def _env_proxy_transport_cls(http_module: ModuleType) -> type[Any]:
    base_cls = http_module.AsyncBaseTransport

    class _EnvProxyTransport(base_cls):  # type: ignore[valid-type, misc]
        def __init__(
            self,
            routes: Mapping[str, str],
            no_proxy: tuple[str, ...],
            options: Mapping[str, Any],
        ) -> None:
            self._no_proxy = no_proxy
            self._direct = http_module.AsyncHTTPTransport(**options)
            self._proxies = {
                scheme: http_module.AsyncHTTPTransport(proxy=proxy, **options)
                for scheme, proxy in routes.items()
            }

        async def handle_async_request(self, request: Any) -> Any:
            if _should_bypass_proxy(request.url, self._no_proxy):
                return await self._direct.handle_async_request(request)
            transport = self._proxies.get(request.url.scheme) or self._proxies.get("all")
            return await (transport or self._direct).handle_async_request(request)

        async def aclose(self) -> None:
            transports = [self._direct, *self._proxies.values()]
            for transport in dict.fromkeys(transports):
                await transport.aclose()

    return _EnvProxyTransport


def _make_env_proxy_transport(
    http_module: ModuleType,
    routes: dict[str, str],
    no_proxy: tuple[str, ...],
    options: Mapping[str, Any],
) -> Any:
    return _env_proxy_transport_cls(http_module)(routes, no_proxy, options)


def egress_proxy_transport(
    http_module: ModuleType = httpx,
    *,
    proxy_url: str,
    verify: ssl.SSLContext,
    limits: Any = None,
    socket_options: Sequence[SocketOption] | None = None,
) -> Any:
    """Build an AsyncBaseTransport that sends every request through the egress proxy `proxy_url`.

    It reads no proxy variable of the environment and has no direct route: a `NO_PROXY` rule
    or a scheme the proxy does not route never connects straight to the server. Pass the TLS
    context in `verify`: with `trust_env=False`, the transport reads no `SSL_CERT_FILE` itself.
    """
    options: dict[str, Any] = {"verify": verify, "trust_env": False}
    if limits is not None:
        options["limits"] = limits
    if socket_options is not None:
        options["socket_options"] = socket_options
    return http_module.AsyncHTTPTransport(proxy=checked_egress_proxy_url(proxy_url), **options)


_EGRESS_PROXY_SCHEMES = frozenset({"http", "https"})


def checked_egress_proxy_url(proxy_url: str) -> str:
    """Return `proxy_url` when it names a proxy by scheme and host, else raise ValueError."""
    try:
        parts = urlsplit(proxy_url)
        names_a_proxy = (
            parts.scheme in _EGRESS_PROXY_SCHEMES and bool(parts.hostname) and parts.port != 0
        )
    except ValueError:
        names_a_proxy = False
    if not names_a_proxy or proxy_url != proxy_url.strip() or not proxy_url.isprintable():
        raise ValueError(f"egress proxy URL is invalid: {shown_origin(proxy_url)}")
    return proxy_url


def _normalize_proxy_url(value: str | None) -> str | None:
    if value is None or not (value := value.strip()):
        return None
    if "://" in value:
        return value
    return f"http://{value}"


def _should_bypass_proxy(url: Any, no_proxy: tuple[str, ...]) -> bool:
    host = url.host
    if host is None:
        return False
    host = host.strip("[]").lower()
    port = url.port or _DEFAULT_PORTS.get(url.scheme)
    return any(_no_proxy_rule_matches(rule.lower(), host, url.scheme, port) for rule in no_proxy)


def _no_proxy_rule_matches(rule: str, host: str, scheme: str, port: int | None) -> bool:
    if rule == "*":
        return True
    if (matches := _ip_network_rule_matches(rule, host)) is not None:
        return matches
    parsed_rule = _parse_no_proxy_host_rule(rule, scheme)
    if parsed_rule is None:
        return False
    rule, rule_port = parsed_rule
    if rule_port is not None and rule_port != port:
        return False
    if (matches := _ip_literal_rule_matches(rule, host)) is not None:
        return matches
    return _host_rule_matches(rule, host)


def _ip_network_rule_matches(rule: str, host: str) -> bool | None:
    try:
        network = ipaddress.ip_network(rule.strip("[]"), strict=False)
    except ValueError:
        return None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip in network


def _ip_literal_rule_matches(rule: str, host: str) -> bool | None:
    try:
        rule_ip = ipaddress.ip_address(rule)
    except ValueError:
        return None
    try:
        host_ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return host_ip == rule_ip


def _host_rule_matches(rule: str, host: str) -> bool:
    if rule.startswith("."):
        return host.endswith(rule)
    return host == rule or host.endswith(f".{rule}")


def _parse_no_proxy_host_rule(rule: str, scheme: str) -> tuple[str, int | None] | None:
    port: int | None = None
    if "://" in rule:
        parsed = urlparse(rule)
        if parsed.scheme and parsed.scheme != scheme:
            return None
        try:
            port = parsed.port
        except ValueError:
            return None
        rule = parsed.hostname or ""
    elif rule.startswith("["):
        parsed = urlparse(f"//{rule}")
        try:
            port = parsed.port
        except ValueError:
            return None
        rule = parsed.hostname or rule
    elif rule.count(":") == 1:
        rule_host, _, raw_rule_port = rule.partition(":")
        if raw_rule_port.isdigit():
            rule = rule_host
            port = int(raw_rule_port)
    if not rule:
        return None
    return rule, port


def shown_origin(url: str) -> str:
    """The origin of `url` for an error or a log: its scheme, host and port.

    Never more: a server may take its credential in the user info, the path or the query.
    A URL with no readable origin returns `<invalid URL>`: this never raises, so a log of
    another error never fails on it.
    """

    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return "<invalid URL>"
    host = parts.hostname
    if not parts.scheme or not host:
        return "<invalid URL>"
    host = f"[{host}]" if ":" in host else host
    netloc = host if port is None else f"{host}:{port}"
    return urlunsplit((parts.scheme, netloc, "", "", ""))


_DEFAULT_PORTS = {"http": 80, "https": 443}


def url_origin(url: str) -> tuple[str, str, int | None]:
    """The origin of `url`: its scheme, host and port, the port defaulted by the scheme.

    The one comparison for which host may receive a credential. A malformed port raises
    ValueError, so no credential goes to a URL whose origin is unknown.
    """

    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    port = parts.port if parts.port is not None else _DEFAULT_PORTS.get(scheme)
    return scheme, (parts.hostname or "").lower(), port
