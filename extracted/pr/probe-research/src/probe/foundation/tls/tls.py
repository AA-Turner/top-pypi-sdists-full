"""The one TLS trust decision for every connection this package opens (plan item (l)). Stdlib only.

Why, the tiers and the shared-context rules: DESIGN.md (tls.py).
"""

from __future__ import annotations

import os
import re
import ssl
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from ..durable import home_look, homedir
from ..machine_slot import is_our_address
from ..safe_warn.safe_warn import warn
from .server_ca import (
    CA_BUNDLE_ENV, CA_HOSTS_ENV, INLINE_PREFIX, CaBundleError, SavedServers, ServerCas, choose_server_cas, get_config_path,
    load_saved_servers, make_trust, read_ca_value,
)

#: OpenSSL's pair (tier 1): variable, load keyword, the built-in path's field on
#: ssl.get_default_verify_paths().
_OPENSSL_PAIR: tuple[tuple[str, str, str], ...] = (
    ("SSL_CERT_FILE", "cafile", "openssl_cafile"),
    ("SSL_CERT_DIR", "capath", "openssl_capath"),
)
#: Tier 2, highest first; the first usable one is ADDED to the defaults.
_EXTRA_BUNDLES: tuple[str, ...] = ("REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")
#: The variables that name a CA file, folder or folder list for every host (`_get_usable`).
_SHARED_ENV_NAMES: tuple[str, ...] = tuple(name for name, _, _ in _OPENSSL_PAIR) + _EXTRA_BUNDLES
#: Every variable that names a CA: those, and the one for the person's own server alone (`server_ca.py`).
CA_ENV_NAMES: tuple[str, ...] = (*_SHARED_ENV_NAMES, CA_BUNDLE_ENV)

_lock = threading.RLock()
#: Env values and the servers' own CAs -> the context built from them, newest last, at most CACHE_SLOTS (None: empty).
#: One entry per process, except the daemon host, where each session's run has its own.
_cached: dict[tuple, ssl.SSLContext] | None = None
CACHE_SLOTS = 16
#: How long a caller waits for another's build of the same variables before it builds its own.
BUILD_WAIT_S = 30.0
#: Variables whose context a caller is building now; others with the same wait (`ssl_context`).
_building: dict[tuple, threading.Event] = {}
#: (variable, value) pairs already warned about: a bad path costs ONE line per process.
_warned: set[tuple[str, str]] = set()

