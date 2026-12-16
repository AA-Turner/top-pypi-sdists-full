"""The platform's three addresses, how the SDK learns them, and which one each route goes to.

The platform answers on three addresses. The app address serves the web pages
people open, the API address serves every API route, and the ingest address
serves the routes that record traces, evals and optimization runs. A user names
one of them, the platform's address, with ``CMPND_ENDPOINT`` or an ``endpoint=``
argument, and the platform states the other two on
``GET /api/v1/platform/addresses``. It may state different addresses for
different API keys, so the SDK asks with the key it holds, and without one when
it holds none.

- The SDK keeps each answer in this process and in ``platform-addresses.json``
  beside the saved logins, under the platform's address and a fingerprint of the
  key. The file never holds a key.
- The hosted platform's addresses are built in. They serve until the platform has
  answered for the key, and again whenever it cannot be asked. Nothing waits for
  the hosted platform to answer: the SDK asks in the background.
- Another platform has no built-in answer, so the first request that needs an
  address asks and waits.
- A server that answers the route with 404 predates it, and serves every role on
  its one address. That is its true answer, not a guess: a server older than the
  route has no setting that splits its hosts. Self-hosted servers keep the release
  they installed while the SDK releases on its own schedule, so the SDK keeps
  working against them, and the hourly refresh picks up the route once the server
  is upgraded.
- The SDK asks again in the background once an answer is an hour old, right
  after ``cmpnd login``, and at once when a kept address does not connect or
  answers a route with a 404 that says the route is missing. A background
  lookup that fails waits a minute before the next one.

:class:`Endpoints` is the platform at one address, with the key that asks, and
:meth:`Endpoints.addresses` returns its :class:`Addresses`. Every request the
SDK sends takes its base from :meth:`Addresses.base_for`, which sends an ingest
route to the ingest address and every other route to the API address.

This module imports only the standard library. A hosted kernel never asks for a
platform's addresses: its sandbox refuses, and its traces go to the worker's
collector.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import process_local

if TYPE_CHECKING:
    import httpx

# The hosted platform's addresses.
HOSTED_APP = "https://platform.cmpnd.ai"
HOSTED_API = "https://api.cmpnd.ai"
HOSTED_INGEST = "https://ingest.cmpnd.ai"

# The route a platform states its addresses on.
ADDRESSES_PATH = "/api/v1/platform/addresses"

# A hosted kernel's environment holds this variable, and nothing reaches the platform from there.
_SANDBOX_ENV = "CMPND_SANDBOX"

# The longest a lookup of a platform's addresses waits, in seconds.
_LOOKUP_TIMEOUT_SECONDS = 10.0

# Every route the ingest address answers, as ``METHOD pattern``. A ``{name}``
# segment matches any one path segment. The server's own list must name the
# same routes, and a test checks the two against each other.
INGEST_ROUTES: tuple[str, ...] = (
    "GET /api/v1/optimizations/{id}/program",
    "PATCH /api/v1/evals/{id}",
    "PATCH /api/v1/optimizations/{id}/progress",
    "PATCH /api/v1/traces/{id}/labels",
    "POST /api/v1/eval-runs/{id}/examples",
    "POST /api/v1/evals",
    "POST /api/v1/optimizations/reserve",
    "POST /api/v1/optimizations/{id}/iterations",
    "POST /api/v1/optimizations/{id}/record-attempts",
    "POST /api/v1/traces",
    # This SDK posts no list here; serve keeps the route for older SDKs.
    "POST /api/v1/traces/batch",
    "POST /api/v1/traces/{id}/finalize",
    "POST /api/v1/traces/{id}/spans",
    "POST /api/v1/traces/{id}/start",
    "PUT /api/v1/eval-runs/{id}/examples",
    "PUT /api/v1/optimizations/{id}",
    "PUT /api/v1/optimizations/{id}/checkpoint",
    "PUT /api/v1/programs/by-name/{name}",
)


def _compile(route: str) -> tuple[str, re.Pattern[str]]:
    method, pattern = route.split(" ", 1)
    parts = (r"[^/]+" if re.fullmatch(r"\{[^/{}]+\}", s) else re.escape(s) for s in pattern.split("/"))
    return method, re.compile("/".join(parts))


_INGEST_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(_compile(r) for r in INGEST_ROUTES)


def is_ingest_route(method: str, path: str) -> bool:
    """Whether ``method path`` is one of :data:`INGEST_ROUTES`. A query string is ignored."""
    method = method.upper()
    path = path.split("?", 1)[0].split("#", 1)[0]
    return any(m == method and p.fullmatch(path) for m, p in _INGEST_PATTERNS)


def _address(value: str) -> str:
    return value.strip().rstrip("/")


class PlatformAddressesUnavailable(RuntimeError):
    """The platform's API and ingest addresses could not be learned."""


