"""How a refused ``POST experiments/`` reads: the platform's reason and code.
``training/submitter.py`` prints and raises it.
"""

from __future__ import annotations

import json
from typing import Any, NamedTuple, cast

from tracebloc.api.responses import own_message
from tracebloc.inference import refusal_message

#: The one create refusal worded as missing fields: the platform's
#: ``MANDATORY_FIELDS`` code, or this text from a platform that sends no code.
MISSING_FIELDS = "Mandatory Fields Missing."
MANDATORY_FIELDS_CODE = "MANDATORY_FIELDS"
#: What a refusal with an empty body says.
NO_REASON = "The platform refused the experiment and gave no reason."


class CreateRefusal(NamedTuple):
    """A refused ``POST experiments/``: the platform's reason as it wrote it
    (else the body as sent), its stable ``code`` (None when it names none),
    and whether the platform worded it (sent a ``message`` or a ``code``)."""

    message: str
    code: str | None
    worded: bool


def create_refusal(response: Any) -> CreateRefusal:
    """The :class:`CreateRefusal` a non-201 create answer carries. Never raises."""
    text = response.content.decode("utf-8", errors="replace")
    try:
        body = json.loads(text)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return CreateRefusal(text or NO_REASON, None, False)
    body = cast("dict[str, Any]", body)
    code, message = refusal_message(body, text or NO_REASON)
    code = code or None
    worded = code is not None or own_message(body)
    return CreateRefusal(message, code, worded)


def with_code(text: str, code: str | None) -> str:
    """``text``, naming the refusal's ``code`` when it has one."""
    return f"{text} (code: {code})" if code else text


def is_missing_fields(refusal: CreateRefusal) -> bool:
    """True for the missing-mandatory-field refusal, and no other."""
    if refusal.code is not None:
        return refusal.code == MANDATORY_FIELDS_CODE
    return refusal.message.strip().rstrip(".") == MISSING_FIELDS.rstrip(".")
