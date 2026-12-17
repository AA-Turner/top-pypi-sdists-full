"""The client half of the platform's retryable-error contract.

A server that turns a request away for a *transient* reason — a failover, a
saturated pool, the window where a rotated credential has reached the database
but not the secret store — says so three ways in one answer:

    HTTP/1.1 503 Service Unavailable
    Retry-After: 5

    {"error": "insert failed", "retryable": true, "retry_after": 5}

The body field is the stable machine signal, so a client is not pinned to a
status list; the header is the hint a proxy also understands; the status is for
clients that never parse a body. ``retryable`` is emitted **only when it is
true**, so the rule here is *retry iff it is exactly true* — never "not false".

An answer is therefore worth re-sending when any of these holds:

* the body says ``retryable: true`` — the primary signal;
* the status is 502/503/504 — the fallback for proxies and for servers that
  never learn the field;
* there was no answer at all (a reset connection, a read timeout), which the
  caller classifies, since only it knows whether re-sending its request is safe.

This module is policy only: it classifies, it says how long to wait, and it
keeps the record of what a loop rode through. The waiting itself belongs to the
caller, which owns the clock it must respect (a caller-supplied deadline, an
export thread's shutdown signal).
"""

from __future__ import annotations

import random
import re

import httpx

# Gateway/overload statuses that mean "transiently busy" even from a hop that
# knows nothing about the body contract.
RETRYABLE_STATUSES = frozenset({502, 503, 504})

# How much transient weather one request may ride through.
#
# The floor is measured, not chosen: the longest transient window observed in
# production ran ~46s from the first rejection to recovery, with the rejections
# themselves bunched into a ~15s burst. A budget that expires before ~46s cannot
# ride through the worst window we have actually seen, so the schedule below is
# sized to span at least 60 seconds of wall clock even at the low end of its
# jitter (0.4 + 0.8 + 1.6 + 3.2 + 6.4 + 4×12 = 60.4s over nine waits).
#
# BUDGET_SECONDS is the outer guard on elapsed time rather than attempts: it is
# what stops a server (or a proxy) that keeps asking for the maximum delay from
# parking the caller indefinitely.
MAX_ATTEMPTS = 10
BUDGET_SECONDS = 90.0

# Ordinary backoff cap. A trace upload can wait longer for its byte allowance
# to refill, within BUDGET_SECONDS.
MAX_DELAY_SECONDS = 15.0

_FIRST_DELAY_SECONDS = 0.5

# Multiplicative spread on each wait. Without it, N clients that hit the same
# window retry in lockstep and re-converge on the server that is still coming
# back up.
_JITTER = 0.2

# Scheduled downtime: an operator has put the platform down for minutes, and
# says so with this ``error_code`` on a 503 (serve's apierr.ScheduledDowntime).
# A trace sender waits it out with no budget, because the platform will come
# back and the traces it holds are lost if it gives up.
DOWNTIME_ERROR_CODE = "scheduled_downtime"

# The longest single wait during downtime, its stretch by DOWNTIME_JITTER
# included. Longer than MAX_DELAY_SECONDS, because downtime lasts minutes and a
# client gains nothing by asking more often.
DOWNTIME_MAX_DELAY_SECONDS = 120.0

# The wait when a downtime answer names none.
_DOWNTIME_DEFAULT_DELAY_SECONDS = 30.0

# Each downtime wait is the server's hint stretched by up to this fraction, never
# shortened. When downtime ends, the clients that were waiting come back spread
# over that span instead of in one burst.
DOWNTIME_JITTER = 0.5


def is_retryable(response: httpx.Response) -> bool:
    """Whether this answer is worth re-sending, per the contract above."""
    if signalled_retryable(response):
        return True
    return response.status_code in RETRYABLE_STATUSES


def signalled_retryable(response: httpx.Response) -> bool:
    """Whether the *server itself* said this is retryable, ignoring the status.

    The stricter half of ``is_retryable``, and the right one for a request whose
    re-send would not be safe unless the first one is known not to have landed.
    A server emits this field having already failed the work, so it is a
    statement about that request; 502/504 come from a hop in between that has no
    idea whether the origin processed anything, so they are a guess, and for a
    non-idempotent write a guess is not good enough.
    """
    return _body_says_retryable(response)


# httpcore's ProxyError for a tunnel the proxy turned down starts with its status.
_PROXY_ANSWER = re.compile(r"^(\d{3})\b")


