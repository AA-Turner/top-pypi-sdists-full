"""Vercel Marketplace resource tokens for apps that run on Vercel.

A Vercel project connected to a Raindrop resource can send with a short-lived
token that Vercel mints for the deployment, instead of ``RAINDROP_WRITE_KEY``::

    import raindrop.analytics as raindrop
    from raindrop.vercel import integration_token

    raindrop.init(api_key=lambda: integration_token("raindrop"))

This mirrors ``getIntegrationToken`` from the ``@vercel/integrations`` npm
package: the same request, the same error codes and the same caching. A token
is reused until 2 minutes before it expires, refreshed in the background
during the minute after that, and minted again (blocking) in its last minute.
Concurrent callers share one request, and failures are not cached.

Minting needs the deployment's OIDC token. It's taken from, in order:

1. the current request's ``x-vercel-oidc-token`` header: passed as
   ``oidc_token=``, or read through ``vercel.headers``, which Vercel's Python
   runtime sets for each request when the ``vercel`` (or ``vercel-headers``)
   package is installed;
2. ``VERCEL_OIDC_TOKEN_FILE`` or ``VERCEL_OIDC_TOKEN`` (``vercel env pull``
   locally);
3. the most recent OIDC token seen anywhere in the process, while it's
   unexpired. Every request in a deployment carries the same identity, so any
   recent one works.

Raindrop sends from a background thread, which sees no request headers, so it
uses the most recent token. Importing this module notes each request's token
as the runtime sets ``vercel.headers``, so that token is there from the first
request on.
"""

from __future__ import annotations

import base64
import functools
import hashlib
import importlib
import inspect
import json
import math
import os
import threading
import time
import urllib.parse
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeoutError
from contextlib import contextmanager
from typing import Any, Callable, Dict, Iterator, Mapping, Optional, Tuple

import requests

from raindrop._write_key import is_valid_key, safe_code
from raindrop.version import VERSION

__all__ = ["IntegrationTokenError", "integration_token"]


API_BASE_URL = "https://api.vercel.com/v1"

_REFRESH_BEFORE_EXPIRY_SECONDS = 60.0
_BACKGROUND_REFRESH_BEFORE_EXPIRY_SECONDS = 2 * _REFRESH_BEFORE_EXPIRY_SECONDS
# encodeURIComponent's unreserved set, so a resource path matches the npm package's.
_PATH_SAFE = "!~*'()"
_OIDC_HEADER = "x-vercel-oidc-token"


class IntegrationTokenError(Exception):
    """Vercel couldn't issue a resource token.

    ``code`` is Vercel's error code (for example ``not_found``, ``forbidden``,
    ``invalid_resource``, ``ambiguous_resource``), ``request_failed`` when the
    response carried none, ``invalid_response`` for a malformed success, or
    ``oidc_token_unavailable`` when no deployment OIDC token is available.
    ``detail`` holds Vercel's own message; it's kept out of ``str()``.
    """

    def __init__(
        self,
        message: str,
        *,
        code: str,
        status: Optional[int] = None,
        detail: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.detail = detail
        self.metadata: Dict[str, Any] = dict(metadata or {})


class _Entry:
    """One resource's current token and its one in-flight mint, if any."""

    __slots__ = ("token", "expires_at", "inflight")

    def __init__(self) -> None:
        self.token: Optional[str] = None
        self.expires_at: Optional[float] = None
        self.inflight: Optional[Future[str]] = None

    def remaining(self, now: float) -> Optional[float]:
        if self.token is None or self.expires_at is None:
            return None
        return self.expires_at - now


_cache: Dict[str, _Entry] = {}
_lock = threading.Lock()
_minting = threading.local()
# The most recent deployment OIDC token seen in the process, and its expiry
# (wall clock, from its exp claim).
_recent_oidc: Optional[Tuple[str, Optional[float]]] = None
_recent_lock = threading.Lock()
# vercel.headers.get_headers, looked up once; False when it isn't installed.
_get_headers: Any = None


def _install_header_observer() -> None:
    """Note each request's OIDC token as Vercel's runtime sets its headers.

    The runtime calls ``vercel.headers.set_headers`` at the start of every
    request; wrapping it lets background sends use a token from the first
    request on, before any send has run on a request's thread.
    """
    try:
        vercel_headers = importlib.import_module("vercel.headers")
    except Exception:
        return
    try:
        current = getattr(vercel_headers, "set_headers", None)
        # After a reload, wrap Vercel's own function again so tokens reach
        # this copy of the module. Only our exact wrapper is unwrapped: one
        # an app stacked on top of it keeps its place.
        installed = getattr(vercel_headers, "_raindrop_set_headers", None)
        original = current.__wrapped__ if installed is not None and current is installed else current
        if not callable(original) or inspect.iscoroutinefunction(original):
            # An async setter would stop looking async behind a sync wrapper.
            return

        @functools.wraps(original)
        def set_headers(*args: Any, **kwargs: Any) -> Any:
            result = original(*args, **kwargs)
            try:
                token = _header_token(args[0] if args else kwargs.get("headers"))
                if token:
                    _observe_oidc_token(token)
            except Exception:
                pass
            return result

        vercel_headers.set_headers = set_headers
        vercel_headers._raindrop_set_headers = set_headers
    except Exception:
        pass


def _reset_after_fork() -> None:
    # A child can't wait on a mint running in its parent's threads.
    global _lock, _minting, _recent_lock
    _lock = threading.Lock()
    _recent_lock = threading.Lock()
    _minting = threading.local()
    _cache.clear()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_after_fork)


