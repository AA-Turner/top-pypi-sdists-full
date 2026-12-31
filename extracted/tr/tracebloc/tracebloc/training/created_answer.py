"""``POST experiments/``, and what its 201 says: the run's key and the budget warning.

The run exists by the time either is read, so a body that names no run is an
:class:`APIError` that says so, never a parse error a user would retry on. So
is no answer at all (:func:`create_experiment`).
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, cast

from termcolor import colored

from tracebloc.api.idempotent_create import OutcomeUnknownError, post_create
from tracebloc.console.logger import say
from tracebloc.exceptions import APIError
from tracebloc.utils.errors import format_exception

if TYPE_CHECKING:
    import requests

#: What a 201 without a readable run id means: the run exists, so a retry
#: would start a second one. ``inference.ACCEPTED_BUT_NO_ID``'s case.
ACCEPTED_BUT_NO_ID = (
    "The platform accepted the experiment, but its answer did not name the "
    "run, so its id is unknown. Do not start it again: look for the run on "
    "the Experiments tab of your use case"
)

#: What a create the platform neither confirmed nor refused in time means.
MAY_EXIST = (
    "The platform did not confirm the experiment, so the run may exist. Do not "
    "start it again: look for the run on the Experiments tab of your use case"
)

#: The key of ``POST experiments/``'s 201 body that carries the budget warning
#: (backend#5361): a sentence, or null when the plan's estimate fits.
BUDGET_WARNING_FIELD = "budget_warning"


def _with_link(text: str, use_cases_url: str | None) -> str:
    return f"{text}: {use_cases_url}" if use_cases_url else text


def create_experiment(
    client: Any, payload: dict[str, Any], use_cases_url: str | None
) -> requests.Response:
    """Post the create under one key (:func:`post_create`); return the answer
    that settles it. A create left open prints and raises :data:`MAY_EXIST`,
    with the link to the use cases when there is one."""
    may_exist = _with_link(MAY_EXIST, use_cases_url)
    try:
        return post_create(client, "experiments/", may_exist=may_exist, data=payload)
    except OutcomeUnknownError as error:
        say(colored(f"Error: {error.message}", "red"), "\n", level=logging.ERROR)
        raise


def created_body(response: Any, use_cases_url: str | None) -> dict[str, Any]:
    """The 201's JSON object, with a non-empty string ``experiment_key``.

    Any other body prints and raises :data:`ACCEPTED_BUT_NO_ID` as an
    :class:`APIError`, with the link to the use cases when there is one and
    what was wrong with the answer, never the body itself.
    """
    cause: ValueError | None = None
    try:
        body: object = json.loads(response.content.decode("utf-8"))
    except ValueError as error:  # not JSON, or not UTF-8
        cause = error
        reason = f"unreadable answer: {format_exception(error)}"
    else:
        if isinstance(body, dict):
            content = cast("dict[str, Any]", body)
            key = content.get("experiment_key")
            if isinstance(key, str) and key:
                return content
            reason = "no experiment_key"
        else:
            reason = "the answer is not a JSON object"
    message = f"{_with_link(ACCEPTED_BUT_NO_ID, use_cases_url)} ({reason})."
    say(colored(f"Error: {message}", "red"), "\n", level=logging.ERROR)
    raise APIError(response.status_code, message) from cause


def budget_warning_from(content: Any) -> str | None:
    """The backend's budget warning from a create answer, else ``None``.

    An older backend sends no such key; anything but a non-empty string is
    no warning, so this never raises on a 201 the server already accepted.
    """
    if not isinstance(content, dict):
        return None
    warning: object = cast("dict[str, Any]", content).get(BUDGET_WARNING_FIELD)
    if isinstance(warning, str) and warning.strip():
        return warning.strip()
    return None
