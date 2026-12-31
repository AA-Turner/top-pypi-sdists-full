"""HTTP client abstraction for the tracebloc API.

:class:`TraceblocClient` wraps a :class:`requests.Session` and
centralizes:

- URL resolution via :class:`~tracebloc.config.TraceblocConfig`
- Default timeout (30s)
- Automatic retry on 5xx responses for idempotent methods (GET/HEAD)
- ``Authorization`` header injection using the scheme the backend
  assigns at login (``Token`` for legacy DRF, ``Bearer`` for the
  client-access token)
- The working account (``X-Tracebloc-Account``): the ``account`` argument,
  else the account the tracebloc CLI chose for this stage, else none, so the
  person's default account applies (:func:`tracebloc.auth.cli_profile.cli_account_choice`)
- A ``User-Agent`` naming this SDK and its version on every request,
  login included (:data:`USER_AGENT`), so the backend can record which
  SDK created an experiment and refuse one below its supported floor
  with HTTP 426 — which always raises, ``raise_on_error=False`` or not
- Uniform :class:`~tracebloc.exceptions.APIError` raising on
  non-2xx responses and on connection failures

**Retry policy (critical design choice):** by default we only retry
idempotent methods (``GET``, ``HEAD``, etc.). POSTs — which include
``/upload-model/`` multipart uploads and ``/experiments/`` creation —
are **not** automatically retried, because a server-side 500 on an
upload might still have persisted the model and a retry would create
a duplicate. POST failures bubble up as :class:`APIError`; callers can
implement idempotent retry at their layer if they want: the model upload
on a bare gateway 503 (``upload/check_model_request.py``), a run's create under an
``Idempotency-Key`` (``api/idempotent_create.py``).

**Overload (HTTP 429):** the backend sheds load with ``429`` plus
``Retry-After``. A rejected request was not processed, so reads
(``GET``/``HEAD``/``OPTIONS``), login and any call that passes
``retry_on_429=True`` (the linking ``check-model/`` POSTs) wait the stated
time and retry (:func:`_send_honouring_429`: each wait capped at :data:`MAX_RETRY_WAIT_SECONDS`,
all waits at :data:`MAX_TOTAL_WAIT_SECONDS`). Past the budget, and at once for
every other call, the failure says the service is busy (:data:`BUSY_MESSAGE`).
``retry_on_busy_503=True`` (a ``check-model/`` upload or link) treats a 503 that carries
``Retry-After`` the same way; without the header a 503 is not re-sent.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Iterable, Mapping, Optional, cast

import json as _json
import platform
import time
from functools import partial
from importlib import metadata as _metadata

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from tracebloc.api.responses import extract_error_message as _extract_error_message
from tracebloc.api.retry_after import busy_message, is_busy_503, retry_after_seconds, rewind
from tracebloc.auth.cli_profile import account_ref_or_none, cli_account_choice
from tracebloc.auth import two_factor
from tracebloc.config import TraceblocConfig
from tracebloc.exceptions import APIError, AuthenticationError
from tracebloc.utils.errors import format_exception


#: The distribution this package installs as -- ``[project] name`` in
#: ``pyproject.toml`` (``tests/test_client.py`` holds the two together).
#: Not ``tracebloc_package``: that is the pre-0.8.0 redirect distribution,
#: which depends on this one, so ``tracebloc`` is installed either way
#: (its import path was removed in 2.0.0; the distribution still resolves).
_DISTRIBUTION = "tracebloc"

#: What the version reads as when the distribution's metadata is missing
#: (a source checkout that was never ``pip install``-ed). Deliberately not
#: a version: the backend records nothing for it and never refuses it.
_UNKNOWN_VERSION = "unknown"


def _sdk_version() -> str:
    """The installed SDK's version (PEP 440, as pip installed it), or
    ``"unknown"`` when the distribution metadata cannot be found. Never
    raises: identifying the SDK must not be able to break importing it."""
    try:
        return _metadata.version(_DISTRIBUTION) or _UNKNOWN_VERSION
    except _metadata.PackageNotFoundError:
        return _UNKNOWN_VERSION


#: This SDK's version, read once at import.
SDK_VERSION = _sdk_version()

#: Sent on every request: ``tracebloc-sdk/<version> (python/<version>)``.
#: The backend parses the SDK version out of it, records it on the
#: experiments this SDK creates, and answers HTTP 426 with the oldest
#: version it supports when this one is below that floor.
USER_AGENT = f"tracebloc-sdk/{SDK_VERSION} (python/{platform.python_version()})"


#: Longest single ``Retry-After`` wait, and the most an SDK call waits in total.
MAX_RETRY_WAIT_SECONDS = 60.0
MAX_TOTAL_WAIT_SECONDS = 180.0

#: Wait when a 429 names no usable ``Retry-After``; also the shortest wait taken,
#: so a ``Retry-After: 0`` still spends the budget and the loop ends.
_DEFAULT_RETRY_WAIT_SECONDS = 1.0

#: Methods that are re-sent on a 429 (reads); login is re-sent explicitly.
_RETRY_ON_429_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

#: What a 429 reads as once the SDK has stopped waiting, or does not wait.
BUSY_MESSAGE = busy_message(429)

# Indirection so tests can run the waits without sleeping.
_sleep = time.sleep


def _retry_after_seconds(response: requests.Response) -> float:
    """Seconds a busy answer asks us to wait; a default without a readable ``Retry-After``."""
    seconds = retry_after_seconds(response)
    return _DEFAULT_RETRY_WAIT_SECONDS if seconds is None else seconds


def _send_honouring_429(
    send: Callable[[], requests.Response], *, retry: bool,
    retry_busy_503: bool = False, files: Iterable[Any] = (),
) -> requests.Response:
    """Run ``send``; on a 429 with ``retry``, or a busy 503 with ``retry_busy_503``,
    wait ``Retry-After``, rewind ``files`` and run it again until the budget
    (:data:`MAX_TOTAL_WAIT_SECONDS`) is spent.

    Returns the last response, which may still be the busy one for the caller's
    error handling. The wait that would overrun the budget is not taken.
    """
    waited = 0.0
    while True:
        response = send()
        throttled = retry and response.status_code == 429
        if not (throttled or (retry_busy_503 and is_busy_503(response))):
            return response
        wait = min(
            max(_retry_after_seconds(response), _DEFAULT_RETRY_WAIT_SECONDS),
            MAX_RETRY_WAIT_SECONDS,
        )
        if waited + wait > MAX_TOTAL_WAIT_SECONDS:
            return response
        response.close()
        _sleep(wait)
        waited += wait
        rewind(files)


def _error_message(response: requests.Response) -> str:
    """The user-facing message for a non-2xx response.

    A 426 is the backend refusing this SDK as older than the oldest it
    supports (``{"error": "upgrade_required", "min_version": ...}``); say
    that, with the fix, rather than the bare ``upgrade_required`` code.
    A 429 is the backend shedding load: :data:`BUSY_MESSAGE`, never the
    server's own wording.
    """
    if response.status_code == 429:
        return BUSY_MESSAGE
    if response.status_code == 426:
        try:
            body = response.json()
        except (ValueError, _json.JSONDecodeError):
            body = None
        fields = cast("dict[str, object]", body) if isinstance(body, dict) else {}
        floor = fields.get("min_version")
        if isinstance(floor, str) and floor:
            needed = f"{floor} or newer"
        else:
            needed = "a newer version"
        return (
            f"this tracebloc SDK ({SDK_VERSION}) is older than the tracebloc "
            f"API supports; it needs {needed}. Upgrade with: "
            "pip install --upgrade tracebloc"
        )
    return _extract_error_message(response)


def _login_credential(response: requests.Response) -> tuple[str, str]:
    """The ``(token, token_scheme)`` a 2xx login response carries; else :class:`APIError`."""
    try:
        body = response.json()
        token = body["token"]
        # The backend names the ``Authorization`` scheme it minted ("Bearer",
        # or "Token" for legacy DRF). No fallback: a backend that does not send
        # ``token_scheme`` fails login here.
        token_scheme = body["token_scheme"]
    except (ValueError, KeyError, TypeError, _json.JSONDecodeError) as error:
        # TypeError: a non-dict body (list, null, scalar, str) fails the
        # ``["token"]`` subscript with TypeError, not KeyError.
        raise APIError(
            response.status_code,
            f"Login succeeded but response had no token/token_scheme: {format_exception(error)}",
        ) from error

    # Null, empty or non-string values pass the guard above; refuse them so
    # set_token's ValueError never reaches login() callers and a null token never
    # leaves the client unauthenticated. The token stays out of the message.
    if not (isinstance(token, str) and token and isinstance(token_scheme, str) and token_scheme):
        raise APIError(
            response.status_code,
            "Login succeeded but response had no usable token/token_scheme",
        )
    return token, token_scheme


class _Retry(Retry):
    """urllib3 ``Retry`` that leaves a 429 alone.

    A 429's ``Retry-After`` is honoured, capped, by ``_send_honouring_429``;
    urllib3's own sleep on it is uncapped and would stack on that budget. The
    header still governs a 503's wait.
    """

    def is_retry(self, method: str, status_code: int, has_retry_after: bool = False) -> bool:
        if status_code == 429:
            return False
        return super().is_retry(method, status_code, has_retry_after)


_DEFAULT_RETRY = _Retry(
    total=3,
    backoff_factor=0.5,
    status_forcelist=(500, 502, 503, 504),
    # ``allowed_methods`` defaults to idempotent methods only
    # (GET, HEAD, OPTIONS, PUT, DELETE, TRACE). We keep that default —
    # see module docstring for the rationale.
    raise_on_status=False,
)


class TraceblocClient:
    """HTTP client for the tracebloc API.

    Instantiate once per :class:`~tracebloc.user.User` session.
    The client owns a :class:`requests.Session` so connections can be
    reused across calls.

    Args:
        config: URL + timeout configuration.
        token: Auth token. Optional at construction time so callers can
            build a client for login first, then call :meth:`set_token`
            with the returned token. Must be accompanied by
            ``token_scheme``.
        session: Optional pre-built :class:`requests.Session`. Exposed
            for tests and advanced users. If omitted, the client builds an
            :class:`~tracebloc.api.session.ApiSession` with the retry adapter mounted.
        token_scheme: ``Authorization`` scheme for ``token`` (``Token``
            or ``Bearer``). Required together with ``token``.
        account: The account every request works in, sent as
            ``X-Tracebloc-Account``: its account key (12 characters). Its
            number, the account id, is still accepted but deprecated: the
            backend will stop taking it. Without it, :meth:`login` takes the
            account the tracebloc CLI chose for this stage, if the CLI is
            signed in as the same person; with neither, no header is sent
            and the person's default account applies.
    """

    def __init__(
        self,
        config: TraceblocConfig,
        token: Optional[str] = None,
        session: Optional[requests.Session] = None,
        token_scheme: Optional[str] = None,
        account: str | int | None = None,
    ) -> None:
        self._config = config
        self._token: Optional[str] = None
        self._token_scheme: Optional[str] = None
        self._cli_account: str | None = None
        self.set_token(token, token_scheme)
        self._account: str | None = None
        if account is not None:
            self._account = account_ref_or_none(account)
            if self._account is None:
                raise ValueError("account must be an account key or a positive account id")

        if session is None:
            from tracebloc.api.session import ApiSession
            session = ApiSession()
            adapter = HTTPAdapter(max_retries=_DEFAULT_RETRY)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
        self._session = session

    @property
    def config(self) -> TraceblocConfig:
        return self._config

    @property
    def token(self) -> Optional[str]:
        return self._token

    @property
    def token_scheme(self) -> Optional[str]:
        return self._token_scheme

    def set_token(
        self, token: Optional[str], token_scheme: Optional[str] = None
    ) -> None:
        """Set or clear the auth token for subsequent requests.

        ``token_scheme`` is the ``Authorization`` scheme presented with
        the token (e.g. ``Token`` or ``Bearer``). The backend names the
        scheme in every login payload, so a token always travels with
        its scheme — there is no client-side default. Passing one
        without the other raises ``ValueError``; clearing the token
        clears the scheme.
        """
        if (token is None) != (token_scheme is None):
            raise ValueError(
                "token and token_scheme must be set or cleared together"
            )
        self._token = token
        self._token_scheme = token_scheme
        # The CLI's choice belongs to the login that read it (see login()).
        self._cli_account = None
        # Whether this token came from a sign-in that needed a two-factor code;
        # login() sets it after this, and a 401 on the token clears it.
        self.signed_in_with_two_factor = False

    def close(self) -> None:
        """Close the underlying session. Safe to call multiple times."""
        self._session.close()

    def __enter__(self) -> "TraceblocClient":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    # --- Low-level request plumbing -------------------------------------------------

    def _url(self, path: str) -> str:
        base = self._config.api_base_url.rstrip("/")
        suffix = path.lstrip("/")
        return f"{base}/{suffix}"

    def _headers(
        self, extra: Optional[Mapping[str, str]] = None
    ) -> Dict[str, str]:
        headers: Dict[str, str] = {"User-Agent": USER_AGENT}
        if self._token:
            headers["Authorization"] = f"{self._token_scheme} {self._token}"
        account = self._account or self._cli_account
        if account:
            headers["X-Tracebloc-Account"] = account
        if extra:
            headers.update(extra)
        return headers

    def request(
        self,
        method: str,
        path: str,
        *,
        data: Optional[Any] = None,
        json: Optional[Any] = None,
        files: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        raise_on_error: bool = True,
        stream: bool = False,
        retry_on_429: bool = False,
        retry_on_busy_503: bool = False,
    ) -> requests.Response:
        """Issue a request to the tracebloc API.

        Args:
            raise_on_error: If ``True`` (the default), non-2xx responses
                raise :class:`APIError`; pass ``False`` to inspect the status
                and body yourself. No response at all still raises with
                ``status_code=0``, and a 426 (this SDK is below the supported
                floor) raises with the upgrade message, whatever this says.
            stream: Leave the body unread so the caller can iterate it
                (``User.fetch_model``'s multi-GB weights). The caller then
                owns closing the response.
            retry_on_429: Wait out a 429's ``Retry-After`` and re-send, as
                reads do. Pass it for a write whose body is re-sendable and
                that the server did not process when it answered 429.
            retry_on_busy_503: The same for a 503 that carries ``Retry-After``.

        Returns:
            The :class:`requests.Response`.

        Raises:
            APIError: Non-2xx response (only when ``raise_on_error`` is
                ``True``, except a 426 or a redirected write, which always
                raise), or the request never reached the server.
        """
        url = self._url(path)
        request_timeout = timeout if timeout is not None else self._config.timeout_seconds
        # Only passed when asked for, so other calls are issued unchanged.
        extra: Mapping[str, Any] = {"stream": True} if stream else {}
        verb = method.upper()
        try:
            response = _send_honouring_429(
                lambda: self._session.request(
                    method=verb,
                    url=url,
                    data=data,
                    json=json,
                    files=files,
                    params=params,
                    headers=self._headers(headers),
                    timeout=request_timeout,
                    **extra,
                ),
                retry=retry_on_429 or verb in _RETRY_ON_429_METHODS,
                retry_busy_503=retry_on_busy_503,
                files=(files or {}).values(),
            )
        except requests.RequestException as error:
            raise APIError(
                0, f"Failed to reach tracebloc API at {url}: {format_exception(error)}"
            ) from error

        # A 426 refuses this SDK outright, so it raises whatever ``raise_on_error``
        # says; otherwise an opted-out caller (``start()``'s ``POST experiments/``)
        # would swallow the upgrade message into its own generic failure.
        if response.status_code == 401:  # the token is dead: nothing to keep (User.login)
            self.signed_in_with_two_factor = False
        if response.status_code == 426 or (raise_on_error and not response.ok):
            raise APIError(response.status_code, _error_message(response))
        return response

    def get_external(self, url: str, *, stream: bool = False) -> requests.Response:
        """GET ``url`` on another host (a presigned download) on this session,
        with its timeout, 5xx retries and 429 waits but no tracebloc header.
        Any status is returned; no answer raises :class:`requests.RequestException`
        as is, for the caller to name the host."""
        timeout = self._config.timeout_seconds
        return _send_honouring_429(
            lambda: self._session.get(url, stream=stream, timeout=timeout), retry=True
        )

    # Convenience shortcuts mirroring requests.* names.

    def get(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("DELETE", path, **kwargs)

    # --- Domain-specific helpers ----------------------------------------------------

    def login(
        self, username: str, password: str, *, two_factor_code: two_factor.TwoFactorCode = None
    ) -> str:
        """Authenticate and return a fresh token.

        On success the token is also stored on the client (:meth:`set_token`), so
        later calls are authenticated. With two-factor authentication on,
        ``two_factor_code`` finishes the sign-in (:mod:`tracebloc.auth.two_factor`).

        Raises:
            AuthenticationError: HTTP 400, 401, or 403 — invalid credentials.
                The token endpoint (DRF ``ObtainAuthToken``) answers a bad
                username/password with **400** plus
                ``{"non_field_errors": [...]}``, not 401/403, so a 400 on this
                endpoint is a credential failure rather than a generic client
                error. Or a ``TwoFactorRequiredError`` / ``TwoFactorLockedError``.
            APIError: Other non-2xx responses, or network failures
                (``status_code=0``).
        """
        credentials = {"username": username, "password": password}
        response = self._post_unauthenticated("api-token-auth/", retry=True, data=credentials)
        needs_code = two_factor.is_required(response)
        if needs_code:
            verify = partial(self._post_unauthenticated, two_factor.VERIFY_PATH, retry=False)
            response = two_factor.complete_sign_in(response, two_factor_code, verify)
        elif response.status_code in (400, 401, 403):
            raise AuthenticationError("Login credentials are not correct. Please try again.")
        if not response.ok:
            raise APIError(response.status_code, _error_message(response))

        token, token_scheme = _login_credential(response)
        self.set_token(token, token_scheme=token_scheme)
        self.signed_in_with_two_factor = needs_code
        self._cli_account = cli_account_choice(self._config.api_base_url, username)
        return token

    def _post_unauthenticated(self, path: str, *, retry: bool, **body: Any) -> requests.Response:
        """POST a sign-in body, a 429 waited out with ``retry``; unreachable: ``APIError(0)``."""
        url = self._url(path)
        try:
            return _send_honouring_429(
                lambda: self._session.post(
                    url,
                    **body,
                    # Not self._headers(): a sign-in never carries an old Authorization.
                    headers={"User-Agent": USER_AGENT},
                    timeout=self._config.timeout_seconds,
                ),
                retry=retry,
            )
        except requests.RequestException as error:
            raise APIError(
                0, f"Failed to reach tracebloc API at {url}: {format_exception(error)}"
            ) from error

    def logout(self) -> None:
        """Invalidate the current session on the server.

        Clears the local token even if the server call fails — the
        in-memory session is done regardless.

        Raises:
            APIError: Non-200 response or network failure.
        """
        try:
            self.post("logout/")
        finally:
            self.set_token(None)
