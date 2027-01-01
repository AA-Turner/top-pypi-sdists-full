"""Credentials of a deployed SegmentStream engine service, by the deployment's runtime identity.

On Vercel the engine's service is the workspace's own code in the workspace application's project,
as the ontology service is. It identifies itself the way the ontology does: with the
deployment's Vercel OIDC token, sent to SegmentStream as ``X-SegmentStream-Runtime-Identity``
beside the organization id that selects the tenant. That token names the workspace's Vercel
project and its environment, not a deployment or a service: the boundary is the project. While
the workspace's current deployment is a ready production deployment on the SegmentStream engine,
SegmentStream gives the project's production functions Google access tokens for the workspace
user identity, workload tokens for the workspace's own ontology as its pipeline workers, and the
values of the workspace secrets that deployment's assets declare, and evaluates through the
evaluation connections they declare; it admits connection calls under the ontology's grant. It
also answers, when a tick of one of the deployment's schedules is due, whether SegmentStream holds
that schedule as active (see :func:`schedule_state`). Previews and local sessions,
``segmentstream dev`` among them, are refused there, whatever their environment holds.

The source is selected when the environment carries the deployment's identity: ``VERCEL_ENV``
(set in every Vercel deployment) and the ``SEGMENTSTREAM_URL``, ``SEGMENTSTREAM_WORKSPACE_ID`` and
``SEGMENTSTREAM_ORGANIZATION_ID`` the workspace's production environment holds.

SegmentStream refuses a token, retryably, for the moments a promotion of the workspace's
deployment is pending. The token cache, one per kind of token, keeps a token still valid through
such a refusal, and with none sends its request again, after a pause every thread of the process
keeps to, until the deadline of the work at hand (:mod:`segmentstream._deadline`); see
:class:`_TokenCache`. A secret's value is kept for the engine run that read it (see
:class:`_RunSecrets`), so a rotated secret takes effect on the next run.
"""

from __future__ import annotations

import http.client
import json
import logging
import os
import re
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, build_opener

from google.auth.credentials import Credentials
from google.auth.exceptions import RefreshError

from segmentstream import _deadline
from segmentstream._ontology_credentials import OntologyCredentials, bearer_value, ontology_url
from segmentstream._runtime_context import (
    _MAXIMUM_CONTEXT_BYTES,
    _MAXIMUM_SECRET_BYTES,
    RuntimeContextError,
    RuntimeContextRefusedError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
    _RuntimeConnection,
    _RuntimeSecret,
    _unique_object,
)

if TYPE_CHECKING:
    from segmentstream.warehouse._journal import Journal

DEPLOYED_ENV = "VERCEL_ENV"
SEGMENTSTREAM_URL_ENV = "SEGMENTSTREAM_URL"
WORKSPACE_ID_ENV = "SEGMENTSTREAM_WORKSPACE_ID"
ORGANIZATION_ID_ENV = "SEGMENTSTREAM_ORGANIZATION_ID"
DEPLOYMENT_IDENTITY_ENVIRONMENT = (
    DEPLOYED_ENV,
    SEGMENTSTREAM_URL_ENV,
    WORKSPACE_ID_ENV,
    ORGANIZATION_ID_ENV,
)
#: Vercel sets it in builds and, as a fallback, in functions; each request carries the header.
OIDC_TOKEN_ENV = "VERCEL_OIDC_TOKEN"

#: A Google token, which lives ten minutes, is renewed this long before it expires: longer than
#: google-auth's own threshold, so google-auth never asks again for a token the cache would hand
#: back unchanged.
RENEW_BEFORE = timedelta(minutes=5)
#: While a renewal of a Google token meets a passing failure, the token held is handed out until
#: this long before it expires, so no request leaves with a token about to expire on its way.
KEEP_BEFORE = timedelta(minutes=1)
#: An ontology token lives five minutes at most and is renewed this long before it expires, as a
#: managed run's is; through a passing failure it is kept until :data:`ONTOLOGY_KEEP_BEFORE`.
ONTOLOGY_RENEW_BEFORE = timedelta(minutes=1)
ONTOLOGY_KEEP_BEFORE = timedelta(seconds=30)
#: A token answered with less than this left is refused as expired.
_SHORTEST_TOKEN = timedelta(seconds=30)
#: How many engine runs' secrets the process keeps at most; the run read least recently is
#: forgotten first, and reads them again if it reads one more.
_RUNS_KEPT = 16
#: After a renewal met a passing failure while a valid token is held, the next renewal waits
#: this long on the process's own clock: callers get the held token meanwhile, and SegmentStream
#: is not asked on every call.
RENEW_PAUSE_SECONDS = 5.0
#: The first pause before a token request is sent again when no valid token is held, and the
#: longest it grows to. The cache holds it for every thread of the process.
_RETRY_FIRST_SECONDS = 0.5
_RETRY_MOST_SECONDS = 4.0
_REQUEST_TIMEOUT_SECONDS = 30
#: How long a thread waiting for another's token request sleeps at most before it looks at its
#: own deadline again; the request's end wakes it at once.
_WAIT_SECONDS = 0.05
_MAXIMUM_RESPONSE_BYTES = 65_536
#: A secret's answer may be this long: its value at its longest, with every byte written as a
#: six-byte JSON escape, beside its name and version.
_MAXIMUM_SECRET_RESPONSE_BYTES = 6 * _MAXIMUM_SECRET_BYTES + 1_024
_WORKSPACE_ID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
_ORGANIZATION_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