#: (variable, value, what is wrong with it), collected while building.
_Problem = tuple[str, str, str]
#: certifi's certificates as read once by `keep_certifi_bundle` (a Probe service's relay, at its start), if it was: a
#: context built later never reads the file again, so one built for a new caller while the home its venv lives on
#: stopped answering never waits on it (cluster smoke S6).
_kept_certifi: list[str] = []
_PEM_CERTIFICATE = re.compile(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----\n?", re.S)


def _reset_lock_after_fork() -> None:
    # A fork mid-build (a DataLoader worker) would leave the child's lock held forever and its
    # first client hung. The cached context itself is safe to inherit.
    global _lock, _building
    _lock = threading.RLock()
    _building = {}  # its builders are the parent's threads: none runs here


if hasattr(os, "register_at_fork"):  # POSIX only
    os.register_at_fork(after_in_child=_reset_lock_after_fork)


#: The variables a server's own CA is found by.
_SERVER_CA_NAMES = ("PROBE_CONFIG_PATH", "XDG_CONFIG_HOME", "PROBE_BASE_URL", CA_BUNDLE_ENV, CA_HOSTS_ENV)
#: The config's path and those variables' values -> what the last look said (`load_cas`).
_last_cas: dict[tuple, ServerCas] = {}


def load_servers(environ=None) -> SavedServers:
    """The servers this machine's config names, with the CA saved for each."""
    return load_saved_servers(os.environ if environ is None else environ, homedir.home)


def load_cas(environ=None) -> ServerCas:
    """What each server is trusted with besides the public CAs (`server_ca.py`). The config and a CA's file are read as
    every look at the home is (`home_look`): in a job, one that does not answer costs one hand-back, then what the last
    look said serves, else what the environment itself carries (not `is_whole`). Never raises."""
    env = os.environ if environ is None else environ
    # Read here: a look may run on another thread, and a hosted session's environment is its own thread's.
    named = {name: env[name] for name in _SERVER_CA_NAMES if env.get(name)}
    home = homedir.home()
    path = get_config_path(named, lambda: home)
    unanswered: list[Path] = []

    def look(read: Callable[[], Any], folder: Path) -> Any:
        found = home_look.run_home_look(read, None, folder)
        if found is None:
            unanswered.append(folder)
        return found

    def read_value(value: str) -> str:
        if value.startswith(INLINE_PREFIX):
            return read_ca_value(value)
        found = look(lambda: read_ca_value(value), Path(value).parent)
        if found is None:
            raise CaBundleError("its file did not answer")
        return found

    # Never the helper a service's start runs on (`service_api.handoff`): a start takes seconds, and this would wait.
    saved = look(lambda: load_saved_servers(named, lambda: home), path.parent)
    found = choose_server_cas(saved, named, is_our_address, read_value)
    key = (str(path), *(named.get(name) for name in _SERVER_CA_NAMES))
    if unanswered:
        last = _last_cas.get(key)
        return replace(found, is_whole=False) if last is None else last
    _last_cas.pop(key, None)
    _last_cas[key] = found
    while len(_last_cas) > CACHE_SLOTS:
        _last_cas.pop(next(iter(_last_cas)), None)
    return found


def is_replaced(environ=None) -> str | None:
    """The variable that names every CA this process trusts, a server's own included (tier 1), or None."""
    env = os.environ if environ is None else environ
    return next((name for name, _, _ in _OPENSSL_PAIR if env.get(name) and _get_usable(name, env[name], [])), None)


def ssl_context(environ=None, server_cas: ServerCas | None = None) -> ssl.SSLContext:
    """The shared verifying context: pass it as httpx ``verify=`` / urllib ``context=``.
    ``environ``: another process's variables (the Probe service relaying a training process's
    request, plan D10) instead of this one's. ``server_cas``: `load_cas`'s answer, when the caller has it.

    First usable wins: ``SSL_CERT_FILE``/``SSL_CERT_DIR`` (replace the defaults), else
    ``REQUESTS_CA_BUNDLE``/``CURL_CA_BUNDLE`` ADDED to the OS store plus certifi, and a server's own CA
    (`load_cas`) to those for that server's hosts. Never
    raises; every branch verifies certificates and hostnames. One per set of those variables,
    never mutated (so no ``http2=``; tests/test_tls_trust.py): an edited bundle needs a restart.
    """
    global _cached
    env = os.environ if environ is None else environ
    cas = load_cas(environ) if server_cas is None else server_cas
    key = (*(env.get(name) or None for name in _SHARED_ENV_NAMES), cas)
    fresh: list[_Problem] = []
    pending: threading.Event | None = None
    # Registered and released in one try: an interrupt anywhere (a SIGINT, an
    # eval harness's alarm) never leaves the variables marked as being built.
    try:
        while True:
            with _lock:
                hit = (_cached or {}).get(key)
                if hit is not None:
                    return hit
                building = _building.get(key)
                if building is None:
                    pending = _building[key] = threading.Event()
                    break
            # Another caller is building these variables: use theirs. A hung one (a stuck mount)
            # costs a waiter BUILD_WAIT_S, then it builds its own; either context is right.
            if not building.wait(BUILD_WAIT_S):
                break
        # Built OUTSIDE the lock: in the daemon host, one run's path on a hung mount must not
        # stall every other run's next client.
        problems: list[_Problem] = []
        context = _build(problems, env, cas)
        with _lock:
            cache = dict(_cached or {})
            cache.pop(key, None)
            cache[key] = context
            while len(cache) > CACHE_SLOTS:
                cache.pop(next(iter(cache)))
            _cached = cache
            for name, value, problem in problems:
                if (name, value) not in _warned:
                    _warned.add((name, value))
                    fresh.append((name, value, problem))
    finally:
        if pending is not None:
            try:
                pending.set()
            finally:
                with _lock:
                    if _building.get(key) is pending:
                        del _building[key]
    # Emitted OUTSIDE the lock: a warnings hook (a logging handler, a harness's
    # showwarning) that builds a client of its own would otherwise deadlock on it.
    for name, value, problem in fresh:
        warn(
            f"probe: {name}={value!r} {problem}; ignoring it for TLS verification. "
            "Restart the process after fixing it: the certificates are read once."
        )
    return context


def _build(problems: list[_Problem], env=None, cas: ServerCas = ServerCas()) -> ssl.SSLContext:
    env = os.environ if env is None else env
    if cas.problem is not None:
        problems.append(cas.problem)
    try:
        context = _load_openssl_pair(problems, env)
        return context if context is not None else make_trust(lambda: _make_public_context(problems, env), cas)
    except Exception:  # noqa: BLE001 -- trust setup may never crash a caller
        # Still verifying: an empty store refuses every handshake (fails closed), the right
        # failure for a broken OpenSSL.
        return ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def _make_public_context(problems: list[_Problem], env) -> ssl.SSLContext:
    """Tiers 2 and 3: the OS store and certifi, and the first usable extra bundle."""
    context = _defaults()
    for name in _EXTRA_BUNDLES:
        if _add(context, name, problems, env):
            break
    return context


def _load_openssl_pair(problems: list[_Problem], env=None) -> ssl.SSLContext | None:
    """Tier 1, or None when neither variable names anything usable.

    Mirrors ``set_default_verify_paths``: each half comes from its variable
    when set, else from OpenSSL's built-in path for that half. A set-but-broken
    half also takes the built-in path, with a warning.
    """
    env = os.environ if env is None else env
    defaults = ssl.get_default_verify_paths()
    context: ssl.SSLContext | None = None
    has_used_variable = False
    for name, keyword, builtin_field in _OPENSSL_PAIR:
        value = env.get(name)
        where = _get_usable(name, value, problems) if value else None
        if where is not None:
            try:
                context = _load(context, where)
                has_used_variable = True
                continue
            except (OSError, ValueError) as exc:  # ssl.SSLError is an OSError
                problems.append((name, value or "", _describe_no_certificate(exc)))
        builtin = getattr(defaults, builtin_field, None)
        if builtin and os.path.exists(builtin):
            try:
                context = _load(context, {keyword: builtin})
            except (OSError, ValueError):
                pass  # the platform's own path is unreadable: nothing to add
    return context if has_used_variable else None


def _add(context: ssl.SSLContext, name: str, problems: list[_Problem], env=None) -> bool:
    """Load ``name``'s bundle into ``context``; True when it held a certificate."""
    value = (os.environ if env is None else env).get(name)
    if not value:
        return False  # unset and empty are the same: `requests` treats "" as unset too
    where = _get_usable(name, value, problems)
    if where is None:
        return False
    try:
        context.load_verify_locations(**where)
        return True
    except (OSError, ValueError) as exc:
        problems.append((name, value, _describe_no_certificate(exc)))
        return False


def _load(context: ssl.SSLContext | None, where: dict[str, str]) -> ssl.SSLContext:
    if context is None:
        return ssl.create_default_context(**where)
    context.load_verify_locations(**where)
    return context


def _get_usable(name: str, value: str, problems: list[_Problem]) -> dict[str, str] | None:
    """``{"cafile": ...}`` or ``{"capath": ...}`` for a readable path, else None."""
    if os.path.isdir(value):
        return {"capath": value}
    if os.path.isfile(value) and os.access(value, os.R_OK):
        return {"cafile": value}
    # OpenSSL reads SSL_CERT_DIR as a separator-joined LIST of directories.
    if os.pathsep in value and any(os.path.isdir(p) for p in value.split(os.pathsep) if p):
        return {"capath": value}
    problems.append((name, value, "does not exist or cannot be read"))
    return None


def _describe_no_certificate(exc: BaseException) -> str:
    return f"holds no usable certificate ({type(exc).__name__})"


def _defaults() -> ssl.SSLContext:
    """The OS store plus certifi: every root either stack trusted before, together."""
    context = ssl.create_default_context()  # OS verify paths; Windows' system store too
    if os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR"):
        # Set but unusable (else tier 1 won), and OpenSSL's default loader reads them in place of
        # its built-in paths: load those by name so a typo'd variable cannot empty the OS store.
        paths = ssl.get_default_verify_paths()
        for keyword, path in (("cafile", paths.openssl_cafile), ("capath", paths.openssl_capath)):
            if path and os.path.exists(path):
                try:
                    context.load_verify_locations(**{keyword: path})
                except (OSError, ValueError):
                    pass
    try:
        if _kept_certifi:
            context.load_verify_locations(cadata=_kept_certifi[0])
        else:
            import certifi

            context.load_verify_locations(cafile=certifi.where())
    except Exception:  # noqa: BLE001 -- certifi absent or its bundle unreadable
        pass
    return context


def keep_certifi_bundle() -> None:
    """Read certifi's bundle now and build every later context from that copy (`_kept_certifi`). For a long-lived
    process that builds contexts for callers that come later (the Probe service's relay): call it at its start. A
    certifi upgrade is seen at the next start, as an edited bundle is. Never raises: no certifi keeps nothing."""
    try:
        import certifi

        with open(certifi.where(), encoding="utf-8", errors="replace") as bundle:
            text = bundle.read()
    except Exception:  # noqa: BLE001 -- certifi absent or its bundle unreadable: contexts read it as before
        return
    # Its certificates only: `cadata` takes ASCII, and older bundles name some authorities in UTF-8 comments.
    certificates = "".join(_PEM_CERTIFICATE.findall(text))
    if certificates:
        _kept_certifi[:] = [certificates]