class PlatformAddressesRefused(PlatformAddressesUnavailable):
    """The platform refused the API key that asked for its addresses (HTTP 401)."""


@dataclass(frozen=True)
class Addresses:
    """A platform's app, API and ingest origins, each without a trailing slash."""

    app: str
    api: str
    ingest: str

    def base_for(self, method: str, path: str) -> str:
        """The address that answers ``method path``: ingest for an ingest route, else the API."""
        return self.ingest if is_ingest_route(method, path) else self.api

    def url(self, method: str, path: str) -> str:
        """The full URL of ``method path``, on the address that answers it."""
        return self.base_for(method, path) + path


HOSTED = Addresses(app=HOSTED_APP, api=HOSTED_API, ingest=HOSTED_INGEST)

# How long an answer serves before the SDK asks again in the background, in seconds.
REFRESH_AFTER_SECONDS = 3600.0

# How long a failed background lookup waits before the next one, in seconds.
RETRY_AFTER_FAILURE_SECONDS = 60.0


@dataclass(frozen=True)
class Endpoints:
    """The platform at ``app``, the address a user names, and the key that asks it for its addresses.

    ``app`` names saved logins and the web pages the SDK links to. Building this
    value never touches the network: :meth:`addresses` learns the API and ingest
    addresses on first use. Two values for one platform compare equal whatever
    their keys, and neither shows its key.
    """

    app: str
    api_key: str | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "app", _address(self.app))

    def with_key(self, api_key: str | None) -> Endpoints:
        """The same platform, asked with ``api_key``."""
        return self if api_key == self.api_key else Endpoints(self.app, api_key)

    def addresses(self) -> Addresses:
        """The platform's addresses for this key: the kept answer, else the hosted built-in one, else asked now.

        Asking now happens only for a platform other than the hosted one that has
        never answered for this key. It raises :class:`PlatformAddressesRefused` for a key
        it refuses, and :class:`PlatformAddressesUnavailable` when it cannot be asked.
        """
        return _resolve(self.app, self.api_key)

    def kept(self) -> Addresses | None:
        """The addresses :meth:`addresses` would give without asking now, or None when it would ask.

        For a caller that must not wait on the network, such as the exporter's
        event loop: it gives the kept answer or the hosted built-in one, and starts
        the same background refresh :meth:`addresses` starts.
        """
        return _kept(self.app, self.api_key)

    def base_for(self, method: str, path: str) -> str:
        return self.addresses().base_for(method, path)

    def url(self, method: str, path: str) -> str:
        return self.addresses().url(method, path)

    def refresh(self) -> Addresses | None:
        """Ask the platform for its addresses now, and keep the answer. None when it cannot be asked."""
        if _sandboxed():
            return None
        try:
            return _ask(self.app, self.api_key)
        except PlatformAddressesUnavailable:
            return None

    def rediscover(self, method: str, path: str, failed: str) -> Addresses | None:
        """Ask again after ``failed`` did not serve ``method path``, and return the addresses when it moved.

        Called when an address did not connect or answered a route with a 404 that
        says the route is missing. The answer counts as moved when it sends the route
        anywhere but ``failed``, so a caller whose request was in flight while another
        thread learned the new address moves too. When the platform cannot be asked,
        the hosted platform goes back to its built-in addresses, and another platform
        keeps the ones it has.
        """
        after = self.refresh()
        if after is None:
            if self.app == HOSTED_APP:
                _forget(self.app, self.api_key)
                after = HOSTED
            else:
                after = self.kept()
        if after is None or after.base_for(method, path) == _address(failed):
            return None
        return after


