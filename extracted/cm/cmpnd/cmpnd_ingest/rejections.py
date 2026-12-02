"""Tell the user when the server rejects trace data for good.

The exporter sends traces from a background thread, so a refusal never reaches
the program as an exception. A refusal the exporter will not retry is a 4xx
other than 429: the server read the request and will refuse it again unchanged.
A 429 is backpressure and a 5xx is the server's fault, and the exporter keeps
its own handling for both.

For each rejection the exporter drops the records, counts them under the
``rejected`` reason and logs one ERROR line. The first rejection for each pair of
status and ``error_code`` in a process also raises a
:class:`TraceIngestRejectedWarning`, a ``UserWarning``, so Python shows it by
default. The warning carries the server's ``error``, ``error_code``, ``field``
and ``upgrade`` values and the number of records dropped. A contract refusal
also names the upgrade command.

Silence the warning in code with
``warnings.filterwarnings("ignore", category=cmpnd.TraceIngestRejectedWarning)``.
The ERROR log line stays.
"""

from __future__ import annotations

import json
import re
import threading
import warnings
from dataclasses import dataclass

import httpx

from . import process_local, retry

# The error code serve gives a submission an older producer built under a
# stricter contract. Only an upgrade fixes it.
CONTRACT_ERROR_CODE = "trace_submission_contract"

UPGRADE_COMMAND = "pip install -U cmpnd"

# The status that is backpressure, not a rejection. The exporter drops the
# records as shed by the server.
_SHED_STATUS = 429

_TEXT_LIMIT = 300


class TraceIngestRejectedWarning(UserWarning):
    """The server rejected trace data, and the exporter dropped it without a resend.

    ``status``, ``error``, ``error_code``, ``field`` and ``upgrade`` come from the
    server's answer, and each is ``None`` when the answer did not carry it.
    ``dropped`` is the number of records the exporter dropped for this rejection.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int,
        error: str | None,
        error_code: str | None,
        field: str | None,
        upgrade: str | None,
        dropped: int,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.error = error
        self.error_code = error_code
        self.field = field
        self.upgrade = upgrade
        self.dropped = dropped


@dataclass(frozen=True)
class Rejection:
    """The facts of one refusal the exporter will not retry."""

    status: int
    method: str
    path: str
    error: str | None
    error_code: str | None
    field: str | None
    upgrade: str | None

    @property
    def needs_upgrade(self) -> bool:
        return self.upgrade is not None or (
            self.error_code == CONTRACT_ERROR_CODE
            and (
                self.field is None
                or re.fullmatch(r"(?:\[\d+\]\.)?(?:spans\[\d+\]\.)?schema_version", self.field) is not None
            )
        )


def bounded(value: str, limit: int = _TEXT_LIMIT) -> str:
    """A server-supplied string, shortened, with control characters escaped for a log line."""
    return json.dumps(value[:limit], ensure_ascii=True)[1:-1]


def rejection_of(exc: BaseException) -> Rejection | None:
    """The rejection ``exc`` carries, or None when the exporter handles it otherwise."""
    if not isinstance(exc, httpx.HTTPStatusError):
        return None
    response = exc.response
    status = response.status_code
    if status == _SHED_STATUS or not 400 <= status < 500 or retry.is_retryable(response):
        return None
    try:
        body = response.json()
    except (ValueError, httpx.ResponseNotRead):
        body = None
    if not isinstance(body, dict):
        body = {}

    def string(key: str) -> str | None:
        value = body.get(key)
        return bounded(value) if isinstance(value, str) and value else None

    return Rejection(
        status=status,
        method=exc.request.method,
        path=exc.request.url.path,
        error=string("error"),
        error_code=string("error_code"),
        field=string("field"),
        upgrade=string("upgrade"),
    )


def describe(rejection: Rejection, subject: str, dropped: str) -> str:
    """One message that states the rejection, what it cost and how to fix it.

    ``subject`` names what was sent, such as "the spans of trace X", and
    ``dropped`` names the records, such as "3 records (1 trace, 2 spans)".
    """
    message = (
        f"cmpnd: the server rejected {subject}, and the exporter dropped {dropped} without a resend. "
        f"HTTP {rejection.status} for {rejection.method} {rejection.path}"
    )
    if rejection.error:
        message += f": {rejection.error}"
    named = (("error_code", rejection.error_code), ("field", rejection.field))
    facts = [f"{name}={value}" for name, value in named if value]
    if facts:
        message += f" ({', '.join(facts)})"
    message += "."
    if rejection.upgrade:
        message += f" {rejection.upgrade}"
    if rejection.needs_upgrade:
        message += f" Upgrade with: {UPGRADE_COMMAND}"
    return message


_warned: set[tuple[int, str]] = set()


def _lock() -> threading.Lock:
    """This process's lock for the warned set.

    Built by the process that takes it (see ``process_local``), so a lock another
    thread held when this process was forked never blocks it. The set of warned
    keys is copied into a child, so a child does not repeat a warning its parent gave.
    """
    return process_local.lock("rejections")


def warn_once(rejection: Rejection, message: str, *, dropped: int) -> None:
    """Raise the warning for the first rejection of its status and error code.

    Never raises: it runs on the exporter's threads, and a warnings filter set to
    ``error`` must not turn a dropped record into a failed export loop.
    """
    key = (rejection.status, rejection.error_code or "")
    with _lock():
        if key in _warned:
            return
        _warned.add(key)
    warning = TraceIngestRejectedWarning(
        message,
        status=rejection.status,
        error=rejection.error,
        error_code=rejection.error_code,
        field=rejection.field,
        upgrade=rejection.upgrade,
        dropped=dropped,
    )
    try:
        warnings.warn(warning, stacklevel=2)
    except Exception:  # noqa: BLE001, S110 — the ERROR log already carries the facts
        pass
