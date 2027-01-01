"""The errors the warehouse raises, and which of their causes pass.

A warehouse failure is transient when the warehouse was briefly unable to do what it was asked
and the same work can succeed when it is tried again: BigQuery's rate and capacity limits
(``rateLimitExceeded``; ``resourcesExceeded`` for too many outstanding, queued or concurrent
statements; ``quotaExceeded`` for a rate or concurrency quota, such as a table's DML jobs
pending and running, never a daily one; ``apiLimitExceeded`` for API request rates, never a
limit over days), its internal errors (``backendError``, ``internalError`` and their job forms)
and a failed transport (a dropped or reset connection, a timeout, a 408, 429 or 5xx response).
So is a failure to refresh the warehouse's Google credentials that google-auth marks retryable
or that met a 408, 429 or 5xx response or a failed transport on its way (SegmentStream briefly
unable to issue the workspace's token, say), however deeply the response lies in its causes;
one that refuses the credentials themselves (an invalid grant, an identity not recognized or
not granted, a token that cannot be used) does not pass.
Everything else is the request's own: its schema, SQL, permissions, a missing table, an invalid
argument, the author's code. The warehouse decides where the cause is known, when it wraps a
client error, and raises :class:`TransientWarehouseError` for a transient one; callers read
``transient``. (The engine still retries an exception the author's own code raises, under the
asset's policy, unless it is an ``s.NonRetryableError``: only a warehouse error's ``transient``
decides a warehouse failure.)
"""

from __future__ import annotations

import http.client
import re
from collections.abc import Iterator


class WarehouseConfigurationError(ValueError):
    """The pipeline warehouse runtime configuration is missing or invalid."""


class WarehouseConnectionError(RuntimeError):
    """The pipeline could not connect to its configured warehouse."""


class WarehouseMaterializationError(RuntimeError):
    """A warehouse-backed asset could not be loaded or materialized."""

    #: Whether the warehouse was briefly unable, so the same work can succeed when retried.
    transient: bool = False


class TransientWarehouseError(WarehouseMaterializationError):
    """The warehouse was briefly unable: a rate or capacity limit, an internal error, a transport
    failure. The same work can succeed when it is tried again later."""

    transient = True


def materialization_error(message: str, cause: BaseException) -> WarehouseMaterializationError:
    """The error to raise ``from cause``: a :class:`TransientWarehouseError` when it passes."""
    kind = TransientWarehouseError if is_transient(cause) else WarehouseMaterializationError
    return kind(message)


#: BigQuery error reasons that always pass: rate limits and the service's internal errors.
TRANSIENT_REASONS = frozenset(
    {
        "rateLimitExceeded",
        "jobRateLimitExceeded",
        "backendError",
        "jobBackendError",
        "internalError",
        "jobInternalError",
    }
)
#: ``resourcesExceeded`` passes when the table or project had too much in flight (``Too many DML
#: statements outstanding against table ..., limit is 20``), not when the query is too large.
_CAPACITY = re.compile(r"outstanding|queued|concurren|shuffle", re.IGNORECASE)
#: ``quotaExceeded`` passes for a rate or concurrency quota (``Your table exceeded quota for total
#: number of DML jobs writing to a table, pending + running``); a daily quota stays exceeded.
_RATE = re.compile(
    r"rate limit|per (?:second|minute)|every \d+ seconds|concurren|queued|outstanding|pending",
    re.IGNORECASE,
)
#: A limit counted over days (``Cannot add more than 4 replicas for a region within 1 day(s)``):
#: retrying under the asset's policy cannot outlast it.
_DAILY = re.compile(r"per day|daily|within \d+ day", re.IGNORECASE)
#: The request's URL, which a REST error's message starts with; its ids are no reason.
_URL = re.compile(r"https?://\S+")
#: HTTP statuses of a request that may succeed when it is sent again.
TRANSIENT_STATUSES = frozenset({408, 429, 500, 502, 503, 504})
#: The statuses below 500 of a failed credential refresh that may succeed when it is tried
#: again; every 5xx does too.
_REFRESH_RETRY_STATUSES = frozenset({408, 429})


def is_transient(error: BaseException) -> bool:
    """Whether ``error``, or the first cause behind it that tells, is transient.

    A warehouse error decides by its own class, which was chosen from its cause; a Google API
    error by its reasons, else its status; a transport error always passes. Other links say
    nothing, and the chain is followed through them; a chain where nothing tells is not
    transient.
    """
    for link in _chain(error):
        decided = _classify(link)
        if decided is not None:
            return decided
    return False


def _chain(error: BaseException) -> Iterator[BaseException]:
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        yield current
        retried = getattr(current, "cause", None) if _is_retry_error(current) else None
        current = (
            retried
            if isinstance(retried, BaseException)
            else current.__cause__
            or (None if current.__suppress_context__ else current.__context__)
        )


#: The attribute a replayed error carries: whether the error it stands for passed.
_DECIDED = "_segmentstream_transient"


def decided_transient[E: BaseException](error: E, transient: bool) -> E:
    """``error``, held transient or not whatever its own status and reasons say: the copy of an
    error met earlier, whose classification was decided then, from more than the copy keeps."""
    setattr(error, _DECIDED, transient)
    return error


