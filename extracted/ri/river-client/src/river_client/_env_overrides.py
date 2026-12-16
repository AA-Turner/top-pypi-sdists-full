"""Connection overrides read from the environment.

``RIVER_GRPC_URL`` names the River API endpoint a :class:`river_client.Client`
connects to when the caller passes none of ``endpoint``, ``port`` or
``use_ssl``. The REST base URL follows the same endpoint unless
``RIVER_CLIENT_REST_URL`` (or ``Client(rest_url=...)``) names a separate one.

``RIVER_PROXY_URL`` is a proxy for river-client's own HTTP calls to River: the
REST API (dedicated deployments) and River Console metrics. An ``http://``
proxy is reached in plaintext, an ``https://`` proxy over TLS (its certificate
verified, no plaintext fallback). HTTPS calls are CONNECT-tunnelled to their
own host with their TLS inside, so the proxy sees only the host, port and its
own ``Proxy-Authorization``, never the request or its ``Authorization``.
Plain-HTTP calls are forwarded as ordinary proxied requests, which the proxy
can read. Redirects are not followed through the proxy. It does not apply to
gRPC, to signed storage uploads, or to third-party calls such as Hugging Face.
It neither reads nor changes ``HTTP(S)_PROXY`` / ``NO_PROXY``: River calls
ignore them while it is set, and every other call keeps them.

With none of these variables set (or set to an empty string), nothing here
changes any behaviour.
"""

from __future__ import annotations

import base64
import copy
from dataclasses import dataclass
import functools
import http.client
import io
import logging
import os
import re
import socket
import ssl
import urllib.parse
import urllib.request

GRPC_URL_ENV = "RIVER_GRPC_URL"
PROXY_URL_ENV = "RIVER_PROXY_URL"
REST_URL_ENV = "RIVER_CLIENT_REST_URL"

_TLS_SCHEMES = {"https": 443, "grpcs": 443}
_PLAINTEXT_SCHEMES = {"http": 80, "grpc": 80}

_logger = logging.getLogger(__name__)
_logged: set[str] = set()


@dataclass(frozen=True)
class GrpcTarget:
    """Where ``RIVER_GRPC_URL`` points: ``Client(endpoint, port, use_ssl)``."""

    endpoint: str
    port: int
    use_ssl: bool


# Everything after the scheme up to the last "@": the user info, however
# malformed. Redaction must not depend on the value parsing as a URL.
_USER_INFO = re.compile(r"^((?:[A-Za-z][A-Za-z0-9+.-]*:)?//)?.*@", re.DOTALL)


def redact_url(url: str) -> str:
    """``url`` with everything before its last ``@`` (the user name and
    password, even when malformed) replaced by ``***``."""
    return _USER_INFO.sub(lambda match: f"{match.group(1) or ''}***@", url, count=1)


def _log_once(message: str) -> None:
    if message not in _logged:
        _logged.add(message)
        _logger.info(message)


