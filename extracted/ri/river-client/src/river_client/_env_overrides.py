"""Connection overrides read from the environment.

``RIVER_GRPC_URL`` names the River API endpoint a :class:`river_client.Client`
connects to when the caller passes none of ``endpoint``, ``port`` or
``use_ssl``. The REST base URL follows the same endpoint.

``RIVER_PROXY_URL`` is an HTTP proxy for river-client's own HTTP calls to
River: the REST API (dedicated deployments) and River Console metrics. It does
not apply to gRPC, to signed storage uploads, or to third-party calls such as
Hugging Face. It neither reads nor changes ``HTTPS_PROXY`` / ``NO_PROXY``:
River calls ignore them while it is set, and every other call keeps them.

With neither variable set (or set to an empty string), nothing here changes
any behaviour.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import functools
import logging
import os
import re
import urllib.parse
import urllib.request

GRPC_URL_ENV = "RIVER_GRPC_URL"
PROXY_URL_ENV = "RIVER_PROXY_URL"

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
    if parts.scheme.lower() != "http":
        raise _invalid(
            PROXY_URL_ENV,
            value,
            "use an http:// proxy URL; HTTPS requests are tunnelled through it",
        )
    if not parts.hostname:
        raise _invalid(PROXY_URL_ENV, value, "it names no host")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise _invalid(PROXY_URL_ENV, value, "it must not have a path or query")
    return url


class _RiverProxyHandler(urllib.request.ProxyHandler):
    """Sends every request through one HTTP proxy (HTTPS through a CONNECT
    tunnel). Unlike ``ProxyHandler``, it ignores ``*_PROXY`` and ``NO_PROXY``."""

    def __init__(self, url: str) -> None:
        super().__init__({})
        parts = urllib.parse.urlsplit(url)
        self._hostport = parts.netloc.rpartition("@")[2]
        self._authorization = None
        if parts.username and parts.password:
            user_pass = (
                f"{urllib.parse.unquote(parts.username)}:"
                f"{urllib.parse.unquote(parts.password)}"
            )
            token = base64.b64encode(user_pass.encode()).decode("ascii")
            self._authorization = f"Basic {token}"

    def _through_proxy(self, request: urllib.request.Request) -> None:
        # A retried request is opened again: set_proxy a second time would
        # turn an HTTPS tunnel into a plaintext request to the proxy.
        if getattr(request, "_river_proxy", None) is self:
            return
        request._river_proxy = self
        if self._authorization is not None:
            request.add_header("Proxy-authorization", self._authorization)
        request.set_proxy(self._hostport, "http")
        # None lets the HTTP(S) handler open the request through the proxy.

    http_open = _through_proxy
    https_open = _through_proxy


@functools.lru_cache(maxsize=8)
def _proxy_opener(
    url: str, handlers: tuple[type[urllib.request.BaseHandler], ...]
) -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_RiverProxyHandler(url), *handlers)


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
