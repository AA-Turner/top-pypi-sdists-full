"""The proxy and CA settings every transport client uses, resolved once per process tree.

httpx reads the proxy settings each time it builds a client with ``trust_env``. On
macOS that read goes through ``urllib.request.getproxies``, which asks the system
configuration through CoreFoundation (``_scproxy``). CoreFoundation is not safe in a
forked child of a multi-threaded parent, so a client built there can crash the
child. This module reads the settings once, in the process that configures cmpnd,
and every client the transport builds passes ``trust_env=False`` with the result. A
forked child inherits the resolved values as plain data and never asks again.
The TLS context is built once too, on the caller's thread, and a forked child
reuses its parent's (see :func:`ssl_context`). Each process builds its own clients.

``trust_env=False`` also turns off what httpx would read besides the proxies. This
module reads ``SSL_CERT_FILE`` and ``SSL_CERT_DIR`` itself, and ``ALL_PROXY`` arrives
through ``getproxies`` as the ``all`` scheme. ``.netrc`` credentials are not read:
the SDK authenticates with its API key header and sends no other credentials.

Reading the settings imports neither ``ssl`` nor httpx, so ``cmpnd.configure()``
stays cheap; building a client imports both.

:func:`resolve` is called by ``cmpnd.configure()``, ``cmpnd.Client()`` and the
exporter's constructor, so a parent resolves before it forks. :func:`settings`
resolves on first use in a process that skipped all three.
"""

from __future__ import annotations

import ipaddress
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from . import process_local

if TYPE_CHECKING:
    import ssl


@dataclass(frozen=True)
class NetworkSettings:
    """What the transport's clients need from the environment."""

    # httpx mount patterns: a proxy URL for each scheme, and None for a no_proxy host.
    proxies: dict[str, str | None] = field(default_factory=dict)
    cafile: str | None = None
    capath: str | None = None
    # Each setting that could not be used, in words, for configure() to warn about.
    problems: tuple[str, ...] = ()


_settings: NetworkSettings | None = None
# The process that read them. A forked child keeps its parent's and never reads again.
_settings_pid: int | None = None
# The process that imported this module. A process with another pid that has no settings
# yet is a fork child of one that imported cmpnd and never configured it.
_imported_pid = os.getpid()


def resolve() -> NetworkSettings:
    """Read the proxy and CA settings now, and keep them for this process and its forks.

    A forked child returns what its parent read, without reading: on macOS the read
    goes through CoreFoundation, which can crash the child of a multi-threaded
    parent. Only the process that read them reads again, so it sees a changed
    environment.
    """
    global _settings, _settings_pid
    if _settings is not None and _settings_pid != os.getpid():
        return _settings
    _settings = _read()
    _settings_pid = os.getpid()
    return _settings


def settings() -> NetworkSettings:
    """The resolved settings, reading them first if no call has yet."""
    return _settings if _settings is not None else resolve()


def can_start_threads() -> bool:
    """False on a platform with no threads, where no trace can be sent in the background."""
    return sys.platform not in ("emscripten", "wasi")


def _read() -> NetworkSettings:
    problems: list[str] = []
    proxies = _proxy_mounts(_proxy_settings(problems), problems)
    cafile = os.environ.get("SSL_CERT_FILE") or None
    capath = os.environ.get("SSL_CERT_DIR") or None
    if cafile and not os.path.isfile(cafile):
        problems.append(f"SSL_CERT_FILE names {cafile!r}, which is not a file")
        cafile = None
    if capath and not os.path.isdir(capath):
        problems.append(f"SSL_CERT_DIR names {capath!r}, which is not a directory")
        capath = None
    return NetworkSettings(proxies=proxies, cafile=cafile, capath=capath, problems=tuple(problems))


def _proxy_settings(problems: list[str]) -> dict[str, str]:
    """``urllib``'s proxy map, from the environment alone in a forked child.

    A process forked from one that imported cmpnd and never configured it, as a Celery
    ``worker_process_init`` handler is, reads only the environment's proxy variables.
    ``getproxies`` also asks the system configuration on macOS, through CoreFoundation,
    which aborts in the child of a multi-threaded parent. On other platforms the two
    read the same variables. The alternative, reading the settings at import, would
    cost every import a few milliseconds and give such a child the values from before
    its parent set its own variables.

    The child warns only when the system settings name a proxy the environment does not
    override, as ``getproxies`` reads them only then. It asks ``scutil`` in a process of
    its own, which runs nothing in this one.
    """
    if os.getpid() == _imported_pid:
        return urllib.request.getproxies()
    environment = urllib.request.getproxies_environment()
    if sys.platform == "darwin" and not environment and _system_proxy_enabled():
        problems.append(
            "this process was forked after cmpnd was imported and before it was configured, so it "
            "skipped the system proxy settings, which name a proxy but are unsafe to read in a forked "
            "child; configure cmpnd before forking, or name the proxy in HTTPS_PROXY"
        )
    return environment


# The settings ``urllib`` reads from macOS's system configuration (``_scproxy``).
_SYSTEM_PROXY_ENABLED = re.compile(r"^\s*(HTTP|HTTPS)Enable\s*:\s*1\s*$", re.MULTILINE)


def _system_proxy_enabled() -> bool:
    """Whether macOS's system settings turn on an HTTP or HTTPS proxy. True when it cannot tell."""
    output = _scutil_proxy_output()
    return output is None or _SYSTEM_PROXY_ENABLED.search(output) is not None