# The error code serve's 404 carries for a path no route serves.
ROUTE_NOT_FOUND = "route_not_found"


def answers_a_missing_route(response: httpx.Response) -> bool:
    """Whether ``response`` is a 404 that says this address does not serve the route.

    Serve answers a path no route serves with its error envelope and the error code
    ``route_not_found``, and a load balancer answers a hostname it routes nowhere
    with a 404 that is not JSON. Both say the address is wrong for the route. A 404
    with any other error code is a missing record on a route the address serves.
    """
    if response.status_code != 404:
        return False
    try:
        body = response.json()
    except ValueError:
        return True
    return isinstance(body, dict) and body.get("error_code") == ROUTE_NOT_FOUND


def fingerprint(api_key: str | None) -> str:
    """What names a key in the kept answers: a hash, never the key."""
    if not api_key:
        return "anonymous"
    return hashlib.sha256(b"cmpnd platform addresses\0" + api_key.encode()).hexdigest()[:32]


@dataclass(frozen=True)
class _Answer:
    addresses: Addresses
    # When the platform gave it, in seconds since the epoch.
    at: float


_lock = process_local.Lock()
_known: dict[tuple[str, str], _Answer] = {}
# The lookups running in the background. A forked child inherits the set but not
# the threads, so the set belongs to the process that filled it.
_asking: set[tuple[str, str]] = set()
_asking_pid = os.getpid()
# When each platform and key's last background lookup failed, in monotonic seconds.
_failed_at: dict[tuple[str, str], float] = {}


def _sandboxed() -> bool:
    return os.environ.get(_SANDBOX_ENV) == "1"


def _resolve(app: str, api_key: str | None) -> Addresses:
    found = _kept(app, api_key)
    if found is not None:
        return found
    if _sandboxed():
        raise PlatformAddressesUnavailable(f"a hosted kernel does not ask {app} for its addresses")
    return _ask(app, api_key)


def _kept(app: str, api_key: str | None) -> Addresses | None:
    entry = (app, fingerprint(api_key))
    with _lock:
        answer = _known.get(entry)
    if answer is None and not _sandboxed():
        answer = _read_disk().get(entry)
        if answer is not None:
            with _lock:
                _known.setdefault(entry, answer)
    if answer is not None:
        if time.time() - answer.at > REFRESH_AFTER_SECONDS:
            _refresh_later(app, api_key)
        return answer.addresses
    if app == HOSTED_APP:
        _refresh_later(app, api_key)
        return HOSTED
    return None


def _ask(app: str, api_key: str | None) -> Addresses:
    """Ask the platform at ``app`` for its addresses with ``api_key``, and keep the answer."""
    found = _discover(app, api_key)
    answer = _Answer(found, time.time())
    entry = (app, fingerprint(api_key))
    with _lock:
        _known[entry] = answer
    _write_disk(entry, answer)
    return found


def _refresh_later(app: str, api_key: str | None) -> None:
    """Ask in the background, once at a time for each platform and key.

    A failure keeps what serves now, and the next lookup waits
    :data:`RETRY_AFTER_FAILURE_SECONDS`, so a platform that cannot be asked is not
    asked on every request.
    """
    if _sandboxed():
        return
    global _asking_pid
    entry = (app, fingerprint(api_key))
    with _lock:
        if _asking_pid != os.getpid():
            _asking.clear()
            _asking_pid = os.getpid()
        if entry in _asking:
            return
        failed_at = _failed_at.get(entry)
        if failed_at is not None and time.monotonic() - failed_at < RETRY_AFTER_FAILURE_SECONDS:
            return
        _asking.add(entry)

    def ask() -> None:
        try:
            _ask(app, api_key)
            with _lock:
                _failed_at.pop(entry, None)
        except PlatformAddressesUnavailable:
            with _lock:
                _failed_at[entry] = time.monotonic()
        finally:
            with _lock:
                _asking.discard(entry)

    threading.Thread(target=ask, name="cmpnd-platform-addresses", daemon=True).start()


def _forget(app: str, api_key: str | None) -> None:
    entry = (app, fingerprint(api_key))
    with _lock:
        _known.pop(entry, None)
    data = _read_all()
    kept = data.get(app)
    if isinstance(kept, dict) and kept.pop(entry[1], None) is not None:
        _write_all(data)