def proxy_refusal(exc: BaseException) -> str | None:
    """The proxy's answer when it refused to open a tunnel to the server for good, else None.

    A proxy that answers ``CONNECT`` with a 4xx, a 501 or a 505 is configured not to
    tunnel there, or not to tunnel at all, and no retry changes that. A 502, 503 or 504
    says the server is out of reach for now, as a failed direct connection would, and
    stays transient.
    """
    if not isinstance(exc, httpx.ProxyError):
        return None
    answer = str(exc)
    status = _PROXY_ANSWER.match(answer)
    if status is None:
        return None
    code = int(status.group(1))
    if 400 <= code < 500 or code in (501, 505):
        return answer
    return None


def never_left_the_client(exc: BaseException) -> bool:
    """Whether this transport failure happened before the request was sent.

    A connection that was never established carries nothing to the server, so
    re-sending is safe even for a request that mints something. A failure after
    the bytes went out — a read timeout, a peer that closed mid-answer — looks
    the same to the caller but may well have been processed, and re-sending it
    is how one intended write becomes two records.
    """
    return isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout))


def retry_after_seconds(response: httpx.Response) -> float | None:
    """The server's own wait hint, uncapped, or None when it gave none.

    The header wins; the body's ``retry_after`` carries the same value and is
    the fallback for a hop that strips headers. Only the seconds form is read —
    the contract sends seconds, and guessing at anything else is worse than
    backing off on our own schedule.
    """
    header = response.headers.get("Retry-After")
    if header is not None:
        try:
            return float(int(str(header).strip()))
        except (TypeError, ValueError):
            pass
    body = _json_body(response)
    if isinstance(body, dict):
        asked = body.get("retry_after")
        if isinstance(asked, (int, float)) and not isinstance(asked, bool):
            return float(asked)
    return None


def delay_for(attempt: int, response: httpx.Response | None = None) -> float:
    """Seconds to wait before retry ``attempt`` (0 is the first retry).

    Exponential with jitter, floored by whatever the server asked for so a
    re-send never arrives sooner than it was told to, and capped so neither the
    schedule nor the hint can run away.
    """
    base = min(_FIRST_DELAY_SECONDS * (2**attempt), MAX_DELAY_SECONDS)
    delay = base * random.uniform(1.0 - _JITTER, 1.0 + _JITTER)  # noqa: S311 — spread, not secrecy
    asked = retry_after_seconds(response) if response is not None else None
    if asked is not None:
        delay = max(delay, asked)
    return min(delay, MAX_DELAY_SECONDS)


def is_trace_throttle(response: httpx.Response) -> bool:
    """Serve refused the upload before writing and will replenish the allowance."""
    if response.status_code != 429:
        return False
    body = _json_body(response)
    return isinstance(body, dict) and body.get("error_code") == "trace_rate_limit" and body.get("retryable") is True


def is_downtime(response: httpx.Response) -> bool:
    """Whether this answer says the platform is in scheduled downtime."""
    body = _json_body(response)
    return isinstance(body, dict) and body.get("error_code") == DOWNTIME_ERROR_CODE


def downtime_message(response: httpx.Response) -> str:
    """The operator's message in a downtime answer, or a plain sentence when it has none."""
    body = _json_body(response)
    message = body.get("error") if isinstance(body, dict) else None
    if isinstance(message, str) and message.strip():
        return message.strip()
    return "The cmpnd platform is down for scheduled maintenance."


def downtime_delay(response: httpx.Response) -> float:
    """Seconds to wait before re-sending a request that met downtime.

    The server's ``Retry-After``, stretched by up to DOWNTIME_JITTER so the clients
    holding work do not all return at once when downtime ends. The stretched wait
    is at most DOWNTIME_MAX_DELAY_SECONDS, so a hint longer than the cap allows
    for its stretch is shortened first, and the clients stay spread.
    """
    asked = retry_after_seconds(response)
    base = _DOWNTIME_DEFAULT_DELAY_SECONDS if asked is None else asked
    base = min(max(base, 1.0), DOWNTIME_MAX_DELAY_SECONDS / (1.0 + DOWNTIME_JITTER))
    return base * random.uniform(1.0, 1.0 + DOWNTIME_JITTER)  # noqa: S311 — spread, not secrecy


