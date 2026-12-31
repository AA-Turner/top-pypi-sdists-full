"""A create that starts one run however long the platform takes to answer.

``POST experiments/`` and ``POST experiments/inference-only/`` can outlast the
client's read timeout while the platform goes on and creates the run. So each
create carries one ``Idempotency-Key``: when no answer comes back, the same
request goes out again under the same key, and the platform answers it with the
run it already made instead of making a second one. While the first request is
still running it answers 409 :data:`KEY_IN_PROGRESS`, which is waited out.

The platform ties a key to the sign-in that sent it and to the exact body, so
the caller builds its payload once, and a new sign-in ends the re-sending.
"""

from __future__ import annotations

import logging
import ssl
import time
import uuid
from typing import Any, Protocol, cast

import requests
from termcolor import colored
from urllib3.exceptions import ConnectTimeoutError, NewConnectionError, ProxyError

from tracebloc.api.responses import error_code, error_text
from tracebloc.api.retry_after import retry_after_seconds
from tracebloc.console.logger import say
from tracebloc.exceptions import APIError
from tracebloc.utils.errors import format_exception


class CreateClient(Protocol):
    """What :func:`post_create` uses of ``TraceblocClient``, which sits above ``api``."""

    @property
    def token(self) -> str | None: ...

    def post(self, path: str, **kwargs: Any) -> requests.Response: ...


KEY_HEADER = "Idempotency-Key"
#: 409: the first request with this key is still running.
KEY_IN_PROGRESS = "IDEMPOTENCY_KEY_IN_PROGRESS"
#: 409: the key was sent with a different request.
KEY_REUSED = "IDEMPOTENCY_KEY_REUSED"

#: How long after the first send a create is still re-sent, and the pause before each.
MAX_WAIT_SECONDS = 180.0
RESEND_PAUSE_SECONDS = 5.0

#: The gateway's statuses for "the platform did not answer": the request may
#: have reached it all the same. The create endpoints never answer these.
NO_ANSWER_STATUSES = frozenset({502, 504})

STILL_WAITING = (
    "The platform has not answered yet. Still waiting for the run: asking "
    "again does not start a second one."
)

#: The failures that come before a request leaves: no connection was made.
_NEVER_SENT = (
    ConnectTimeoutError, NewConnectionError, ProxyError, ssl.SSLCertVerificationError
)
_LOST_ANSWER = (
    requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError
)

# Indirections so tests can run the waits without sleeping.
_sleep = time.sleep
_now = time.monotonic


class OutcomeUnknownError(APIError):
    """A create the platform never confirmed or refused: the run may exist."""


def _may_have_arrived(error: APIError) -> bool:
    """Whether the request behind ``error`` can have reached the platform."""
    cause: object = error.__cause__
    if not isinstance(cause, _LOST_ANSWER):
        return False
    # requests wraps urllib3's error, which wraps the socket's or ssl's.
    while isinstance(cause, BaseException):
        if isinstance(cause, _NEVER_SENT):
            return False
        cause = getattr(cause, "reason", None) or (cause.args[0] if cause.args else None)
    return True


def _fields(response: requests.Response) -> dict[str, Any]:
    """The answer's JSON object, or ``{}``."""
    try:
        body: object = response.json()
    except ValueError:
        return {}
    return cast("dict[str, Any]", body) if isinstance(body, dict) else {}


def _settles(response: requests.Response, unanswered: bool) -> bool:
    """Whether the answer says what became of the run.

    ``unanswered``: an earlier send got no answer. A 429 or a bare 503 then says
    nothing about that send, where on a first send it means nothing was created.
    """
    status = response.status_code
    if status in NO_ANSWER_STATUSES:
        return False
    if status == 409 and error_code(_fields(response)) == KEY_IN_PROGRESS:
        return False
    if not unanswered:
        return True
    return status != 429 and not (status == 503 and error_text(_fields(response)) is None)


def post_create(
    client: CreateClient, path: str, *, may_exist: str, **body: Any
) -> requests.Response:
    """POST a create under one ``Idempotency-Key``; return the answer that settles it.

    ``body`` is the request's ``data=`` or ``json=``, sent unchanged each time.
    ``may_exist`` says, without a full stop, that the run may exist and where to
    look. It is what :class:`OutcomeUnknownError` reads when no answer settles
    the create within :data:`MAX_WAIT_SECONDS`, and is printed when the wait is
    interrupted.

    Raises:
        OutcomeUnknownError: The run may exist.
        APIError: The request never reached the platform: no run exists.
    """
    try:
        return _post_until_settled(client, path, may_exist, body)
    except KeyboardInterrupt:
        say(colored(f"Stopped waiting. {may_exist}.", "yellow"), "\n", level=logging.WARNING)
        raise


def _post_until_settled(
    client: CreateClient, path: str, may_exist: str, body: dict[str, Any]
) -> requests.Response:
    headers = {KEY_HEADER: str(uuid.uuid4())}
    token = client.token
    deadline = _now() + MAX_WAIT_SECONDS
    unanswered = False
    while True:
        status, pause = 0, RESEND_PAUSE_SECONDS
        cause: APIError | None = None
        try:
            response = client.post(path, headers=headers, raise_on_error=False, **body)
        except APIError as error:
            if not (unanswered or _may_have_arrived(error)):
                raise
            cause = error
            seen = f"no answer: {format_exception(error.__cause__ or error)}"
        else:
            status = response.status_code
            seen = f"HTTP {status}"
            # Refused before the key was read, or not matched to it: no word on
            # the earlier send, and sending again would get the same.
            dead_end = unanswered and (
                status == 401 or error_code(_fields(response)) == KEY_REUSED
            )
            if dead_end:
                raise OutcomeUnknownError(status, f"{may_exist} ({seen}).")
            if _settles(response, unanswered):
                return response
            pause = max(pause, retry_after_seconds(response) or 0.0)
        if _now() + pause > deadline:
            raise OutcomeUnknownError(status, f"{may_exist} ({seen}).") from cause
        if not unanswered:
            say(colored(STILL_WAITING, "yellow"), "\n", level=logging.WARNING)
        unanswered = True
        _sleep(pause)
        if client.token != token:
            raise OutcomeUnknownError(status, f"{may_exist} (signed in again).") from cause
