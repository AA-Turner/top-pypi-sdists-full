"""The second sign-in step for a person with two-factor authentication on.

A password sign-in (``api-token-auth/``) for such a person answers
``401 {"code": "TWO_FACTOR_REQUIRED", "detail", "mfa_ticket"}`` instead of a
token. The sign-in is finished by posting the ticket with a code from their
authenticator app, or one of their recovery codes, to ``auth/2fa/verify``,
which answers the usual login body. A backend without two-factor
authentication never sends that 401, so nothing here runs for it.

Where the code comes from is the caller's choice (:data:`TwoFactorCode`): a
string it already holds, a callable asked once per try (an authenticator
library's ``now``, or :func:`prompt_for_code` at a terminal), or nothing, in
which case sign-in stops with :class:`~tracebloc.exceptions.TwoFactorRequiredError`
rather than prompting where no one can answer. The code and the ticket are
never logged nor put in an error message.
"""

from __future__ import annotations

import getpass
import json
import logging
import math
import sys
from collections.abc import Callable, Mapping
from typing import Any, cast

import requests

from tracebloc.api.retry_after import retry_after_seconds
from tracebloc.console.logger import say
from tracebloc.exceptions import AuthenticationError, TwoFactorLockedError, TwoFactorRequiredError

#: The backend's names for the answers this step handles (RFC-0508 D5).
REQUIRED = "TWO_FACTOR_REQUIRED"
CODE_INVALID = "TWO_FACTOR_CODE_INVALID"
TICKET_INVALID = "TWO_FACTOR_TICKET_INVALID"
LOCKED = "TWO_FACTOR_LOCKED"

#: Where the ticket and the code are posted.
VERIFY_PATH = "auth/2fa/verify"

#: A code the caller holds, a callable asked for one on every try, or nothing.
TwoFactorCode = str | Callable[[], str] | None

#: How many digits an authenticator-app code has; any other answer is a recovery code.
_CODE_DIGITS = 6

_PROMPT = (
    "Two-factor code (6 digits from your authenticator app, "
    "or one of your recovery codes): "
)

_NO_PROMPT_HELP = (
    "This session cannot ask for the code. Run it where you can type the code, "
    "pass it as User(..., two_factor_code=...), or sign in with the tracebloc "
    "CLI (tb login)."
)

_REPEATED = (
    "The two-factor code given is the one just refused, so it was not sent again. "
    "Sign in again with the next code from your authenticator app."
)


def _body(response: requests.Response) -> Mapping[str, Any]:
    """The response's JSON object, or an empty mapping when it has none."""
    try:
        body = response.json()
    except (ValueError, json.JSONDecodeError):
        return {}
    return cast("dict[str, Any]", body) if isinstance(body, dict) else {}


def _detail(body: Mapping[str, Any], fallback: str) -> str:
    detail = body.get("detail")
    return detail.strip() if isinstance(detail, str) and detail.strip() else fallback


def _int_or_none(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)) and math.isfinite(value):
        return max(0, math.ceil(value))
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def is_required(response: requests.Response) -> bool:
    """Whether a sign-in answer is ``401 TWO_FACTOR_REQUIRED``: the second step."""
    return response.status_code == 401 and _body(response).get("code") == REQUIRED


def _ticket(first: requests.Response) -> str:
    """The ``mfa_ticket`` of a ``401 TWO_FACTOR_REQUIRED`` answer.

    Raises:
        AuthenticationError: The answer names the step but carries no ticket.
    """
    body = _body(first)
    ticket = body.get("mfa_ticket")
    if not (isinstance(ticket, str) and ticket):
        raise AuthenticationError(
            _detail(body, "Two-factor authentication is required.")
            + " The sign-in answer carried no ticket for the code; please sign in again."
        )
    return ticket


def _answer_fields(answer: str) -> dict[str, str]:
    """``{"code": ...}`` for six digits (spaces ignored), else ``{"recovery_code": ...}``."""
    compact = "".join(answer.split())
    if len(compact) == _CODE_DIGITS and compact.isascii() and compact.isdigit():
        return {"code": compact}
    return {"recovery_code": answer.strip()}