#: Why an evaluation a replayed function asks for is refused, and what its author can do.
_EVALUATION_REPLAYED = (
    "This step is being called again in a later leg of its attempt, after a warehouse job it "
    "waits on outlasted the leg, and an evaluation is billed each time it is sent, so it is "
    "refused in a replay. Evaluate in an ingestion that yields or pages its rows and waits on "
    "no warehouse job of its own, and do the warehouse work in a model downstream that reads "
    "its table."
)

_INVALID_IDENTITY = "SegmentStream deployment identity configuration is invalid."

#: The engine run a step belongs to, sent for attribution; SegmentStream logs it, never trusts it.
current_run_id: ContextVar[str | None] = ContextVar("segmentstream_engine_run_id", default=None)


@contextmanager
def attributed_to(run_id: str) -> Iterator[None]:
    """Attributes the deployment's credential requests inside the block to an engine run."""
    reset = current_run_id.set(run_id)
    try:
        yield
    finally:
        current_run_id.reset(reset)


def deployment_identity_configured(environ: Mapping[str, str] | None = None) -> bool:
    """Whether the environment carries a deployed workspace service's identity."""
    environment = os.environ if environ is None else environ
    return all(environment.get(name) for name in DEPLOYMENT_IDENTITY_ENVIRONMENT)


class SegmentStreamUnavailableError(RuntimeContextUnavailableError):
    """SegmentStream did not answer the deployment's request, or answered that it is briefly
    unable to (a 408, a 429, any 5xx): the same request may succeed when it is sent again."""


def _vercel_oidc_token() -> str:
    """The deployment's OIDC token: the request's header, a cached one, or the environment's."""
    token: object
    try:
        from vercel.oidc import get_vercel_oidc_token_sync
    except ImportError:
        # Without the Vercel SDK (the engine extra brings it), the environment's token only.
        token = os.environ.get(OIDC_TOKEN_ENV, "")
    else:
        try:
            token = get_vercel_oidc_token_sync()
        except Exception as error:  # noqa: BLE001 - the SDK reports a missing token in many ways
            raise RuntimeContextUnavailableError(
                "The deployment's Vercel OIDC token is unavailable."
            ) from error
    if not isinstance(token, str) or not token or len(token) > 16_384:
        raise RuntimeContextUnavailableError("The deployment's Vercel OIDC token is unavailable.")
    return token