def _scutil_proxy_output() -> str | None:
    """``scutil --proxy``'s report of the system proxy settings, or None if it did not run."""
    try:
        done = subprocess.run(["/usr/sbin/scutil", "--proxy"], capture_output=True, text=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout


def _proxy_mounts(proxy_info: dict[str, str], problems: list[str]) -> dict[str, str | None]:
    """httpx's mount patterns for ``urllib``'s proxy map.

    A close port of ``httpx._utils.get_environment_proxies`` (httpx 0.28.1), the
    translation httpx applies under ``trust_env``, so a client here routes as an
    httpx client with default settings would. It differs in one way: a proxy URL
    that does not parse, or has a port httpx cannot read, is left out and reported,
    rather than failing every client later. See ``cmpnd_ingest/LINEAGE.md``.
    """
    mounts: dict[str, str | None] = {}
    for scheme in ("http", "https", "all"):
        if proxy_info.get(scheme):
            hostname = proxy_info[scheme]
            url = hostname if "://" in hostname else f"http://{hostname}"
            if _parses(url):
                mounts[f"{scheme}://"] = url
            else:
                problems.append(f"the {scheme} proxy {hostname!r} is not a URL with a host and a valid port")
    for hostname in (host.strip() for host in proxy_info.get("no", "").split(",")):
        if hostname == "*":
            return {}
        if not hostname:
            continue
        if "://" in hostname:
            mounts[hostname] = None
        elif _is_ip(hostname, 4):
            mounts[f"all://{hostname}"] = None
        elif _is_ip(hostname, 6):
            mounts[f"all://[{hostname}]"] = None
        elif hostname.lower() == "localhost":
            mounts[f"all://{hostname}"] = None
        else:
            mounts[f"all://*{hostname}"] = None
    return mounts


def _parses(url: str) -> bool:
    """Whether ``url`` has a scheme, a host and a port httpx can read."""
    try:
        parsed = urllib.parse.urlsplit(url)
        parsed.port  # noqa: B018 — reading it validates it
    except ValueError:
        return False
    return bool(parsed.scheme and parsed.hostname)


def _is_ip(hostname: str, version: int) -> bool:
    try:
        address = ipaddress.ip_address(hostname.split("/")[0])
    except ValueError:
        return False
    return address.version == version


# The TLS context every client uses, and the settings it was built from. Kept across
# a fork: see ssl_context.
_context: ssl.SSLContext | None = None
_context_settings: NetworkSettings | None = None


def ssl_context(resolved: NetworkSettings) -> ssl.SSLContext:
    """The verifying TLS context for the resolved CA settings, as httpx builds its default.

    Built once for the same settings and kept, and a forked child keeps its parent's.
    Loading the CA certificates holds OpenSSL's process-wide locks, and a process that
    forks while another of its threads holds them leaves them held for ever in the
    child. So the caller that starts the sender builds the context, on the thread a
    server forks from, and the sender's thread never loads certificates.

    A context of a class ``ssl`` no longer exports is rebuilt. A gevent worker patches
    ``ssl`` after its master built the context, and anyio checks the context's class
    against ``ssl.SSLContext``: on a mismatch it hands the TLS work to a worker thread,
    which under gevent is a greenlet of a hub nothing runs, so no request completes.
    The caller checks the context each time a lane attaches to the sender, so the
    rebuild runs on the caller's thread, before the sender builds the lane's client.
    """
    global _context, _context_settings
    found = _context
    if found is not None and _context_settings == resolved and type(found) is _current_ssl_context_class():
        return found
    # One caller builds and the others wait for it: loading the certificates takes
    # tens of milliseconds. The lock is this process's, so a forked child never waits
    # on one a parent thread held at the fork.
    with process_local.lock("network.ssl_context"):
        found = _context
        if found is not None and _context_settings == resolved and type(found) is _current_ssl_context_class():
            return found
        import ssl

        if resolved.cafile:
            built = ssl.create_default_context(cafile=resolved.cafile)
        elif resolved.capath:
            built = ssl.create_default_context(capath=resolved.capath)
        else:
            import certifi

            built = ssl.create_default_context(cafile=certifi.where())
        _context, _context_settings = built, resolved
        return built


def _current_ssl_context_class() -> type:
    """``ssl.SSLContext`` as the ``ssl`` module exports it now, which gevent replaces."""
    return sys.modules["ssl"].SSLContext


def prepare_clients() -> None:
    """Import every module building a client imports, and build the TLS context.

    For the caller that starts the sender, which must leave the sender thread nothing
    to import and no certificates to load (see :mod:`cmpnd_ingest.sender`).
    """
    import importlib

    for name in ("ssl", "httpx"):
        importlib.import_module(name)
    ssl_context(settings())


def client_kwargs(*, asynchronous: bool, transport: Any = None) -> dict[str, Any]:
    """The arguments that route an httpx client by the resolved settings, never by the environment.

    An injected ``transport`` (a test's) carries its own routing, so it gets no mounts.
    """
    if transport is not None:
        return {"trust_env": False, "transport": transport}
    import httpx

    resolved = settings()
    context = ssl_context(resolved)
    make = httpx.AsyncHTTPTransport if asynchronous else httpx.HTTPTransport
    mounts: dict[str, Any] = {
        pattern: (make(proxy=url, verify=context) if url is not None else None)
        for pattern, url in resolved.proxies.items()
    }
    return {"trust_env": False, "verify": context, "mounts": mounts}


def endpoint_problem(endpoint: str) -> str | None:
    """Why ``endpoint`` cannot be sent to, or None when it can."""
    try:
        parsed = urllib.parse.urlsplit(endpoint)
    except ValueError:
        return f"the endpoint {endpoint!r} is not a URL"
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return f"the endpoint {endpoint!r} is not an http or https URL with a host"
    try:
        parsed.port  # noqa: B018 — reading it validates it
    except ValueError:
        return f"the endpoint {endpoint!r} has a port that is not a number from 0 to 65535"
    return None