def prompt_for_code() -> str:
    """Ask at the prompt until something is typed; the answer is not echoed.

    Hidden like a password, so a recovery code never lands in a notebook's
    saved output.
    """
    while True:
        answer = getpass.getpass(_PROMPT).strip()
        if answer:
            return answer


def complete_sign_in(
    first: requests.Response,
    code: TwoFactorCode,
    send: Callable[..., requests.Response],
) -> requests.Response:
    """Post ``first``'s ticket with a code until the backend accepts one.

    ``first`` is the sign-in answer :func:`is_required` is true of, and
    ``send(json=...)`` posts a body to :data:`VERIFY_PATH`. A wrong code is asked
    for again while the backend has tries left, but only from a callable, and a
    code already refused is never sent again (an authenticator's ``now`` repeats
    one for its whole time step): each would only spend a try.

    Returns:
        The verify response once it is not one of this step's refusals: the
        login body on success, or any other answer for the caller to raise.

    Raises:
        TwoFactorRequiredError: ``code`` is ``None``: no one to ask.
        TwoFactorLockedError: ``429 TWO_FACTOR_LOCKED``; ``retry_after`` says when.
        AuthenticationError: A wrong code with no try left (or a fixed one), a
            callable repeating a refused code, a blank code, or an expired, spent
            or missing ticket.
    """
    ticket = _ticket(first)
    if code is None:
        detail = _detail(_body(first), "Two-factor authentication is on for this account.")
        raise TwoFactorRequiredError(f"{detail} {_NO_PROMPT_HELP}", detail=detail)
    refused: list[dict[str, str]] = []
    while True:
        # A callable from a script may return anything; only a non-blank str is sent.
        answer = cast(object, code() if callable(code) else code)
        if not (isinstance(answer, str) and answer.strip()):
            raise AuthenticationError("No two-factor code was given.")
        fields = _answer_fields(answer)
        if fields in refused:  # resending it would only spend a try
            if code is prompt_for_code:
                say("That code was just refused; enter a new one.", level=logging.WARNING)
                continue
            raise AuthenticationError(_REPEATED)
        response = send(json={"mfa_ticket": ticket, **fields})
        body = _body(response)
        refusal = body.get("code")
        if response.status_code == 400 and refusal == CODE_INVALID:
            refused.append(fields)
            tries_left = _int_or_none(body.get("tries_left"))
            detail = _detail(body, "That two-factor code was not accepted.")
            if callable(code) and tries_left:
                say(f"{detail} Tries left: {tries_left}.", level=logging.WARNING)
                continue
            raise AuthenticationError(f"{detail} Please sign in again.")
        if response.status_code == 401 and refusal == TICKET_INVALID:
            detail = _detail(body, "The sign-in has expired.")
            raise AuthenticationError(f"{detail} Please sign in again.")
        if response.status_code == 429 and refusal == LOCKED:
            retry_after = _int_or_none(body.get("retry_after"))
            if retry_after is None:
                retry_after = _int_or_none(retry_after_seconds(response))
            detail = _detail(body, "Too many two-factor codes were tried.")
            when = (
                f"Try again in {retry_after} seconds."
                if retry_after is not None
                else "Try again later."
            )
            raise TwoFactorLockedError(f"{detail} {when}", retry_after=retry_after)
        return response


def _stdin_is_terminal() -> bool:
    try:
        return sys.stdin is not None and sys.stdin.isatty()
    except (AttributeError, ValueError):  # replaced or closed stdin
        return False


def code_source(given: TwoFactorCode, *, prompted: bool) -> TwoFactorCode:
    """Where a sign-in's code comes from: ``given`` when the caller passed one,
    else :func:`prompt_for_code` when someone is there to answer it (they just
    typed their credentials at a prompt, or stdin is a terminal), else ``None``.

    Never a prompt otherwise: a notebook kernel or job with no one at it would
    wait on it forever (see :mod:`tracebloc.auth.env_login`).
    """
    if given is not None:
        return given
    if prompted or _stdin_is_terminal():
        return prompt_for_code
    return None