def _env(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


# Not the parser's message, which can quote the value, credentials included.
_NOT_A_URL = "it is not a valid URL (check the host and port)"


def _invalid(name: str, value: str, reason: str) -> ValueError:
    return ValueError(f"{name}={redact_url(value)!r} is invalid: {reason}")


def parse_grpc_url(value: str) -> GrpcTarget:
    """Parse a ``RIVER_GRPC_URL`` value.

    ``host:port`` and ``https://`` / ``grpcs://host[:port]`` use TLS (default
    port 443); ``http://`` / ``grpc://host[:port]`` are plaintext (default 80).
    """
    has_scheme = "://" in value
    try:
        parts = urllib.parse.urlsplit(value if has_scheme else f"//{value}")
        port = parts.port
    except ValueError:
        raise _invalid(GRPC_URL_ENV, value, _NOT_A_URL) from None
    scheme = parts.scheme.lower()
    if has_scheme and scheme in _TLS_SCHEMES:
        use_ssl, default_port = True, _TLS_SCHEMES[scheme]
    elif has_scheme and scheme in _PLAINTEXT_SCHEMES:
        use_ssl, default_port = False, _PLAINTEXT_SCHEMES[scheme]
    elif has_scheme:
        raise _invalid(
            GRPC_URL_ENV, value, "the scheme must be https, grpcs, http or grpc"
        )
    else:
        if port is None:
            raise _invalid(
                GRPC_URL_ENV, value, "give host:port or a URL such as https://host"
            )
        use_ssl, default_port = True, 443
    if not parts.hostname:
        raise _invalid(GRPC_URL_ENV, value, "it names no host")
    if parts.username is not None or parts.password is not None:
        raise _invalid(GRPC_URL_ENV, value, "credentials are not supported")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise _invalid(GRPC_URL_ENV, value, "it must not have a path or query")
    if port == 0:
        raise _invalid(GRPC_URL_ENV, value, "port 0 is not a valid port")
    host = parts.hostname
    endpoint = f"[{host}]" if ":" in host else host
    return GrpcTarget(endpoint, default_port if port is None else port, use_ssl)


def grpc_target_from_env() -> GrpcTarget | None:
    """The ``RIVER_GRPC_URL`` target, or None when the variable is unset."""
    value = _env(GRPC_URL_ENV)
    if value is None:
        return None
    target = parse_grpc_url(value)
    _log_once(
        f"river-client: {GRPC_URL_ENV} sets the River endpoint to "
        f"{target.endpoint}:{target.port} ({'TLS' if target.use_ssl else 'plaintext'})"
    )
    return target


def log_grpc_url_ignored(passed: list[str]) -> None:
    """Note, once, that explicit ``Client`` arguments override the variable."""
    if _env(GRPC_URL_ENV) is not None:
        message = (
            f"river-client: {GRPC_URL_ENV} is ignored because Client was given "
            f"{', '.join(passed)}"
        )
        if message not in _logged:
            _logged.add(message)
            _logger.debug(message)


def parse_rest_url(value: str, name: str = REST_URL_ENV) -> str:
    """Validate a REST base URL (``https://host[:port][/prefix]`` or
    ``http://...``) and return it without a trailing ``/``."""
    if "@" in value:
        # Also catches user info the parser reads as host, port and path.
        raise _invalid(name, value, "credentials are not supported")
    try:
        parts = urllib.parse.urlsplit(value)
        port = parts.port
    except ValueError:
        raise _invalid(name, value, _NOT_A_URL) from None
    if parts.scheme.lower() not in ("https", "http"):
        raise _invalid(name, value, "the scheme must be https or http")
    if not parts.hostname:
        raise _invalid(name, value, "it names no host")
    if parts.query or parts.fragment:
        raise _invalid(name, value, "it must not have a query or fragment")
    if port == 0:
        raise _invalid(name, value, "port 0 is not a valid port")
    return value.rstrip("/")


def resolve_rest_url(explicit: str | None) -> str | None:
    """The REST base URL: ``explicit`` (``Client(rest_url=...)``), else
    ``RIVER_CLIENT_REST_URL``, else None (derive it from the gRPC endpoint)."""
    if explicit is not None:
        return parse_rest_url(explicit, "rest_url")
    value = _env(REST_URL_ENV)
    if value is None:
        return None
    url = parse_rest_url(value)
    _log_once(f"river-client: {REST_URL_ENV} sets the River REST base URL to {url}")
    return url


def parse_proxy_url(value: str) -> str:
    """Validate a ``RIVER_PROXY_URL`` value; ``host:port`` means ``http://``."""
    url = value if "://" in value else f"http://{value}"
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        raise _invalid(PROXY_URL_ENV, value, _NOT_A_URL) from None
    if port == 0:
        raise _invalid(PROXY_URL_ENV, value, "port 0 is not a valid port")
    if parts.scheme.lower() not in ("http", "https"):
        raise _invalid(PROXY_URL_ENV, value, "the scheme must be http or https")
    if not parts.hostname:
        raise _invalid(PROXY_URL_ENV, value, "it names no host")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise _invalid(PROXY_URL_ENV, value, "it must not have a path or query")
    return url


def _proxy_authorization(parts: urllib.parse.SplitResult) -> str | None:
    # Like curl: a user name alone (``token@host``) is sent with an empty
    # password rather than dropped, so a proxy is never silently anonymous.
    if parts.username is None:
        return None
    user_pass = (
        f"{urllib.parse.unquote(parts.username)}:"
        f"{urllib.parse.unquote(parts.password or '')}"
    )
    return "Basic " + base64.b64encode(user_pass.encode()).decode("ascii")


def _tls_context() -> ssl.SSLContext:
    # urllib's own default: certificates verified against the system store,
    # which OpenSSL lets SSL_CERT_FILE / SSL_CERT_DIR replace.
    context = ssl.create_default_context()
    context.set_alpn_protocols(["http/1.1"])
    return context


class _TunnelReader(io.RawIOBase):
    def __init__(self, tunnel: _TLSInTLS) -> None:
        self._tunnel = tunnel

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        return self._tunnel.recv_into(buffer)

    def close(self) -> None:
        if not self.closed:
            super().close()
            self._tunnel.release()


class _TLSInTLS:
    """TLS to the target inside a TLS connection to the proxy: the socket
    module cannot layer one TLS socket on another, so the inner session runs
    on memory buffers over the outer socket. Provides what ``http.client``
    uses of a socket: ``sendall``, ``makefile`` and ``close``."""

    def __init__(
        self, outer: ssl.SSLSocket, context: ssl.SSLContext, server_hostname: str
    ) -> None:
        self._outer = outer
        self._incoming = ssl.MemoryBIO()
        self._outgoing = ssl.MemoryBIO()
        self._tls = context.wrap_bio(
            self._incoming, self._outgoing, server_hostname=server_hostname
        )
        self._readers = 0
        self._closed = False
        self._run(self._tls.do_handshake)

    def _flush(self) -> None:
        data = self._outgoing.read()
        if data:
            self._outer.sendall(data)

    def _run(self, operation, *args):
        while True:
            try:
                result = operation(*args)
            except ssl.SSLWantReadError:
                self._flush()
                data = self._outer.recv(65536)
                if data:
                    self._incoming.write(data)
                else:
                    self._incoming.write_eof()
                continue
            self._flush()
            return result

    def sendall(self, data) -> None:
        view = memoryview(data).cast("B")
        while view:
            view = view[self._run(self._tls.write, view) :]

    def recv_into(self, buffer) -> int:
        try:
            return self._run(self._tls.read, len(buffer), buffer)
        except (ssl.SSLZeroReturnError, ssl.SSLEOFError):
            return 0

    def makefile(self, _mode: str = "rb") -> io.BufferedReader:
        # http.client calls makefile("rb") and only reads its responses.
        self._readers += 1
        return io.BufferedReader(_TunnelReader(self))

    def release(self) -> None:
        self._readers -= 1
        if self._closed and not self._readers:
            self._outer.close()

    def close(self) -> None:
        # Like a socket: urllib closes the connection before reading the
        # response, so the outer socket lives until the last reader closes.
        self._closed = True
        if not self._readers:
            self._outer.close()


class _ProxyTunnelConnection(http.client.HTTPConnection):
    """An HTTPS connection CONNECT-tunnelled through a proxy, which is
    reached over TLS when ``proxy_context`` is given, else in plaintext."""

    def __init__(
        self,
        host: str,
        *,
        timeout,
        proxy: tuple[str, int],
        authorization: str | None,
        proxy_context: ssl.SSLContext | None,
        target_context: ssl.SSLContext,
    ) -> None:
        self.default_port = 443
        super().__init__(host, timeout=timeout)
        self._proxy = proxy
        self._authorization = authorization
        self._proxy_context = proxy_context
        self._target_context = target_context

    def connect(self) -> None:
        sock = socket.create_connection(self._proxy, self.timeout)
        try:
            if self._proxy_context is not None:
                sock = self._proxy_context.wrap_socket(
                    sock, server_hostname=self._proxy[0]
                )
            host = f"[{self.host}]" if ":" in self.host else self.host
            lines = [
                f"CONNECT {host}:{self.port} HTTP/1.1",
                f"Host: {host}:{self.port}",
            ]
            if self._authorization is not None:
                lines.append(f"Proxy-Authorization: {self._authorization}")
            sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1"))
            response = http.client.HTTPResponse(sock, method="CONNECT")
            response.begin()
            response.close()
            if response.status != 200:
                raise OSError(
                    f"Tunnel connection failed: {response.status} {response.reason}"
                )
            if isinstance(sock, ssl.SSLSocket):
                sock = _TLSInTLS(sock, self._target_context, self.host)
            else:
                sock = self._target_context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise
        self.sock = sock


class _ProxyConnection(http.client.HTTPConnection):
    """A connection to the proxy itself, over TLS when ``proxy_context`` is
    given, for plain-HTTP requests forwarded with absolute URIs."""

    def __init__(
        self, *, timeout, proxy: tuple[str, int], proxy_context: ssl.SSLContext | None
    ) -> None:
        super().__init__(proxy[0], proxy[1], timeout=timeout)
        self._proxy_context = proxy_context

    def connect(self) -> None:
        super().connect()
        if self._proxy_context is not None:
            self.sock = self._proxy_context.wrap_socket(
                self.sock, server_hostname=self.host
            )


class _RiverProxyHandler(urllib.request.ProxyHandler):
    """Sends every request through one proxy, reached over TLS for an
    ``https://`` proxy URL. HTTPS requests go through a CONNECT tunnel to
    their own host and port with their TLS inside it, so the proxy cannot
    read them; plain-HTTP requests are forwarded with an absolute URI, as
    any HTTP proxy forwards them (and can read them). Ignores ``*_PROXY``
    and ``NO_PROXY``. Requests are not changed, so a retry goes through the
    proxy the same way again."""

    def __init__(self, url: str) -> None:
        super().__init__({})
        parts = urllib.parse.urlsplit(url)
        tls = parts.scheme.lower() == "https"
        self._proxy = (parts.hostname, parts.port or (443 if tls else 80))
        self._authorization = _proxy_authorization(parts)
        self._proxy_context = _tls_context() if tls else None
        self._target_context = _tls_context()
        self._debuglevel = 0  # read by AbstractHTTPHandler.do_open

    def https_open(self, request: urllib.request.Request):
        def connection(host: str, *, timeout) -> _ProxyTunnelConnection:
            return _ProxyTunnelConnection(
                host,
                timeout=timeout,
                proxy=self._proxy,
                authorization=self._authorization,
                proxy_context=self._proxy_context,
                target_context=self._target_context,
            )

        return urllib.request.AbstractHTTPHandler.do_open(self, connection, request)

    def http_open(self, request: urllib.request.Request):
        forwarded = copy.copy(request)
        forwarded.selector = request.full_url
        forwarded.headers = dict(request.headers)
        forwarded.unredirected_hdrs = dict(request.unredirected_hdrs)
        if self._authorization is not None:
            forwarded.unredirected_hdrs["Proxy-authorization"] = self._authorization

        # do_open passes the target host first; the connection is to the proxy.
        def connection(_host: str, *, timeout) -> _ProxyConnection:
            return _ProxyConnection(
                timeout=timeout, proxy=self._proxy, proxy_context=self._proxy_context
            )

        return urllib.request.AbstractHTTPHandler.do_open(self, connection, forwarded)


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """Through the proxy, a redirect is returned as its HTTP error instead of
    followed, so no tunnel opens to a host the client was not configured for."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@functools.lru_cache(maxsize=8)
def _proxy_opener(
    url: str, handlers: tuple[type[urllib.request.BaseHandler], ...]
) -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_RiverProxyHandler(url), _NoRedirects, *handlers)


def river_proxy_opener(
    *handlers: type[urllib.request.BaseHandler],
) -> urllib.request.OpenerDirector | None:
    """An opener sending requests through ``RIVER_PROXY_URL`` with the extra
    handler classes ``handlers``, or None when the variable is unset (callers
    then keep their usual opener)."""
    value = _env(PROXY_URL_ENV)
    if value is None:
        return None
    url = parse_proxy_url(value)
    _log_once(
        f"river-client: {PROXY_URL_ENV} routes River REST and metrics calls "
        f"through {redact_url(url)}"
    )
    return _proxy_opener(url, handlers)