def integration_token(
    resource: str,
    *,
    role: Optional[str] = None,
    team_id: Optional[str] = None,
    vercel_token: Optional[str] = None,
    oidc_token: Optional[str] = None,
    timeout: float = 10.0,
) -> str:
    """A resource token for ``resource``, minted with the deployment's OIDC token.

    Args:
        resource: The product alias (``"raindrop"``), ``alias/PREFIX`` for a
            project connection with an environment variable prefix, or a
            resource id.
        role: A resource role, when the resource defines roles.
        team_id: The Vercel team, when it can't be inferred.
        vercel_token: A token to mint with instead of the deployment's OIDC token.
        oidc_token: The current request's ``x-vercel-oidc-token`` header, when
            the app has it at hand.
        timeout: Seconds to wait for Vercel.

    Raises:
        IntegrationTokenError: Vercel didn't issue a token.
    """
    if not resource:
        raise IntegrationTokenError("`resource` is required.", code="invalid_resource")
    if oidc_token:
        _observe_oidc_token(oidc_token)
    else:
        _observe_request_header()
    url = f"{API_BASE_URL}/integrations/resources/{urllib.parse.quote(resource, safe=_PATH_SAFE)}/token"
    query = {name: value for name, value in (("role", role), ("teamId", team_id)) if value}
    if query:
        url = f"{url}?{urllib.parse.urlencode(query)}"
    key = url
    if vercel_token is not None:
        key = f"{url} {hashlib.sha256(vercel_token.encode('utf-8')).hexdigest()}"
    return _cached_token(
        key,
        lambda: _mint(url, vercel_token if vercel_token is not None else _deployment_oidc_token(oidc_token), timeout),
        timeout,
    )


def _cached_token(key: str, mint: Callable[[], Tuple[str, float]], timeout: float) -> str:
    if key in getattr(_minting, "keys", ()):
        # The mint itself asked for this token: waiting on our own future
        # would deadlock.
        raise IntegrationTokenError("A resource token was requested while minting it.", code="reentrant_mint")
    with _lock:
        now = time.monotonic()
        _prune(now)
        entry = _cache.setdefault(key, _Entry())
        remaining = entry.remaining(now)
        if remaining is not None and remaining > _BACKGROUND_REFRESH_BEFORE_EXPIRY_SECONDS:
            return entry.token  # type: ignore[return-value]
        if remaining is not None and remaining > _REFRESH_BEFORE_EXPIRY_SECONDS:
            if entry.inflight is None:
                _start_background(key, entry, mint)
            return entry.token  # type: ignore[return-value]
        owner = entry.inflight is None
        if owner:
            entry.inflight = Future()
        future = entry.inflight
    if owner:
        _run_mint(key, entry, future, mint)  # type: ignore[arg-type]
        return future.result()  # type: ignore[union-attr]
    try:
        # A caller joining another's mint waits no longer than its own timeout.
        return future.result(timeout=timeout)  # type: ignore[union-attr]
    except FutureTimeoutError:
        raise IntegrationTokenError(
            "Timed out waiting for a resource token being minted.", code="request_failed"
        ) from None


def _prune(now: float) -> None:
    for key in [k for k, e in _cache.items() if e.inflight is None and not (e.remaining(now) or 0) > 0]:
        del _cache[key]


def _start_background(key: str, entry: _Entry, mint: Callable[[], Tuple[str, float]]) -> None:
    future: Future[str] = Future()
    entry.inflight = future
    try:
        threading.Thread(
            target=_run_mint, args=(key, entry, future, mint), name="raindrop-vercel-token", daemon=True
        ).start()
    except Exception:
        entry.inflight = None
        future.cancel()


def _run_mint(key: str, entry: _Entry, future: Future[str], mint: Callable[[], Tuple[str, float]]) -> None:
    requested_at = time.monotonic()
    keys = getattr(_minting, "keys", None)
    if keys is None:
        keys = _minting.keys = set()
    keys.add(key)
    try:
        with _suppress_instrumentation():
            token, expires_in = mint()
    except BaseException as exc:
        with _lock:
            entry.inflight = None
            if not (entry.remaining(time.monotonic()) or 0) > 0:
                entry.token = entry.expires_at = None
        future.set_exception(exc)
        if not isinstance(exc, Exception):
            raise
        return
    finally:
        keys.discard(key)
    with _lock:
        entry.token = token
        entry.expires_at = requested_at + expires_in
        entry.inflight = None
    future.set_result(token)