@dataclass(frozen=True)
class DeploymentIdentity:
    """The deployment's identity as SegmentStream checks it, and where to present it."""

    segmentstream_url: str
    workspace_id: str
    organization_id: str
    token_source: Callable[[], str] = _vercel_oidc_token

    @classmethod
    def from_environment(cls) -> DeploymentIdentity:
        url = os.environ.get(SEGMENTSTREAM_URL_ENV, "").rstrip("/")
        workspace_id = os.environ.get(WORKSPACE_ID_ENV, "")
        organization_id = os.environ.get(ORGANIZATION_ID_ENV, "")
        parsed = urlsplit(url)
        try:
            parsed.port  # noqa: B018 - raises for a port that is not a number in range
        except ValueError as error:
            raise RuntimeContextError(_INVALID_IDENTITY) from error
        if (
            parsed.scheme not in ("https", "http")
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or (parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1"))
            or _WORKSPACE_ID.fullmatch(workspace_id) is None
            or _ORGANIZATION_ID.fullmatch(organization_id) is None
        ):
            raise RuntimeContextError(_INVALID_IDENTITY)
        return cls(url, workspace_id.lower(), organization_id)

    @property
    def workspace_url(self) -> str:
        return f"{self.segmentstream_url}/api/internal/v1/workspaces/{self.workspace_id}"

    def headers(self) -> dict[str, str]:
        run_id = current_run_id.get()
        return {
            "X-SegmentStream-Runtime-Identity": self.token_source(),
            "X-SegmentStream-Organization-Id": self.organization_id,
            **({"X-SegmentStream-Run-Id": run_id[:200]} if run_id else {}),
        }

    def send(
        self,
        path: str,
        *,
        timeout: float = _REQUEST_TIMEOUT_SECONDS,
        maximum: int = _MAXIMUM_RESPONSE_BYTES,
        body: bytes = b"{}",
        failure: Callable[[HTTPError], Exception] | None = None,
    ) -> bytes:
        """POSTs ``body``, a JSON object (empty by default), to a workspace-scoped route once,
        and returns its response's body, read no further than one byte past ``maximum``, so a
        caller sees an answer over its limit. A refusal or failure SegmentStream answers is
        raised as ``failure`` reads it, by default as :func:`_http_failure` does. A failed
        transport is raised as :class:`SegmentStreamUnavailableError`, and never sent again
        here: a connection that fails, resets or times out, a response that breaks off or is not
        HTTP (:data:`_TRANSPORT_FAILURES`), whether it happens while the request is sent, while
        an answer's body is read, or while ``failure`` reads the body of a refusal. A URL the
        transport cannot use is the deployment's configuration, not a failed transport: it is
        raised as :class:`RuntimeContextError`, which no caller tries again. Cancellation and
        interrupts propagate as they are."""
        request = Request(
            f"{self.workspace_url}{path}",
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", **self.headers()},
        )
        try:
            return _open(request, timeout, maximum)
        except HTTPError as error:
            # Raised here, a failure reading the refusal's body would escape the handler below.
            try:
                refusal = (failure or _http_failure)(error)
            except _TRANSPORT_FAILURES as cause:
                raise _unreachable() from cause
            raise refusal from error
        except http.client.InvalidURL as error:
            raise RuntimeContextError(_INVALID_IDENTITY) from error
        except _TRANSPORT_FAILURES as error:
            raise _unreachable() from error

    def post(
        self,
        path: str,
        *,
        timeout: float = _REQUEST_TIMEOUT_SECONDS,
        maximum: int = _MAXIMUM_RESPONSE_BYTES,
        body: bytes = b"{}",
    ) -> Any:
        """POSTs ``body``, a JSON object (empty by default), to a workspace-scoped route once
        (:meth:`send`) and decodes its JSON response, of ``maximum`` bytes at most."""
        raw = self.send(path, timeout=timeout, maximum=maximum, body=body)
        if len(raw) > maximum:
            raise RuntimeContextError("SegmentStream returned an invalid response.")
        try:
            return json.loads(raw, object_pairs_hook=_unique_object)
        except (UnicodeDecodeError, ValueError) as error:
            raise RuntimeContextError("SegmentStream returned an invalid response.") from error


#: How the transport fails, as urllib and :mod:`http.client` raise it: an ``OSError`` for a
#: connection refused, reset, timed out or unresolved (``URLError``, ``TimeoutError``,
#: ``ssl.SSLError``), and an :class:`http.client.HTTPException` for a response that breaks off
#: (``IncompleteRead``) or is not HTTP (``BadStatusLine``, ``LineTooLong``). ``HTTPError``, an
#: ``OSError`` too, is SegmentStream's answer, and is read before these, as is
#: ``http.client.InvalidURL``, which is the deployment's configuration.
_TRANSPORT_FAILURES: tuple[type[Exception], ...] = (OSError, http.client.HTTPException)


def _unreachable() -> SegmentStreamUnavailableError:
    return SegmentStreamUnavailableError(
        "SegmentStream is temporarily unreachable from the deployment."
    )


def _open(request: Request, timeout: float, maximum: int) -> bytes:
    """Sends one request without following redirects; its body, read no further than one byte
    past ``maximum``, the caller's own limit, which the caller then holds it to."""
    from segmentstream._managed_credentials import _NoRedirectHandler

    with build_opener(_NoRedirectHandler()).open(request, timeout=timeout) as response:
        body: bytes = response.read(maximum + 1)
        return body


def _http_failure(error: HTTPError) -> RuntimeContextError:
    """The SDK's error for a refused or failed call, keeping SegmentStream's code and request id."""
    from segmentstream._managed_credentials import _error_payload

    payload = _error_payload(error)
    code = payload.get("error")
    request_id = payload.get("requestId")
    reference = ", ".join(
        part
        for part in (
            str(error.code),
            code if isinstance(code, str) and re.fullmatch(r"[a-z_]{1,64}", code) else "",
            f"request {request_id}"
            if isinstance(request_id, str) and re.fullmatch(r"[\w-]{1,128}", request_id)
            else "",
        )
        if part
    )
    if error.code in {408, 429} or error.code >= 500:
        return SegmentStreamUnavailableError(
            f"SegmentStream is temporarily unavailable to the deployment ({reference})."
        )
    if error.code == 403:
        return RuntimeValueNotGrantedError(
            f"SegmentStream did not grant this deployment the requested value ({reference})."
        )
    if error.code == 401:
        return RuntimeContextRefusedError(
            f"SegmentStream did not recognize the deployment's identity ({reference})."
        )
    return RuntimeContextError(f"SegmentStream refused the deployment's request ({reference}).")


@dataclass(frozen=True)
class _Issuance[T]:
    """One kind of token the deployment asks SegmentStream for, as a :class:`_TokenCache` keeps
    it: where it is issued, how its answer is read, and when it is renewed."""

    #: The workspace-scoped route that issues it.
    path: str
    #: What it is, as the cache's logs and failures name it.
    name: str
    #: The token in SegmentStream's answer and when it expires, or :class:`RuntimeContextError`
    #: for an answer that is not a valid one.
    read: Callable[[object], tuple[T, datetime]]
    #: It is renewed this long before it expires.
    renew_before: timedelta
    #: Through a renewal that meets a passing failure, the token held is handed out until this
    #: long before it expires.
    keep_before: timedelta


def _google_token(payload: object) -> tuple[str, datetime]:
    if not isinstance(payload, dict):
        raise RuntimeContextError("SegmentStream returned an invalid token.")
    token = payload.get("accessToken")
    raw_expiry = payload.get("expiresAt")
    if not isinstance(token, str) or not token or len(token) > 16_384:
        raise RuntimeContextError("SegmentStream returned an invalid token.")
    try:
        expiry = datetime.fromisoformat(str(raw_expiry))
    except ValueError as error:
        raise RuntimeContextError("SegmentStream returned an invalid token.") from error
    return token, expiry


def _ontology_token(payload: object) -> tuple[OntologyCredentials, datetime]:
    if not isinstance(payload, dict) or not all(
        isinstance(payload.get(key), str) for key in ("ontologyUrl", "accessToken", "expiresAt")
    ):
        raise RuntimeContextError("SegmentStream returned an invalid ontology token.")
    try:
        url = ontology_url(payload["ontologyUrl"], managed=True)
        token = bearer_value(payload["accessToken"])
        expiry = datetime.fromisoformat(payload["expiresAt"])
    except ValueError:
        valid = False
    else:
        valid = expiry.tzinfo is not None
    # Raised apart from the cause, which may quote the token.
    if not valid:
        raise RuntimeContextError("SegmentStream returned an invalid ontology token.")
    return OntologyCredentials(url, token, expiry.astimezone(UTC)), expiry


#: The workspace user identity's Google access token, for the warehouse.
GOOGLE_TOKEN = _Issuance(
    path="/pipeline/google-token/issue",
    name="workspace Google token",
    read=_google_token,
    renew_before=RENEW_BEFORE,
    keep_before=KEEP_BEFORE,
)
#: A workload token for the workspace's own ontology, as its pipeline workers.
ONTOLOGY_TOKEN = _Issuance(
    path="/pipeline/ontology-token/issue",
    name="workspace ontology token",
    read=_ontology_token,
    renew_before=ONTOLOGY_RENEW_BEFORE,
    keep_before=ONTOLOGY_KEEP_BEFORE,
)


@dataclass
class _Waiting:
    """A wait of the process for a token, as it is logged: none valid is held, a token request
    met a passing failure, and a caller still waits."""

    #: When, on the cache's clock, the wait's first request was sent.
    since: float
    #: The token requests of the wait that met a passing failure.
    failures: int = 0


@dataclass
class _Call:
    """One :meth:`_TokenCache.get`: the deadline it keeps to, and whether it waits."""

    deadline: _deadline.Deadline
    #: Whether that deadline governs its request (:func:`segmentstream._deadline.sending`).
    strict: bool
    #: Whether it counts among the calls with no valid token held (``_TokenCache._waiters``).
    waiting: bool = False


class _TokenCache[T]:
    """One token of one kind (:class:`_Issuance`) per process, shared by every client that uses
    it: the Google access token by every client the warehouse builds, the ontology token by every
    ontology client. It is renewed :attr:`_Issuance.renew_before` before it expires.

    SegmentStream refuses to issue a token, retryably (``runtime_credentials_unavailable``), for
    the moments a promotion of the workspace's deployment is pending, and may be briefly
    unreachable. Neither fails work that a token held or a moment's patience can carry:

    - A token still valid is kept. A renewal that meets a passing failure (a 408, a 429, any
      5xx, a failed transport: :class:`SegmentStreamUnavailableError`) hands back the token
      held while it has more than :attr:`_Issuance.keep_before` left, and the next renewal
      waits :data:`RENEW_PAUSE_SECONDS` on the
      process's own clock (``clock``), so a caller in that window is not held up and
      SegmentStream is not asked on every call.
    - With no valid token, the request is sent again after a pause until the deadline of the
      work at hand (:func:`segmentstream._deadline.bounded`: a leg's own, or a fixed bound
      outside one), and then its failure is raised. Each request's transport timeout is what
      is left of that deadline, at most :data:`_REQUEST_TIMEOUT_SECONDS`. The pause is the
      cache's, on ``clock``: once a request meets a passing failure, no thread sends the next
      before the pause is over, however many wait, so the process sends its requests one after
      another at that pace. It is :data:`_RETRY_FIRST_SECONDS` after the first failure and
      doubles after each one, to :data:`_RETRY_MOST_SECONDS`; it starts again once a token is
      stored, and not before: a caller that comes after the last one gave up keeps to the pause
      that one's failure left.

    One request is in flight at a time. The lock guards the cache only, and is never held across
    a request or a pause: while one thread renews, another gets the token held when it is still
    valid, and with none waits for that request to end.

    A refresh inside a request whose deadline governs it
    (:func:`segmentstream._deadline.sending_within`: the engine's waits, lookups and
    submissions of its jobs, and the work that ends a leg) keeps to that deadline strictly:
    waiting for another thread's request or for the pause counts against it, and with nothing
    left when its request is to be sent, none is (the token held is handed back while still
    valid; with none, the refresh fails as a timed-out request would). Elsewhere (a leg's other
    work, which may run past its budget) a refresh gets its first try past its deadline too: it
    waits out a pause held, and then sends its request, with the full
    :data:`_REQUEST_TIMEOUT_SECONDS`, or waits for the one another thread sent then.

    A refusal of the identity (401, 403) that SegmentStream answered in full, an invalid answer
    or a missing OIDC token is never tried again, and never hidden behind a token held. A refusal
    whose body breaks off or times out while it is read is a failed transport, whatever its
    status: it passes like any other.

    A wait with no valid token is logged twice, not once per try or per thread: when it begins,
    with the first failure, and when it ends, with the time waited on ``clock`` and the requests
    that met a passing failure in it. It ends when a token is stored, or when the last caller
    waiting gives up, whose failure says why.
    """

    def __init__(self, issuance: _Issuance[T], clock: Callable[[], float] = time.monotonic) -> None:
        self._issuance = issuance
        self._lock = threading.Lock()
        #: Notified when a request in flight ends.
        self._ended = threading.Condition(self._lock)
        self._clock = clock
        self._token: T | None = None
        self._expiry: datetime | None = None
        #: When, on ``clock``, a renewal may be sent again after one met a passing failure.
        self._renew_after: float | None = None
        #: Whether a thread's token request is in flight.
        self._renewing = False
        #: When, on ``clock``, the next token request may be sent with no valid token held, after
        #: one met a passing failure; and the pause the next such failure leaves. Both start
        #: again when a token is stored.
        self._retry_after: float | None = None
        self._retry_pause = _RETRY_FIRST_SECONDS
        #: The process's wait for a token, while one lasts: what is logged of it.
        self._waiting: _Waiting | None = None
        #: The calls under way that found no valid token held. The wait lasts while there is one.
        self._waiters = 0

    def get(self, identity: DeploymentIdentity, now: Callable[[], datetime]) -> tuple[T, datetime]:
        governing = _deadline.sending()
        call = _Call(governing or _deadline.bounded(), strict=governing is not None)
        failure: SegmentStreamUnavailableError | None = None
        # Whether this call's first try is still to come: a call that is not strict has one,
        # past its deadline too.
        owed = not call.strict
        try:
            while True:
                held, failed, pause = self._try(identity, now, call)
                if held is not None:
                    return held
                if failed is not None:
                    failure, owed = failed, False
                if pause is None:
                    raise failure or _out_of_time(self._issuance)
                if owed:
                    call.deadline.sleep(pause)
                    owed = False
                elif not _paused(call.deadline, pause):
                    raise failure or _out_of_time(self._issuance)
        finally:
            if call.waiting:
                self._leave()

    def _try(
        self, identity: DeploymentIdentity, now: Callable[[], datetime], call: _Call
    ) -> tuple[tuple[T, datetime] | None, SegmentStreamUnavailableError | None, float | None]:
        """One try: the token; or the pause before the next try, the cache's, with the passing
        failure of this thread's request when it sent one; or none of these, when a strict
        call had no time left to send one."""
        with self._ended:
            while True:
                current = now()
                fresh = self._fresh(current)
                if fresh is not None:
                    return fresh, None, None
                kept = self._kept(current)
                paused = self._renew_after is not None and self._clock() < self._renew_after
                if kept is not None and (paused or self._renewing):
                    # A renewal met a passing failure a moment ago, or another thread's is in
                    # flight: the token held is still valid.
                    return kept, None, None
                left = call.deadline.remaining()
                if call.strict and left <= 0:
                    return kept, None, None
                if kept is None:
                    self._join(call)
                if self._renewing:
                    # Another thread's request is in flight and no valid token is held: wait for it
                    # to end, a strict caller only while its deadline leaves time.
                    self._ended.wait(min(left, _WAIT_SECONDS) if call.strict else _WAIT_SECONDS)
                    continue
                if kept is None and self._retry_after is not None:
                    # The last request met a passing failure: none is sent before its pause is
                    # over, by any thread.
                    pause = self._retry_after - self._clock()
                    if pause > 0:
                        return None, None, pause
                break
            self._renewing = True
        try:
            return self._renew(identity, current, kept, call)
        finally:
            # After the token is stored: a thread woken here finds it.
            with self._ended:
                self._renewing = False
                self._ended.notify_all()

    def _renew(
        self,
        identity: DeploymentIdentity,
        current: datetime,
        kept: tuple[T, datetime] | None,
        call: _Call,
    ) -> tuple[tuple[T, datetime] | None, SegmentStreamUnavailableError | None, float | None]:
        """This thread's one request (its ``_renewing`` is set), as :meth:`_try` answers."""
        timeout = min(_REQUEST_TIMEOUT_SECONDS, call.deadline.remaining())
        if call.strict and timeout <= 0:
            return kept, None, None
        # Nothing may hold this thread up between that reading of the deadline and the request:
        # no lock is taken here.
        sent = self._clock()
        try:
            payload = identity.post(
                self._issuance.path,
                # Past a deadline that does not govern the request (a leg's work that went on
                # past its budget), the one request it still makes keeps the full timeout.
                timeout=timeout if timeout > 0 else _REQUEST_TIMEOUT_SECONDS,
            )
        except SegmentStreamUnavailableError as error:
            if kept is None:
                return None, error, self._refused(error, sent)
            with self._lock:
                self._renew_after = self._clock() + RENEW_PAUSE_SECONDS
            logging.getLogger(__name__).warning(
                "Kept the %s, which expires at %s: %s",
                self._issuance.name,
                kept[1].isoformat(),
                error,
            )
            return kept, None, None
        with self._lock:
            held = self._store(payload, current)
            waited, self._waiting = self._waiting, None
        if waited is not None:
            logging.getLogger(__name__).warning(
                "Got the %s after waiting %.1f s; failed requests: %d",
                self._issuance.name,
                self._clock() - waited.since,
                waited.failures,
            )
        return held, None, None

    def _refused(self, error: SegmentStreamUnavailableError, sent: float) -> float:
        """Records that this call's request, sent at ``sent`` with no valid token held, met a
        passing failure; the pause before any thread sends the next."""
        with self._lock:
            began = self._waiting is None
            waiting = self._waiting = self._waiting or _Waiting(since=sent)
            waiting.failures += 1
            pause = self._retry_pause
            self._retry_after = self._clock() + pause
            self._retry_pause = min(pause * 2, _RETRY_MOST_SECONDS)
        if began:
            logging.getLogger(__name__).warning(
                "Waiting for the %s: %s", self._issuance.name, error
            )
        return pause

    def _join(self, call: _Call) -> None:
        """Counts ``call`` among the calls with no valid token held, once; the lock is held."""
        if not call.waiting:
            call.waiting = True
            self._waiters += 1

    def _leave(self) -> None:
        """A call that found no valid token ends. When it was the last and no token was stored,
        the wait ends with it, as it is logged; the pause its failure left stays."""
        with self._lock:
            self._waiters -= 1
            if self._waiters or self._waiting is None:
                return
            stopped, self._waiting = self._waiting, None
        logging.getLogger(__name__).warning(
            "Stopped waiting for the %s after %.1f s; failed requests: %d",
            self._issuance.name,
            self._clock() - stopped.since,
            stopped.failures,
        )

    def _fresh(self, current: datetime) -> tuple[T, datetime] | None:
        """The token held, while it is not yet due for renewal at ``current``."""
        return self._held(current, self._issuance.renew_before)

    def _kept(self, current: datetime) -> tuple[T, datetime] | None:
        """The token held, while it is still valid well past ``current``."""
        return self._held(current, self._issuance.keep_before)

    def _held(self, current: datetime, margin: timedelta) -> tuple[T, datetime] | None:
        if self._token is not None and self._expiry is not None and current < self._expiry - margin:
            return self._token, self._expiry
        return None

    def _store(self, payload: object, current: datetime) -> tuple[T, datetime]:
        token, expiry = self._issuance.read(payload)
        if expiry.tzinfo is None or expiry <= current + _SHORTEST_TOKEN:
            raise RuntimeContextError("SegmentStream returned an expired token.")
        self._token, self._expiry = token, expiry.astimezone(UTC)
        self._renew_after = None
        self._retry_after, self._retry_pause = None, _RETRY_FIRST_SECONDS
        return self._token, self._expiry

    def clear(self) -> None:
        """Forgets the token and the pauses. A wait under way stays its callers': it ends, and is
        logged, when a token is stored or the last of them gives up."""
        with self._lock:
            self._token = None
            self._expiry = None
            self._renew_after = None
            self._retry_after, self._retry_pause = None, _RETRY_FIRST_SECONDS


def _paused(deadline: _deadline.Deadline, seconds: float) -> bool:
    """Pauses ``seconds`` before the next try, never past ``deadline``; False, without pausing,
    when it leaves no time to try again, and when it passed in the pause."""
    left = deadline.remaining()
    if left <= 0:
        return False
    deadline.sleep(min(seconds, left))
    return not deadline.passed


def _out_of_time(issuance: _Issuance[Any]) -> SegmentStreamUnavailableError:
    """The failure of a refresh with no time left to ask SegmentStream for a token: as for a
    token request that timed out, it may pass."""
    error = SegmentStreamUnavailableError(
        f"SegmentStream could not be asked for the {issuance.name} before the deadline of the "
        "work at hand."
    )
    error.__cause__ = TimeoutError("No time was left to send the token request.")
    return error


_tokens = _TokenCache(GOOGLE_TOKEN)
_ontology_tokens = _TokenCache(ONTOLOGY_TOKEN)


class DeploymentGoogleCredentials(Credentials):
    """Google credentials of the workspace user identity, issued to the deployed engine."""

    def __init__(
        self,
        identity: DeploymentIdentity,
        *,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        cache: _TokenCache[str] | None = None,
    ) -> None:
        super().__init__()
        self._identity = identity
        self._now = now
        self._cache = cache or _tokens

    def refresh(self, request: object) -> None:
        del request
        try:
            token, expiry = self._cache.get(self._identity, self._now)
        except RuntimeContextError as error:
            self.token = None
            self.expiry = None
            raise RefreshError(
                f"SegmentStream could not issue workspace Google credentials: {error}"
            ) from error
        self.token = token
        # google-auth compares expiry with a naive UTC clock.
        self.expiry = expiry.replace(tzinfo=None)


class _Read:
    """One request for a secret's value, which every caller of the same run shares."""

    def __init__(self) -> None:
        self.done = threading.Event()
        self.value: str | None = None
        self.error: BaseException | None = None


class _RunSecrets:
    """The workspace secrets the engine's runs read, each kept for the run that read it.

    A function instance outlives the runs whose steps it executes, so a value kept for the
    process would outlive a rotation of the secret. A value is kept per engine run
    (:data:`current_run_id`), as a Dagster run's processes keep theirs: the next run asks again
    and reads the rotated value. No clock decides it. Only the :data:`_RUNS_KEPT` runs read most
    recently are kept; a run forgotten reads again. Outside a run nothing is kept.

    One request per run and name is in flight at a time: callers that ask while it is share its
    answer, a value or a failure. A failure is not kept; the next call asks again.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: OrderedDict[str, dict[str, _Read]] = OrderedDict()
        #: Requests in flight outside a run, forgotten once they end.
        self._unattributed: dict[str, _Read] = {}

    def get(self, identity: DeploymentIdentity, name: str) -> str:
        run = current_run_id.get()
        with self._lock:
            reads = self._reads(run)
            read = reads.get(name)
            asking = read is None
            if read is None:
                read = reads[name] = _Read()
        if not asking:
            return _answer(read)
        try:
            value = read.value = _resolve_secret(identity, name)
        except BaseException as error:
            read.error = error
            raise
        finally:
            # A failure is not kept, and nothing is outside a run; the callers waiting have it.
            if read.error is not None or run is None:
                with self._lock:
                    if reads.get(name) is read:
                        del reads[name]
            read.done.set()
        return value

    def _reads(self, run: str | None) -> dict[str, _Read]:
        """The requests of ``run``, the run read most recently from now on; the lock is held."""
        if run is None:
            return self._unattributed
        reads = self._runs.get(run)
        if reads is None:
            reads = self._runs[run] = {}
            while len(self._runs) > _RUNS_KEPT:
                self._runs.popitem(last=False)
        self._runs.move_to_end(run)
        return reads


def _answer(read: _Read) -> str:
    """The answer of another caller's request, once it has one."""
    read.done.wait()
    if read.error is not None:
        raise read.error
    if read.value is None:
        raise RuntimeContextError("SegmentStream returned an invalid secret.")
    return read.value


def _resolve_secret(identity: DeploymentIdentity, name: str) -> str:
    """The value of a secret an asset of the deployment declares, as SegmentStream reads it."""
    payload = identity.post(
        f"/pipeline/secrets/{quote(name, safe='')}/resolve",
        maximum=_MAXIMUM_SECRET_RESPONSE_BYTES,
    )
    try:
        secret: _RuntimeSecret | None = _RuntimeSecret.model_validate(payload)
    except ValueError:
        secret = None
    # Raised apart from the validation error, which would quote the value.
    if secret is None or secret.name != name:
        raise RuntimeContextError("SegmentStream returned an invalid secret.")
    return secret.value


#: The one state of a schedule that may fire. Every other state SegmentStream answers says why
#: not: ``paused``, ``retired``, ``unknown``, ``other_deployment``, or one a later SegmentStream
#: adds, which may not fire either.
SCHEDULE_ACTIVE = "active"
_SCHEDULE_STATE = re.compile(r"[a-z_]{1,64}")


def schedule_state(identity: DeploymentIdentity, name: str) -> str:
    """Whether SegmentStream holds a schedule of the deployment as active now:
    :data:`SCHEDULE_ACTIVE`, or the state that says why it may not fire.

    SegmentStream owns a schedule's pause state, and answers for the workspace's current
    deployment on the SegmentStream engine, under the checks of the deployment's other
    credentials: only a schedule it holds as active for that deployment may fire. Asked once,
    when a tick of the schedule is due, and never kept, so a pause or a resume takes effect at
    the next tick. A refusal, a failure and an invalid answer are raised as
    :meth:`DeploymentIdentity.send` raises them, or as :class:`RuntimeContextError`, and are
    never tried again here: the caller starts nothing."""
    payload = identity.post(
        "/pipeline/schedules/check",
        body=json.dumps({"name": name}, separators=(",", ":")).encode("utf-8"),
    )
    return _schedule_state_of(payload, name)


def report_schedule_tick(
    identity: DeploymentIdentity,
    name: str,
    tick: datetime,
    *,
    run_id: str | None = None,
    reason: str | None = None,
) -> str:
    """Reports what the engine did with a due tick of a schedule SegmentStream answered active
    for: it started the tick's run ``run_id``, or it failed to start one for ``reason``, a machine
    reason (a plan's stable code, or the class of the error that stopped it), never words for a
    person.

    SegmentStream records the report as the schedule's tick while it holds the schedule active
    for the deployment, under the checks of :func:`schedule_state`, and answers the schedule's
    state as that does. A tick has one record there: a repeated report of the same tick finds
    it, and only a started run replaces a recorded failure. Sent once; a refusal, a failure and
    an invalid answer are raised as :meth:`DeploymentIdentity.send` raises them, or as
    :class:`RuntimeContextError`, and are never tried again here."""
    if (run_id is None) == (reason is None):
        raise ValueError("Report either the started run's id or the reason none started.")
    outcome = (
        {"outcome": "started", "runId": run_id}
        if run_id is not None
        else {"outcome": "failed", "reason": reason}
    )
    payload = identity.post(
        "/pipeline/schedules/ticks",
        body=json.dumps(
            {"name": name, "tick": tick.isoformat(), **outcome}, separators=(",", ":")
        ).encode("utf-8"),
    )
    return _schedule_state_of(payload, name)


def report_run_outcome(identity: DeploymentIdentity, event: Mapping[str, object]) -> None:
    """Reports a job run's terminal state to SegmentStream as the run's platform event, the one
    its coordinator built for the workspace's own ontology service (see
    :mod:`segmentstream.engine.platform_events`), so the platform can tell the workspace's members
    that a production job failed, and that it no longer does.

    SegmentStream admits it from the workspace's current production deployment on the
    SegmentStream engine only, under the checks of :func:`schedule_state`, and reads only ids,
    codes and times from it. A repeated report of the same run is recorded once. Sent once; a
    refusal, a failure and an invalid answer are raised as :meth:`DeploymentIdentity.send` raises
    them, and are never tried again here."""
    identity.post(
        "/pipeline/runs/outcomes",
        body=json.dumps({"event": dict(event)}, separators=(",", ":")).encode("utf-8"),
    )


def _schedule_state_of(payload: Any, name: str) -> str:
    """The schedule state SegmentStream answered for ``name``, or :class:`RuntimeContextError`."""
    state = payload.get("state") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or payload.get("name") != name
        or not isinstance(state, str)
        or _SCHEDULE_STATE.fullmatch(state) is None
    ):
        raise RuntimeContextError("SegmentStream returned an invalid schedule state.")
    return state