def _new_client() -> httpx.Client:
    """The client a lookup uses: the release's ``User-Agent`` and the resolved proxy and CA settings."""
    import httpx

    from . import network, user_agent

    return httpx.Client(
        headers=user_agent.headers(),
        timeout=_LOOKUP_TIMEOUT_SECONDS,
        **network.client_kwargs(asynchronous=False),
    )


def _discover(app: str, api_key: str | None) -> Addresses:
    """Ask the platform at ``app`` for its addresses, with ``api_key`` when there is one."""
    import httpx

    url = app + ADDRESSES_PATH
    headers = {"X-API-Key": api_key} if api_key else {}
    try:
        with _new_client() as client:
            response = client.get(url, headers=headers)
    except httpx.HTTPError as exc:
        raise PlatformAddressesUnavailable(
            f"could not ask the Cmpnd server at {app} for its addresses ({type(exc).__name__}: {exc}). "
            "Check CMPND_ENDPOINT."
        ) from exc
    if response.status_code == 404:
        # The server predates the route. No release older than the route can serve
        # its roles on separate hosts, so every role is on this address: the
        # server's true answer, kept and refreshed like any other. Self-hosted
        # servers keep the release they installed while the SDK releases on its own
        # schedule, so an older server must keep working with a newer SDK.
        return Addresses(app=app, api=app, ingest=app)
    if response.status_code == 401:
        raise PlatformAddressesRefused(
            f"the Cmpnd server at {app} refused the API key. Check CMPND_API_KEY or --api-key, or run `cmpnd login`."
        )
    if response.status_code >= 400:
        raise PlatformAddressesUnavailable(
            f"the Cmpnd server at {app} answered HTTP {response.status_code} to GET {ADDRESSES_PATH}."
        )
    try:
        found = _addresses_from(response.json())
    except ValueError:
        found = None
    if found is None:
        raise PlatformAddressesUnavailable(
            f"the Cmpnd server at {app} answered GET {ADDRESSES_PATH} with no app, api and ingest origins."
        )
    return found


def _addresses_from(body: Any) -> Addresses | None:
    if not isinstance(body, dict):
        return None
    values = [body.get(k) for k in ("app", "api", "ingest")]
    if not all(isinstance(v, str) and re.match(r"https?://[^/\s]+", v) for v in values):
        return None
    app, api, ingest = (_address(v) for v in values)  # pyright: ignore[reportArgumentType]
    return Addresses(app=app, api=api, ingest=ingest)


def config_dir() -> Path:
    """Where the SDK keeps what it saves: ``$CMPND_CONFIG_DIR``, else ``~/.config/cmpnd``."""
    override = os.environ.get("CMPND_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".config" / "cmpnd"


def _cache_path() -> Path:
    return config_dir() / "platform-addresses.json"


def _read_all() -> dict[str, Any]:
    try:
        data = json.loads(_cache_path().read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_disk() -> dict[tuple[str, str], _Answer]:
    """The kept answers: ``{platform address: {key fingerprint: {app, api, ingest, at}}}``."""
    kept: dict[tuple[str, str], _Answer] = {}
    for app, by_key in _read_all().items():
        if not isinstance(by_key, dict):
            continue
        for fp, body in by_key.items():
            found = _addresses_from(body)
            at = body.get("at") if isinstance(body, dict) else None
            if found is not None and isinstance(at, int | float):
                kept[(app, fp)] = _Answer(found, float(at))
    return kept


def _write_all(data: dict[str, Any]) -> None:
    """Replace the file whole, 0600 in a 0700 folder. A failure leaves the answer kept in memory only."""
    # tempfile pulls in shutil and zlib, which the worker kernel's CPython lacks;
    # the kernel never discovers, so only this write needs it.
    import tempfile

    path = _cache_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".platform-addresses.")
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2, sort_keys=True)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except OSError:
        pass


def _write_disk(entry: tuple[str, str], answer: _Answer) -> None:
    data = _read_all()
    by_key = data.get(entry[0])
    by_key = by_key if isinstance(by_key, dict) else {}
    by_key[entry[1]] = {**asdict(answer.addresses), "at": answer.at}
    data[entry[0]] = by_key
    _write_all(data)
