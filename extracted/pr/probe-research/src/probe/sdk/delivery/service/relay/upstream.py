"""The relay's side toward the API, shared by its lanes and its held streams: an httpx client per caller's
network settings, `api.call`'s timeouts, and the failure kind an exception answers as."""

from __future__ import annotations

import os

from probe.foundation.service_api.vocabularies import RelayFailure
from probe.foundation.machine_slot import is_our_address
from probe.foundation.tls.server_ca import (
    CA_BUNDLE_ENV, INLINE_PREFIX, CaBundleError, SavedServers, ServerCas, choose_server_cas, read_ca_value,
)
from probe.foundation.tls.tls import load_servers
from probe.generated.units import BYTES_PER_KIB

from .background_read import BackgroundRead

#: A response body up to this size rides in the answer (base64 keeps the line under 1 MiB).
INLINE_BYTES = 512 * BYTES_PER_KIB
#: Headers that describe the wire, not the body handed back (it is decoded here).
DECODED_DROPS = frozenset({"content-encoding", "content-length", "transfer-encoding"})


def _get_own_value() -> str:
    return (os.environ.get(CA_BUNDLE_ENV) or "").strip()


def _read_own_ca() -> str | CaBundleError:
    """The certificates this service's own `CA_BUNDLE_ENV` names, or why it cannot be used."""
    try:
        return read_ca_value(_get_own_value())
    except CaBundleError as exc:
        return exc


#: The CAs saved with this machine's own servers, and this service's own CA file: both may be in the home, so a call
#: never reads them itself.
_saved_servers = BackgroundRead(load_servers, name="probe-relay-cas")
_own_ca = BackgroundRead(_read_own_ca, name="probe-relay-ca-file")
#: What each last said: it serves on while the home does not answer.
_last_saved: list[SavedServers | None] = [None]
_last_own: list[str | CaBundleError] = [CaBundleError("its file has not answered yet")]


def _is_own_file(value: str) -> bool:
    return bool(value) and value == _get_own_value() and not value.startswith(INLINE_PREFIX)


def start_reads() -> None:
    """Starts reading the servers' CAs, for the first call to find."""
    _saved_servers.start()
    if _is_own_file(_get_own_value()):
        _own_ca.start()


def get_server_cas(env: dict) -> ServerCas:
    """What the servers are trusted with for a caller with `env`: this machine's saved CAs, and the caller's own
    (`CA_BUNDLE_ENV`) over them."""
    saved = _saved_servers.get()
    if saved is not None:
        _last_saved[0] = saved
    return choose_server_cas(_last_saved[0], env, is_our_address, _get_certificates)


def _get_certificates(value: str) -> str:
    """`read_ca_value(value)`, the file this service's own setting names read off the call (a caller's value carries
    its certificates)."""
    if not _is_own_file(value):
        return read_ca_value(value)
    found = _own_ca.get()
    if found is not None:
        _last_own[0] = found
    if isinstance(_last_own[0], CaBundleError):  # a new one: a kept error keeps the frames of every raise
        raise CaBundleError(str(_last_own[0]))
    return _last_own[0]


def make_client(env: dict, limits):
    """An httpx client sending through `env`'s proxies and CAs (the caller's; a fenced caller's are this
    service's own): no redirects, nothing read from this process's environment."""
    import httpx

    from probe.foundation.tls.tls import ssl_context

    verify = ssl_context(env, get_server_cas(env))
    mounts = {pattern: (None if proxy is None else httpx.HTTPTransport(proxy=proxy, verify=verify))
              for pattern, proxy in _get_proxy_mounts(env).items()}
    # No cookie jar: a client is shared by every caller with these settings, so a cookie one answer set would
    # ride another caller's request past `KeyAccounts` (N1). Each call carries only the headers it sent.
    return httpx.Client(verify=verify, mounts=mounts, trust_env=False, follow_redirects=False, limits=limits,
                        cookies=_make_refusing_jar())


def _make_refusing_jar():
    """A cookie jar that keeps nothing."""
    from http.cookiejar import CookieJar, DefaultCookiePolicy

    return CookieJar(policy=DefaultCookiePolicy(allowed_domains=[]))


def get_timeout_parts(parts: dict) -> dict:
    """httpx's four timeouts from `api.call`'s (30 s each when the caller named none)."""
    return {name: parts.get(name, 30.0) for name in ("connect", "read", "write", "pool")}


def get_failure_kind(exc: Exception) -> str:
    import httpx

    # The transport's `_CONNECT_ERRORS` (a refused proxy tunnel included), plus a URL httpx cannot send.
    if isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout, httpx.ProxyError,
                        httpx.UnsupportedProtocol)):
        return RelayFailure.CONNECT
    if isinstance(exc, httpx.TimeoutException):
        return RelayFailure.TIMEOUT
    if isinstance(exc, (httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError, httpx.LocalProtocolError)):
        return RelayFailure.PROTOCOL
    return RelayFailure.OTHER


def _get_proxy_mounts(env: dict) -> dict:
    """httpx's mounts for `env`'s proxy variables, as httpx reads its own environment
    (`httpx._utils.get_environment_proxies`, by `relay.get_env_proxies`), NO_PROXY hosts going direct."""
    from probe.sdk.delivery.transport.relay import get_env_proxies

    proxies = get_env_proxies(env)
    mounts: dict[str, str | None] = {}
    for scheme in ("http", "https", "all"):
        url = proxies.get(scheme)
        if url:
            mounts[f"{scheme}://"] = url if "://" in url else f"http://{url}"
    for host in (h.strip() for h in proxies.get("no", "").split(",")):
        if host == "*":
            return {}
        if not host:
            continue
        if "://" in host:
            mounts[host] = None
        elif host.replace(".", "").isdigit() or host.lower() == "localhost":
            mounts[f"all://{host}"] = None
        elif ":" in host:
            mounts[f"all://[{host}]"] = None
        else:
            mounts[f"all://*{host}"] = None
    return mounts