class TransientTally:
    """The record of what a retry loop rode through.

    A run that survived several transient answers and one that never hit a blip
    must not be indistinguishable afterwards, so the loops carry this and name
    it: in a warning when they recover, and in the terminal error's own sentence
    when the budget runs out.
    """

    def __init__(self) -> None:
        self.count: int = 0
        self.labels: dict[str, int] = {}
        self.first_at: float | None = None
        self.sample: str = ""
        # Seconds spent waiting out scheduled downtime since first_at. They do
        # not count against the budget.
        self.paused: float = 0.0

    def record(self, label: str, at: float, sample: str = "") -> None:
        """Note one transient answer, labelled by status code or exception type."""
        self.count += 1
        self.labels[label] = self.labels.get(label, 0) + 1
        if self.first_at is None:
            self.first_at = at
        if sample:
            self.sample = sample.strip()[:400]

    def pause(self, seconds: float) -> None:
        """Note time spent in scheduled downtime, its requests and waits both,
        which the budget does not count."""
        if self.first_at is not None:
            self.paused += seconds

    def elapsed(self, now: float) -> float:
        if self.first_at is None:
            return 0.0
        return max(0.0, now - self.first_at - self.paused)

    def exhausted(self, now: float) -> bool:
        return self.count >= MAX_ATTEMPTS or self.elapsed(now) >= BUDGET_SECONDS

    def export_delay(self, now: float, response: httpx.Response | None) -> float | None:
        """Stop if the next upload cannot fit rather than retry before the refill."""
        if self.exhausted(now):
            return None
        delay = delay_for(self.count - 1, response)
        if response is not None and is_trace_throttle(response):
            delay = max(delay, retry_after_seconds(response) or 0.0)
            if self.elapsed(now) + delay >= BUDGET_SECONDS:
                return None
        return delay

    def describe(self, now: float) -> str:
        """e.g. ``7 transient responses over 63.4s (503=6, ConnectError=1)``."""
        noun = "response" if self.count == 1 else "responses"
        mix = ", ".join(f"{label}={n}" for label, n in sorted(self.labels.items()))
        return f"{self.count} transient {noun} over {self.elapsed(now):.1f}s ({mix})"


# The ids in the paths a recovery line names, so the line names routes, not traces: a
# trace's id before its spans, start or finalize, and a program's name.
_PATH_IDS = re.compile(r"(/traces/)[^/]+(?=/(?:spans|start|finalize)$)|(/programs/by-name/)[^/]+$")


def route_of(method: str, path: str) -> str:
    """``method path`` with its ids replaced, e.g. ``POST /api/v1/traces/{id}/spans``."""

    def placeholder(match: re.Match[str]) -> str:
        return match.group(1) + "{id}" if match.group(1) else match.group(2) + "{name}"

    return f"{method} {_PATH_IDS.sub(placeholder, path)}"


class Recoveries:
    """What a sender's requests rode through before they succeeded, for one line.

    An outage that ends with many requests waiting to retry would otherwise log a line
    for each. The sender adds each recovered request here and logs the sum once its
    sends have settled.
    """

    def __init__(self) -> None:
        self.requests = 0
        self.tally = TransientTally()
        self.routes: dict[str, int] = {}
        # When the first request was added, for when to report, and when the last one
        # succeeded, where the outage the line describes ended.
        self.first_added_at: float | None = None
        self.recovered_at: float | None = None

    def add(
        self, tally: TransientTally, since: tuple[int, dict[str, int]], method: str, path: str, *, at: float
    ) -> None:
        """Add one request that recovered at ``at``: what ``tally`` recorded after ``since``,
        its snapshot before the request, as a tally can be shared across requests."""
        _, labels_before = since
        self.requests += 1
        if self.first_added_at is None:
            self.first_added_at = at
        self.recovered_at = at if self.recovered_at is None else max(self.recovered_at, at)
        for label, n in tally.labels.items():
            added = n - labels_before.get(label, 0)
            if added > 0:
                self.tally.labels[label] = self.tally.labels.get(label, 0) + added
                self.tally.count += added
        if tally.first_at is not None and (self.tally.first_at is None or tally.first_at < self.tally.first_at):
            self.tally.first_at = tally.first_at
        route = route_of(method, path)
        self.routes[route] = self.routes.get(route, 0) + 1

    def describe(self) -> str:
        """e.g. ``6 requests rode through 9 transient responses over 41.2s (503=9) to POST /api/v1/traces``.

        The window ends at the last recovery, not when the line is logged.
        """
        noun = "request" if self.requests == 1 else "requests"
        routes = ", ".join(sorted(self.routes))
        ended = self.recovered_at if self.recovered_at is not None else 0.0
        return f"{self.requests} {noun} rode through {self.tally.describe(ended)} to {routes}"


def snapshot(tally: TransientTally) -> tuple[int, dict[str, int]]:
    """What ``tally`` holds now, for :meth:`Recoveries.add`."""
    return tally.count, dict(tally.labels)


def _body_says_retryable(response: httpx.Response) -> bool:
    body = _json_body(response)
    return isinstance(body, dict) and body.get("retryable") is True


def _json_body(response: httpx.Response) -> object:
    try:
        return response.json()
    except Exception:  # noqa: BLE001 — a body we can't parse simply carries no signal
        return None