def _classify(error: BaseException) -> bool | None:
    if isinstance(error, WarehouseMaterializationError):
        return error.transient
    decided = getattr(error, _DECIDED, None)
    if isinstance(decided, bool):
        return decided
    try:
        from google.api_core.exceptions import GoogleAPICallError
    except ImportError:  # pragma: no cover - the BigQuery extra is not installed
        GoogleAPICallError = None  # type: ignore[assignment,misc]  # noqa: N806
    if GoogleAPICallError is not None and isinstance(error, GoogleAPICallError):
        return _api_error_is_transient(error)
    if _is_retry_error(error):
        # The client retried only what its predicate holds transient, until its deadline.
        return True
    if _is_refresh_error(error):
        return _refresh_is_transient(error)
    return True if _is_transport_error(error) else None


def _is_refresh_error(error: BaseException) -> bool:
    try:
        from google.auth.exceptions import RefreshError
    except ImportError:  # pragma: no cover - google-auth comes with the BigQuery client
        return False
    return isinstance(error, RefreshError)


def _refresh_is_transient(error: BaseException) -> bool:
    """Whether a failed refresh of Google credentials may succeed when it is tried again.

    google-auth marks its own retryable; the SDK's credentials raise one from the error of their
    token request, which a response or a failed transport lies behind, one link or several
    down. The first status found decides (every 5xx, a 408 or a 429 passes, as the credential
    sources' own retries hold it: a front such as a CDN answers 520 to 524 when the token
    service cannot be reached); a failed transport passes; with neither, the refresh was refused
    (or got a token it cannot use), and does not pass.
    """
    if getattr(error, "retryable", False) is True:
        return True
    for link in _chain(error):
        if link is error:
            continue
        status = _http_status(link)
        if status is not None:
            # As the SDK's credential sources hold it: any 5xx, a 408 or a 429 may pass.
            return status in _REFRESH_RETRY_STATUSES or 500 <= status <= 599
        if _is_transport_error(link) or _is_unreached(link):
            return True
    return False


def _http_status(error: BaseException) -> int | None:
    """The status of the HTTP response ``error`` reports, if it reports one."""
    from urllib.error import HTTPError

    if isinstance(error, HTTPError):
        return int(error.code)
    response = getattr(error, "response", None)
    status = getattr(response, "status_code", None) if response is not None else None
    return status if isinstance(status, int) else None


def _is_unreached(error: BaseException) -> bool:
    """A request urllib could not send or get an answer to (refused, unresolved, reset)."""
    from urllib.error import HTTPError, URLError

    return isinstance(error, URLError) and not isinstance(error, HTTPError)


def _api_error_is_transient(error: BaseException) -> bool:
    entries = [entry for entry in getattr(error, "errors", None) or () if isinstance(entry, dict)]
    reasons = [str(entry.get("reason")) for entry in entries if entry.get("reason")]
    if reason := getattr(error, "reason", None):
        reasons.append(str(reason))
    if not reasons:
        return getattr(error, "code", None) in TRANSIENT_STATUSES
    messages = _URL.sub(
        " ",
        " ".join(
            [str(getattr(error, "message", "") or error)]
            + [str(entry.get("message", "")) for entry in entries]
        ),
    )
    for reason in reasons:
        if reason in TRANSIENT_REASONS:
            return True
        if reason == "resourcesExceeded" and _CAPACITY.search(messages):
            return True
        if reason == "quotaExceeded" and _RATE.search(messages) and not _DAILY.search(messages):
            return True
        # API request rates and concurrent metadata reads; not a replica limit over days.
        if reason == "apiLimitExceeded" and not _DAILY.search(messages):
            return True
    return False


def _is_retry_error(error: BaseException) -> bool:
    try:
        from google.api_core.exceptions import RetryError
    except ImportError:  # pragma: no cover - the BigQuery extra is not installed
        return False
    return isinstance(error, RetryError)


def _transport_errors() -> tuple[type[BaseException], ...]:
    """A dropped, reset or timed-out connection, as each layer of the client stack raises it."""
    kinds: list[type[BaseException]] = [ConnectionError, TimeoutError, http.client.IncompleteRead]
    try:
        import requests.exceptions

        kinds += [
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.ChunkedEncodingError,
        ]
    except ImportError:  # pragma: no cover - requests comes with the BigQuery client
        pass
    try:
        import urllib3.exceptions

        kinds += [urllib3.exceptions.ProtocolError, urllib3.exceptions.TimeoutError]
    except ImportError:  # pragma: no cover - urllib3 comes with the BigQuery client
        pass
    try:
        import google.auth.exceptions

        kinds.append(google.auth.exceptions.TransportError)
    except ImportError:  # pragma: no cover - google-auth comes with the BigQuery client
        pass
    return tuple(kinds)


def _is_transport_error(error: BaseException) -> bool:
    return isinstance(error, _transport_errors())


__all__ = [
    "TRANSIENT_REASONS",
    "TRANSIENT_STATUSES",
    "TransientWarehouseError",
    "WarehouseConfigurationError",
    "WarehouseConnectionError",
    "WarehouseMaterializationError",
    "is_transient",
    "materialization_error",
]