class DeploymentCredentialsProvider:
    """What the deployed engine's steps are given by the deployment's identity: the workspace
    secrets its assets declare, connection access under the deployment's ontology grant,
    evaluations through the evaluation connections its assets declare, and the workspace's own
    ontology as its pipeline workers."""

    def __init__(
        self,
        identity: DeploymentIdentity,
        *,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        ontology_tokens: _TokenCache[OntologyCredentials] | None = None,
    ) -> None:
        self._identity = identity
        self._now = now
        self._ontology_tokens = ontology_tokens or _ontology_tokens
        self._secrets = _RunSecrets()
        self._connections: dict[str, _RuntimeConnection] = {}
        self._lock = threading.Lock()

    @classmethod
    def from_environment(cls) -> DeploymentCredentialsProvider:
        return cls(DeploymentIdentity.from_environment())

    def get_secret(self, name: str) -> str:
        """A workspace secret an asset of the deployment declares, kept for the engine run."""
        return self._secrets.get(self._identity, name)

    def get_ontology_credentials(self) -> OntologyCredentials:
        """The workspace's own ontology and a workload token for it, shared by every ontology
        client of the process and renewed before it expires."""
        credentials, _ = self._ontology_tokens.get(self._identity, self._now)
        return credentials

    def get_connection_configuration(self, key: str) -> _RuntimeConnection:
        current = self._connections.get(key)
        if current is not None:
            return current
        with self._lock:
            current = self._connections.get(key)
            if current is None:
                payload = self._identity.post(
                    f"/ontology/connections/{quote(key, safe='')}/describe"
                )
                try:
                    current = _RuntimeConnection.model_validate(
                        payload, by_alias=True, by_name=False
                    )
                except ValueError as error:
                    raise RuntimeContextError(
                        "SegmentStream returned an invalid connection description."
                    ) from error
                if current.key != key:
                    raise RuntimeContextError(
                        "SegmentStream returned an invalid connection description."
                    )
                self._connections[key] = current
            return current

    def get_connection_request(self, key: str) -> tuple[str, dict[str, str]]:
        self.get_connection_configuration(key)
        return (
            f"{self._identity.workspace_url}/ontology/connections/{quote(key, safe='')}/request",
            self._identity.headers(),
        )

    def ga4_request(self, key: str, operation: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        """The broker checks the current model step and resolves the connection itself."""
        from segmentstream._managed_credentials import _BROKER_REQUEST_TIMEOUT_SECONDS
        from segmentstream.warehouse._journal import current

        if operation not in {"describe", "query", "query/status", "query/cancel"}:
            raise ValueError("Unsupported GA4 operation")
        if not current_run_id.get() or payload.get("runId") != current_run_id.get():
            raise RuntimeContextError("GA4 queries require the active model run.")
        body = json.dumps({**payload, "operation": operation}, separators=(",", ":")).encode()
        if len(body) > 1024 * 1024:
            raise RuntimeContextError("GA4 query request is too large.")
        timeout = float(_BROKER_REQUEST_TIMEOUT_SECONDS)
        journal = current()
        if journal is not None:
            journal.ensure_open()
            if journal.budget is not None:
                left = journal.budget.remaining()
                if left < 1:
                    journal.pause_for_broker()
                timeout = min(timeout, left)
        result = self._identity.post(
            f"/pipeline/connections/{quote(key, safe='')}/ga4",
            timeout=timeout,
            body=body,
            maximum=_MAXIMUM_CONTEXT_BYTES,
        )
        if not isinstance(result, dict):
            raise RuntimeContextError("Invalid GA4 query response.")
        return result

    def evaluations(self) -> _Evaluations:
        """What an evaluation client created here sends through: this provider, with the step's
        journal bound where the client is created, so the client is refused in a replay from
        whichever thread it is called (see :meth:`evaluation_request`)."""
        from segmentstream.warehouse._journal import current

        return _Evaluations(self, current())

    def evaluation_request(
        self, key: str, payload: Mapping[str, Any], *, created_under: Journal | None = None
    ) -> dict[str, Any]:
        """Evaluates ``payload`` through an evaluation connection an asset of the deployment
        declares, as a managed run's provider does, with the same errors.

        A step that returns a table is called again in each later leg of its attempt while a
        warehouse job spans legs; an evaluation such a replay asks for is refused before it is
        sent, and the attempt fails, not retried (see
        :func:`segmentstream.warehouse._journal.refuse_in_replay`). The replay is read from the
        journal bound in the calling thread, or from ``created_under``, the one bound where the
        client was created. A client created in a thread without the step's context carries
        none, and is not refused, as the warehouse calls such a thread makes are made again in
        every leg. A step that fits one leg is never replayed.

        One request, with a managed run's transport timeout for it, which a connection's HTTPX
        client in the same step also has: a model's evaluation of a large state may take minutes,
        and the platform, which gives up on it sooner, answers first. It is not bounded by the leg's
        budget: a billed call cut short is worse than one let finish. It is never sent again
        here: an evaluation is billed once it is made, so whether to ask again is the step's,
        under its asset's retry policy."""
        from segmentstream._managed_credentials import (
            _BROKER_REQUEST_TIMEOUT_SECONDS,
            EVALUATION_UNAVAILABLE,
            evaluation_answer,
            evaluation_failure,
        )
        from segmentstream.warehouse._journal import refuse_in_replay

        # Before anything is sent: a replayed function would be billed for it again.
        refuse_in_replay(_EVALUATION_REPLAYED, created_under)
        try:
            raw = self._identity.send(
                f"/pipeline/connections/{quote(key, safe='')}/evaluate",
                timeout=_BROKER_REQUEST_TIMEOUT_SECONDS,
                body=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
                maximum=_MAXIMUM_CONTEXT_BYTES,
                failure=evaluation_failure,
            )
        except SegmentStreamUnavailableError as error:
            # Only a failed transport: SegmentStream's own answers are read by the failure above.
            raise RuntimeContextUnavailableError(EVALUATION_UNAVAILABLE) from error
        return evaluation_answer(raw)


class _Evaluations:
    """The deployed engine's provider as an evaluation client uses it: with the journal bound
    where the client was created, which :meth:`DeploymentCredentialsProvider.evaluation_request`
    reads for a replay whichever thread the client is called from."""

    def __init__(
        self, provider: DeploymentCredentialsProvider, created_under: Journal | None
    ) -> None:
        self._provider = provider
        self._created_under = created_under

    def evaluation_request(self, key: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._provider.evaluation_request(key, payload, created_under=self._created_under)


def _reset_for_testing() -> None:
    _tokens.clear()
    _ontology_tokens.clear()


__all__ = [
    "DEPLOYMENT_IDENTITY_ENVIRONMENT",
    "GOOGLE_TOKEN",
    "ONTOLOGY_TOKEN",
    "SCHEDULE_ACTIVE",
    "DeploymentCredentialsProvider",
    "DeploymentGoogleCredentials",
    "DeploymentIdentity",
    "SegmentStreamUnavailableError",
    "attributed_to",
    "current_run_id",
    "deployment_identity_configured",
    "report_schedule_tick",
    "schedule_state",
]