@contextmanager
def _suppress_instrumentation() -> Iterator[None]:
    """Keep OpenTelemetry HTTP instrumentation off the mint's own requests."""
    try:
        from opentelemetry import context as otel_context

        suppress_key = getattr(otel_context, "_SUPPRESS_INSTRUMENTATION_KEY", None)
    except Exception:
        suppress_key = None
    if suppress_key is None:
        yield
        return
    token = otel_context.attach(otel_context.set_value(suppress_key, True))
    try:
        yield
    finally:
        otel_context.detach(token)


def _token_expiry(token: str) -> Optional[float]:
    """The ``exp`` claim of a JWT, without verifying it, or None."""
    try:
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        exp = claims.get("exp")
        return float(exp) if isinstance(exp, (int, float)) else None
    except Exception:
        return None


def _unexpired(expiry: Optional[float]) -> bool:
    return expiry is None or expiry > time.time()


def _observe_oidc_token(token: str) -> None:
    global _recent_oidc
    if not is_valid_key(token):
        return
    expiry = _token_expiry(token)
    with _recent_lock:
        current = _recent_oidc
        # Keep the longer-lived token: an older request still running can
        # report its token after a newer one.
        if (
            current is None
            or not _unexpired(current[1])
            or expiry is None
            or current[1] is None
            or expiry >= current[1]
        ):
            _recent_oidc = (token, expiry)


def _header_token(headers: Any) -> Optional[str]:
    if not headers:
        return None
    token = headers.get(_OIDC_HEADER)
    if token is None:
        token = next((v for k, v in headers.items() if str(k).lower() == _OIDC_HEADER), None)
    return token if isinstance(token, str) and token else None


def _observe_request_header() -> Optional[str]:
    """The current request's OIDC header, through ``vercel.headers``, if any."""
    global _get_headers
    if _get_headers is None:
        try:
            _get_headers = importlib.import_module("vercel.headers").get_headers
        except Exception:
            _get_headers = False
    if not _get_headers:
        return None
    try:
        token = _header_token(_get_headers())
    except Exception:
        return None
    if token:
        _observe_oidc_token(token)
    return token


def _deployment_oidc_token(oidc_token: Optional[str] = None) -> str:
    if oidc_token and _unexpired(_token_expiry(oidc_token)):
        return oidc_token
    observed = _observe_request_header()
    if observed and _unexpired(_token_expiry(observed)):
        return observed
    # An expired token from the environment can't mint; a newer one seen on
    # a request can.
    path = os.environ.get("VERCEL_OIDC_TOKEN_FILE")
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                token = fh.read().strip()
            if token and _unexpired(_token_expiry(token)):
                return token
        except OSError:
            pass
    token = os.environ.get("VERCEL_OIDC_TOKEN")
    if token and _unexpired(_token_expiry(token)):
        return token
    recent = _recent_oidc
    if recent is not None and _unexpired(recent[1]):
        return recent[0]
    raise IntegrationTokenError(
        "No Vercel OIDC token: pass the request's x-vercel-oidc-token, install the vercel package on Vercel, "
        "or set VERCEL_OIDC_TOKEN (vercel env pull) locally.",
        code="oidc_token_unavailable",
    )


def _mint(url: str, token: str, timeout: float) -> Tuple[str, float]:
    try:
        response = requests.post(
            url,
            headers={
                "accept": "application/json",
                "authorization": f"Bearer {token}",
                "content-type": "application/json",
                "user-agent": f"raindrop-ai-python/{VERSION}",
            },
            timeout=timeout,
        )
    except Exception as exc:
        raise IntegrationTokenError(
            f"Integration token request failed ({type(exc).__name__}).", code="request_failed"
        ) from None
    if not response.ok:
        raise _error_from_response(response)
    try:
        body = response.json()
        minted = body["token"]
        expires_in = float(body["expiresIn"])
    except Exception:
        raise IntegrationTokenError(
            "Integration token response was malformed.", code="invalid_response", status=response.status_code
        ) from None
    if not is_valid_key(minted) or not math.isfinite(expires_in) or expires_in <= 0:
        raise IntegrationTokenError(
            "Integration token response was malformed.", code="invalid_response", status=response.status_code
        )
    return minted, expires_in


def _error_from_response(response: requests.Response) -> IntegrationTokenError:
    try:
        parsed = response.json()
    except Exception:
        parsed = None
    api_error = parsed.get("error") if isinstance(parsed, dict) else None
    code = "request_failed"
    detail: Optional[str] = None
    metadata: Dict[str, Any] = {}
    if isinstance(api_error, dict):
        if isinstance(api_error.get("code"), str):
            code = api_error["code"]
        if isinstance(api_error.get("message"), str):
            detail = api_error["message"]
        metadata = {k: v for k, v in api_error.items() if k not in ("code", "message")}
    return IntegrationTokenError(
        f"Vercel didn't issue a resource token (HTTP {response.status_code}, {safe_code(code) or 'unknown'}).",
        code=code,
        status=response.status_code,
        detail=detail,
        metadata=metadata,
    )


_install_header_observer()
# Imported inside a request handler: the runtime already set this request's
# headers, before the observer was there to see them.
_observe_request_header()
